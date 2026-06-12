"""
Makes config a Python package and exposes Celery app for worker discovery.
"""
from .celery import app as celery_app

__all__ = ('celery_app',)
