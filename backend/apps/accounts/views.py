import logging
import random
import string
from datetime import timedelta

from django.conf import settings
from django.contrib.auth import authenticate
from django.utils import timezone
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenRefreshView
from rest_framework_simplejwt.exceptions import TokenError

from .models import User, OTPVerification, AuditLog
from .serializers import (
    UserRegistrationSerializer,
    CustomTokenObtainPairSerializer,
    OTPVerifySerializer,
    PasswordResetRequestSerializer,
    PasswordResetConfirmSerializer,
    ChangePasswordSerializer,
    UserProfileSerializer,
)
from .tasks import send_verification_email, send_password_reset_email

logger = logging.getLogger(__name__)


def _get_client_ip(request):
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        return x_forwarded_for.split(',')[0].strip()
    return request.META.get('REMOTE_ADDR')


def _generate_otp(length=6):
    return ''.join(random.choices(string.digits, k=length))


def _create_otp(user, otp_type):
    OTPVerification.objects.filter(user=user, otp_type=otp_type, is_used=False).update(is_used=True)
    code = _generate_otp()
    expires_at = timezone.now() + timedelta(minutes=getattr(settings, 'OTP_EXPIRY_MINUTES', 10))
    OTPVerification.objects.create(
        user=user,
        otp_type=otp_type,
        otp_code=code,
        expires_at=expires_at,
    )
    return code


def _log_action(user, action, request, resource_type='', resource_id='', extra=None):
    try:
        AuditLog.objects.create(
            user=user,
            action=action,
            resource_type=resource_type,
            resource_id=str(resource_id),
            ip_address=_get_client_ip(request),
            user_agent=request.META.get('HTTP_USER_AGENT', '')[:500],
            extra_data=extra or {},
        )
    except Exception:
        logger.exception('Failed to write audit log for action=%s', action)


class RegisterView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = UserRegistrationSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(
                {'success': False, 'errors': serializer.errors},
                status=status.HTTP_400_BAD_REQUEST,
            )

        user = serializer.save()
        otp_code = _create_otp(user, 'email')

        try:
            send_verification_email.delay(str(user.id), otp_code)
        except Exception:
            logger.exception('Failed to enqueue verification email for user=%s', user.id)

        _log_action(user, 'register', request, 'user', user.id)

        return Response({
            'success': True,
            'message': 'Registration successful. Please verify your email with the OTP sent.',
            'data': {
                'id': str(user.id),
                'email': user.email,
                'full_name': user.full_name,
                'role': user.role,
                'is_verified': user.is_verified,
            },
        }, status=status.HTTP_201_CREATED)


class LoginView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        email = request.data.get('email', '').strip().lower()
        password = request.data.get('password', '')

        if not email or not password:
            return Response(
                {'success': False, 'message': 'Email and password are required.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        user = authenticate(request, email=email, password=password)
        if user is None:
            return Response(
                {'success': False, 'message': 'Invalid credentials.'},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        if not user.is_active:
            return Response(
                {'success': False, 'message': 'Account is disabled. Contact support.'},
                status=status.HTTP_403_FORBIDDEN,
            )

        try:
            token_serializer = CustomTokenObtainPairSerializer(
                data={'email': email, 'password': password}
            )
            token_serializer.is_valid(raise_exception=True)
            token_data = token_serializer.validated_data
        except Exception as exc:
            return Response(
                {'success': False, 'message': str(exc)},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        user.last_login_ip = _get_client_ip(request)
        user.save(update_fields=['last_login_ip', 'updated_at'])

        _log_action(user, 'login', request, 'user', user.id)

        return Response({'success': True, 'data': token_data})


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        refresh_token = request.data.get('refresh_token')
        if not refresh_token:
            return Response(
                {'success': False, 'message': 'refresh_token is required.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            token = RefreshToken(refresh_token)
            token.blacklist()
        except TokenError as exc:
            return Response(
                {'success': False, 'message': str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )

        _log_action(request.user, 'logout', request, 'user', request.user.id)
        return Response({'success': True, 'message': 'Logged out successfully.'})


class OTPVerifyView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = OTPVerifySerializer(data=request.data)
        if not serializer.is_valid():
            return Response(
                {'success': False, 'errors': serializer.errors},
                status=status.HTTP_400_BAD_REQUEST,
            )

        data = serializer.validated_data
        try:
            user = User.objects.get(email=data['email'])
        except User.DoesNotExist:
            return Response(
                {'success': False, 'message': 'User not found.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        otp = (
            OTPVerification.objects
            .filter(user=user, otp_type=data['otp_type'], otp_code=data['otp_code'], is_used=False)
            .order_by('-created_at')
            .first()
        )

        if otp is None:
            return Response(
                {'success': False, 'message': 'Invalid OTP.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        otp.attempts += 1
        otp.save(update_fields=['attempts'])

        if not otp.is_valid:
            return Response(
                {'success': False, 'message': 'OTP expired or too many attempts.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        otp.is_used = True
        otp.save(update_fields=['is_used'])

        if data['otp_type'] == 'email':
            user.is_verified = True
            user.save(update_fields=['is_verified', 'updated_at'])

        _log_action(user, f'otp_verify_{data["otp_type"]}', request, 'user', user.id)
        return Response({'success': True, 'message': 'OTP verified successfully.'})


class ResendOTPView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        email = request.data.get('email', '').strip().lower()
        otp_type = request.data.get('otp_type', 'email')

        if not email:
            return Response(
                {'success': False, 'message': 'Email is required.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        valid_types = [choice[0] for choice in OTPVerification.OTP_TYPE_CHOICES]
        if otp_type not in valid_types:
            return Response(
                {'success': False, 'message': f'Invalid OTP type. Choices: {valid_types}'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            user = User.objects.get(email=email)
        except User.DoesNotExist:
            return Response({'success': True, 'message': 'If the email exists, an OTP has been sent.'})

        recent = OTPVerification.objects.filter(
            user=user,
            otp_type=otp_type,
            is_used=False,
            created_at__gte=timezone.now() - timedelta(minutes=1),
        ).exists()
        if recent:
            return Response(
                {'success': False, 'message': 'Please wait at least 1 minute before requesting a new OTP.'},
                status=status.HTTP_429_TOO_MANY_REQUESTS,
            )

        otp_code = _create_otp(user, otp_type)

        try:
            if otp_type in ['email', 'login']:
                send_verification_email.delay(str(user.id), otp_code)
            elif otp_type == 'password_reset':
                send_password_reset_email.delay(str(user.id), otp_code)
        except Exception:
            logger.exception('Failed to enqueue OTP email for user=%s type=%s', user.id, otp_type)

        return Response({'success': True, 'message': 'OTP sent successfully.'})


class PasswordResetRequestView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = PasswordResetRequestSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(
                {'success': False, 'errors': serializer.errors},
                status=status.HTTP_400_BAD_REQUEST,
            )

        email = serializer.validated_data['email'].lower()
        try:
            user = User.objects.get(email=email)
            otp_code = _create_otp(user, 'password_reset')
            send_password_reset_email.delay(str(user.id), otp_code)
            _log_action(user, 'password_reset_request', request, 'user', user.id)
        except User.DoesNotExist:
            pass  # Security: never reveal whether email is registered

        return Response({
            'success': True,
            'message': 'If this email is registered, a password reset OTP has been sent.',
        })


class PasswordResetConfirmView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = PasswordResetConfirmSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(
                {'success': False, 'errors': serializer.errors},
                status=status.HTTP_400_BAD_REQUEST,
            )

        data = serializer.validated_data
        try:
            user = User.objects.get(email=data['email'].lower())
        except User.DoesNotExist:
            return Response(
                {'success': False, 'message': 'User not found.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        otp = (
            OTPVerification.objects
            .filter(user=user, otp_type='password_reset', otp_code=data['otp_code'], is_used=False)
            .order_by('-created_at')
            .first()
        )

        if otp is None or not otp.is_valid:
            return Response(
                {'success': False, 'message': 'Invalid or expired OTP.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        otp.is_used = True
        otp.save(update_fields=['is_used'])

        user.set_password(data['new_password'])
        user.save(update_fields=['password', 'updated_at'])

        _log_action(user, 'password_reset_confirm', request, 'user', user.id)
        return Response({'success': True, 'message': 'Password reset successfully. Please login.'})


class ChangePasswordView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = ChangePasswordSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(
                {'success': False, 'errors': serializer.errors},
                status=status.HTTP_400_BAD_REQUEST,
            )

        data = serializer.validated_data
        user = request.user

        if not user.check_password(data['old_password']):
            return Response(
                {'success': False, 'message': 'Current password is incorrect.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        user.set_password(data['new_password'])
        user.save(update_fields=['password', 'updated_at'])

        _log_action(user, 'change_password', request, 'user', user.id)
        return Response({'success': True, 'message': 'Password changed successfully.'})


class GoogleOAuthView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        google_token = request.data.get('token')
        if not google_token:
            return Response(
                {'success': False, 'message': 'Google token is required.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            from google.oauth2 import id_token
            from google.auth.transport import requests as google_requests
            from django.conf import settings as django_settings

            client_id = django_settings.GOOGLE_CLIENT_ID
            idinfo = id_token.verify_oauth2_token(
                google_token, google_requests.Request(), client_id
            )

            email = idinfo.get('email', '').lower()
            first_name = idinfo.get('given_name', '')
            last_name = idinfo.get('family_name', '')
            avatar_url = idinfo.get('picture', '')

            if not email:
                return Response(
                    {'success': False, 'message': 'Email not provided by Google.'},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            user, created = User.objects.get_or_create(
                email=email,
                defaults={
                    'first_name': first_name,
                    'last_name': last_name,
                    'is_verified': True,
                    'role': request.data.get('role', 'patient'),
                },
            )

            if created:
                user.set_unusable_password()
                user.save()
                _log_action(user, 'google_register', request, 'user', user.id)
            else:
                _log_action(user, 'google_login', request, 'user', user.id)

            refresh = RefreshToken.for_user(user)
            refresh['email'] = user.email
            refresh['role'] = user.role
            refresh['full_name'] = user.full_name

            return Response({
                'success': True,
                'data': {
                    'access': str(refresh.access_token),
                    'refresh': str(refresh),
                    'user': {
                        'id': str(user.id),
                        'email': user.email,
                        'full_name': user.full_name,
                        'role': user.role,
                        'is_verified': user.is_verified,
                        'avatar': user.avatar.url if user.avatar else avatar_url,
                    },
                    'is_new_user': created,
                },
            })

        except ImportError:
            return Response(
                {'success': False, 'message': 'Google OAuth library not installed.'},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )
        except ValueError as exc:
            return Response(
                {'success': False, 'message': f'Invalid Google token: {exc}'},
                status=status.HTTP_401_UNAUTHORIZED,
            )
        except Exception:
            logger.exception('Google OAuth error')
            return Response(
                {'success': False, 'message': 'Google authentication failed.'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )


class MeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        serializer = UserProfileSerializer(request.user)
        return Response({'success': True, 'data': serializer.data})

    def put(self, request):
        serializer = UserProfileSerializer(request.user, data=request.data)
        if not serializer.is_valid():
            return Response(
                {'success': False, 'errors': serializer.errors},
                status=status.HTTP_400_BAD_REQUEST,
            )
        serializer.save()
        _log_action(request.user, 'profile_update', request, 'user', request.user.id)
        return Response({'success': True, 'data': serializer.data})

    def patch(self, request):
        serializer = UserProfileSerializer(request.user, data=request.data, partial=True)
        if not serializer.is_valid():
            return Response(
                {'success': False, 'errors': serializer.errors},
                status=status.HTTP_400_BAD_REQUEST,
            )
        serializer.save()
        _log_action(request.user, 'profile_partial_update', request, 'user', request.user.id)
        return Response({'success': True, 'data': serializer.data})


class CustomRefreshTokenView(TokenRefreshView):
    """Wrap simplejwt's TokenRefreshView in standard response envelope."""

    def post(self, request, *args, **kwargs):
        response = super().post(request, *args, **kwargs)
        if response.status_code == 200:
            return Response({'success': True, 'data': response.data})
        return response
