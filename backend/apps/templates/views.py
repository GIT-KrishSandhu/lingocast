from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.filters import SearchFilter, OrderingFilter
from django_filters.rest_framework import DjangoFilterBackend
from django.utils import timezone
from apps.core.permissions import IsStaffActor, IsCommunicationSpecialist
from apps.templates.models import CommunicationTemplate
from apps.templates.serializers import (
    CommunicationTemplateSerializer,
    TemplatePreviewRequestSerializer,
    TemplatePreviewResponseSerializer,
)
from apps.templates.placeholders import (
    ALLOWED_PLACEHOLDERS,
    extract_placeholders,
    validate_template_placeholders,
    safe_render_template,
)


class CommunicationTemplateViewSet(viewsets.ModelViewSet):
    serializer_class = CommunicationTemplateSerializer
    permission_classes = [IsStaffActor, IsCommunicationSpecialist]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ['category', 'language', 'is_active']
    search_fields = ['name', 'description', 'subject', 'body_template']
    ordering_fields = ['name', 'created_at', 'category']
    ordering = ['-created_at']

    def get_queryset(self):
        active_org = getattr(self.request, 'active_organization', None)
        if not active_org:
            return CommunicationTemplate.objects.none()
        return CommunicationTemplate.objects.filter(organization=active_org).select_related('created_by')

    @action(detail=True, methods=['post'], url_path='preview')
    def preview_instance(self, request, pk=None):
        template = self.get_object()
        sample_context = self._get_default_context(request)
        user_overrides = request.data.get('sample_context', {})
        sample_context.update(user_overrides)

        rendered_subject = safe_render_template(template.subject, sample_context)
        rendered_body = safe_render_template(template.body_template, sample_context)

        return Response({
            'rendered_subject': rendered_subject,
            'rendered_body': rendered_body,
            'placeholders_used': template.placeholders,
            'context': sample_context,
        })

    @action(detail=False, methods=['post'], url_path='render-preview')
    def render_preview_raw(self, request):
        serializer = TemplatePreviewRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        subject = serializer.validated_data.get('subject', '')
        body_template = serializer.validated_data['body_template']
        user_context = serializer.validated_data.get('sample_context', {})

        combined_text = f"{subject} {body_template}"
        invalid = validate_template_placeholders(combined_text)
        if invalid:
            return Response(
                {
                    'detail': f"Unsupported or malformed placeholders: {', '.join(invalid)}",
                    'invalid_placeholders': invalid,
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        context = self._get_default_context(request)
        context.update(user_context)

        rendered_subject = safe_render_template(subject, context)
        rendered_body = safe_render_template(body_template, context)
        placeholders_used = extract_placeholders(combined_text)

        return Response({
            'rendered_subject': rendered_subject,
            'rendered_body': rendered_body,
            'placeholders_used': placeholders_used,
            'context': context,
        })

    @action(detail=False, methods=['get'], url_path='catalog')
    def placeholder_catalog(self, request):
        catalog = [
            {'placeholder': f"{{{{ {k} }}}}", 'token': k, 'description': v}
            for k, v in ALLOWED_PLACEHOLDERS.items()
        ]
        return Response({'catalog': catalog})

    def _get_default_context(self, request) -> dict:
        active_org = getattr(request, 'active_organization', None)
        org_name = active_org.name if active_org else 'State Health Department'

        return {
            'recipient_name': 'Aarav Sharma',
            'organization_name': org_name,
            'campaign_title': 'Annual Public Health Awareness Initiative',
            'preferred_language': 'Hindi',
            'state': 'Maharashtra',
            'city': 'Mumbai',
            'date': timezone.now().strftime('%d %B %Y'),
            'contact_info': 'support@lingocast.gov.in / 1800-111-222',
        }

