"""Local development settings."""
from .base import *  # noqa: F401,F403

DEBUG = True
ALLOWED_HOSTS = ["*"]

# Run Celery tasks synchronously in dev if no worker is available.
CELERY_TASK_ALWAYS_EAGER = os.environ.get(  # noqa: F405
    "CELERY_TASK_ALWAYS_EAGER", "False"
).lower() == "true"
