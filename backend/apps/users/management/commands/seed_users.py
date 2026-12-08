"""
Management command to seed the 4 primary test users:
1. IT Admin (admin@portal.local / admin123)
2. HOD (hod@portal.local / hod123)
3. IT Help (ithelp@portal.local / ithelp123)
4. End User (user@portal.local / user123)
"""
from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from apps.users.models import UserRole, PlantChoice

User = get_user_model()


class Command(BaseCommand):
    help = 'Seeds all 4 user roles for testing onboarding workflow'

    def handle(self, *args, **kwargs):
        # 1. IT Administrator
        admin_user, created = User.objects.get_or_create(
            email='admin@portal.local',
            defaults={
                'emp_id': 'EMP0001',
                'name': 'IT Administrator',
                'role': UserRole.IT_ADMIN,
                'department': 'IT',
                'plant': PlantChoice.HO,
                'is_staff': True,
                'is_superuser': True,
            }
        )
        admin_user.set_password('admin123')
        admin_user.save()
        self.stdout.write(self.style.SUCCESS(f"{'Created' if created else 'Updated'} IT Admin: admin@portal.local / admin123"))

        # 2. HOD
        hod_user, created = User.objects.get_or_create(
            email='hod@portal.local',
            defaults={
                'emp_id': 'EMP0002',
                'name': 'Jane HOD',
                'role': UserRole.HOD,
                'department': 'Engineering',
                'plant': PlantChoice.HO,
            }
        )
        hod_user.set_password('hod123')
        hod_user.save()
        self.stdout.write(self.style.SUCCESS(f"{'Created' if created else 'Updated'} HOD: hod@portal.local / hod123"))

        # 3. IT Help
        ithelp_user, created = User.objects.get_or_create(
            email='ithelp@portal.local',
            defaults={
                'emp_id': 'EMP0003',
                'name': 'Alex IT Help',
                'role': UserRole.IT_HELP,
                'department': 'IT',
                'plant': PlantChoice.HO,
            }
        )
        ithelp_user.set_password('ithelp123')
        ithelp_user.save()
        self.stdout.write(self.style.SUCCESS(f"{'Created' if created else 'Updated'} IT Help: ithelp@portal.local / ithelp123"))

        # 4. End User
        end_user, created = User.objects.get_or_create(
            email='user@portal.local',
            defaults={
                'emp_id': 'EMP0004',
                'name': 'John Employee',
                'role': UserRole.END_USER,
                'department': 'Engineering',
                'plant': PlantChoice.HO,
                'hod': hod_user,
            }
        )
        end_user.hod = hod_user
        end_user.set_password('user123')
        end_user.save()
        self.stdout.write(self.style.SUCCESS(f"{'Created' if created else 'Updated'} End User: user@portal.local / user123 (HOD: {hod_user.name})"))

        self.stdout.write(self.style.SUCCESS("\nAll 4 user types ready!"))
