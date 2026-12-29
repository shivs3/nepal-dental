import uuid
from django.db import models
from django.conf import settings
from utils.models import TimestampedModel
from utils.private_files import private_storage


NEPAL_CITIES = [
    ('kathmandu', 'Kathmandu'),
    ('lalitpur', 'Lalitpur'),
    ('bhaktapur', 'Bhaktapur'),
    ('pokhara', 'Pokhara'),
    ('biratnagar', 'Biratnagar'),
    ('birgunj', 'Birgunj'),
    ('butwal', 'Butwal'),
    ('dharan', 'Dharan'),
    ('bharatpur', 'Bharatpur'),
    ('other', 'Other'),
]

GENDER_CHOICES = [
    ('male', 'Male'),
    ('female', 'Female'),
    ('other', 'Other'),
    ('prefer_not_to_say', 'Prefer not to say'),
]

BLOOD_GROUP_CHOICES = [
    ('A+', 'A+'), ('A-', 'A-'),
    ('B+', 'B+'), ('B-', 'B-'),
    ('AB+', 'AB+'), ('AB-', 'AB-'),
    ('O+', 'O+'), ('O-', 'O-'),
]


class UserProfile(TimestampedModel):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='profile',
    )
    date_of_birth = models.DateField(null=True, blank=True)
    gender = models.CharField(max_length=20, choices=GENDER_CHOICES, blank=True)
    blood_group = models.CharField(max_length=5, choices=BLOOD_GROUP_CHOICES, blank=True)
    allergies = models.JSONField(default=list, blank=True, help_text='List of known allergens.')
    medical_conditions = models.JSONField(default=list, blank=True, help_text='Chronic or ongoing conditions.')
    emergency_contact_name = models.CharField(max_length=150, blank=True)
    emergency_contact_phone = models.CharField(max_length=20, blank=True)
    address = models.TextField(blank=True)
    city = models.CharField(max_length=50, choices=NEPAL_CITIES, blank=True)
    saved_clinics = models.ManyToManyField(
        'clinics.Clinic',
        blank=True,
        related_name='saved_by_patients',
    )
    insurance_provider = models.CharField(max_length=150, blank=True)
    insurance_number = models.CharField(max_length=100, blank=True)

    class Meta:
        db_table = 'users_profiles'
        verbose_name = 'User Profile'
        verbose_name_plural = 'User Profiles'

    def __str__(self):
        return f'Profile of {self.user.full_name}'

    @property
    def age(self):
        if not self.date_of_birth:
            return None
        from django.utils import timezone
        today = timezone.now().date()
        dob = self.date_of_birth
        return today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))


class MedicalHistory(TimestampedModel):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='medical_histories',
    )
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    date = models.DateField()
    document = models.FileField(upload_to='medical_history/', storage=private_storage, null=True, blank=True)
    doctor_name = models.CharField(max_length=150, blank=True)
    clinic_name = models.CharField(max_length=255, blank=True)
    is_active = models.BooleanField(default=True)
    deleted_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'users_medical_histories'
        ordering = ['-date']
        verbose_name = 'Medical History'
        verbose_name_plural = 'Medical Histories'

    def __str__(self):
        return f'{self.user.full_name} — {self.title} ({self.date})'

    def soft_delete(self):
        from django.utils import timezone
        self.deleted_at = timezone.now()
        self.is_active = False
        self.save(update_fields=['deleted_at', 'is_active'])


DOCUMENT_TYPE_CHOICES = [
    ('prescription', 'Prescription'),
    ('xray', 'X-Ray'),
    ('report', 'Lab Report'),
    ('other', 'Other'),
]


class PatientDocument(TimestampedModel):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='documents',
    )
    document_type = models.CharField(max_length=20, choices=DOCUMENT_TYPE_CHOICES, default='other')
    file = models.FileField(upload_to='patient_documents/%Y/%m/', storage=private_storage)
    title = models.CharField(max_length=255)
    notes = models.TextField(blank=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=True)
    deleted_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'users_patient_documents'
        ordering = ['-uploaded_at']
        verbose_name = 'Patient Document'
        verbose_name_plural = 'Patient Documents'

    def __str__(self):
        return f'{self.user.full_name} — {self.title}'

    def soft_delete(self):
        from django.utils import timezone
        self.deleted_at = timezone.now()
        self.is_active = False
        self.save(update_fields=['deleted_at', 'is_active'])
