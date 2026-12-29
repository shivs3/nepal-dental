import uuid
from django.db import models
from django.utils import timezone
from utils.models import TimestampedModel
from utils.private_files import private_storage


def generate_invoice_number():
    import random
    import string
    year = timezone.now().year
    suffix = ''.join(random.choices(string.digits, k=6))
    return f'INV-{year}-{suffix}'


class Payment(TimestampedModel):
    PAYMENT_METHOD_CHOICES = [
        ('khalti', 'Khalti'),
        ('esewa', 'eSewa'),
        ('fonepay', 'Fonepay'),
        ('stripe', 'Stripe'),
        ('cash', 'Cash'),
    ]

    PAYMENT_STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('processing', 'Processing'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
        ('refunded', 'Refunded'),
        ('partially_refunded', 'Partially Refunded'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    appointment = models.ForeignKey(
        'appointments.Appointment',
        on_delete=models.CASCADE,
        related_name='payments',
    )
    patient = models.ForeignKey(
        'accounts.User',
        on_delete=models.CASCADE,
        related_name='payments',
    )
    clinic = models.ForeignKey(
        'clinics.Clinic',
        on_delete=models.CASCADE,
        related_name='payments',
    )
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    currency = models.CharField(max_length=10, default='NPR')
    payment_method = models.CharField(max_length=20, choices=PAYMENT_METHOD_CHOICES)
    payment_status = models.CharField(
        max_length=30, choices=PAYMENT_STATUS_CHOICES, default='pending'
    )
    transaction_id = models.CharField(max_length=255, unique=True, blank=True)
    gateway_transaction_id = models.CharField(max_length=255, blank=True)
    gateway_response = models.JSONField(default=dict, blank=True)
    paid_at = models.DateTimeField(null=True, blank=True)
    refund_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    refunded_at = models.DateTimeField(null=True, blank=True)
    invoice_number = models.CharField(max_length=50, blank=True)
    notes = models.TextField(blank=True)

    class Meta:
        db_table = 'payments_payments'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['patient', 'payment_status']),
            models.Index(fields=['appointment']),
            models.Index(fields=['transaction_id']),
            models.Index(fields=['payment_method', 'payment_status']),
        ]

    def __str__(self):
        return f'Payment {self.transaction_id or self.id} — {self.amount} {self.currency}'

    def save(self, *args, **kwargs):
        if not self.transaction_id:
            self.transaction_id = f'ND-{uuid.uuid4().hex[:12].upper()}'
        if not self.invoice_number:
            inv = generate_invoice_number()
            while Payment.objects.filter(invoice_number=inv).exists():
                inv = generate_invoice_number()
            self.invoice_number = inv
        super().save(*args, **kwargs)

    def mark_completed(self, gateway_transaction_id='', gateway_response=None):
        self.payment_status = 'completed'
        self.gateway_transaction_id = gateway_transaction_id
        self.gateway_response = gateway_response or {}
        self.paid_at = timezone.now()
        self.save(update_fields=[
            'payment_status', 'gateway_transaction_id', 'gateway_response', 'paid_at'
        ])
        # Update appointment payment status
        self.appointment.payment_status = 'paid'
        self.appointment.save(update_fields=['payment_status'])

    def mark_failed(self, gateway_response=None):
        self.payment_status = 'failed'
        self.gateway_response = gateway_response or {}
        self.save(update_fields=['payment_status', 'gateway_response'])


class PaymentRefund(TimestampedModel):
    REFUND_STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
        ('processed', 'Processed'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    payment = models.ForeignKey(
        Payment,
        on_delete=models.CASCADE,
        related_name='refunds',
    )
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    reason = models.TextField()
    status = models.CharField(max_length=20, choices=REFUND_STATUS_CHOICES, default='pending')
    requested_at = models.DateTimeField(default=timezone.now)
    processed_at = models.DateTimeField(null=True, blank=True)
    processed_by = models.ForeignKey(
        'accounts.User',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='processed_refunds',
    )

    class Meta:
        db_table = 'payments_refunds'
        ordering = ['-requested_at']

    def __str__(self):
        return f'Refund {self.id} for Payment {self.payment_id} — {self.amount} NPR'

    def approve_and_process(self, processed_by):
        self.status = 'processed'
        self.processed_at = timezone.now()
        self.processed_by = processed_by
        self.save(update_fields=['status', 'processed_at', 'processed_by'])

        payment = self.payment
        payment.refund_amount = self.amount
        payment.refunded_at = timezone.now()
        if self.amount >= payment.amount:
            payment.payment_status = 'refunded'
        else:
            payment.payment_status = 'partially_refunded'
        payment.save(update_fields=['refund_amount', 'refunded_at', 'payment_status'])


class Invoice(TimestampedModel):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    payment = models.OneToOneField(
        Payment,
        on_delete=models.CASCADE,
        related_name='invoice',
    )
    invoice_number = models.CharField(max_length=50, unique=True)
    invoice_date = models.DateField()
    due_date = models.DateField(null=True, blank=True)
    subtotal = models.DecimalField(max_digits=10, decimal_places=2)
    tax_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    discount_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    total_amount = models.DecimalField(max_digits=10, decimal_places=2)
    pdf_file = models.FileField(upload_to='invoices/pdfs/', storage=private_storage, null=True, blank=True)
    items = models.JSONField(
        default=list,
        blank=True,
        help_text='List of {desc, qty, unit_price, total}',
    )

    class Meta:
        db_table = 'payments_invoices'
        ordering = ['-invoice_date']

    def __str__(self):
        return f'Invoice #{self.invoice_number}'
