from django.db import migrations


PLATFORM_MEDIUMS = [
    ('EMAIL', 'Email', 'Official electronic mail communication medium'),
    ('SMS', 'SMS', 'Short Message Service text alert medium'),
    ('WHATSAPP', 'WhatsApp Business API', 'WhatsApp Business messaging medium'),
    ('PUSH', 'Push Notifications', 'Mobile and browser push notification medium'),
    ('WEB_BROADCAST', 'Web Broadcast', 'Citizen portal and public web broadcast medium'),
]


def seed_platform_mediums(apps, schema_editor):
    Channel = apps.get_model('channels', 'Channel')
    for code, name, desc in PLATFORM_MEDIUMS:
        Channel.objects.get_or_create(
            channel_type='DELIVERY_MEDIUM',
            medium_code=code,
            defaults={
                'organization': None,
                'name': name,
                'description': desc,
                'visibility': None,
                'status': 'ACTIVE',
                'configuration': {},
            },
        )


def reverse_platform_mediums(apps, schema_editor):
    Channel = apps.get_model('channels', 'Channel')
    Channel.objects.filter(
        channel_type='DELIVERY_MEDIUM',
        medium_code__in=[m[0] for m in PLATFORM_MEDIUMS],
    ).delete()


class Migration(migrations.Migration):

    dependencies = [
        ('channels', '0001_initial'),
    ]

    operations = [
        migrations.RunPython(seed_platform_mediums, reverse_platform_mediums),
    ]
