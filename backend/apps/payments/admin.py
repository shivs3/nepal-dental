from django.contrib import admin
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from unfold.admin import ModelAdmin, StackedInline
from unfold.decorators import display
from .models import Payment, PaymentRefund, Invoice


class PaymentRefundInline(StackedInline):
    model = PaymentRefund
    extra = 0
    fields = ('amount', 'reason', 'status', 'requested_at', 'processed_at', 'processed_by')
    readonly_fields = ('requested_at',)


class InvoiceInline(StackedInline):
    model = Invoice
    extra = 0
    fields = ('invoice_number', 'invoice_date', 'subtotal', 'tax_amount', 'discount_amount', 'total_amount')
    readonly_fields = ('invoice_number',)


@admin.register(Payment)
class PaymentAdmin(ModelAdmin):
    list_display = (
        'transaction_id', 'patient', 'clinic', 'amount', 'currency',
        'display_method', 'display_status', 'paid_at', 'created_at',
    )
    list_filter = ('payment_method', 'payment_status', 'currency')
    search_fields = ('transaction_id', 'gateway_transaction_id', 'patient__email', 'clinic__name', 'invoice_number')
    readonly_fields = ('id', 'created_at', 'updated_at', 'paid_at', 'refunded_at')
    ordering = ('-created_at',)
    date_hierarchy = 'created_at'
    inlines = [PaymentRefundInline, InvoiceInline]

    fieldsets = (
        (_('Identity'), {'fields': ('id', 'transaction_id', 'gateway_transaction_id', 'invoice_number')}),
        (_('Parties'), {'fields': ('appointment', 'patient', 'clinic')}),
        (_('Amount'), {'fields': ('amount', 'currency', 'refund_amount')}),
        (_('Method & Status'), {'fields': ('payment_method', 'payment_status')}),
        (_('Timestamps'), {'fields': ('paid_at', 'refunded_at', 'created_at', 'updated_at')}),
        (_('Gateway Response'), {'fields': ('gateway_response',), 'classes': ('collapse',)}),
        (_('Notes'), {'fields': ('notes',)}),
    )

    actions = ['mark_completed', 'mark_failed']

    @display(description=_('Method'), label={
        'khalti': 'info',
        'esewa': 'success',
        'fonepay': 'warning',
        'stripe': 'info',
        'cash': 'success',
    })
    def display_method(self, obj):
        return obj.payment_method

    @display(description=_('Status'), label={
        'pending': 'warning',
        'processing': 'info',
        'completed': 'success',
        'failed': 'danger',
        'refunded': 'danger',
        'partially_refunded': 'warning',
    })
    def display_status(self, obj):
        return obj.payment_status

    def mark_completed(self, request, queryset):
        queryset.filter(payment_status='processing').update(payment_status='completed', paid_at=timezone.now())
        self.message_user(request, 'Selected payments marked completed.')
    mark_completed.short_description = 'Mark as completed'

    def mark_failed(self, request, queryset):
        queryset.filter(payment_status__in=['pending', 'processing']).update(payment_status='failed')
        self.message_user(request, 'Selected payments marked failed.')
    mark_failed.short_description = 'Mark as failed'


@admin.register(PaymentRefund)
class PaymentRefundAdmin(ModelAdmin):
    list_display = ('payment', 'amount', 'display_status', 'requested_at', 'processed_at', 'processed_by')
    list_filter = ('status',)
    search_fields = ('payment__transaction_id', 'payment__patient__email')
    readonly_fields = ('id', 'requested_at', 'created_at', 'updated_at')
    ordering = ('-requested_at',)

    @display(description=_('Status'), label={
        'pending': 'warning',
        'approved': 'info',
        'rejected': 'danger',
        'processed': 'success',
    })
    def display_status(self, obj):
        return obj.status

    actions = ['approve_refunds', 'reject_refunds', 'mark_processed']

    def approve_refunds(self, request, queryset):
        queryset.filter(status='pending').update(status='approved')
        self.message_user(request, f'{queryset.count()} refund(s) approved.')
    approve_refunds.short_description = 'Approve refunds'

    def reject_refunds(self, request, queryset):
        queryset.filter(status='pending').update(status='rejected')
        self.message_user(request, f'{queryset.count()} refund(s) rejected.')
    reject_refunds.short_description = 'Reject refunds'

    def mark_processed(self, request, queryset):
        queryset.filter(status='approved').update(
            status='processed', processed_at=timezone.now(), processed_by=request.user
        )
        self.message_user(request, f'{queryset.count()} refund(s) processed.')
    mark_processed.short_description = 'Mark as processed'


@admin.register(Invoice)
class InvoiceAdmin(ModelAdmin):
    list_display = ('invoice_number', 'payment', 'invoice_date', 'subtotal', 'tax_amount', 'discount_amount', 'total_amount')
    list_filter = ('invoice_date',)
    search_fields = ('invoice_number', 'payment__transaction_id', 'payment__patient__email')
    readonly_fields = ('id', 'invoice_number', 'created_at', 'updated_at')
    date_hierarchy = 'invoice_date'
