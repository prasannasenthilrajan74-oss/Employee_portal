"""
Management command to seed the software catalog with example entries.
Run: python manage.py seed_catalog
"""
from django.core.management.base import BaseCommand
from apps.onboarding.models import SoftwareCatalog, LicenseType, SoftwareRequest, SoftwareUsage, OnboardingRequest


NEW_CATALOG_DATA = [
    {'name': 'Work Permit', 'category': 'Core Applications', 'vendor': 'Internal', 'license_type': LicenseType.ENTERPRISE},
    {'name': 'SFNS', 'category': 'Core Applications', 'vendor': 'Internal', 'license_type': LicenseType.ENTERPRISE},
    {'name': 'PCR', 'category': 'Core Applications', 'vendor': 'Internal', 'license_type': LicenseType.ENTERPRISE},
    {'name': 'CCA', 'category': 'Core Applications', 'vendor': 'Internal', 'license_type': LicenseType.ENTERPRISE},
    {'name': 'Employee in and Out', 'category': 'Core Applications', 'vendor': 'Internal', 'license_type': LicenseType.ENTERPRISE},
]


class Command(BaseCommand):
    help = 'Seeds the software catalog with the new list of applications'

    def handle(self, *args, **kwargs):
        # 1. Clear existing software requests and usages to prevent FK errors when deleting
        self.stdout.write('Clearing existing usages, requests and catalog entries...')
        SoftwareUsage.objects.all().delete()
        SoftwareRequest.objects.all().delete()
        OnboardingRequest.objects.all().delete()
        SoftwareCatalog.objects.all().delete()

        created_count = 0
        for item in NEW_CATALOG_DATA:
            _, created = SoftwareCatalog.objects.get_or_create(
                name=item['name'],
                defaults=item,
            )
            if created:
                created_count += 1

        self.stdout.write(
            self.style.SUCCESS(
                f'Success: Seeder cleared old entries and seeded {created_count} applications.'
            )
        )
