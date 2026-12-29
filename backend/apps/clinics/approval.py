"""What happens when an administrator approves something a clinic or researcher added."""
from django.db import transaction
from django.utils import timezone

from apps.directory.models import TreatmentPrice


@transaction.atomic
def approve_clinic_service(service):
    """
    Approve a service the clinic itself told us about: it counts as confirmed, and
    its price is published as confirmed by the clinic. Returns the price or None.
    """
    service.is_approved = service.is_confirmed = True
    service.save()
    if not service.treatment_id or (service.price_min is None and service.price_max is None):
        return None
    low, high = service.price_min, service.price_max
    kind = 'up_to' if low is None else 'range' if high is not None and high != low else 'fixed'
    price = TreatmentPrice.objects.filter(
        clinic=service.clinic, treatment=service.treatment, label=service.name, source_type='clinic_direct',
    ).first() or TreatmentPrice(
        clinic=service.clinic, treatment=service.treatment, label=service.name, source_type='clinic_direct',
    )
    price.price_type, price.price_min = kind, low
    price.price_max = None if kind == 'fixed' else high
    price.is_confirmed = price.is_published = True
    price.verified_on = timezone.localdate()
    price.full_clean()
    price.save()
    return price


@transaction.atomic
def approve_image(image):
    """Approve a photo, or put a proposed logo or cover in place."""
    if image.purpose == 'photo':
        image.is_approved = True
        image.save()
        return
    field = 'logo' if image.purpose == 'logo' else 'cover_image'
    setattr(image.clinic, field, image.image.name)
    image.clinic.save(update_fields=[field, 'updated_at'])
    image.delete()  # Removes the row only; the clinic now uses the file.
