# Database

For developers. PostgreSQL 16. The models in `backend/apps/*/models.py` are the full reference; this page explains how the directory fits together.

```
Location (province > district > city > area)
   └─< Clinic ─┬─< ClinicService >── Treatment ─< FAQ
               ├─< TreatmentPrice >──┘   └─< BlogPost
               ├─< Dentist
               ├─< ClinicGallery, ClinicVerificationDocument
               ├─< DataSource            where the record came from
               ├─< VerificationHistory   who changed the status, when, how
               ├─< DuplicateCandidate    pairs to check
               ├─< ClinicSubmission      what clinics send us
               ├─< AppointmentRequest    no account needed
               └─< Appointment           bookings with an account
```

## Directory tables

| Table | Holds | Notes |
|---|---|---|
| `clinics_clinics` | Listings | Two separate statuses, below |
| `clinics_services` | Treatments a clinic offers | Shown once `is_confirmed` and approved |
| `directory_location` | Places, each inside a parent | English and Nepali names, aliases |
| `directory_treatment` | Treatments | English and Nepali names, aliases for search |
| `directory_treatmentprice` | Prices | Type, lowest and highest, conditions, source, address, date checked |
| `directory_datasource` | Origin of a record | Type and outside ID stop a second import |
| `directory_verificationhistory` | Status changes | Read-only in the admin |
| `directory_duplicatecandidate` | Possible duplicates | Score and reasons; a person decides |
| `directory_clinicsubmission` | New, claim, update, removal | Nothing is public until approved |
| `directory_appointmentrequest` | Requests | Reference `ND-` and 8 characters |
| `directory_staticpage`, `_homepagesection`, `_banner`, `_testimonial`, `_faq` | Website content | |
| `directory_siteconfiguration` | One row of site settings | Contact details, analytics IDs |
| `directory_redirect` | Old to new addresses | Added automatically when an address changes |

## Clinic statuses

**Publication** decides whether visitors see a listing. A public listing is published, active, not deleted, and not marked inactive. Use `Clinic.objects.public()`, never your own filter.

**Verification** says how well we know the facts: `unverified`, `partially_verified`, `verified`, `needs_update`, `inactive`. `pending` and `rejected` remain from the earlier version. `is_verified` follows this status automatically. An import never sets it.

## Prices

| Type | Meaning |
|---|---|
| `fixed` | One price |
| `range` | Lowest to highest |
| `from` | Starting from |
| `up_to` | At most |

`is_confirmed` is only for prices the clinic itself confirmed. A clinic without a published price shows "Contact clinic for pricing."

## Migrations

`0001_initial` in each older app describes the tables as they were before this release. On a server that already has them it must be marked as done, not run: see [deployment.md](deployment.md). Migrations numbered `0100` keep existing listings and dentists public.
