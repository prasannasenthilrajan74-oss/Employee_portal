"""
Management command to seed the software catalog with example entries.
Run: python manage.py seed_catalog
"""
from django.core.management.base import BaseCommand
from apps.onboarding.models import SoftwareCatalog, LicenseType


CATALOG_DATA = [
    # Productivity
    {'name': 'Microsoft Office 365', 'category': 'Productivity', 'vendor': 'Microsoft', 'license_type': LicenseType.COMMERCIAL},
    {'name': 'Google Workspace', 'category': 'Productivity', 'vendor': 'Google', 'license_type': LicenseType.COMMERCIAL},
    {'name': 'Slack', 'category': 'Communication', 'vendor': 'Slack Technologies', 'license_type': LicenseType.COMMERCIAL},
    {'name': 'Zoom', 'category': 'Communication', 'vendor': 'Zoom Video Communications', 'license_type': LicenseType.COMMERCIAL},
    {'name': 'Microsoft Teams', 'category': 'Communication', 'vendor': 'Microsoft', 'license_type': LicenseType.COMMERCIAL},
    # Dev Tools
    {'name': 'Visual Studio Code', 'category': 'Development', 'vendor': 'Microsoft', 'license_type': LicenseType.OPEN_SOURCE},
    {'name': 'PyCharm Professional', 'category': 'Development', 'vendor': 'JetBrains', 'license_type': LicenseType.COMMERCIAL},
    {'name': 'IntelliJ IDEA', 'category': 'Development', 'vendor': 'JetBrains', 'license_type': LicenseType.COMMERCIAL},
    {'name': 'Git', 'category': 'Development', 'vendor': 'The Git Project', 'license_type': LicenseType.OPEN_SOURCE},
    {'name': 'Docker Desktop', 'category': 'Development', 'vendor': 'Docker Inc.', 'license_type': LicenseType.COMMERCIAL},
    {'name': 'Postman', 'category': 'Development', 'vendor': 'Postman Inc.', 'license_type': LicenseType.FREEWARE},
    # Security
    {'name': 'LastPass', 'category': 'Security', 'vendor': 'LastPass', 'license_type': LicenseType.COMMERCIAL},
    {'name': 'Cisco AnyConnect VPN', 'category': 'Security', 'vendor': 'Cisco', 'license_type': LicenseType.ENTERPRISE},
    {'name': 'Bitdefender Antivirus', 'category': 'Security', 'vendor': 'Bitdefender', 'license_type': LicenseType.COMMERCIAL},
    # Design
    {'name': 'Figma', 'category': 'Design', 'vendor': 'Figma Inc.', 'license_type': LicenseType.COMMERCIAL},
    {'name': 'Adobe Acrobat Pro', 'category': 'Design', 'vendor': 'Adobe', 'license_type': LicenseType.COMMERCIAL},
    # Finance
    {'name': 'SAP ERP', 'category': 'Finance', 'vendor': 'SAP SE', 'license_type': LicenseType.ENTERPRISE},
    {'name': 'QuickBooks', 'category': 'Finance', 'vendor': 'Intuit', 'license_type': LicenseType.COMMERCIAL},
]


class Command(BaseCommand):
    help = 'Seeds the software catalog with default entries'

    def handle(self, *args, **kwargs):
        created_count = 0
        for item in CATALOG_DATA:
            _, created = SoftwareCatalog.objects.get_or_create(
                name=item['name'],
                defaults=item,
            )
            if created:
                created_count += 1

        self.stdout.write(
            self.style.SUCCESS(
                f'Success: Software catalog seeded: {created_count} new entries added '
                f'({len(CATALOG_DATA) - created_count} already existed).'
            )
        )
