from rest_framework import serializers
from .models import Payment, PaymentRefund, Invoice


class PaymentInitiateSerializer(serializers.Serializer):
    appointment_id = serializers.UUIDField()
    payment_method = serializers.ChoiceField(choices=['khalti', 'esewa', 'fonepay', 'stripe', 'cash'])
    amount = serializers.DecimalField(max_digits=10, decimal_places=2)

    def validate_amount(self, value):
        if value <= 0:
            raise serializers.ValidationError('Amount must be greater than zero.')
        return value

    def validate(self, data):
        from apps.appointments.models import Appointment
        try:
            appt = Appointment.objects.get(id=data['appointment_id'])
        except Appointment.DoesNotExist:
            raise serializers.ValidationError({'appointment_id': 'Appointment not found.'})
        if appt.status == 'cancelled':
            raise serializers.ValidationError({'appointment_id': 'Cannot pay for a cancelled appointment.'})
        data['appointment'] = appt
        return data


class PaymentVerifySerializer(serializers.Serializer):
    transaction_id = serializers.CharField()
    # Khalti fields
    token = serializers.CharField(required=False, allow_blank=True)
    amount = serializers.DecimalField(max_digits=10, decimal_places=2, required=False)
    # eSewa fields
    ref_id = serializers.CharField(required=False, allow_blank=True)
    oid = serializers.CharField(required=False, allow_blank=True)
    # Stripe fields
    payment_intent_id = serializers.CharField(required=False, allow_blank=True)


class PaymentListSerializer(serializers.ModelSerializer):
    patient_name = serializers.SerializerMethodField()
    clinic_name = serializers.CharField(source='clinic.name', read_only=True)
    payment_method_display = serializers.CharField(source='get_payment_method_display', read_only=True)
    payment_status_display = serializers.CharField(source='get_payment_status_display', read_only=True)
    appointment_reference = serializers.CharField(source='appointment.booking_reference', read_only=True)

    class Meta:
        model = Payment
        fields = [
            'id', 'invoice_number', 'appointment_reference', 'patient_name',
            'clinic_name', 'amount', 'currency', 'payment_method',
            'payment_method_display', 'payment_status', 'payment_status_display',
            'transaction_id', 'paid_at', 'created_at',
        ]

    def get_patient_name(self, obj):
        return obj.patient.full_name if obj.patient else ''


class PaymentDetailSerializer(serializers.ModelSerializer):
    patient_name = serializers.SerializerMethodField()
    clinic_name = serializers.CharField(source='clinic.name', read_only=True)
    payment_method_display = serializers.CharField(source='get_payment_method_display', read_only=True)
    payment_status_display = serializers.CharField(source='get_payment_status_display', read_only=True)
    appointment_reference = serializers.CharField(source='appointment.booking_reference', read_only=True)
    refunds = serializers.SerializerMethodField()

    class Meta:
        model = Payment
        fields = [
            'id', 'invoice_number', 'appointment', 'appointment_reference',
            'patient', 'patient_name', 'clinic', 'clinic_name',
            'amount', 'currency', 'payment_method', 'payment_method_display',
            'payment_status', 'payment_status_display', 'transaction_id',
            'gateway_transaction_id', 'gateway_response', 'paid_at',
            'refund_amount', 'refunded_at', 'notes', 'created_at', 'updated_at',
            'refunds',
        ]

    def get_patient_name(self, obj):
        return obj.patient.full_name if obj.patient else ''

    def get_refunds(self, obj):
        refunds = obj.refunds.all()
        return RefundDetailSerializer(refunds, many=True).data


class RefundRequestSerializer(serializers.ModelSerializer):
    class Meta:
        model = PaymentRefund
        fields = ['payment', 'amount', 'reason']

    def validate(self, data):
        payment = data['payment']
        amount = data['amount']
        if payment.payment_status not in ('completed', 'partially_refunded'):
            raise serializers.ValidationError('Only completed payments can be refunded.')
        refundable = payment.amount - payment.refund_amount
        if amount > refundable:
            raise serializers.ValidationError(
                f'Refund amount cannot exceed NPR {refundable}.'
            )
        return data


class RefundDetailSerializer(serializers.ModelSerializer):
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    processed_by_name = serializers.SerializerMethodField()

    class Meta:
        model = PaymentRefund
        fields = [
            'id', 'amount', 'reason', 'status', 'status_display',
            'requested_at', 'processed_at', 'processed_by_name',
        ]

    def get_processed_by_name(self, obj):
        return obj.processed_by.full_name if obj.processed_by else None


class InvoiceSerializer(serializers.ModelSerializer):
    payment_method = serializers.CharField(source='payment.payment_method', read_only=True)
    patient_name = serializers.SerializerMethodField()
    clinic_name = serializers.SerializerMethodField()
    pdf_url = serializers.SerializerMethodField()

    class Meta:
        model = Invoice
        fields = [
            'id', 'invoice_number', 'invoice_date', 'due_date',
            'subtotal', 'tax_amount', 'discount_amount', 'total_amount',
            'items', 'payment_method', 'patient_name', 'clinic_name',
            'pdf_url', 'created_at',
        ]

    def get_patient_name(self, obj):
        return obj.payment.patient.full_name if obj.payment and obj.payment.patient else ''

    def get_clinic_name(self, obj):
        return obj.payment.clinic.name if obj.payment and obj.payment.clinic else ''

    def get_pdf_url(self, obj):
        request = self.context.get('request')
        if obj.pdf_file and request:
            return request.build_absolute_uri(obj.pdf_file.url)
        return None
