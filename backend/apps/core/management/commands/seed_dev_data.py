from django.core.management.base import BaseCommand
from datetime import timedelta
from django.utils import timezone
from apps.organizations.models import Organization, OrganizationMembership, StaffRole, MembershipStatus
from apps.authentication.models import StaffUser, Recipient
from apps.audience.models import AudienceRecord
from apps.segments.models import AudienceSegment
from apps.campaigns.models import Campaign, CampaignSegment, CampaignAssignment, CampaignType, CampaignStatus
from apps.templates.models import CommunicationTemplate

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

        # 5. Audience Records
        rec1, _ = AudienceRecord.objects.get_or_create(
            organization=health_dept,
            email='aarav.sharma@example.org',
            defaults={
                'full_name': 'Aarav Sharma',
                'phone': '+919811223344',
                'age': 28,
                'gender': 'Male',
                'occupation': 'Teacher',
                'preferred_language': 'Hindi',
                'state': 'Maharashtra',
                'district': 'Pune',
                'city': 'Pune',
                'is_active': True,
            }
        )
        rec2, _ = AudienceRecord.objects.get_or_create(
            organization=health_dept,
            email='citizen@example.org',
            defaults={
                'full_name': 'Vikram Seth',
                'phone': '+919876543210',
                'age': 34,
                'gender': 'Male',
                'occupation': 'Engineer',
                'preferred_language': 'Hindi',
                'state': 'Maharashtra',
                'district': 'Mumbai Suburban',
                'city': 'Mumbai',
                'is_active': True,
                'recipient': recipient_user,
            }
        )
        rec3, _ = AudienceRecord.objects.get_or_create(
            organization=health_dept,
            email='priya.deshmukh@example.org',
            defaults={
                'full_name': 'Priya Deshmukh',
                'phone': '+919833445566',
                'age': 24,
                'gender': 'Female',
                'occupation': 'Healthcare Worker',
                'preferred_language': 'Marathi',
                'state': 'Maharashtra',
                'district': 'Nagpur',
                'city': 'Nagpur',
                'is_active': True,
            }
        )

        # 6. Audience Segment
        manager_membership = OrganizationMembership.objects.get(
            organization=health_dept,
            staff_user=manager_user
        )
        segment_mh, _ = AudienceSegment.objects.get_or_create(
            organization=health_dept,
            name='Maharashtra Hindi Speakers',
            defaults={
                'description': 'Hindi speaking residents across Maharashtra urban centers',
                'criteria': {
                    'operator': 'AND',
                    'conditions': [
                        {'field': 'state', 'operator': 'iexact', 'value': 'Maharashtra'},
                        {'field': 'preferred_language', 'operator': 'iexact', 'value': 'Hindi'},
                    ]
                },
                'created_by': manager_user
            }
        )

        # 7. Sample Campaigns
        now = timezone.now()
        camp1, created_camp = Campaign.objects.get_or_create(
            organization=health_dept,
            title='Statewide Polio Immunization Campaign 2026',
            defaults={
                'description': 'Annual public health initiative ensuring vaccine access for children across Maharashtra.',
                'campaign_type': CampaignType.AWARENESS,
                'objectives': 'Reach 50,000 households and achieve 98% coverage in targeted urban & rural sectors.',
                'starts_at': now + timedelta(days=2),
                'ends_at': now + timedelta(days=32),
                'status': CampaignStatus.DRAFT,
                'created_by_membership': manager_membership,
            }
        )
        if created_camp:
            CampaignSegment.objects.get_or_create(campaign=camp1, segment=segment_mh)
            specialist_membership = OrganizationMembership.objects.get(
                organization=health_dept,
                staff_user=specialist_user
            )
            CampaignAssignment.objects.get_or_create(campaign=camp1, membership=specialist_membership)

        # 8. Communication Templates
        CommunicationTemplate.objects.get_or_create(
            organization=health_dept,
            name='Health Drive Community Alert',
            defaults={
                'description': 'Standard notification for statewide public health and vaccination drives.',
                'category': CampaignType.AWARENESS,
                'channel_types': ['EMAIL', 'SMS', 'WHATSAPP'],
                'language': 'English',
                'subject': 'Important Update from {{ organization_name }}: {{ campaign_title }}',
                'body_template': (
                    'Dear {{ recipient_name }},\n\n'
                    '{{ organization_name }} is conducting the {{ campaign_title }} in {{ city }}, {{ state }}.\n'
                    'Date: {{ date }}.\n'
                    'For inquiries and nearest health center details, please contact {{ contact_info }}.\n\n'
                    'Preferred Language: {{ preferred_language }}.'
                ),
                'placeholders': [
                    'recipient_name',
                    'organization_name',
                    'campaign_title',
                    'city',
                    'state',
                    'date',
                    'contact_info',
                    'preferred_language',
                ],
                'created_by': specialist_user,
            }
        )

        CommunicationTemplate.objects.get_or_create(
            organization=health_dept,
            name='Emergency Weather Advisory',
            defaults={
                'description': 'Urgent advisory bulletin for severe weather or emergency conditions.',
                'category': CampaignType.EMERGENCY,
                'channel_types': ['SMS', 'WHATSAPP', 'PUSH', 'WEB_BROADCAST'],
                'language': 'English',
                'subject': 'URGENT: Public Advisory from {{ organization_name }}',
                'body_template': (
                    'EMERGENCY ALERT for residents in {{ city }}, {{ state }}:\n\n'
                    '{{ organization_name }} advises all citizens regarding {{ campaign_title }}.\n'
                    'Please follow official safety guidelines immediately.\n'
                    'Helpline: {{ contact_info }}. Date issued: {{ date }}.'
                ),
                'placeholders': [
                    'organization_name',
                    'city',
                    'state',
                    'campaign_title',
                    'contact_info',
                    'date',
                ],
                'created_by': specialist_user,
            }
        )

        self.stdout.write(self.style.SUCCESS('Successfully seeded development data for all 4 personas, audience records, segments, campaigns and templates!'))

