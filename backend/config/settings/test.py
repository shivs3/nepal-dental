"""Automated tests in CI: like development, but background jobs run at once, without a worker."""
from .development import *  # noqa: F401,F403

CELERY_TASK_ALWAYS_EAGER = True
