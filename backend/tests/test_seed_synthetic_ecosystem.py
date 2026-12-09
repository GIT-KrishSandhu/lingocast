import pytest
from django.core.management import call_command
from django.core.management.base import CommandError
from apps.campaigns.models import Campaign, CampaignStatus
from apps.distributions.models import DistributionJob
from apps.templates.models import CommunicationTemplate
from apps.authentication.models import Recipient
from apps.organizations.models import Organization


@pytest.mark.django_db
def test_seed_synthetic_ecosystem_repeatability_and_safeguards():
    # First seed into empty disposable test DB
    call_command('seed_synthetic_ecosystem', seed=42, password='TestSynthPassword123!')

    assert Organization.objects.count() == 3
    assert Recipient.objects.count() == 150
    assert CommunicationTemplate.objects.count() == 6
    assert Campaign.objects.count() == 8

    approved = Campaign.objects.get(title='Statewide Rural Sanitation & Hygiene Drive 2026')
    assert approved.status == CampaignStatus.APPROVED
    assert DistributionJob.objects.filter(campaign=approved).count() == 0
    assert approved.contents.filter(approval_status='APPROVED').count() == 6

    # Running again without --reset must fail fast cleanly instead of IntegrityError
    with pytest.raises(CommandError, match='already contains operational data'):
        call_command('seed_synthetic_ecosystem', seed=42, password='TestSynthPassword123!')

    # Non-destructive --apply-additions is idempotent
    call_command('seed_synthetic_ecosystem', apply_additions=True)
    assert CommunicationTemplate.objects.count() == 6
    assert Campaign.objects.count() == 8

    # Passing --reset without --confirm-reset must fail fast
    with pytest.raises(CommandError, match='--confirm-reset'):
        call_command('seed_synthetic_ecosystem', reset=True, password='TestSynthPassword123!')
