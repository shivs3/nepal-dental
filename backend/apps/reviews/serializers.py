from rest_framework import serializers
from apps.accounts.models import User
from .models import Review, ReviewReply, ReviewHelpful


class PatientBriefSerializer(serializers.ModelSerializer):
    full_name = serializers.SerializerMethodField()
    avatar_url = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ['id', 'full_name', 'avatar_url']

    def get_full_name(self, obj):
        return obj.full_name

    def get_avatar_url(self, obj):
        request = self.context.get('request')
        if obj.avatar and request:
            return request.build_absolute_uri(obj.avatar.url)
        return None


class ReviewReplySerializer(serializers.ModelSerializer):
    replied_by_name = serializers.SerializerMethodField()

    class Meta:
        model = ReviewReply
        fields = ['id', 'body', 'replied_by', 'replied_by_name', 'created_at', 'updated_at']
        read_only_fields = ['replied_by', 'created_at', 'updated_at']

    def get_replied_by_name(self, obj):
        return obj.replied_by.full_name if obj.replied_by else ''


class ReviewCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Review
        fields = ['clinic', 'dentist', 'appointment', 'rating', 'title', 'body', 'pros', 'cons']

    def validate(self, data):
        request = self.context.get('request')
        patient = request.user
        clinic = data.get('clinic')
        appointment = data.get('appointment')

        # Check patient has completed appointment at this clinic
        from apps.appointments.models import Appointment
        has_completed = Appointment.objects.filter(
            patient=patient,
            clinic=clinic,
            status='completed',
        ).exists()
        if not has_completed:
            raise serializers.ValidationError(
                'You can only review a clinic after completing an appointment there.'
            )

        # Check for duplicate review
        if Review.objects.filter(patient=patient, clinic=clinic, deleted_at__isnull=True).exists():
            raise serializers.ValidationError('You have already reviewed this clinic.')

        # Set verified visit flag
        if appointment:
            if appointment.patient != patient:
                raise serializers.ValidationError({'appointment': 'This appointment does not belong to you.'})
            if appointment.status != 'completed':
                raise serializers.ValidationError({'appointment': 'Appointment must be completed to be linked.'})
            data['is_verified_visit'] = True
        else:
            data['is_verified_visit'] = has_completed

        return data

    def create(self, validated_data):
        request = self.context.get('request')
        validated_data['patient'] = request.user
        return super().create(validated_data)


class ReviewUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Review
        fields = ['rating', 'title', 'body', 'pros', 'cons']


class ReviewListSerializer(serializers.ModelSerializer):
    patient = PatientBriefSerializer(read_only=True)
    clinic_name = serializers.CharField(source='clinic.name', read_only=True)
    dentist_name = serializers.SerializerMethodField()
    has_reply = serializers.SerializerMethodField()

    class Meta:
        model = Review
        fields = [
            'id', 'patient', 'clinic', 'clinic_name', 'dentist', 'dentist_name',
            'rating', 'title', 'body', 'pros', 'cons',
            'is_verified_visit', 'is_approved', 'helpful_count',
            'has_reply', 'created_at',
        ]

    def get_dentist_name(self, obj):
        if obj.dentist:
            return obj.dentist.full_name
        return ''

    def get_has_reply(self, obj):
        return hasattr(obj, 'reply')


class ReviewDetailSerializer(serializers.ModelSerializer):
    patient = PatientBriefSerializer(read_only=True)
    clinic_name = serializers.CharField(source='clinic.name', read_only=True)
    dentist_name = serializers.SerializerMethodField()
    reply = ReviewReplySerializer(read_only=True)

    class Meta:
        model = Review
        fields = [
            'id', 'patient', 'clinic', 'clinic_name', 'dentist', 'dentist_name',
            'appointment', 'rating', 'title', 'body', 'pros', 'cons',
            'is_verified_visit', 'is_approved', 'helpful_count',
            'reply', 'created_at', 'updated_at',
        ]

    def get_dentist_name(self, obj):
        if obj.dentist:
            return obj.dentist.full_name
        return ''


class ReviewReplyCreateSerializer(serializers.Serializer):
    body = serializers.CharField(min_length=10)

    def validate(self, data):
        review = self.context.get('review')
        if hasattr(review, 'reply'):
            raise serializers.ValidationError('A reply already exists for this review.')
        return data


class ReviewModerateSerializer(serializers.Serializer):
    is_approved = serializers.BooleanField()
    reason = serializers.CharField(required=False, allow_blank=True)
