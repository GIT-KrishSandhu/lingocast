import logging
from django.utils import timezone
from django.db import transaction
from celery import shared_task
from apps.ai.models import AITask, AITaskStatus, AITaskType
from apps.ai.services import AIServiceClient, AITransientError, AIPermanentError
from apps.campaigns.models import CampaignContent
from apps.core.languages import normalize_language_code

logger = logging.getLogger("lingocast.apps.ai.tasks")


@shared_task(bind=True, max_retries=2, default_retry_delay=2, soft_time_limit=240, time_limit=270)
def execute_ai_task(self, task_id: str):
    """
    Asynchronous worker task to execute AI generation or translation.
    Connects Django to the stateless FastAPI microservice.
    Persists successful results transactionally into CampaignContent.
    """
    try:
        task = AITask.objects.select_related(
            'campaign', 'campaign_content', 'organization'
        ).get(id=task_id)
    except AITask.DoesNotExist:
        logger.error("AITask %s does not exist. Halting execution.", task_id)
        return

    # Idempotency guard: prevent duplicate execution if already terminal
    if task.status == AITaskStatus.COMPLETED:
        logger.info("AITask %s already COMPLETED. Bypassing duplicate execution.", task_id)
        return

    # Update status to PROCESSING
    if task.status != AITaskStatus.PROCESSING:
        task.status = AITaskStatus.PROCESSING
        task.started_at = timezone.now()
        task.save(update_fields=['status', 'started_at', 'updated_at'])

    client = AIServiceClient(timeout=120 if task.task_type == AITaskType.CONTENT_GENERATION else 45)

    try:
        if task.task_type == AITaskType.CONTENT_GENERATION:
            prompt_override = task.input_parameters.get('prompt_override', '')
            objectives_text = task.campaign.objectives or ''
            if prompt_override:
                objectives_text = f"{objectives_text}\nSpecial instructions: {prompt_override}".strip()

            payload = {
                'campaign_title': task.campaign.title,
                'campaign_description': task.campaign.description,
                'campaign_objectives': objectives_text,
                'campaign_type': task.campaign.campaign_type,
                'requested_content_type': task.input_parameters.get('requested_content_type', 'ANNOUNCEMENT'),
                'requested_language': normalize_language_code(task.input_parameters.get('requested_language', 'en')) or 'en',
                'channel_type': task.input_parameters.get('channel_type', 'EMAIL'),
                'tone': task.input_parameters.get('tone', 'informative'),
                'length_format': task.input_parameters.get('length_format', 'medium'),
                'is_regeneration': bool(task.input_parameters.get('is_regeneration', False)),
                'regeneration_instruction': task.input_parameters.get('regeneration_instruction'),
                'max_tokens': task.input_parameters.get('max_tokens', 1024),
            }
            result = client.generate_content(payload)

            with transaction.atomic():
                # Re-fetch task to check if cancelled or modified
                task.refresh_from_db()
                if task.status == AITaskStatus.COMPLETED:
                    return

                # Persist result into CampaignContent
                if task.campaign_content:
                    content = task.campaign_content
                    content.subject = result.get('subject') or content.subject
                    content.content = result.get('body', '')
                    content.content_status = 'GENERATED'
                    content.save(update_fields=['subject', 'content', 'content_status', 'updated_at'])
                else:
                    content = CampaignContent.objects.create(
                        campaign=task.campaign,
                        language=normalize_language_code(result.get('output_language', 'en')) or 'en',
                        subject=result.get('subject') or task.campaign.title,
                        content=result.get('body', ''),
                        content_status='GENERATED',
                    )
                    task.campaign_content = content

                src_lang_code = normalize_language_code(content.language) or 'en'

                # Automatically evaluate compliance & quality
                try:
                    comp_res = client.validate_compliance({
                        'text': content.content,
                        'subject': content.subject,
                        'campaign_type': task.campaign.campaign_type,
                        'language': src_lang_code,
                        'channel_type': task.input_parameters.get('channel_type', 'EMAIL')
                    })
                    content.quality_score = comp_res.get('overall_quality_score')
                    content.compliance_status = comp_res.get('compliance_status', 'NOT_EVALUATED')
                    content.quality_metadata = comp_res
                    content.save(update_fields=['quality_score', 'compliance_status', 'quality_metadata', 'updated_at'])
                except Exception as comp_err:
                    logger.warning("Auto compliance check non-critical failure: %s", str(comp_err))

                # Multilingual Fan-out: Translate to requested target languages
                target_langs = task.input_parameters.get('target_languages', [])
                created_variant_ids = []
                for raw_lang in target_langs:
                    t_lang = normalize_language_code(raw_lang)
                    if t_lang and t_lang != src_lang_code:
                        try:
                            trans_payload = {
                                'text': content.content,
                                'source_language': src_lang_code,
                                'target_language': t_lang,
                                'domain': 'public_awareness',
                            }
                            trans_res = client.translate_content(trans_payload)
                            translated_subj = content.subject
                            if content.subject and content.subject.strip():
                                try:
                                    subj_res = client.translate_content({
                                        'text': content.subject,
                                        'source_language': src_lang_code,
                                        'target_language': t_lang,
                                        'domain': 'public_awareness',
                                    })
                                    translated_subj = subj_res.get('translated_text', content.subject)
                                except Exception:
                                    translated_subj = content.subject

                            translated_variant = CampaignContent.objects.create(
                                campaign=task.campaign,
                                parent_content=content,
                                language=t_lang,
                                subject=translated_subj,
                                content=trans_res.get('translated_text', ''),
                                content_status='TRANSLATED',
                            )
                            created_variant_ids.append(str(translated_variant.id))
                        except Exception as trans_err:
                            logger.warning("Fanout translation to %s failed: %s", t_lang, str(trans_err))

                task.status = AITaskStatus.COMPLETED
                task.result_metadata = {
                    **result.get('metadata', {}),
                    'model': result.get('model'),
                    'output_language': result.get('output_language'),
                    'content_id': str(content.id),
                    'translated_variant_ids': created_variant_ids,
                }
                task.completed_at = timezone.now()
                task.save(update_fields=['status', 'result_metadata', 'campaign_content', 'completed_at', 'updated_at'])

            logger.info("Successfully completed content generation for AITask %s", task_id)

        elif task.task_type == AITaskType.TRANSLATION:
            source_text = task.input_parameters.get('text', '')
            source_lang = normalize_language_code(task.input_parameters.get('source_language', 'en')) or 'en'
            target_lang = normalize_language_code(task.input_parameters.get('target_language', 'hi')) or 'hi'

            payload = {
                'text': source_text,
                'source_language': source_lang,
                'target_language': target_lang,
                'domain': task.input_parameters.get('domain', 'public_awareness'),
            }
            result = client.translate_content(payload)

            subj_text = task.input_parameters.get('subject_placeholder', '') or task.campaign.title
            translated_subj = subj_text
            if subj_text and subj_text.strip() and source_lang != target_lang:
                try:
                    subj_res = client.translate_content({
                        'text': subj_text,
                        'source_language': source_lang,
                        'target_language': target_lang,
                        'domain': task.input_parameters.get('domain', 'public_awareness'),
                    })
                    translated_subj = subj_res.get('translated_text', subj_text)
                except Exception:
                    translated_subj = subj_text

            with transaction.atomic():
                task.refresh_from_db()
                if task.status == AITaskStatus.COMPLETED:
                    return

                parent = task.campaign_content
                if not parent and task.input_parameters.get('parent_content_id'):
                    try:
                        parent = CampaignContent.objects.get(
                            id=task.input_parameters['parent_content_id'],
                            campaign=task.campaign
                        )
                    except CampaignContent.DoesNotExist:
                        parent = None

                # Create new CampaignContent for the translated language variant
                content = CampaignContent.objects.create(
                    campaign=task.campaign,
                    parent_content=parent,
                    language=target_lang,
                    subject=translated_subj,
                    content=result.get('translated_text', ''),
                    content_status='TRANSLATED',
                )
                task.campaign_content = content
                task.status = AITaskStatus.COMPLETED
                task.result_metadata = {
                    **result.get('metadata', {}),
                    'provider': result.get('provider'),
                    'source_language': source_lang,
                    'target_language': target_lang,
                    'content_id': str(content.id),
                }
                task.completed_at = timezone.now()
                task.save(update_fields=['status', 'result_metadata', 'campaign_content', 'completed_at', 'updated_at'])

            logger.info("Successfully completed translation for AITask %s", task_id)

        elif task.task_type == AITaskType.PERSONALIZATION:
            source_text = task.input_parameters.get('text', '')
            if not source_text and task.campaign_content:
                source_text = task.campaign_content.content
            demographics = task.input_parameters.get('target_demographics', {})
            demographic_name = task.input_parameters.get('demographic_name') or demographics.get('profile') or 'Custom Segment'
            lang_code = normalize_language_code(task.input_parameters.get('language', 'en')) or 'en'

            payload = {
                'base_text': source_text,
                'subject': task.input_parameters.get('subject') or (task.campaign_content.subject if task.campaign_content else task.campaign.title),
                'campaign_type': task.campaign.campaign_type,
                'language': lang_code,
                'target_demographics': demographics,
                'tone_preference': task.input_parameters.get('tone_preference', 'accessible'),
            }
            result = client.personalize_content(payload)

            with transaction.atomic():
                task.refresh_from_db()
                if task.status == AITaskStatus.COMPLETED:
                    return

                content = CampaignContent.objects.create(
                    campaign=task.campaign,
                    parent_content=task.campaign_content,
                    language=lang_code,
                    subject=result.get('personalized_subject') or task.campaign.title,
                    content=result.get('personalized_body', ''),
                    demographic_target=demographic_name,
                    content_status='PERSONALIZED',
                )
                task.campaign_content = content
                task.status = AITaskStatus.COMPLETED
                task.result_metadata = {
                    **result.get('metadata', {}),
                    'adaptations': result.get('demographic_adaptations_made', []),
                    'content_id': str(content.id),
                }
                task.completed_at = timezone.now()
                task.save(update_fields=['status', 'result_metadata', 'campaign_content', 'completed_at', 'updated_at'])

            logger.info("Successfully completed audience personalization for AITask %s", task_id)

        elif task.task_type == AITaskType.COMPLIANCE_VALIDATION:
            content_to_check = task.campaign_content
            if not content_to_check:
                raise AIPermanentError("No campaign content associated with validation task.")

            payload = {
                'text': content_to_check.content,
                'subject': content_to_check.subject,
                'campaign_type': task.campaign.campaign_type,
                'language': normalize_language_code(content_to_check.language) or 'en',
                'channel_type': task.input_parameters.get('channel_type', 'EMAIL'),
            }
            result = client.validate_compliance(payload)

            with transaction.atomic():
                task.refresh_from_db()
                if task.status == AITaskStatus.COMPLETED:
                    return

                content_to_check.quality_score = result.get('overall_quality_score')
                content_to_check.compliance_status = result.get('compliance_status', 'NOT_EVALUATED')
                content_to_check.quality_metadata = result
                content_to_check.save(update_fields=['quality_score', 'compliance_status', 'quality_metadata', 'updated_at'])

                task.status = AITaskStatus.COMPLETED
                task.result_metadata = result
                task.completed_at = timezone.now()
                task.save(update_fields=['status', 'result_metadata', 'completed_at', 'updated_at'])

            logger.info("Successfully completed compliance validation for AITask %s", task_id)


    except AITransientError as exc:
        task.refresh_from_db()
        task.retry_count += 1
        logger.warning(
            "AITask %s encountered transient error (attempt %d/%d): %s",
            task_id, task.retry_count, task.max_retries, exc.message
        )

        effective_max_retries = min(task.max_retries or 2, 2)
        if task.retry_count < effective_max_retries:
            task.save(update_fields=['retry_count', 'updated_at'])
            # Bounded retry with exponential countdown
            raise self.retry(exc=exc, countdown=2 ** task.retry_count)
        else:
            task.status = AITaskStatus.FAILED
            task.error_detail = f"Max retries exceeded: {exc.message}"
            task.completed_at = timezone.now()
            task.save(update_fields=['status', 'error_detail', 'retry_count', 'completed_at', 'updated_at'])

    except (AIPermanentError, Exception) as exc:
        task.refresh_from_db()
        error_msg = getattr(exc, 'message', str(exc))
        logger.error("AITask %s encountered permanent error: %s", task_id, error_msg)
        task.status = AITaskStatus.FAILED
        task.error_detail = error_msg
        task.completed_at = timezone.now()
        task.save(update_fields=['status', 'error_detail', 'completed_at', 'updated_at'])
