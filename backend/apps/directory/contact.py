"""
Ways to send an appointment request to a clinic. These build links only; the
visitor reviews and sends the message themselves.
"""
from urllib.parse import quote

from .phones import to_e164

SUBJECT = 'Appointment Request – NepalDental.com'


def message_text(request):
    service = request.treatment.name if request.treatment else request.service_text
    lines = [
        'Hello, I found your clinic through NepalDental.com. I would like to request an appointment.',
        '',
        f'Name: {request.name}',
        f'Service: {service or "Please advise"}',
        f'Preferred Date: {request.preferred_date.strftime("%d %B %Y") if request.preferred_date else "Any"}',
        f'Preferred Time: {request.preferred_time or "Any"}',
    ]
    if request.message:
        lines += ['', request.message]
    lines += ['', 'Please let me know your availability and consultation charges.', 'Thank you.']
    return '\n'.join(lines)


def channels(clinic, request=None):
    """Options in the order we recommend them. Without a request, the links carry no message."""
    text = message_text(request) if request else ''
    options = []
    whatsapp = to_e164(clinic.whatsapp)
    if whatsapp:
        url = f'https://wa.me/{whatsapp.lstrip("+")}'
        options.append({'type': 'whatsapp', 'label': 'Send on WhatsApp', 'url': f'{url}?text={quote(text)}' if text else url})
    if clinic.email:
        url = f'mailto:{quote(clinic.email, safe="@")}'
        if text:
            body = text + f'\n\nPhone: {request.phone}' + (f'\nEmail: {request.email}' if request.email else '')
            url += f'?subject={quote(SUBJECT)}&body={quote(body)}'
        options.append({'type': 'email', 'label': 'Send by email', 'url': url})
    if clinic.booking_url:
        options.append({'type': 'booking_url', 'label': "Use the clinic's booking page", 'url': clinic.booking_url})
    phone = to_e164(clinic.phone) or clinic.phone
    if phone:
        options.append({'type': 'phone', 'label': 'Call the clinic', 'url': f'tel:{phone.replace(" ", "")}'})
    return options
