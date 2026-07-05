import os
from celery import Celery
from celery.schedules import crontab

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.production')

app = Celery('nepaldental')
app.config_from_object('django.conf:settings', namespace='CELERY')
app.autodiscover_tasks()

app.conf.beat_schedule = {
    'send-appointment-reminders-1h': {
        'task': 'apps.appointments.tasks.send_appointment_reminders',
        'schedule': crontab(minute='*/30'),
        'args': (60,),
    },
    'send-appointment-reminders-24h': {
        'task': 'apps.appointments.tasks.send_appointment_reminders',
        'schedule': crontab(hour=8, minute=0),
        'args': (1440,),
    },
    'cleanup-expired-otps': {
        'task': 'apps.accounts.tasks.cleanup_expired_otps',
        'schedule': crontab(hour=2, minute=0),
    },
    'update-clinic-ratings': {
        'task': 'apps.clinics.tasks.update_clinic_ratings',
        'schedule': crontab(minute=0, hour='*/4'),
    },
    'process-pending-payments': {
        'task': 'apps.payments.tasks.process_pending_payments',
        'schedule': crontab(minute='*/15'),
    },
}
