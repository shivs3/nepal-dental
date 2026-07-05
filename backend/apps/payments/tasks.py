import logging
from celery import shared_task
from django.core.mail import send_mail
from django.conf import settings
from django.utils import timezone

logger = logging.getLogger(__name__)


@shared_task(bind=True, max_retries=3)
def generate_invoice_pdf(self, payment_id: str):
    """
    Generate a PDF invoice for a completed payment and attach it to the Invoice model.
    Uses ReportLab if available, otherwise creates a plain-text record.
    """
    from apps.payments.models import Payment, Invoice

    try:
        payment = Payment.objects.select_related(
            'appointment', 'patient', 'clinic', 'appointment__service'
        ).get(id=payment_id)
    except Payment.DoesNotExist:
        logger.error(f'Payment {payment_id} not found')
        return

    # Build invoice record
    service_name = (
        payment.appointment.service.name
        if payment.appointment.service
        else 'Dental Consultation'
    )
    items = [
        {
            'desc': service_name,
            'qty': 1,
            'unit_price': float(payment.amount),
            'total': float(payment.amount),
        }
    ]
    today = timezone.now().date()

    invoice, created = Invoice.objects.get_or_create(
        payment=payment,
        defaults={
            'invoice_number': payment.invoice_number,
            'invoice_date': today,
            'subtotal': payment.amount,
            'tax_amount': 0,
            'discount_amount': 0,
            'total_amount': payment.amount,
            'items': items,
        },
    )

    if not created:
        # Update items in case they changed
        invoice.items = items
        invoice.save(update_fields=['items'])

    # Try to generate PDF with ReportLab
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.units import cm
        from reportlab.lib import colors
        from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
        from reportlab.lib.styles import getSampleStyleSheet
        import io
        from django.core.files.base import ContentFile

        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4)
        styles = getSampleStyleSheet()
        story = []

        # Header
        story.append(Paragraph('NepalDental', styles['Title']))
        story.append(Paragraph('Your Smile, Our Priority', styles['Normal']))
        story.append(Spacer(1, 0.5 * cm))
        story.append(Paragraph(f'INVOICE #{invoice.invoice_number}', styles['Heading2']))
        story.append(Paragraph(f'Date: {invoice.invoice_date}', styles['Normal']))
        story.append(Spacer(1, 0.5 * cm))

        # Patient & Clinic info
        patient = payment.patient
        clinic = payment.clinic
        story.append(Paragraph(f'Patient: {patient.full_name}', styles['Normal']))
        story.append(Paragraph(f'Email: {patient.email}', styles['Normal']))
        story.append(Paragraph(f'Clinic: {clinic.name}', styles['Normal']))
        story.append(Spacer(1, 0.5 * cm))

        # Items table
        table_data = [['Description', 'Qty', 'Unit Price (NPR)', 'Total (NPR)']]
        for item in invoice.items:
            table_data.append([
                item['desc'],
                str(item['qty']),
                f"{item['unit_price']:.2f}",
                f"{item['total']:.2f}",
            ])
        table_data.append(['', '', 'Total:', f"NPR {invoice.total_amount:.2f}"])

        table = Table(table_data, colWidths=[8 * cm, 2 * cm, 4 * cm, 4 * cm])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1a73e8')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('ROWBACKGROUNDS', (0, 1), (-1, -2), [colors.white, colors.HexColor('#f8f9fa')]),
            ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
            ('ALIGN', (1, 0), (-1, -1), 'RIGHT'),
        ]))
        story.append(table)
        story.append(Spacer(1, 1 * cm))
        story.append(Paragraph(
            'Thank you for choosing NepalDental. Payment method: '
            + payment.get_payment_method_display(),
            styles['Normal'],
        ))

        doc.build(story)
        pdf_bytes = buffer.getvalue()
        buffer.close()

        filename = f'invoice_{invoice.invoice_number}.pdf'
        invoice.pdf_file.save(filename, ContentFile(pdf_bytes), save=True)
        logger.info(f'PDF invoice generated: {filename}')

    except ImportError:
        logger.warning('ReportLab not installed. Skipping PDF generation. Run: pip install reportlab')
    except Exception as exc:
        logger.error(f'PDF generation failed for payment {payment_id}: {exc}')
        raise self.retry(exc=exc, countdown=120)

    return f'Invoice {invoice.invoice_number} processed'


@shared_task(bind=True, max_retries=3)
def send_payment_confirmation(self, payment_id: str):
    """Send payment confirmation email to patient."""
    from apps.payments.models import Payment

    try:
        payment = Payment.objects.select_related(
            'patient', 'clinic', 'appointment'
        ).get(id=payment_id)
    except Payment.DoesNotExist:
        logger.error(f'Payment {payment_id} not found')
        return

    try:
        subject = f'NepalDental: Payment Confirmed — {payment.invoice_number}'
        message = (
            f'Dear {payment.patient.first_name},\n\n'
            f'Your payment has been received successfully.\n\n'
            f'Payment Details:\n'
            f'  Invoice Number: {payment.invoice_number}\n'
            f'  Appointment: {payment.appointment.booking_reference}\n'
            f'  Clinic: {payment.clinic.name}\n'
            f'  Amount: NPR {payment.amount}\n'
            f'  Payment Method: {payment.get_payment_method_display()}\n'
            f'  Transaction ID: {payment.transaction_id}\n'
            f'  Date: {payment.paid_at.strftime("%Y-%m-%d %H:%M") if payment.paid_at else "N/A"}\n\n'
            f'Your invoice will be sent separately.\n\n'
            f'NepalDental — Your Smile, Our Priority'
        )

        send_mail(
            subject,
            message,
            settings.DEFAULT_FROM_EMAIL,
            [payment.patient.email],
            fail_silently=True,
        )
        logger.info(f'Payment confirmation sent for {payment.invoice_number}')
    except Exception as exc:
        logger.error(f'Failed to send payment confirmation for {payment_id}: {exc}')
        raise self.retry(exc=exc, countdown=60)


@shared_task(bind=True)
def process_pending_payments(self):
    """
    Periodic task: find payments stuck in 'processing' for over 30 minutes
    and attempt to re-verify or mark them as failed.
    """
    from apps.payments.models import Payment
    from datetime import timedelta

    cutoff = timezone.now() - timedelta(minutes=30)
    stale_payments = Payment.objects.filter(
        payment_status='processing',
        created_at__lt=cutoff,
    ).select_related('appointment')

    count = 0
    for payment in stale_payments:
        # Attempt re-verification based on method
        if payment.payment_method == 'khalti':
            pidx = payment.gateway_response.get('pidx', '')
            if pidx:
                from apps.payments.services import KhaltiService
                service = KhaltiService()
                result = service.verify_payment(pidx)
                if result['success']:
                    payment.mark_completed(
                        gateway_transaction_id=result.get('transaction_id', pidx),
                        gateway_response=result.get('raw', {}),
                    )
                    count += 1
                    continue
        # Mark as failed if cannot verify
        payment.payment_status = 'failed'
        payment.save(update_fields=['payment_status'])
        count += 1

    logger.info(f'Processed {count} stale payments')
    return f'Processed {count} stale payments'
