import logging
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.filters import SearchFilter, OrderingFilter
from django_filters.rest_framework import DjangoFilterBackend
from apps.core.permissions import IsStaffActor
from apps.core.languages import normalize_language_code
from apps.organizations.models import StaffRole
from apps.campaigns.models import Campaign, CampaignContent
from apps.ai.models import AITask, AITaskStatus, AITaskType
from apps.ai.serializers import (
    CreateAITaskSerializer,
    AITaskStatusSerializer,
    AITaskDetailSerializer,
)
from apps.ai.tasks import execute_ai_task

logger = logging.getLogger("lingocast.apps.ai.views")


class AITaskViewSet(viewsets.ReadOnlyModelViewSet):
    """
    ViewSet for managing and polling asynchronous AI processing tasks.
    Enforces organization multi-tenant boundaries and staff role restrictions.
    """
    serializer_class = AITaskDetailSerializer
    permission_classes = [IsStaffActor]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ['status', 'task_type', 'campaign']
    search_fields = ['campaign__title', 'error_detail']
    ordering_fields = ['created_at', 'status', 'started_at', 'completed_at']
    ordering = ['-created_at']

    def get_queryset(self):
        active_org = getattr(self.request, 'active_organization', None)
        membership = getattr(self.request, 'active_membership', None)

        if not active_org or not membership:
            return AITask.objects.none()

        qs = AITask.objects.filter(organization=active_org).select_related(
            'campaign', 'campaign_content', 'created_by_membership__staff_user'
        )

        # Communication Specialists can only view tasks for campaigns assigned to them
        if membership.role == StaffRole.COMMUNICATION_SPECIALIST:
            qs = qs.filter(campaign__assigned_memberships=membership)

        return qs

    def create(self, request, *args, **kwargs):
        """
        Initiate an asynchronous AI task (generation or translation).
        Enforces tenant isolation, persona boundaries, idempotency, and pre-enqueue persistence.
        """
        active_org = getattr(request, 'active_organization', None)
        membership = getattr(request, 'active_membership', None)

        if not active_org or not membership:
            raise PermissionDenied("Active organization and membership required.")

        serializer = CreateAITaskSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)

        campaign_id = serializer.validated_data['campaign_id']
        campaign = Campaign.objects.get(id=campaign_id, organization=active_org)

        # Enforce persona boundary: Communication Specialists must be assigned to the campaign
        if membership.role == StaffRole.COMMUNICATION_SPECIALIST:
            if not campaign.assigned_memberships.filter(id=membership.id).exists():
                raise PermissionDenied("Communication Specialists can only create AI tasks for campaigns assigned to them.")

        # Idempotency check: return existing task if key matches within organization
        idempotency_key = serializer.validated_data.get('idempotency_key')
        if idempotency_key:
            existing_task = AITask.objects.filter(
                organization=active_org,
                idempotency_key=idempotency_key
            ).first()
            if existing_task:
                logger.info(
                    "Idempotency hit for key %s in org %s. Returning existing task %s.",
                    idempotency_key, active_org.id, existing_task.id
                )
                return Response(AITaskStatusSerializer(existing_task).data, status=status.HTTP_200_OK)

        content_id = serializer.validated_data.get('campaign_content_id')
        campaign_content = None
        if content_id:
            campaign_content = CampaignContent.objects.get(id=content_id, campaign=campaign)

        input_parameters = dict(serializer.validated_data.get('input_parameters', {}))
        task_type = serializer.validated_data.get('task_type', AITaskType.CONTENT_GENERATION)

        # If translating and text not explicitly provided in params, copy from CampaignContent
        if task_type == AITaskType.TRANSLATION and campaign_content:
            if not input_parameters.get('text'):
                input_parameters['text'] = campaign_content.content
            if not input_parameters.get('source_language'):
                input_parameters['source_language'] = normalize_language_code(campaign_content.language) or 'en'
            if not input_parameters.get('subject_placeholder'):
                input_parameters['subject_placeholder'] = campaign_content.subject

        # 1. Create AITask record in DB BEFORE dispatching to Celery
        task = AITask.objects.create(
            organization=active_org,
            campaign=campaign,
            campaign_content=campaign_content,
            created_by_membership=membership,
            task_type=task_type,
            status=AITaskStatus.QUEUED,
            idempotency_key=idempotency_key,
            input_parameters=input_parameters,
        )

        # 2. Dispatch to Celery worker queue
        try:
            celery_task = execute_ai_task.delay(str(task.id))
            task.celery_task_id = celery_task.id
            task.save(update_fields=['celery_task_id', 'updated_at'])
        except Exception as exc:
            logger.exception("Failed to dispatch task %s to Celery: %s", task.id, str(exc))
            task.status = AITaskStatus.FAILED
            task.error_detail = "Failed to dispatch task to asynchronous worker queue."
            task.save(update_fields=['status', 'error_detail', 'updated_at'])
            return Response(
                {
                    "detail": "Failed to enqueue task to worker queue.",
                    "task": AITaskStatusSerializer(task).data
                },
                status=status.HTTP_503_SERVICE_UNAVAILABLE
            )

        return Response(AITaskStatusSerializer(task).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['get'], url_path='status')
    def task_status(self, request, pk=None):
        """
        Fast status polling endpoint for frontend clients.
        GET /api/v1/ai-tasks/<id>/status/
        Hides internal stack traces, tokens, and raw secrets.
        """
        task = self.get_object()
        return Response(AITaskStatusSerializer(task).data)

