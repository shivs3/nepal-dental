"""Applying what clinics send us, once an administrator approves it."""
from django.db import transaction
from django.utils import timezone

from apps.clinics.models import Clinic, ClinicService

from .models import DataSource, Treatment
from .places import assign_location

DECIMALS = {'latitude', 'longitude'}


class SubmissionError(Exception):
    pass


@transaction.atomic
def approve(submission, user, note=''):
    if submission.status != 'pending':
        raise SubmissionError('This submission has already been reviewed.')
    payload = dict(submission.payload)
    treatments = payload.pop('treatments', [])

    if submission.kind == 'new':
        clinic = Clinic(publication_status='published', verification_status='unverified')
    else:
        clinic = submission.clinic
        if clinic is None:
            raise SubmissionError('The clinic this is about no longer exists.')

    if submission.kind == 'removal':
        clinic.publication_status = 'rejected'
    else:
        for name, value in payload.items():
            if name in DECIMALS and value in ('', None):
                value = None
            setattr(clinic, name, value)
        assign_location(clinic)
    if submission.kind in ('new', 'claim') and submission.submitted_by and submission.submitted_by.role == 'clinic_owner':
        clinic.owner = submission.submitted_by
    clinic._changed_by = user
    clinic.save()

    if submission.kind != 'removal':
        for treatment in Treatment.objects.filter(slug__in=treatments):
            ClinicService.objects.update_or_create(
                clinic=clinic, treatment=treatment,
                defaults={'name': treatment.name, 'category': treatment.category, 'is_confirmed': True,
                          'is_approved': True, 'is_active': True},
            )
        DataSource.objects.create(
            clinic=clinic, source_type='clinic_direct', external_id=str(submission.pk), raw=submission.payload,
        )

    submission.clinic = clinic
    _close(submission, 'approved', user, note)
    return clinic


def reject(submission, user, note=''):
    if submission.status != 'pending':
        raise SubmissionError('This submission has already been reviewed.')
    _close(submission, 'rejected', user, note)


def _close(submission, status, user, note):
    submission.status = status
    submission.reviewed_by = user
    submission.reviewed_at = timezone.now()
    submission.review_note = note or submission.review_note
    submission.save()
