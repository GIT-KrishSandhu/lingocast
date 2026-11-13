from django.core.management.base import BaseCommand
from apps.organizations.models import Organization, OrganizationMembership, StaffRole, MembershipStatus
from apps.authentication.models import StaffUser, Recipient

class Command(BaseCommand):
    help = 'Seed initial development organizations and persona users for LingoCast.'

    def handle(self, *args, **options):
        self.stdout.write('Seeding LingoCast development data...')

        # Organizations
        health_dept, _ = Organization.objects.get_or_create(
            slug='state-health-dept',
            defaults={'name': 'State Health Department', 'status': 'ACTIVE'}
        )
        edu_council, _ = Organization.objects.get_or_create(
            slug='state-edu-council',
            defaults={'name': 'State Education Council', 'status': 'ACTIVE'}
        )

        # 1. Organization Administrator
        admin_user, created = StaffUser.objects.get_or_create(
            email='admin@example.org',
            defaults={'full_name': 'Dr. Anita Roy (Admin)', 'is_staff': True, 'is_superuser': True}
        )
        admin_user.set_password('Password123!')
        admin_user.save()

        OrganizationMembership.objects.get_or_create(
            organization=health_dept,
            staff_user=admin_user,
            defaults={'role': StaffRole.ORG_ADMIN, 'status': MembershipStatus.ACTIVE}
        )
        OrganizationMembership.objects.get_or_create(
            organization=edu_council,
            staff_user=admin_user,
            defaults={'role': StaffRole.ORG_ADMIN, 'status': MembershipStatus.ACTIVE}
        )

        # 2. Campaign Manager
        manager_user, _ = StaffUser.objects.get_or_create(
            email='manager@example.org',
            defaults={'full_name': 'Rajesh Sharma (Campaign Manager)', 'is_staff': False}
        )
        manager_user.set_password('Password123!')
        manager_user.save()

        OrganizationMembership.objects.get_or_create(
            organization=health_dept,
            staff_user=manager_user,
            defaults={'role': StaffRole.CAMPAIGN_MANAGER, 'status': MembershipStatus.ACTIVE}
        )

        # 3. Communication Specialist
        specialist_user, _ = StaffUser.objects.get_or_create(
            email='specialist@example.org',
            defaults={'full_name': 'Priya Patel (Communication Specialist)', 'is_staff': False}
        )
        specialist_user.set_password('Password123!')
        specialist_user.save()

        OrganizationMembership.objects.get_or_create(
            organization=health_dept,
            staff_user=specialist_user,
            defaults={'role': StaffRole.COMMUNICATION_SPECIALIST, 'status': MembershipStatus.ACTIVE}
        )

        # 4. Registered Recipient
        recipient_user, _ = Recipient.objects.get_or_create(
            email='citizen@example.org',
            defaults={
                'full_name': 'Vikram Seth',
                'phone': '+919876543210',
                'preferred_language': 'Hindi',
                'is_active': True
            }
        )
        recipient_user.set_password('Password123!')
        recipient_user.save()

        self.stdout.write(self.style.SUCCESS('Successfully seeded development data for all 4 personas!'))

