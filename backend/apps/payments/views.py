import logging
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
from rest_framework import viewsets, status, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated, AllowAny
from utils.permissions import IsAdminUser, IsClinicOwner
from .models import Payment, PaymentRefund, Invoice
from .serializers import (
    PaymentInitiateSerializer,
    PaymentVerifySerializer,
    PaymentListSerializer,
    PaymentDetailSerializer,
    RefundRequestSerializer,
    RefundDetailSerializer,
    InvoiceSerializer,
)
from .services import KhaltiService, EsewaService, StripeService
from .tasks import generate_invoice_pdf, send_payment_confirmation

logger = logging.getLogger(__name__)


class PaymentViewSet(viewsets.ReadOnlyModelViewSet):
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        qs = Payment.objects.select_related('appointment', 'patient', 'clinic')
        if user.role in ('admin',) or user.is_staff:
            return qs.all()
        if user.role == 'clinic_owner':
            return qs.filter(clinic__owner=user)
        return qs.filter(patient=user)

    def get_serializer_class(self):
        if self.action == 'retrieve':
            return PaymentDetailSerializer
        return PaymentListSerializer

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset()
        appt_status = request.query_params.get('status')
        method = request.query_params.get('method')
        if appt_status:
            queryset = queryset.filter(payment_status=appt_status)
        if method:
            queryset = queryset.filter(payment_method=method)
        serializer = PaymentListSerializer(queryset, many=True, context={'request': request})
        return Response({'success': True, 'data': serializer.data, 'count': queryset.count()})

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = PaymentDetailSerializer(instance, context={'request': request})
        return Response({'success': True, 'data': serializer.data})

    @action(detail=False, methods=['post'], url_path='initiate/khalti')
    def initiate_khalti(self, request):
        serializer = PaymentInitiateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        payment = Payment.objects.create(
            appointment=data['appointment'],
            patient=request.user,
            clinic=data['appointment'].clinic,
            amount=data['amount'],
            payment_method='khalti',
            payment_status='pending',
        )

        return_url = request.build_absolute_uri(f'/api/payments/{payment.id}/verify/khalti/')
        service = KhaltiService()
        result = service.initiate_payment(float(data['amount']), data['appointment'], return_url)

        if not result['success']:
            payment.delete()
            return Response(
                {'success': False, 'message': result.get('error', 'Khalti initiation failed.')},
                status=status.HTTP_502_BAD_GATEWAY,
            )

        payment.gateway_response = {'pidx': result.get('pidx', '')}
        payment.payment_status = 'processing'
        payment.save(update_fields=['gateway_response', 'payment_status'])

        return Response({
            'success': True,
            'data': {
                'payment_id': str(payment.id),
                'payment_url': result['payment_url'],
                'pidx': result.get('pidx', ''),
                'transaction_id': payment.transaction_id,
            },
        })

    @action(detail=True, methods=['post'], url_path='verify/khalti')
    def verify_khalti(self, request, pk=None):
        payment = self.get_object()
        pidx = request.data.get('pidx') or payment.gateway_response.get('pidx', '')
        if not pidx:
            return Response(
                {'success': False, 'message': 'pidx is required.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        service = KhaltiService()
        result = service.verify_payment(pidx)

        if result['success']:
            payment.mark_completed(
                gateway_transaction_id=result.get('transaction_id', pidx),
                gateway_response=result.get('raw', {}),
            )
            try:
                send_payment_confirmation.delay(str(payment.id))
                generate_invoice_pdf.delay(str(payment.id))
            except Exception:
                pass
            return Response({'success': True, 'message': 'Payment verified and completed.'})
        else:
            payment.mark_failed(gateway_response=result)
            return Response(
                {'success': False, 'message': 'Payment verification failed.', 'detail': result},
                status=status.HTTP_400_BAD_REQUEST,
            )

    @action(detail=False, methods=['post'], url_path='initiate/esewa')
    def initiate_esewa(self, request):
        serializer = PaymentInitiateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        payment = Payment.objects.create(
            appointment=data['appointment'],
            patient=request.user,
            clinic=data['appointment'].clinic,
            amount=data['amount'],
            payment_method='esewa',
            payment_status='pending',
        )

        service = EsewaService()
        result = service.initiate_payment(float(data['amount']), data['appointment'])
        payment.payment_status = 'processing'
        payment.gateway_response = {'transaction_uuid': result.get('transaction_uuid', '')}
        payment.save(update_fields=['payment_status', 'gateway_response'])

        return Response({
            'success': True,
            'data': {
                'payment_id': str(payment.id),
                'form_action': result['form_action'],
                'form_data': result['form_data'],
            },
        })

    @action(detail=True, methods=['post'], url_path='verify/esewa')
    def verify_esewa(self, request, pk=None):
        payment = self.get_object()
        ref_id = request.data.get('ref_id', '')
        product_code = payment.gateway_response.get('transaction_uuid', str(payment.appointment_id))

        service = EsewaService()
        result = service.verify_payment(ref_id, float(payment.amount), product_code)

        if result['success']:
            payment.mark_completed(
                gateway_transaction_id=ref_id,
                gateway_response={'raw': result.get('raw', ''), 'ref_id': ref_id},
            )
            try:
                send_payment_confirmation.delay(str(payment.id))
                generate_invoice_pdf.delay(str(payment.id))
            except Exception:
                pass
            return Response({'success': True, 'message': 'eSewa payment verified.'})
        else:
            payment.mark_failed(gateway_response=result)
            return Response(
                {'success': False, 'message': 'eSewa payment verification failed.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

    @action(detail=False, methods=['post'], url_path='initiate/stripe')
    def initiate_stripe(self, request):
        serializer = PaymentInitiateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        payment = Payment.objects.create(
            appointment=data['appointment'],
            patient=request.user,
            clinic=data['appointment'].clinic,
            amount=data['amount'],
            payment_method='stripe',
            payment_status='pending',
        )

        service = StripeService()
        result = service.create_payment_intent(float(data['amount']))

        if not result['success']:
            payment.delete()
            return Response(
                {'success': False, 'message': result.get('error', 'Stripe initiation failed.')},
                status=status.HTTP_502_BAD_GATEWAY,
            )

        payment.gateway_response = {'payment_intent_id': result['payment_intent_id']}
        payment.payment_status = 'processing'
        payment.save(update_fields=['gateway_response', 'payment_status'])

        return Response({
            'success': True,
            'data': {
                'payment_id': str(payment.id),
                'client_secret': result['client_secret'],
                'payment_intent_id': result['payment_intent_id'],
            },
        })

    @action(
        detail=False,
        methods=['post'],
        url_path='stripe-webhook',
        permission_classes=[AllowAny],
    )
    @method_decorator(csrf_exempt)
    def stripe_webhook(self, request):
        sig_header = request.META.get('HTTP_STRIPE_SIGNATURE', '')
        service = StripeService()
        event = service.construct_webhook_event(request.body, sig_header)

        if event is None:
            return Response({'error': 'Invalid webhook.'}, status=status.HTTP_400_BAD_REQUEST)

        if event['type'] == 'payment_intent.succeeded':
            intent = event['data']['object']
            payment_intent_id = intent['id']
            payment = Payment.objects.filter(
                gateway_response__payment_intent_id=payment_intent_id
            ).first()
            if payment:
                payment.mark_completed(
                    gateway_transaction_id=payment_intent_id,
                    gateway_response=dict(intent),
                )
                try:
                    send_payment_confirmation.delay(str(payment.id))
                    generate_invoice_pdf.delay(str(payment.id))
                except Exception:
                    pass

        elif event['type'] == 'payment_intent.payment_failed':
            intent = event['data']['object']
            payment_intent_id = intent['id']
            payment = Payment.objects.filter(
                gateway_response__payment_intent_id=payment_intent_id
            ).first()
            if payment:
                payment.mark_failed(gateway_response=dict(intent))

        return Response({'received': True})

    @action(detail=True, methods=['post'], url_path='refund')
    def request_refund(self, request, pk=None):
        payment = self.get_object()
        request.data['payment'] = str(payment.id)
        serializer = RefundRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        refund = serializer.save()
        return Response(
            {
                'success': True,
                'data': RefundDetailSerializer(refund).data,
                'message': 'Refund request submitted. It will be processed within 3-5 business days.',
            },
            status=status.HTTP_201_CREATED,
        )

    @action(detail=True, methods=['get'], url_path='invoice')
    def get_invoice(self, request, pk=None):
        payment = self.get_object()
        invoice = getattr(payment, 'invoice', None)
        if not invoice:
            # Trigger generation
            try:
                generate_invoice_pdf.delay(str(payment.id))
            except Exception:
                pass
            return Response(
                {'success': False, 'message': 'Invoice is being generated. Please try again shortly.'},
                status=status.HTTP_202_ACCEPTED,
            )
        serializer = InvoiceSerializer(invoice, context={'request': request})
        return Response({'success': True, 'data': serializer.data})


class InvoiceViewSet(viewsets.ReadOnlyModelViewSet):
    permission_classes = [IsAuthenticated]
    serializer_class = InvoiceSerializer

    def get_queryset(self):
        user = self.request.user
        qs = Invoice.objects.select_related('payment', 'payment__patient', 'payment__clinic')
        if user.role in ('admin',) or user.is_staff:
            return qs.all()
        if user.role == 'clinic_owner':
            return qs.filter(payment__clinic__owner=user)
        return qs.filter(payment__patient=user)

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = InvoiceSerializer(instance, context={'request': request})
        return Response({'success': True, 'data': serializer.data})

    @action(detail=True, methods=['get'], url_path='download')
    def download_pdf(self, request, pk=None):
        invoice = self.get_object()
        if not invoice.pdf_file:
            try:
                generate_invoice_pdf.delay(str(invoice.payment_id))
            except Exception:
                pass
            return Response(
                {'success': False, 'message': 'PDF is being generated. Please try again shortly.'},
                status=status.HTTP_202_ACCEPTED,
            )
        pdf_url = request.build_absolute_uri(invoice.pdf_file.url)
        return Response({'success': True, 'data': {'pdf_url': pdf_url}})
