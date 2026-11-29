from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.filters import SearchFilter, OrderingFilter
from django_filters.rest_framework import DjangoFilterBackend
from django.utils import timezone
from apps.core.permissions import IsStaffActor, IsCommunicationSpecialist
from apps.core.languages import normalize_language_code, get_language_display_name, SUPPORTED_LANGUAGES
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
        qs = CommunicationTemplate.objects.filter(organization=active_org).select_related('created_by')
        lang_param = self.request.query_params.get('language')
        if lang_param:
            code = normalize_language_code(lang_param)
            if code:
                name = get_language_display_name(code)
                qs = qs.filter(language__iexact=code) | qs.filter(language__iexact=name)
            else:
                qs = qs.filter(language__iexact=lang_param)
        return qs

    def filter_queryset(self, queryset):
        # Allow custom normalized language filter without exact filterset rejection
        original_backends = [b for b in self.filter_backends if b != DjangoFilterBackend]
        for backend in list(original_backends):
            queryset = backend().filter_queryset(self.request, queryset, self)
        category = self.request.query_params.get('category')
        if category:
            queryset = queryset.filter(category=category)
        is_active = self.request.query_params.get('is_active')
        if is_active is not None:
            queryset = queryset.filter(is_active=(is_active.lower() == 'true'))
        return queryset

    def _maybe_translate_preview(self, rendered_subject, rendered_body, source_lang_code, target_lang_code):
        """Translate rendered template preview into requested target language via AI service."""
        from apps.ai.services import AIServiceClient
        client = AIServiceClient()
        translated_subject = rendered_subject
        if rendered_subject.strip():
            subj_res = client.translate_content({
                'text': rendered_subject,
                'source_language': source_lang_code,
                'target_language': target_lang_code,
                'domain': 'public_awareness',
            })
            translated_subject = subj_res.get('translated_text', rendered_subject)

        body_res = client.translate_content({
            'text': rendered_body,
            'source_language': source_lang_code,
            'target_language': target_lang_code,
            'domain': 'public_awareness',
        })
        translated_body = body_res.get('translated_text', rendered_body)
        return translated_subject, translated_body

    @action(detail=True, methods=['post'], url_path='preview')
    def preview_instance(self, request, pk=None):
        template = self.get_object()
        src_code = normalize_language_code(template.language) or 'en'
        requested_target = request.data.get('translate_to_language')
        tgt_code = normalize_language_code(requested_target) if requested_target else src_code

        if requested_target and not tgt_code:
            return Response(
                {'detail': f"Target preview language '{requested_target}' is not supported."},
                status=status.HTTP_400_BAD_REQUEST
            )

        sample_context = self._get_default_context(request, language_code=tgt_code)
        user_overrides = request.data.get('sample_context', {})
        sample_context.update(user_overrides)

        rendered_subject = safe_render_template(template.subject, sample_context)
        rendered_body = safe_render_template(template.body_template, sample_context)
        is_translated = False

        if tgt_code != src_code:
            try:
                rendered_subject, rendered_body = self._maybe_translate_preview(
                    rendered_subject, rendered_body, src_code, tgt_code
                )
                is_translated = True
            except Exception as exc:
                return Response(
                    {'detail': f"Failed to translate preview to {get_language_display_name(tgt_code)}: {str(exc)}"},
                    status=status.HTTP_502_BAD_GATEWAY
                )

        return Response({
            'rendered_subject': rendered_subject,
            'rendered_body': rendered_body,
            'placeholders_used': template.placeholders,
            'context': sample_context,
            'template_language': src_code,
            'template_language_name': get_language_display_name(src_code),
            'preview_language': tgt_code,
            'preview_language_name': get_language_display_name(tgt_code),
            'is_translated_preview': is_translated,
        })

    @action(detail=False, methods=['post'], url_path='render-preview')
    def render_preview_raw(self, request):
        serializer = TemplatePreviewRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        subject = serializer.validated_data.get('subject', '')
        body_template = serializer.validated_data['body_template']
        user_context = serializer.validated_data.get('sample_context', {})
        src_lang = request.data.get('language', 'en')
        src_code = normalize_language_code(src_lang) or 'en'
        requested_target = request.data.get('translate_to_language')
        tgt_code = normalize_language_code(requested_target) if requested_target else src_code

        if requested_target and not tgt_code:
            return Response(
                {'detail': f"Target preview language '{requested_target}' is not supported."},
                status=status.HTTP_400_BAD_REQUEST
            )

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

        context = self._get_default_context(request, language_code=tgt_code)
        context.update(user_context)

        rendered_subject = safe_render_template(subject, context)
        rendered_body = safe_render_template(body_template, context)
        placeholders_used = extract_placeholders(combined_text)
        is_translated = False

        if tgt_code != src_code:
            try:
                rendered_subject, rendered_body = self._maybe_translate_preview(
                    rendered_subject, rendered_body, src_code, tgt_code
                )
                is_translated = True
            except Exception as exc:
                return Response(
                    {'detail': f"Failed to translate preview to {get_language_display_name(tgt_code)}: {str(exc)}"},
                    status=status.HTTP_502_BAD_GATEWAY
                )

        return Response({
            'rendered_subject': rendered_subject,
            'rendered_body': rendered_body,
            'placeholders_used': placeholders_used,
            'context': context,
            'template_language': src_code,
            'template_language_name': get_language_display_name(src_code),
            'preview_language': tgt_code,
            'preview_language_name': get_language_display_name(tgt_code),
            'is_translated_preview': is_translated,
        })

    @action(detail=False, methods=['get'], url_path='catalog')
    def placeholder_catalog(self, request):
        catalog = [
            {'placeholder': f"{{{{ {k} }}}}", 'token': k, 'description': v}
            for k, v in ALLOWED_PLACEHOLDERS.items()
        ]
        return Response({'catalog': catalog, 'languages': SUPPORTED_LANGUAGES})

    def _get_default_context(self, request, language_code: str = 'en') -> dict:
        active_org = getattr(request, 'active_organization', None)
        org_name = active_org.name if active_org else 'State Health Department'

        return {
            'recipient_name': 'Aarav Sharma',
            'organization_name': org_name,
            'campaign_title': 'Annual Public Health Awareness Initiative',
            'preferred_language': get_language_display_name(language_code),
            'state': 'Maharashtra',
            'city': 'Mumbai',
            'date': timezone.now().strftime('%d %B %Y'),
            'contact_info': 'support@lingocast.gov.in / 1800-111-222',
        }

