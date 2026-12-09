import hashlib
import os
import random
import secrets
from datetime import timedelta
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone
from apps.core.languages import SUPPORTED_LANGUAGES, normalize_language_code
from apps.organizations.models import Organization, OrganizationMembership, StaffRole, MembershipStatus
from apps.authentication.models import StaffUser, Recipient
from apps.audience.models import AudienceRecord
from apps.segments.models import AudienceSegment
from apps.templates.models import CommunicationTemplate
from apps.campaigns.models import (
    Campaign,
    CampaignType,
    CampaignStatus,
    CampaignSegment,
    CampaignAssignment,
    CampaignTemplate,
    CampaignContent,
    ContentApprovalStatus,
    ContentComplianceStatus,
    CampaignDeliveryRecord,
)
from apps.channels.models import (
    Channel,
    ChannelType,
    DeliveryMediumCode,
    ChannelVisibility,
    ChannelStatus,
    ChannelSubscription,
    SubscriptionStatus,
    ChannelInvitation,
    InvitationStatus,
)
from apps.distributions.models import (
    DistributionJob,
    DistributionJobStatus,
    DeliveryRecord,
    DeliveryStatus,
    DeliveryAttempt,
    AttemptStatus,
    ErrorClassification,
)
from apps.engagement.models import (
    EngagementEvent,
    EngagementEventType,
    RecipientFeedback,
    FeedbackCategory,
    FeedbackAnalysis,
    FeedbackAnalysisStatus,
    FeedbackSentiment,
    compute_feedback_content_hash,
)
from apps.ai.models import AITask


LANGUAGE_LOCALE_PROFILES = [
    ('hi', 'Uttar Pradesh', 'Lucknow', 'Lucknow', ['Aarav', 'Ananya', 'Rohan', 'Kavita'], ['Verma', 'Tiwari', 'Mishra']),
    ('en', 'Maharashtra', 'Mumbai Suburban', 'Mumbai', ['Nikhil', 'Rhea', 'Siddharth', 'Meera'], ['Desai', 'Kapoor', 'Nair']),
    ('ur', 'Telangana', 'Hyderabad', 'Hyderabad', ['Zaid', 'Ayesha', 'Imran', 'Sana'], ['Siddiqui', 'Khan', 'Qureshi']),
    ('bn', 'West Bengal', 'Kolkata', 'Kolkata', ['Subham', 'Rituparna', 'Anirban', 'Debolina'], ['Chatterjee', 'Sen', 'Bose']),
    ('mr', 'Maharashtra', 'Pune', 'Pune', ['Omkar', 'Pranjal', 'Tanmay', 'Snehal'], ['Kulkarni', 'Joshi', 'Patil']),
    ('te', 'Andhra Pradesh', 'Visakhapatnam', 'Visakhapatnam', ['Karthik', 'Divya', 'Sai', 'Lakshmi'], ['Reddy', 'Rao', 'Naidu']),
    ('ta', 'Tamil Nadu', 'Chennai', 'Chennai', ['Aravind', 'Janani', 'Vignesh', 'Keerthana'], ['Subramanian', 'Sundaram', 'Iyer']),
    ('kn', 'Karnataka', 'Bengaluru Urban', 'Bengaluru', ['Prajwal', 'Shreya', 'Darshan', 'Aishwarya'], ['Gowda', 'Hegde', 'Bhat']),
    ('ml', 'Kerala', 'Ernakulam', 'Kochi', ['Akhil', 'Nandini', 'Vishnu', 'Athira'], ['Menon', 'Pillai', 'Kurian']),
    ('gu', 'Gujarat', 'Ahmedabad', 'Ahmedabad', ['Harsh', 'Krina', 'Parth', 'Nidhi'], ['Patel', 'Shah', 'Mehta']),
    ('pa', 'Punjab', 'Ludhiana', 'Ludhiana', ['Gurpreet', 'Harleen', 'Manpreet', 'Simran'], ['Gill', 'Sandhu', 'Dhillon']),
    ('or', 'Odisha', 'Khordha', 'Bhubaneswar', ['Subrat', 'Lipsa', 'Biswajit', 'Smita'], ['Mohanty', 'Patnaik', 'Dash']),
    ('as', 'Assam', 'Kamrup Metro', 'Guwahati', ['Bikash', 'Juri', 'Pranjit', 'Barasha'], ['Das', 'Kalita', 'Baruah']),
]

DEMOGRAPHIC_OCCUPATIONS = {
    'rural': ('Farmer', 'ASHA Worker', 'Dairy Cooperative Member', 'Artisan'),
    'urban_youth': ('Software Trainee', 'University Student', 'Graphic Designer', 'Retail Associate'),
    'elderly': ('Retired Teacher', 'Pensioner', 'Senior Homemaker', 'Retired Clerk'),
}

LOCALIZED_SNIPPETS = {
    'en': ('Public Service Update', 'Important guidance for {{city}} residents regarding {{campaign_title}}. Helpline: {{contact_info}}.'),
    'hi': ('जन सेवा सूचना', '{{city}} के निवासियों के लिए {{campaign_title}} की महत्वपूर्ण जानकारी। सहायता: {{contact_info}}।'),
    'ur': ('عوامی خدمت کی اطلاع', '{{city}} کے رہائشیوں کے لیے {{campaign_title}} سے متعلق اہم ہدایات۔ ہیلپ لائن: {{contact_info}}۔'),
    'bn': ('জনসেবা বিজ্ঞপ্তি', '{{city}}-এর নাগরিকদের জন্য {{campaign_title}} সংক্রান্ত গুরুত্বপূর্ণ তথ্য। হেল্পলাইন: {{contact_info}}।'),
    'mr': ('जनसेवा सूचना', '{{city}} मधील नागरिकांसाठी {{campaign_title}} बाबत महत्त्वाची माहिती. हेल्पलाइन: {{contact_info}}.'),
    'te': ('ప్రజా సేవా ప్రకటన', '{{city}} నివాసితులకు {{campaign_title}} గురించిన ముఖ్య సమాచారం. హెల్ప్‌లైన్: {{contact_info}}.'),
    'ta': ('பொது சேவை அறிவிப்பு', '{{city}} மக்களுக்கான {{campaign_title}} முக்கிய வழிகாட்டுதல். உதவி எண்: {{contact_info}}.'),
    'kn': ('ಸಾರ್ವಜನಿಕ ಸೇವಾ ಸೂಚನೆ', '{{city}} ನಿವಾಸಿಗಳಿಗೆ {{campaign_title}} ಕುರಿತು ಮುಖ್ಯ ಮಾಹಿತಿ. ಸಹಾಯವಾಣಿ: {{contact_info}}.'),
    'ml': ('പൊതുസേവന അറിയിപ്പ്', '{{city}} നിവാസികൾക്കായി {{campaign_title}} സംബന്ധിച്ച പ്രധാന നിർദ്ദേശങ്ങൾ. ഹെൽപ്‌ലൈൻ: {{contact_info}}.'),
    'gu': ('જાહેર સેવા સૂચના', '{{city}} ના નાગરિકો માટે {{campaign_title}} અંગે મહત્વની માહિતી. હેલ્પલાઇન: {{contact_info}}.'),
    'pa': ('ਜਨਤਕ ਸੇਵਾ ਸੂਚਨਾ', '{{city}} ਦੇ ਵਸਨੀਕਾਂ ਲਈ {{campaign_title}} ਬਾਰੇ ਮਹੱਤਵਪੂਰਨ ਜਾਣਕਾਰੀ। ਹੈਲਪਲਾਈਨ: {{contact_info}}।'),
    'or': ('ଜନସେବା ସୂଚନା', '{{city}} ବାସିନ୍ଦାଙ୍କ ପାଇଁ {{campaign_title}} ସମ୍ପର୍କିତ ଗୁରୁତ୍ୱପୂର୍ଣ୍ଣ ସୂଚନା। ହେଲ୍ପଲାଇନ୍: {{contact_info}}।'),
    'as': ('ৰাজহুৱা সেৱা জাননী', '{{city}} ৰ বাসিন্দাসকলৰ বাবে {{campaign_title}} সম্পৰ্কীয় গুৰুত্বপূৰ্ণ তথ্য। হেল্পলাইন: {{contact_info}}।'),
}


class Command(BaseCommand):
    help = 'Safely reset local operational demo data (with confirmation) and generate a cohesive synthetic LingoCast ecosystem.'

    def add_arguments(self, parser):
        parser.add_argument('--reset', action='store_true', help='Clear operational demo records before seeding.')
        parser.add_argument('--confirm-reset', action='store_true', help='Explicit safety confirmation required with --reset.')
        parser.add_argument('--apply-additions', action='store_true', help='Non-destructively and idempotently add Stage 1 templates and APPROVED campaign.')
        parser.add_argument('--seed', type=int, default=42, help='Deterministic RNG seed (default: 42).')
        parser.add_argument('--password', type=str, default='', help='Synthetic account password (or set LINGOCAST_SYNTHETIC_PASSWORD).')

    def _apply_stage1_additions(self):
        org_health = Organization.objects.get(slug='state-health-dept')
        org_edu = Organization.objects.get(slug='state-edu-council')
        org_civic = Organization.objects.get(slug='municipal-civic-board')

        m_admin_h = OrganizationMembership.objects.get(organization=org_health, role=StaffRole.ORG_ADMIN)
        m_mgr_h = OrganizationMembership.objects.get(organization=org_health, role=StaffRole.CAMPAIGN_MANAGER)
        m_sp1_h = OrganizationMembership.objects.filter(organization=org_health, role=StaffRole.COMMUNICATION_SPECIALIST).first()
        m_mgr_e = OrganizationMembership.objects.get(organization=org_edu, role=StaffRole.CAMPAIGN_MANAGER)
        m_mgr_c = OrganizationMembership.objects.get(organization=org_civic, role=StaffRole.CAMPAIGN_MANAGER)

        CommunicationTemplate.objects.get_or_create(
            organization=org_health,
            name='Senior Citizen Preventive Care Template',
            defaults={
                'description': 'Hindi preventive wellness & geriatric outreach template.',
                'category': CampaignType.AWARENESS,
                'channel_types': ['EMAIL', 'WHATSAPP', 'WEB_BROADCAST'],
                'language': 'hi',
                'subject': '{{campaign_title}} — वरिष्ठ नागरिक स्वास्थ्य',
                'body_template': 'आदरणीय {{recipient_name}}, {{organization_name}} की ओर से {{city}}, {{state}} में {{campaign_title}} हेतु स्वास्थ्य सूचना। हेल्पलाइन: {{contact_info}}।',
                'created_by': m_mgr_h.staff_user,
            },
        )
        CommunicationTemplate.objects.get_or_create(
            organization=org_edu,
            name='Academic Calendar & Policy Circular',
            defaults={
                'description': 'Institutional announcement template for academic schedules and policy notices.',
                'category': CampaignType.ORGANIZATIONAL,
                'channel_types': ['EMAIL', 'WEB_BROADCAST'],
                'language': 'en',
                'subject': 'Official Circular: {{campaign_title}}',
                'body_template': 'Dear {{recipient_name}}, {{organization_name}} announces {{campaign_title}} for {{city}}, {{state}}. Enquiries: {{contact_info}}.',
                'created_by': m_mgr_e.staff_user,
            },
        )
        CommunicationTemplate.objects.get_or_create(
            organization=org_civic,
            name='Community Waste & Clean Air Notice',
            defaults={
                'description': 'Urdu civic sanitation & clean air awareness template.',
                'category': CampaignType.AWARENESS,
                'channel_types': ['WHATSAPP', 'SMS', 'WEB_BROADCAST'],
                'language': 'ur',
                'subject': '{{campaign_title}} — شہری صفائی مہم',
                'body_template': 'محترم {{recipient_name}}، {{city}} میں {{organization_name}} کی جانب سے {{campaign_title}} کی اطلاع۔ ہیلپ لائن: {{contact_info}}۔',
                'created_by': m_mgr_c.staff_user,
            },
        )

        now = timezone.now()
        approved_camp, created = Campaign.objects.get_or_create(
            organization=org_health,
            title='Statewide Rural Sanitation & Hygiene Drive 2026',
            defaults={
                'description': 'Approved statewide rural sanitation, clean drinking water, and community hygiene outreach ready for distribution.',
                'campaign_type': CampaignType.AWARENESS,
                'objectives': 'Demonstrate APPROVED campaign lifecycle state eligible for immediate multi-channel distribution.',
                'starts_at': now,
                'ends_at': now + timedelta(days=21),
                'status': CampaignStatus.APPROVED,
                'created_by_membership': m_mgr_h,
                'approved_by_membership': m_admin_h,
                'reviewed_at': now - timedelta(hours=2),
            },
        )
        if created:
            seg = AudienceSegment.objects.filter(organization=org_health, name='Rural Adults & Families').first()
            if seg:
                CampaignSegment.objects.get_or_create(campaign=approved_camp, segment=seg)
            tpl = CommunicationTemplate.objects.filter(organization=org_health, name='Public Health Advisory Template').first()
            if tpl:
                CampaignTemplate.objects.get_or_create(campaign=approved_camp, template=tpl)
            if m_sp1_h:
                CampaignAssignment.objects.get_or_create(campaign=approved_camp, membership=m_sp1_h)

            en_subj, en_body = LOCALIZED_SNIPPETS['en']
            parent = CampaignContent.objects.create(
                campaign=approved_camp,
                language='en',
                subject=f"{en_subj}: {approved_camp.title}",
                content=en_body,
                content_status='APPROVED',
                approval_status=ContentApprovalStatus.APPROVED,
                compliance_status=ContentComplianceStatus.PASSED,
                quality_score=93.0,
                demographic_target='rural',
                approved_by_membership=m_admin_h,
                reviewed_at=approved_camp.reviewed_at,
            )
            for lc in ['hi', 'ur', 'bn', 'mr', 'ta']:
                subj, body = LOCALIZED_SNIPPETS[lc]
                CampaignContent.objects.create(
                    campaign=approved_camp,
                    parent_content=parent,
                    language=lc,
                    subject=f"{subj}: {approved_camp.title}",
                    content=body,
                    content_status='APPROVED',
                    approval_status=ContentApprovalStatus.APPROVED,
                    compliance_status=ContentComplianceStatus.PASSED,
                    quality_score=90.5,
                    demographic_target='rural',
                    approved_by_membership=m_admin_h,
                    reviewed_at=approved_camp.reviewed_at,
                )

    def _assert_safe_local_environment(self):
        db = settings.DATABASES['default']
        host = str(db.get('HOST', '')).lower()
        name = str(db.get('NAME', ''))
        if not settings.DEBUG:
            raise CommandError('Refusing to reset database when DEBUG is False.')
        if host not in ('localhost', '127.0.0.1', ''):
            raise CommandError(f'Refusing to reset non-local database host: {host}')
        if name != 'lingocast_db':
            raise CommandError(f'Refusing to reset unexpected database name: {name}')

    def _reset_operational_data(self):
        deletion_order = [
            ('FeedbackAnalysis', FeedbackAnalysis),
            ('RecipientFeedback', RecipientFeedback),
            ('EngagementEvent', EngagementEvent),
            ('DeliveryAttempt', DeliveryAttempt),
            ('DeliveryRecord', DeliveryRecord),
            ('DistributionJob', DistributionJob),
            ('CampaignDeliveryRecord', CampaignDeliveryRecord),
            ('AITask', AITask),
            ('ChannelSubscription', ChannelSubscription),
            ('ChannelInvitation', ChannelInvitation),
        ]
        counts = {}
        for label, model in deletion_order:
            deleted_count, _ = model.objects.all().delete()
            counts[label] = deleted_count

        # Preserve platform DELIVERY_MEDIUM channels; delete only PUBLISHING channels
        pub_deleted, _ = Channel.objects.filter(channel_type=ChannelType.PUBLISHING).delete()
        counts['Channel(PUBLISHING)'] = pub_deleted

        for label, model in [
            ('CampaignContent', CampaignContent),
            ('CampaignTemplate', CampaignTemplate),
            ('CampaignAssignment', CampaignAssignment),
            ('CampaignSegment', CampaignSegment),
            ('Campaign', Campaign),
            ('CommunicationTemplate', CommunicationTemplate),
            ('AudienceSegment', AudienceSegment),
            ('AudienceRecord', AudienceRecord),
            ('OrganizationMembership', OrganizationMembership),
            ('Organization', Organization),
            ('Recipient', Recipient),
            ('StaffUser', StaffUser),
        ]:
            deleted_count, _ = model.objects.all().delete()
            counts[label] = deleted_count

        return counts

    def handle(self, *args, **options):
        rng = random.Random(options['seed'])
        do_reset = options['reset']
        confirm_reset = options['confirm_reset']
        apply_additions = options['apply_additions']

        if apply_additions and not do_reset:
            with transaction.atomic():
                self._apply_stage1_additions()
            self.stdout.write(self.style.SUCCESS(
                f"Stage 1 additions applied idempotently. Templates={CommunicationTemplate.objects.count()}, "
                f"Campaigns={Campaign.objects.count()}, APPROVED={Campaign.objects.filter(status=CampaignStatus.APPROVED).count()}"
            ))
            return

        if do_reset:
            if not confirm_reset:
                raise CommandError('Passing --reset requires --confirm-reset after verifying local backup.')
            self._assert_safe_local_environment()
        elif Organization.objects.exists() or Recipient.objects.exists():
            raise CommandError(
                'Database already contains operational data. Pass --reset --confirm-reset for a controlled local reset, '
                'or --apply-additions for non-destructive Stage 1 additions.'
            )

        password = options['password'] or os.getenv('LINGOCAST_SYNTHETIC_PASSWORD')
        generated_ephemeral = False
        if not password:
            password = secrets.token_urlsafe(12)
            generated_ephemeral = True

        with transaction.atomic():
            if do_reset:
                deleted = self._reset_operational_data()
                self.stdout.write(self.style.WARNING('Controlled operational reset completed. Deleted counts:'))
                for k, v in deleted.items():
                    self.stdout.write(f'  - {k}: {v}')

            # Verify 5 platform delivery mediums exist
            mediums = {}
            for code, label in DeliveryMediumCode.choices:
                ch, _ = Channel.objects.get_or_create(
                    channel_type=ChannelType.DELIVERY_MEDIUM,
                    medium_code=code,
                    defaults={'name': label, 'status': ChannelStatus.ACTIVE},
                )
                mediums[code] = ch

            # 1. Organizations (3)
            org_health = Organization.objects.create(name='State Health Department', slug='state-health-dept', status='ACTIVE')
            org_edu = Organization.objects.create(name='State Education Council', slug='state-edu-council', status='ACTIVE')
            org_civic = Organization.objects.create(name='Municipal Civic & Environment Board', slug='municipal-civic-board', status='ACTIVE')

            # 2. Synthetic Staff (10 accounts)
            def mk_staff(email, full_name, is_staff=False):
                u = StaffUser(email=email, full_name=full_name, is_staff=is_staff, is_superuser=False, is_active=True)
                u.set_password(password)
                u.save()
                return u

            s_admin_health = mk_staff('admin.health@synthetic.lingocast.local', 'Dr. Anita Roy [Synthetic Admin]', is_staff=True)
            s_mgr_health = mk_staff('manager.health@synthetic.lingocast.local', 'Rajesh Sharma [Synthetic Manager]')
            s_spec1_health = mk_staff('specialist1.health@synthetic.lingocast.local', 'Priya Patel [Synthetic Specialist]')
            s_spec2_health = mk_staff('specialist2.health@synthetic.lingocast.local', 'Karan Mehta [Synthetic Specialist]')

            s_admin_edu = mk_staff('admin.edu@synthetic.lingocast.local', 'Prof. Sunita Menon [Synthetic Admin]')
            s_mgr_edu = mk_staff('manager.edu@synthetic.lingocast.local', 'Arjun Rao [Synthetic Manager]')
            s_spec_edu = mk_staff('specialist.edu@synthetic.lingocast.local', 'Neha Gupta [Synthetic Specialist]')

            s_admin_civic = mk_staff('admin.civic@synthetic.lingocast.local', 'Vikramaditya Bose [Synthetic Admin]')
            s_mgr_civic = mk_staff('manager.civic@synthetic.lingocast.local', 'Farhan Siddiqui [Synthetic Manager]')
            s_spec_civic = mk_staff('specialist.civic@synthetic.lingocast.local', 'Kavya Nair [Synthetic Specialist]')

            m_admin_h = OrganizationMembership.objects.create(organization=org_health, staff_user=s_admin_health, role=StaffRole.ORG_ADMIN, status=MembershipStatus.ACTIVE)
            # Multi-organization admin membership for OrgSwitcher demonstration
            OrganizationMembership.objects.create(organization=org_edu, staff_user=s_admin_health, role=StaffRole.ORG_ADMIN, status=MembershipStatus.ACTIVE)
            m_mgr_h = OrganizationMembership.objects.create(organization=org_health, staff_user=s_mgr_health, role=StaffRole.CAMPAIGN_MANAGER, status=MembershipStatus.ACTIVE)
            m_sp1_h = OrganizationMembership.objects.create(organization=org_health, staff_user=s_spec1_health, role=StaffRole.COMMUNICATION_SPECIALIST, status=MembershipStatus.ACTIVE)
            m_sp2_h = OrganizationMembership.objects.create(organization=org_health, staff_user=s_spec2_health, role=StaffRole.COMMUNICATION_SPECIALIST, status=MembershipStatus.ACTIVE)

            m_admin_e = OrganizationMembership.objects.create(organization=org_edu, staff_user=s_admin_edu, role=StaffRole.ORG_ADMIN, status=MembershipStatus.ACTIVE)
            m_mgr_e = OrganizationMembership.objects.create(organization=org_edu, staff_user=s_mgr_edu, role=StaffRole.CAMPAIGN_MANAGER, status=MembershipStatus.ACTIVE)
            m_sp_e = OrganizationMembership.objects.create(organization=org_edu, staff_user=s_spec_edu, role=StaffRole.COMMUNICATION_SPECIALIST, status=MembershipStatus.ACTIVE)

            m_admin_c = OrganizationMembership.objects.create(organization=org_civic, staff_user=s_admin_civic, role=StaffRole.ORG_ADMIN, status=MembershipStatus.ACTIVE)
            m_mgr_c = OrganizationMembership.objects.create(organization=org_civic, staff_user=s_mgr_civic, role=StaffRole.CAMPAIGN_MANAGER, status=MembershipStatus.ACTIVE)
            m_sp_c = OrganizationMembership.objects.create(organization=org_civic, staff_user=s_spec_civic, role=StaffRole.COMMUNICATION_SPECIALIST, status=MembershipStatus.ACTIVE)

            # 3. 150 Synthetic Recipients across all 3 demographics and all 13 languages
            recipients = []
            recipient_profiles = {}  # recipient.id -> {'demo': ..., 'lang': ..., 'state': ..., 'city': ...}
            demographics_cycle = (['rural'] * 55) + (['urban_youth'] * 55) + (['elderly'] * 40)
            rng.shuffle(demographics_cycle)

            for idx in range(150):
                lang_code, state, district, city, firsts, lasts = LANGUAGE_LOCALE_PROFILES[idx % len(LANGUAGE_LOCALE_PROFILES)]
                demo = demographics_cycle[idx]
                first = firsts[idx % len(firsts)]
                last = lasts[idx % len(lasts)]
                full_name = f"{first} {last} (Synthetic #{idx + 1:03d})"
                email = f"citizen.{idx + 1:03d}@synthetic.lingocast.local"
                age = rng.randint(24, 54) if demo == 'rural' else (rng.randint(18, 29) if demo == 'urban_youth' else rng.randint(62, 82))
                occ = rng.choice(DEMOGRAPHIC_OCCUPATIONS[demo])
                gender = 'Female' if idx % 2 == 0 else 'Male'

                rec = Recipient(
                    email=email,
                    full_name=full_name,
                    phone=f"+9198{idx + 10000000:08d}",
                    preferred_language=lang_code,
                    is_active=True,
                )
                rec.set_password(password)
                rec.save()
                recipients.append(rec)
                recipient_profiles[rec.id] = {
                    'demo': demo,
                    'lang': lang_code,
                    'state': state,
                    'district': district,
                    'city': city,
                    'age': age,
                    'gender': gender,
                    'occupation': occ,
                }

            # Create org-scoped AudienceRecords linked to synthetic recipients
            aud_by_org = {org_health.id: [], org_edu.id: [], org_civic.id: []}
            for idx, rec in enumerate(recipients):
                prof = recipient_profiles[rec.id]
                target_orgs = [org_health]
                if prof['demo'] == 'urban_youth' or idx % 2 == 0:
                    target_orgs.append(org_edu)
                if prof['demo'] in ('rural', 'elderly') or idx % 3 == 0:
                    target_orgs.append(org_civic)
                for org in target_orgs:
                    ar = AudienceRecord.objects.create(
                        organization=org,
                        recipient=rec,
                        email=rec.email,
                        full_name=rec.full_name,
                        phone=rec.phone,
                        age=prof['age'],
                        gender=prof['gender'],
                        occupation=prof['occupation'],
                        preferred_language=prof['lang'],
                        state=prof['state'],
                        district=prof['district'],
                        city=prof['city'],
                        is_active=True,
                    )
                    aud_by_org[org.id].append(ar)

            # 4. Publishing Channels (6 PUBLIC + 1 PRIVATE) & Subscriptions
            ch_health_pub = Channel.objects.create(
                organization=org_health, channel_type=ChannelType.PUBLISHING,
                medium_code=DeliveryMediumCode.WEB_BROADCAST, name='Public Health & Immunization Bulletins',
                description='Official statewide health awareness and preventive care notices.',
                visibility=ChannelVisibility.PUBLIC, status=ChannelStatus.ACTIVE, created_by_membership=m_admin_h,
            )
            ch_health_rural = Channel.objects.create(
                organization=org_health, channel_type=ChannelType.PUBLISHING,
                medium_code=DeliveryMediumCode.SMS, name='Rural Maternal & Sanitation Alerts',
                description='Community health alerts tailored for rural households.',
                visibility=ChannelVisibility.PUBLIC, status=ChannelStatus.ACTIVE, created_by_membership=m_mgr_h,
            )
            ch_health_priv = Channel.objects.create(
                organization=org_health, channel_type=ChannelType.PUBLISHING,
                medium_code=DeliveryMediumCode.EMAIL, name='District Medical Officer Briefings',
                description='Private invitation-only coordination channel.',
                visibility=ChannelVisibility.PRIVATE, status=ChannelStatus.ACTIVE, created_by_membership=m_admin_h,
            )
            ch_edu_youth = Channel.objects.create(
                organization=org_edu, channel_type=ChannelType.PUBLISHING,
                medium_code=DeliveryMediumCode.WEB_BROADCAST, name='Youth Education & Scholarship Portal',
                description='Higher education scholarships, digital literacy, and vocational drives.',
                visibility=ChannelVisibility.PUBLIC, status=ChannelStatus.ACTIVE, created_by_membership=m_admin_e,
            )
            ch_edu_literacy = Channel.objects.create(
                organization=org_edu, channel_type=ChannelType.PUBLISHING,
                medium_code=DeliveryMediumCode.EMAIL, name='Adult & Community Literacy Updates',
                description='Community learning centers and foundational literacy programs.',
                visibility=ChannelVisibility.PUBLIC, status=ChannelStatus.ACTIVE, created_by_membership=m_mgr_e,
            )
            ch_civic_env = Channel.objects.create(
                organization=org_civic, channel_type=ChannelType.PUBLISHING,
                medium_code=DeliveryMediumCode.WEB_BROADCAST, name='Environmental & Clean Air Awareness',
                description='Air quality advisories, waste segregation, and green city initiatives.',
                visibility=ChannelVisibility.PUBLIC, status=ChannelStatus.ACTIVE, created_by_membership=m_admin_c,
            )
            ch_civic_senior = Channel.objects.create(
                organization=org_civic, channel_type=ChannelType.PUBLISHING,
                medium_code=DeliveryMediumCode.WHATSAPP, name='Senior Citizen Welfare & Monsoon Safety',
                description='Civic safety, emergency helplines, and senior support updates.',
                visibility=ChannelVisibility.PUBLIC, status=ChannelStatus.ACTIVE, created_by_membership=m_mgr_c,
            )

            # Subscribe ~115 recipients (leave ~35 unsubscribed for discovery demo)
            for idx, rec in enumerate(recipients[:115]):
                demo = recipient_profiles[rec.id]['demo']
                if demo == 'rural':
                    ChannelSubscription.objects.create(channel=ch_health_pub, recipient=rec, status=SubscriptionStatus.ACTIVE)
                    ChannelSubscription.objects.create(channel=ch_health_rural, recipient=rec, status=SubscriptionStatus.ACTIVE)
                    if idx % 2 == 0:
                        ChannelSubscription.objects.create(channel=ch_civic_env, recipient=rec, status=SubscriptionStatus.ACTIVE)
                elif demo == 'urban_youth':
                    ChannelSubscription.objects.create(channel=ch_edu_youth, recipient=rec, status=SubscriptionStatus.ACTIVE)
                    ChannelSubscription.objects.create(channel=ch_civic_env, recipient=rec, status=SubscriptionStatus.ACTIVE)
                    if idx % 3 == 0:
                        ChannelSubscription.objects.create(channel=ch_health_pub, recipient=rec, status=SubscriptionStatus.ACTIVE)
                else:
                    ChannelSubscription.objects.create(channel=ch_civic_senior, recipient=rec, status=SubscriptionStatus.ACTIVE)
                    ChannelSubscription.objects.create(channel=ch_health_pub, recipient=rec, status=SubscriptionStatus.ACTIVE)

            # Private channel invitations for 3 recipients
            for rec in recipients[115:118]:
                raw_token = f'synth-invite-{rec.id}'
                ChannelInvitation.objects.create(
                    channel=ch_health_priv,
                    invitee_email=rec.email,
                    recipient=rec,
                    token_hash=hashlib.sha256(raw_token.encode('utf-8')).hexdigest(),
                    invited_by_membership=m_admin_h,
                    status=InvitationStatus.PENDING,
                    expires_at=timezone.now() + timedelta(days=14),
                )

            # 5. Segments, Templates, Campaigns, Content
            seg_health_rural = AudienceSegment.objects.create(
                organization=org_health, created_by=s_mgr_health, name='Rural Adults & Families',
                description='Rural occupation outreach targets.',
                criteria={'operator': 'OR', 'rules': [{'field': 'occupation', 'op': 'equals', 'value': 'Farmer'}]},
            )
            seg_health_senior = AudienceSegment.objects.create(
                organization=org_health, created_by=s_mgr_health, name='Senior Citizens (60+)',
                description='Elderly citizens for preventive care.',
                criteria={'operator': 'AND', 'rules': [{'field': 'age', 'op': 'gte', 'value': 60}]},
            )
            seg_edu_youth = AudienceSegment.objects.create(
                organization=org_edu, created_by=s_mgr_edu, name='Urban Youth & Students',
                description='Youth aged 18-30.',
                criteria={'operator': 'AND', 'rules': [{'field': 'age', 'op': 'lte', 'value': 30}]},
            )
            seg_civic_all = AudienceSegment.objects.create(
                organization=org_civic, created_by=s_mgr_civic, name='All Active Municipal Residents',
                description='City and district residents.',
                criteria={'operator': 'AND', 'rules': [{'field': 'is_active', 'op': 'equals', 'value': True}]},
            )

            tpl_health = CommunicationTemplate.objects.create(
                organization=org_health, name='Public Health Advisory Template',
                description='Standard multilingual health advisory with helpline.',
                category=CampaignType.AWARENESS, channel_types=['EMAIL', 'WEB_BROADCAST', 'SMS'],
                language='en', subject='{{campaign_title}} — {{organization_name}}',
                body_template='Dear {{recipient_name}}, {{organization_name}} advises residents of {{city}}, {{state}} on {{campaign_title}}. Helpline: {{contact_info}}.',
                created_by=s_mgr_health,
            )
            tpl_edu = CommunicationTemplate.objects.create(
                organization=org_edu, name='Youth Scholarship & Literacy Template',
                description='Youth education outreach template.',
                category=CampaignType.EDUCATIONAL, channel_types=['EMAIL', 'WEB_BROADCAST', 'PUSH'],
                language='en', subject='Opportunity: {{campaign_title}}',
                body_template='Hello {{recipient_name}}, explore {{campaign_title}} in {{city}} via {{organization_name}}. Support: {{contact_info}}.',
                created_by=s_mgr_edu,
            )
            tpl_civic = CommunicationTemplate.objects.create(
                organization=org_civic, name='Municipal Safety & Environment Alert',
                description='Civic emergency & environment alert.',
                category=CampaignType.EMERGENCY, channel_types=['WHATSAPP', 'SMS', 'WEB_BROADCAST'],
                language='en', subject='Civic Advisory: {{campaign_title}}',
                body_template='Attention {{recipient_name}} in {{city}}: {{campaign_title}} issued by {{organization_name}}. Contact: {{contact_info}}.',
                created_by=s_mgr_civic,
            )

            now = timezone.now()

            def mk_campaign(org, title, ctype, status, creator, approver, days_ago_start, days_ahead_end, segment, tpl, specialists):
                c = Campaign.objects.create(
                    organization=org,
                    title=title,
                    description=f'Synthetic public awareness campaign: {title}.',
                    campaign_type=ctype,
                    objectives='Demonstrate multilingual reach, simulated multi-channel distribution, and engagement analytics.',
                    starts_at=now - timedelta(days=days_ago_start),
                    ends_at=now + timedelta(days=days_ahead_end),
                    status=status,
                    created_by_membership=creator,
                    approved_by_membership=approver,
                    reviewed_at=(now - timedelta(days=days_ago_start)) if approver else None,
                )
                if segment:
                    CampaignSegment.objects.create(campaign=c, segment=segment)
                if tpl:
                    CampaignTemplate.objects.create(campaign=c, template=tpl)
                for sp in specialists:
                    CampaignAssignment.objects.create(campaign=c, membership=sp)
                return c

            c_health_monsoon = mk_campaign(
                org_health, 'Rural Monsoon Health & Clean Water Drive 2026', CampaignType.AWARENESS,
                CampaignStatus.COMPLETED, m_mgr_h, m_admin_h, 7, 10, seg_health_rural, tpl_health, [m_sp1_h, m_sp2_h],
            )
            c_health_senior = mk_campaign(
                org_health, 'Senior Citizen Preventive Care & Vaccination 2026', CampaignType.AWARENESS,
                CampaignStatus.RUNNING, m_mgr_h, m_admin_h, 4, 14, seg_health_senior, tpl_health, [m_sp1_h],
            )
            c_health_review = mk_campaign(
                org_health, 'Dengue Vector Control Rapid Advisory', CampaignType.EMERGENCY,
                CampaignStatus.IN_REVIEW, m_mgr_h, None, 1, 10, seg_health_rural, tpl_health, [m_sp2_h],
            )
            c_edu_youth = mk_campaign(
                org_edu, 'Urban Youth Digital Literacy & Scholarship Drive', CampaignType.EDUCATIONAL,
                CampaignStatus.COMPLETED, m_mgr_e, m_admin_e, 6, 20, seg_edu_youth, tpl_edu, [m_sp_e],
            )
            c_edu_sched = mk_campaign(
                org_edu, 'National Vocational Skills Fair 2026', CampaignType.EDUCATIONAL,
                CampaignStatus.SCHEDULED, m_mgr_e, m_admin_e, 1, 30, seg_edu_youth, tpl_edu, [m_sp_e],
            )
            c_civic_safety = mk_campaign(
                org_civic, 'Multilingual Community Monsoon Safety Advisory', CampaignType.EMERGENCY,
                CampaignStatus.RUNNING, m_mgr_c, m_admin_c, 3, 12, seg_civic_all, tpl_civic, [m_sp_c],
            )
            c_civic_draft = mk_campaign(
                org_civic, 'Clean Neighborhood & Plastic-Free Pledge', CampaignType.AWARENESS,
                CampaignStatus.DRAFT, m_mgr_c, None, 0, 25, seg_civic_all, tpl_civic, [m_sp_c],
            )

            # Create approved multilingual CampaignContent variants
            def seed_campaign_contents(campaign, langs, demo_target, approver, approval_status=ContentApprovalStatus.APPROVED):
                en_subj, en_body = LOCALIZED_SNIPPETS['en']
                parent = CampaignContent.objects.create(
                    campaign=campaign,
                    language='en',
                    subject=f"{en_subj}: {campaign.title}",
                    content=en_body,
                    content_status='APPROVED' if approval_status == ContentApprovalStatus.APPROVED else 'DRAFT',
                    approval_status=approval_status,
                    compliance_status=ContentComplianceStatus.PASSED,
                    quality_score=91.5,
                    demographic_target=demo_target,
                    approved_by_membership=approver if approval_status == ContentApprovalStatus.APPROVED else None,
                    reviewed_at=campaign.reviewed_at if approval_status == ContentApprovalStatus.APPROVED else None,
                )
                by_lang = {'en': parent}
                for lc in langs:
                    if lc == 'en':
                        continue
                    subj, body = LOCALIZED_SNIPPETS[lc]
                    var = CampaignContent.objects.create(
                        campaign=campaign,
                        parent_content=parent,
                        language=lc,
                        subject=f"{subj}: {campaign.title}",
                        content=body,
                        content_status='APPROVED' if approval_status == ContentApprovalStatus.APPROVED else 'DRAFT',
                        approval_status=approval_status,
                        compliance_status=ContentComplianceStatus.PASSED,
                        quality_score=89.0,
                        demographic_target=demo_target,
                        approved_by_membership=approver if approval_status == ContentApprovalStatus.APPROVED else None,
                        reviewed_at=campaign.reviewed_at if approval_status == ContentApprovalStatus.APPROVED else None,
                    )
                    by_lang[lc] = var
                return by_lang

            all_13_codes = [l['code'] for l in SUPPORTED_LANGUAGES]
            contents_monsoon = seed_campaign_contents(c_health_monsoon, all_13_codes, 'rural', m_admin_h)
            contents_senior = seed_campaign_contents(c_health_senior, ['en', 'hi', 'ur', 'bn', 'mr', 'ta', 'te'], 'elderly', m_admin_h)
            seed_campaign_contents(c_health_review, ['en', 'hi'], 'rural', None, ContentApprovalStatus.PENDING_REVIEW)
            contents_edu = seed_campaign_contents(c_edu_youth, ['en', 'hi', 'ur', 'bn', 'kn', 'ml', 'gu', 'pa'], 'urban_youth', m_admin_e)
            contents_edu_sched = seed_campaign_contents(c_edu_sched, ['en', 'hi', 'ta'], 'urban_youth', m_admin_e)
            contents_civic = seed_campaign_contents(c_civic_safety, ['en', 'hi', 'ur', 'mr', 'or', 'as'], 'rural', m_admin_c)
            seed_campaign_contents(c_civic_draft, ['en'], 'urban_youth', None, ContentApprovalStatus.DRAFT)

            # 6. Simulated DistributionJobs, DeliveryRecords, DeliveryAttempts, EngagementEvents & Feedback
            def run_synthetic_distribution(
                *,
                campaign,
                creator,
                channel_list,
                content_map,
                aud_pool,
                days_ago,
                success_rate_target,
                open_rate_target,
                click_rate_target,
                ack_rate_target,
                feedback_count,
                sentiment_profile,
            ):
                created_at_base = now - timedelta(days=days_ago)
                job = DistributionJob.objects.create(
                    organization=campaign.organization,
                    campaign=campaign,
                    created_by_membership=creator,
                    status=DistributionJobStatus.PROCESSING,
                    started_at=created_at_base,
                    simulation_mode='SYNTHETIC_SIMULATED',
                )
                job.channels.set(channel_list)

                for aud_idx, aud in enumerate(aud_pool):
                    rec = aud.recipient
                    pref_lang = normalize_language_code(aud.preferred_language) or 'en'
                    content = content_map.get(pref_lang) or content_map['en']
                    delivered_lang = content.language

                    for ch in channel_list:
                        roll = rng.random()
                        is_permanent_fail = roll > success_rate_target
                        is_transient_retry = (not is_permanent_fail) and (aud_idx % 7 == 0)

                        dr = DeliveryRecord.objects.create(
                            organization=campaign.organization,
                            campaign=campaign,
                            distribution_job=job,
                            channel=ch,
                            campaign_content=content,
                            audience_record=aud,
                            recipient=rec,
                            delivered_language=delivered_lang,
                            rendered_subject=content.subject,
                            rendered_body=f"[Synthetic] {content.content.replace('{{city}}', aud.city or 'District').replace('{{campaign_title}}', campaign.title).replace('{{contact_info}}', '1075')}",
                            status=DeliveryStatus.QUEUED,
                            queued_at=created_at_base,
                        )

                        if is_permanent_fail:
                            DeliveryAttempt.objects.create(
                                delivery_record=dr,
                                attempt_number=1,
                                status=AttemptStatus.FAILED,
                                error_classification=ErrorClassification.PERMANENT,
                                error_message='Synthetic permanent bounce: unreachable simulated address.',
                                retry_eligible=False,
                                attempted_at=created_at_base + timedelta(minutes=2),
                            )
                            dr.status = DeliveryStatus.FAILED
                            dr.attempt_count = 1
                            dr.error_code = 'SYNTHETIC_PERM_BOUNCE'
                            dr.error_message = 'Synthetic permanent failure.'
                            dr.failed_at = created_at_base + timedelta(minutes=2)
                            dr.save()
                            continue

                        if is_transient_retry:
                            DeliveryAttempt.objects.create(
                                delivery_record=dr,
                                attempt_number=1,
                                status=AttemptStatus.FAILED,
                                error_classification=ErrorClassification.TRANSIENT,
                                error_message='Synthetic transient timeout.',
                                retry_eligible=True,
                                next_retry_at=created_at_base + timedelta(minutes=5),
                                attempted_at=created_at_base + timedelta(minutes=1),
                            )
                            DeliveryAttempt.objects.create(
                                delivery_record=dr,
                                attempt_number=2,
                                status=AttemptStatus.DELIVERED,
                                provider_reference=f'sim-retry-{ch.medium_code.lower()}-{str(dr.id)[:8]}',
                                error_classification=ErrorClassification.NONE,
                                attempted_at=created_at_base + timedelta(minutes=6),
                            )
                            dr.attempt_count = 2
                            deliv_ts = created_at_base + timedelta(minutes=6)
                        else:
                            DeliveryAttempt.objects.create(
                                delivery_record=dr,
                                attempt_number=1,
                                status=AttemptStatus.DELIVERED,
                                provider_reference=f'sim-{ch.medium_code.lower()}-{str(dr.id)[:8]}',
                                error_classification=ErrorClassification.NONE,
                                attempted_at=created_at_base + timedelta(minutes=1),
                            )
                            dr.attempt_count = 1
                            deliv_ts = created_at_base + timedelta(minutes=1)

                        dr.sent_at = deliv_ts
                        dr.delivered_at = deliv_ts
                        dr.provider_reference = f'sim-{str(dr.id)[:12]}'
                        dr.status = DeliveryStatus.DELIVERED

                        # Engagement events spread across days_ago .. 0
                        eng_day_offset = rng.randint(0, max(days_ago, 1))
                        eng_ts = min(now - timedelta(minutes=5), created_at_base + timedelta(days=eng_day_offset, hours=rng.randint(1, 10)))

                        opened = rng.random() < open_rate_target
                        if opened:
                            dr.status = DeliveryStatus.READ
                            dr.read_at = eng_ts
                            EngagementEvent.objects.create(
                                organization=campaign.organization,
                                campaign=campaign,
                                delivery_record=dr,
                                channel=ch,
                                recipient=rec,
                                audience_record=aud,
                                event_type=EngagementEventType.OPEN,
                                occurred_at=eng_ts,
                                dedup_key=f'open:{dr.id}',
                                metadata={'channel_medium': ch.medium_code, 'language': delivered_lang, 'synthetic': 'true'},
                            )
                            if rng.random() < 0.7:
                                EngagementEvent.objects.create(
                                    organization=campaign.organization,
                                    campaign=campaign,
                                    delivery_record=dr,
                                    channel=ch,
                                    recipient=rec,
                                    audience_record=aud,
                                    event_type=EngagementEventType.VIEW,
                                    occurred_at=eng_ts + timedelta(seconds=10),
                                    metadata={'channel_medium': ch.medium_code, 'language': delivered_lang, 'synthetic': 'true'},
                                )
                            if rng.random() < click_rate_target:
                                EngagementEvent.objects.create(
                                    organization=campaign.organization,
                                    campaign=campaign,
                                    delivery_record=dr,
                                    channel=ch,
                                    recipient=rec,
                                    audience_record=aud,
                                    event_type=EngagementEventType.CLICK,
                                    occurred_at=eng_ts + timedelta(minutes=1),
                                    metadata={'channel_medium': ch.medium_code, 'language': delivered_lang, 'target_label': 'helpline_link'},
                                )
                        if rng.random() < ack_rate_target:
                            EngagementEvent.objects.create(
                                organization=campaign.organization,
                                campaign=campaign,
                                delivery_record=dr,
                                channel=ch,
                                recipient=rec,
                                audience_record=aud,
                                event_type=EngagementEventType.PARTICIPATION,
                                occurred_at=eng_ts + timedelta(minutes=2),
                                dedup_key=f'participate:{dr.id}',
                                metadata={'channel_medium': ch.medium_code, 'language': delivered_lang},
                            )
                        dr.save()

                job.refresh_counters()

                # Feedback + clearly tagged synthetic FeedbackAnalysis
                fb_comments = {
                    FeedbackSentiment.POSITIVE: [
                        'Very clear and helpful public awareness guidance for our community.',
                        'Appreciate receiving this verified information in our preferred language.',
                        'Timely and reassuring campaign update with useful helpline details.',
                    ],
                    FeedbackSentiment.NEUTRAL: [
                        'Received the update. Please share exact local center timings next time.',
                        'Standard announcement noted.',
                    ],
                    FeedbackSentiment.NEGATIVE: [
                        'The local camp timing conflicted with morning transit hours.',
                        'SMS text arrived late and lacked nearby center address.',
                    ],
                }
                for fb_i in range(feedback_count):
                    aud = aud_pool[fb_i % len(aud_pool)]
                    rec = aud.recipient
                    lang = normalize_language_code(aud.preferred_language) or 'en'
                    fb_ts = min(now - timedelta(minutes=2), created_at_base + timedelta(days=rng.randint(0, max(days_ago, 1)), hours=3))

                    # Include realistic PENDING / SKIPPED / FAILED analysis edge cases
                    if fb_i == feedback_count - 1 and feedback_count >= 6:
                        fb = RecipientFeedback.objects.create(
                            organization=campaign.organization, campaign=campaign, recipient=rec,
                            category=FeedbackCategory.QUESTION, comment='', language=lang,
                        )
                        RecipientFeedback.objects.filter(id=fb.id).update(created_at=fb_ts)
                        FeedbackAnalysis.objects.create(
                            feedback=fb, status=FeedbackAnalysisStatus.SKIPPED,
                            error_message='No free-text comment provided.', analyzed_at=fb_ts,
                        )
                    elif fb_i == feedback_count - 2 and feedback_count >= 8:
                        comment = 'Please confirm whether weekend registration is open.'
                        fb = RecipientFeedback.objects.create(
                            organization=campaign.organization, campaign=campaign, recipient=rec,
                            category=FeedbackCategory.QUESTION, comment=comment, language=lang,
                        )
                        RecipientFeedback.objects.filter(id=fb.id).update(created_at=fb_ts)
                        FeedbackAnalysis.objects.create(
                            feedback=fb, status=FeedbackAnalysisStatus.PENDING,
                            content_hash=compute_feedback_content_hash(comment, lang),
                        )
                    else:
                        sent_label = rng.choices(
                            [FeedbackSentiment.POSITIVE, FeedbackSentiment.NEUTRAL, FeedbackSentiment.NEGATIVE],
                            weights=sentiment_profile,
                            k=1,
                        )[0]
                        cat = (
                            FeedbackCategory.COMPLAINT if sent_label == FeedbackSentiment.NEGATIVE
                            else (FeedbackCategory.SUGGESTION if sent_label == FeedbackSentiment.POSITIVE else FeedbackCategory.GENERAL)
                        )
                        comment = rng.choice(fb_comments[sent_label])
                        fb = RecipientFeedback.objects.create(
                            organization=campaign.organization, campaign=campaign, recipient=rec,
                            category=cat, comment=comment, language=lang,
                        )
                        RecipientFeedback.objects.filter(id=fb.id).update(created_at=fb_ts)
                        score = 0.65 if sent_label == FeedbackSentiment.POSITIVE else (-0.45 if sent_label == FeedbackSentiment.NEGATIVE else 0.05)
                        FeedbackAnalysis.objects.create(
                            feedback=fb,
                            status=FeedbackAnalysisStatus.COMPLETED,
                            sentiment_label=sent_label,
                            sentiment_score=score,
                            detected_tone='empathetic' if sent_label == FeedbackSentiment.POSITIVE else ('urgent' if sent_label == FeedbackSentiment.NEGATIVE else 'informative'),
                            urgency_level='HIGH' if sent_label == FeedbackSentiment.NEGATIVE else 'LOW',
                            content_hash=compute_feedback_content_hash(comment, lang),
                            raw_response={'synthetic_seed': True, 'source': 'seed_synthetic_ecosystem'},
                            attempt_count=1,
                            analyzed_at=fb_ts + timedelta(seconds=15),
                        )

                    EngagementEvent.objects.create(
                        organization=campaign.organization,
                        campaign=campaign,
                        recipient=rec,
                        audience_record=aud,
                        event_type=EngagementEventType.RESPONSE,
                        occurred_at=fb_ts,
                        dedup_key=f'feedback-response:{fb.id}',
                        metadata={'category': fb.category, 'language': lang},
                    )

            # Distribute across all 5 mediums with distinct campaign profiles
            run_synthetic_distribution(
                campaign=c_health_monsoon, creator=m_mgr_h,
                channel_list=[ch_health_pub, mediums[DeliveryMediumCode.SMS], mediums[DeliveryMediumCode.WHATSAPP]],
                content_map=contents_monsoon, aud_pool=aud_by_org[org_health.id][:45],
                days_ago=6, success_rate_target=0.92, open_rate_target=0.68, click_rate_target=0.35, ack_rate_target=0.45,
                feedback_count=14, sentiment_profile=[0.65, 0.20, 0.15],
            )
            run_synthetic_distribution(
                campaign=c_health_senior, creator=m_mgr_h,
                channel_list=[mediums[DeliveryMediumCode.EMAIL], mediums[DeliveryMediumCode.WEB_BROADCAST]],
                content_map=contents_senior, aud_pool=aud_by_org[org_health.id][45:75],
                days_ago=3, success_rate_target=0.88, open_rate_target=0.52, click_rate_target=0.22, ack_rate_target=0.30,
                feedback_count=9, sentiment_profile=[0.50, 0.30, 0.20],
            )
            run_synthetic_distribution(
                campaign=c_edu_youth, creator=m_mgr_e,
                channel_list=[ch_edu_youth, mediums[DeliveryMediumCode.PUSH], mediums[DeliveryMediumCode.EMAIL]],
                content_map=contents_edu, aud_pool=aud_by_org[org_edu.id][:40],
                days_ago=5, success_rate_target=0.95, open_rate_target=0.74, click_rate_target=0.48, ack_rate_target=0.40,
                feedback_count=12, sentiment_profile=[0.75, 0.15, 0.10],
            )
            run_synthetic_distribution(
                campaign=c_civic_safety, creator=m_mgr_c,
                channel_list=[ch_civic_senior, mediums[DeliveryMediumCode.SMS], mediums[DeliveryMediumCode.WEB_BROADCAST]],
                content_map=contents_civic, aud_pool=aud_by_org[org_civic.id][:35],
                days_ago=2, success_rate_target=0.76, open_rate_target=0.38, click_rate_target=0.14, ack_rate_target=0.18,
                feedback_count=10, sentiment_profile=[0.30, 0.30, 0.40],
            )

            # Scheduled future DistributionJob for c_edu_sched
            sched_job = DistributionJob.objects.create(
                organization=org_edu,
                campaign=c_edu_sched,
                created_by_membership=m_mgr_e,
                status=DistributionJobStatus.SCHEDULED,
                scheduled_at=now + timedelta(days=3),
                simulation_mode='SYNTHETIC_SIMULATED',
            )
            sched_job.channels.set([ch_edu_youth, mediums[DeliveryMediumCode.EMAIL]])

            self._apply_stage1_additions()

        self.stdout.write(self.style.SUCCESS('Synthetic LingoCast ecosystem generated successfully!'))
        self.stdout.write(
            f"Summary: Orgs={Organization.objects.count()}, Staff={StaffUser.objects.count()}, "
            f"Recipients={Recipient.objects.count()}, AudienceRecords={AudienceRecord.objects.count()}, "
            f"Channels={Channel.objects.count()} (Public={Channel.objects.filter(visibility='PUBLIC').count()}, "
            f"Private={Channel.objects.filter(visibility='PRIVATE').count()}), "
            f"Subscriptions={ChannelSubscription.objects.count()}, Templates={CommunicationTemplate.objects.count()}, "
            f"Campaigns={Campaign.objects.count()}, Contents={CampaignContent.objects.count()}, "
            f"Jobs={DistributionJob.objects.count()}, Deliveries={DeliveryRecord.objects.count()}, "
            f"Attempts={DeliveryAttempt.objects.count()}, Events={EngagementEvent.objects.count()}, "
            f"Feedback={RecipientFeedback.objects.count()}, Analyses={FeedbackAnalysis.objects.count()}"
        )
        if generated_ephemeral:
            self.stdout.write(
                self.style.WARNING(
                    'Ephemeral synthetic password was generated for this run. '
                    'Set LINGOCAST_SYNTHETIC_PASSWORD in your local .env or pass --password when re-seeding.'
                )
            )
