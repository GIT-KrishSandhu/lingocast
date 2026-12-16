import React, { useState, useRef, useEffect } from 'react';
import {
  Box,
  Button,
  Card,
  Chip,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  Grid,
  MenuItem,
  TextField,
  Typography,
  Alert,
  FormControlLabel,
  Checkbox,
  Stack,
  Tabs,
  Tab,
  LinearProgress,
  Collapse,
  CircularProgress,
} from '@mui/material';
import {
  Sparkles,
  Languages,
  ShieldCheck,
  ThumbsUp,
  ThumbsDown,
  RefreshCw,
  Gauge,
  Users,
  Send,
  BellRing,
  Pencil,
} from 'lucide-react';
import { Campaign } from '@/types/campaign';
import { CommunicationTemplate, CampaignContent } from '@/types/template';
import {
  aiApi,
  SentimentAnalysisResponse,
  EligibleDemoRecipient,
  DemoDeliveryRecord,
} from '@/api/ai';
import { SUPPORTED_LANGUAGES, normalizeLanguageCode, getLanguageMeta } from '@/i18n/languages';
import { useI18n } from '@/i18n';

export { SUPPORTED_LANGUAGES };

interface CampaignContentStudioProps {
  open: boolean;
  onClose: () => void;
  campaign: Campaign | null;
  contents: CampaignContent[];
  onRefreshContents: () => Promise<void>;
  availableTemplates: CommunicationTemplate[];
  onSelectTemplate: (templateId: string) => Promise<void>;
  userRole?: string;
}

const APPROVED_DEMOGRAPHIC_PROFILES = [
  {
    value: 'rural',
    label: 'Rural Communities (rural)',
    description: 'Plain vernacular clarity, community desks, and Gram Panchayat hours',
  },
  {
    value: 'urban_youth',
    label: 'Urban Youth (urban_youth)',
    description: 'Concise mobile-first phrasing with quick digital portal links',
  },
  {
    value: 'elderly',
    label: 'Elderly / Senior Citizens (elderly)',
    description: 'Respectful framing, priority counters, and dedicated helpline support',
  },
];

export const CampaignContentStudio: React.FC<CampaignContentStudioProps> = ({
  open,
  onClose,
  campaign,
  contents,
  onRefreshContents,
  availableTemplates,
  onSelectTemplate,
  userRole,
}) => {
  const { t } = useI18n();
  const [activeTab, setActiveTab] = useState(0);
  const [selectedLanguageFilter, setSelectedLanguageFilter] = useState('ALL');

  // AI Generation Form State
  const [channelType, setChannelType] = useState('EMAIL');
  const [tone, setTone] = useState('informative');
  const [lengthFormat, setLengthFormat] = useState('medium');
  const [selectedTargetLanguages, setSelectedTargetLanguages] = useState<string[]>(['en']);
  const [promptOverride, setPromptOverride] = useState('');
  const [isRegeneration, setIsRegeneration] = useState(false);
  const [regenerationInstruction, setRegenerationInstruction] = useState('');
  const [isGenerating, setIsGenerating] = useState(false);
  const [generationProgressMsg, setGenerationProgressMsg] = useState('');
  const [generationProgressPct, setGenerationProgressPct] = useState(0);
  const [actionSuccessMsg, setActionSuccessMsg] = useState<string | null>(null);
  const [actionErrorMsg, setActionErrorMsg] = useState<string | null>(null);

  // Template Copy State
  const [selectedTemplateToCopy, setSelectedTemplateToCopy] = useState('');

  // Per-Card Inspection states
  const [expandedComplianceId, setExpandedComplianceId] = useState<string | null>(null);
  const [evaluatingContentId, setEvaluatingContentId] = useState<string | null>(null);
  const [sentimentByContentId, setSentimentByContentId] = useState<Record<string, SentimentAnalysisResponse>>({});
  const [sentimentLoadingId, setSentimentLoadingId] = useState<string | null>(null);

  // Review Dialog State
  const [reviewModalOpen, setReviewModalOpen] = useState(false);
  const [reviewTargetContent, setReviewTargetContent] = useState<CampaignContent | null>(null);
  const [reviewActionType, setReviewActionType] = useState<'submit' | 'approve' | 'reject'>('submit');
  const [reviewFeedback, setReviewFeedback] = useState('');
  const [reviewSubmitting, setReviewSubmitting] = useState(false);
  const [reviewModalError, setReviewModalError] = useState<string | null>(null);

  // Demographic Personalization Dialog State
  const [personalizeModalOpen, setPersonalizeModalOpen] = useState(false);
  const [personalizeTargetContent, setPersonalizeTargetContent] = useState<CampaignContent | null>(null);
  const [selectedDemographic, setSelectedDemographic] = useState('elderly');
  const [personalizeLoading, setPersonalizeLoading] = useState(false);

  // Single-Variant Translate Dialog State
  const [translateModalOpen, setTranslateModalOpen] = useState(false);
  const [translateTargetContent, setTranslateTargetContent] = useState<CampaignContent | null>(null);
  const [translateToLang, setTranslateToLang] = useState('ur');
  const [translateLoading, setTranslateLoading] = useState(false);

  // Edit Variant Dialog State
  const [editModalOpen, setEditModalOpen] = useState(false);
  const [editTargetContent, setEditTargetContent] = useState<CampaignContent | null>(null);
  const [editSubject, setEditSubject] = useState('');
  const [editBody, setEditBody] = useState('');
  const [editSubmitting, setEditSubmitting] = useState(false);
  const [editModalError, setEditModalError] = useState<string | null>(null);

  // Demo In-App Alert Modal State
  const [sendDemoModalOpen, setSendDemoModalOpen] = useState(false);
  const [sendDemoTargetContent, setSendDemoTargetContent] = useState<CampaignContent | null>(null);
  const [eligibleRecipients, setEligibleRecipients] = useState<EligibleDemoRecipient[]>([]);
  const [selectedRecipientIds, setSelectedRecipientIds] = useState<string[]>([]);
  const [demoDeliveries, setDemoDeliveries] = useState<DemoDeliveryRecord[]>([]);
  const [sendDemoLoading, setSendDemoLoading] = useState(false);
  const [loadingRecipients, setLoadingRecipients] = useState(false);

  const pollTimersRef = useRef<Map<string, number>>(new Map());
  const isMountedRef = useRef<boolean>(true);

  const clearAllPollTimers = () => {
    pollTimersRef.current.forEach((id) => window.clearTimeout(id));
    pollTimersRef.current.clear();
  };

  useEffect(() => {
    isMountedRef.current = true;
    return () => {
      isMountedRef.current = false;
      clearAllPollTimers();
    };
  }, []);

  useEffect(() => {
    if (!open) {
      clearAllPollTimers();
    }
  }, [open]);

  const canApprove = userRole === 'ORG_ADMIN' || userRole === 'CAMPAIGN_MANAGER';

  const extractApiError = (err: any, fallback: string): string => {
    const data = err?.response?.data;
    if (!data) return fallback;
    if (typeof data.detail === 'string') return data.detail;
    if (data.field_errors) {
      const first = Object.values(data.field_errors)[0];
      return Array.isArray(first) ? String(first[0]) : String(first);
    }
    const keys = Object.keys(data);
    if (keys.length > 0) {
      const val = data[keys[0]];
      return Array.isArray(val) ? String(val[0]) : String(val);
    }
    return fallback;
  };

  // Toggle Language Checkbox
  const handleToggleLanguage = (langCode: string) => {
    if (selectedTargetLanguages.includes(langCode)) {
      if (selectedTargetLanguages.length > 1) {
        setSelectedTargetLanguages(selectedTargetLanguages.filter((c) => c !== langCode));
      }
    } else {
      setSelectedTargetLanguages([...selectedTargetLanguages, langCode]);
    }
  };

  const handleSelectAllLanguages = () => {
    setSelectedTargetLanguages(SUPPORTED_LANGUAGES.map((l) => l.code));
  };

  // Generic Task Poller: 3s initial interval, 1.5x exponential backoff capped at 15s
  const startPollingTask = (
    taskId: string,
    maxDurationMs: number,
    initialDelayMs: number,
    onTick: (attempt: number, status: string, maxChecks: number, elapsedSec: number, maxSec: number) => void,
    onCompleted: () => Promise<void>,
    onFailed: (reason: string) => void
  ) => {
    // Prevent duplicate polling loops for the same taskId
    const existingTimer = pollTimersRef.current.get(taskId);
    if (existingTimer !== undefined) {
      window.clearTimeout(existingTimer);
      pollTimersRef.current.delete(taskId);
    }

    let attempts = 0;
    let currentDelay = Math.max(initialDelayMs, 3000);
    const startedAt = Date.now();

    // Pre-calculate exact check budget so UI can show check X / N
    let simElapsed = 0;
    let simDelay = currentDelay;
    let maxChecks = 0;
    while (simElapsed < maxDurationMs) {
      maxChecks += 1;
      simElapsed += simDelay;
      simDelay = Math.min(Math.round(simDelay * 1.5), 15000);
    }
    maxChecks = Math.max(maxChecks, 1);
    const maxSec = Math.round(maxDurationMs / 1000);

    const scheduleNext = (delayMs: number) => {
      const timerId = window.setTimeout(async () => {
        if (!isMountedRef.current) return;
        attempts += 1;
        try {
          const statusRes = await aiApi.getTaskStatus(taskId);
          if (!isMountedRef.current) return;

          if (statusRes.status === 'COMPLETED') {
            pollTimersRef.current.delete(taskId);
            await onCompleted();
          } else if (statusRes.status === 'FAILED') {
            pollTimersRef.current.delete(taskId);
            onFailed(statusRes.error_detail || 'Background task failed.');
          } else {
            const elapsedSec = Math.round((Date.now() - startedAt) / 1000);
            onTick(attempts, statusRes.status, maxChecks, elapsedSec, maxSec);
            if (Date.now() - startedAt >= maxDurationMs || attempts >= maxChecks) {
              pollTimersRef.current.delete(taskId);
              onFailed(`Task polling timed out after ${maxSec}s (${attempts}/${maxChecks} checks). Please refresh to check status.`);
            } else {
              currentDelay = Math.min(Math.round(currentDelay * 1.5), 15000);
              scheduleNext(currentDelay);
            }
          }
        } catch (err: any) {
          pollTimersRef.current.delete(taskId);
          if (isMountedRef.current) {
            onFailed(extractApiError(err, 'Failed to poll AI task status.'));
          }
        }
      }, delayMs);

      pollTimersRef.current.set(taskId, timerId);
    };

    scheduleNext(currentDelay);
  };

  // Launch AI Generation Task & Poll
  const handleGenerateAI = async () => {
    if (!campaign) return;
    setIsGenerating(true);
    setGenerationProgressPct(5);
    setActionErrorMsg(null);
    setActionSuccessMsg(null);
    setGenerationProgressMsg('Dispatching AI generation task to background pipeline...');

    try {
      const taskRes = await aiApi.createTask({
        campaign_id: campaign.id,
        task_type: 'CONTENT_GENERATION',
        input_parameters: {
          channel_type: channelType,
          tone,
          length_format: lengthFormat,
          target_languages: selectedTargetLanguages,
          prompt_override: promptOverride,
          is_regeneration: isRegeneration,
          regeneration_instruction: isRegeneration ? regenerationInstruction : undefined,
        },
      });

      setGenerationProgressMsg('AI Task queued. Waiting for Gemini & Translation worker...');

      startPollingTask(
        taskRes.id,
        180000,
        3000,
        (attempt, status, maxChecks, elapsedSec, maxSec) => {
          setGenerationProgressPct(Math.min(95, Math.max(10, Math.round((attempt / maxChecks) * 100))));
          setGenerationProgressMsg(
            `Processing... (Status: ${status} · check ${attempt}/${maxChecks} · ${elapsedSec}s / ${maxSec}s max)`
          );
        },
        async () => {
          setIsGenerating(false);
          setGenerationProgressPct(100);
          setGenerationProgressMsg('');
          setActionSuccessMsg(
            `Successfully generated campaign content with ${selectedTargetLanguages.length} language selection(s)!`
          );
          await onRefreshContents();
          setSelectedLanguageFilter('ALL');
          setActiveTab(0);
        },
        (reason) => {
          setIsGenerating(false);
          setGenerationProgressMsg('');
          setActionErrorMsg(`Generation failed: ${reason}`);
        }
      );
    } catch (err: any) {
      setIsGenerating(false);
      setGenerationProgressMsg('');
      setActionErrorMsg(extractApiError(err, 'Failed to dispatch AI generation task.'));
    }
  };

  // Trigger Single-Variant Translation Task
  const handleRunTranslateVariant = async () => {
    if (!campaign || !translateTargetContent) return;
    const srcCode = normalizeLanguageCode(translateTargetContent.language);
    if (srcCode === translateToLang) {
      setActionErrorMsg('Target language must differ from the source variant language.');
      return;
    }

    setTranslateLoading(true);
    setActionErrorMsg(null);
    setActionSuccessMsg(null);

    try {
      const taskRes = await aiApi.createTask({
        campaign_id: campaign.id,
        task_type: 'TRANSLATION',
        campaign_content_id: translateTargetContent.id,
        input_parameters: {
          text: translateTargetContent.content,
          source_language: srcCode,
          target_language: translateToLang,
          parent_content_id: translateTargetContent.id,
          subject_placeholder: translateTargetContent.subject,
        },
      });

      startPollingTask(
        taskRes.id,
        300000,
        3000,
        () => {},
        async () => {
          setTranslateLoading(false);
          setTranslateModalOpen(false);
          const targetMeta = getLanguageMeta(translateToLang);
          setActionSuccessMsg(`Translated variant created in ${targetMeta.native} (${targetMeta.name})!`);
          await onRefreshContents();
          setSelectedLanguageFilter(translateToLang);
          setActiveTab(0);
        },
        (reason) => {
          setTranslateLoading(false);
          setActionErrorMsg(`Translation failed: ${reason}`);
        }
      );
    } catch (err: any) {
      setTranslateLoading(false);
      setActionErrorMsg(extractApiError(err, 'Failed to dispatch translation task.'));
    }
  };

  // Trigger Compliance Inspection
  const handleInspectCompliance = async (content: CampaignContent) => {
    if (!campaign) return;
    setEvaluatingContentId(content.id);
    setActionErrorMsg(null);
    setActionSuccessMsg(null);
    try {
      await aiApi.evaluateContent(campaign.id, content.id, channelType);
      setExpandedComplianceId(content.id);
      await onRefreshContents();
      setActionSuccessMsg('Quality & compliance validation evaluated successfully.');
    } catch (err: any) {
      setActionErrorMsg(extractApiError(err, 'Failed to evaluate content compliance.'));
    } finally {
      setEvaluatingContentId(null);
    }
  };

  // Trigger Sentiment Analysis
  const handleAnalyzeSentiment = async (content: CampaignContent) => {
    if (!campaign) return;
    setSentimentLoadingId(content.id);
    setActionErrorMsg(null);
    try {
      const res = await aiApi.analyzeSentiment(campaign.id, content.id, tone);
      setSentimentByContentId((prev) => ({ ...prev, [content.id]: res }));
    } catch (err: any) {
      setActionErrorMsg(extractApiError(err, 'Failed to analyze sentiment and tone.'));
    } finally {
      setSentimentLoadingId(null);
    }
  };

  // Demographic Personalization
  const handleRunPersonalization = async () => {
    if (!campaign || !personalizeTargetContent) return;
    setPersonalizeLoading(true);
    setActionErrorMsg(null);
    setActionSuccessMsg(null);
    try {
      const srcCode = normalizeLanguageCode(personalizeTargetContent.language);
      const taskRes = await aiApi.createTask({
        campaign_id: campaign.id,
        task_type: 'PERSONALIZATION',
        campaign_content_id: personalizeTargetContent.id,
        input_parameters: {
          text: personalizeTargetContent.content,
          subject: personalizeTargetContent.subject,
          language: srcCode,
          target_demographics: { profile: selectedDemographic },
          demographic_name: selectedDemographic,
        },
      });

      startPollingTask(
        taskRes.id,
        300000,
        3000,
        () => {},
        async () => {
          setPersonalizeLoading(false);
          setPersonalizeModalOpen(false);
          setActionSuccessMsg(`Demographic variant created for cohort '${selectedDemographic}'!`);
          await onRefreshContents();
          setActiveTab(0);
        },
        (reason) => {
          setPersonalizeLoading(false);
          setActionErrorMsg(`Personalization failed: ${reason}`);
        }
      );
    } catch (err: any) {
      setPersonalizeLoading(false);
      setActionErrorMsg(extractApiError(err, 'Failed to dispatch personalization task.'));
    }
  };

  const handleOpenEditVariant = (cc: CampaignContent) => {
    setEditTargetContent(cc);
    setEditSubject(cc.subject || '');
    setEditBody(cc.content || '');
    setEditModalError(null);
    setEditModalOpen(true);
  };

  const handleSaveEditVariant = async () => {
    if (!campaign || !editTargetContent) return;
    if (!editBody.trim()) {
      setEditModalError('Message content cannot be empty.');
      return;
    }

    setEditSubmitting(true);
    setEditModalError(null);
    try {
      await aiApi.updateContent(campaign.id, editTargetContent.id, {
        subject: editSubject.trim() || null,
        content: editBody.trim(),
      });
      setEditModalOpen(false);
      setActionSuccessMsg('Variant content updated successfully.');
      await onRefreshContents();
    } catch (err: any) {
      setEditModalError(extractApiError(err, 'Failed to update variant content.'));
    } finally {
      setEditSubmitting(false);
    }
  };

  // Submit Content Review
  const handleSubmitContentReview = async () => {
    if (!campaign || !reviewTargetContent) return;
    if (reviewActionType === 'reject' && !reviewFeedback.trim()) {
      setReviewModalError('Please provide revision directives when requesting changes.');
      return;
    }

    setReviewSubmitting(true);
    setReviewModalError(null);
    setActionErrorMsg(null);
    setActionSuccessMsg(null);

    try {
      await aiApi.reviewContent(
        campaign.id,
        reviewTargetContent.id,
        reviewActionType,
        reviewFeedback.trim()
      );
      setReviewModalOpen(false);
      setReviewFeedback('');
      const label =
        reviewActionType === 'submit'
          ? 'PENDING REVIEW'
          : reviewActionType === 'approve'
          ? 'APPROVED'
          : 'REVISION REQUIRED';
      setActionSuccessMsg(`Content variant updated to ${label}.`);
      await onRefreshContents();
    } catch (err: any) {
      const msg = extractApiError(err, 'Failed to update review status.');
      setReviewModalError(msg);
      setActionErrorMsg(msg);
    } finally {
      setReviewSubmitting(false);
    }
  };

  // Open Demo In-App Delivery Dialog
  const handleOpenSendDemoModal = async (cc: CampaignContent) => {
    if (!campaign) return;
    setSendDemoTargetContent(cc);
    setSelectedRecipientIds([]);
    setSendDemoModalOpen(true);
    setLoadingRecipients(true);
    setActionErrorMsg(null);
    try {
      const [recRes, delivRes] = await Promise.all([
        aiApi.getEligibleDemoRecipients(campaign.id),
        aiApi.getDemoDeliveries(campaign.id),
      ]);
      setEligibleRecipients(recRes.results || []);
      setDemoDeliveries(delivRes || []);
    } catch (err: any) {
      setActionErrorMsg(extractApiError(err, 'Failed to load eligible recipients.'));
    } finally {
      setLoadingRecipients(false);
    }
  };

  const handleToggleRecipientTarget = (recipientId: string) => {
    setSelectedRecipientIds((prev) =>
      prev.includes(recipientId) ? prev.filter((id) => id !== recipientId) : [...prev, recipientId]
    );
  };

  const handleDispatchDemoAlert = async () => {
    if (!campaign || !sendDemoTargetContent || selectedRecipientIds.length === 0) return;
    setSendDemoLoading(true);
    setActionErrorMsg(null);
    setActionSuccessMsg(null);
    try {
      const res = await aiApi.sendDemoAlert(campaign.id, sendDemoTargetContent.id, {
        recipient_ids: selectedRecipientIds,
      });
      setDemoDeliveries((prev) => [...res.deliveries, ...prev]);
      setSelectedRecipientIds([]);
      setActionSuccessMsg(res.message);
      setSendDemoModalOpen(false);
    } catch (err: any) {
      setActionErrorMsg(extractApiError(err, 'Failed to deliver demo in-app alert.'));
    } finally {
      setSendDemoLoading(false);
    }
  };

  // Normalize language codes so 'English' matches 'en', 'Urdu' matches 'ur', etc.
  const filteredContents = contents.filter((c) => {
    if (selectedLanguageFilter === 'ALL') return true;
    return normalizeLanguageCode(c.language) === selectedLanguageFilter;
  });

  return (
    <>
      <Dialog open={open} onClose={onClose} maxWidth="lg" fullWidth>
        <DialogTitle sx={{ fontWeight: 700, pb: 1 }}>
          <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 1 }}>
            <Box>
              <Typography variant="h6" fontWeight={700}>
                {t('camp.contentStudio')}
              </Typography>
              <Typography variant="caption" color="text.secondary">
                Campaign: <strong>{campaign?.title}</strong> • Category: {campaign?.campaign_type}
              </Typography>
            </Box>
            <Chip
              label={`${contents.length} Variant(s) Available`}
              color="primary"
              variant="outlined"
              size="small"
            />
          </Box>
        </DialogTitle>

        <Box sx={{ borderBottom: 1, borderColor: 'divider', px: 3 }}>
          <Tabs value={activeTab} onChange={(_, val) => setActiveTab(val)}>
            <Tab label={`${t('camp.variantsTab')} (${contents.length})`} icon={<Languages size={16} />} iconPosition="start" />
            <Tab label={t('camp.aiGeneratorTab')} icon={<Sparkles size={16} />} iconPosition="start" />
            <Tab label={t('camp.templateCopyTab')} />
          </Tabs>
        </Box>

        <DialogContent dividers sx={{ p: 3 }}>
          {actionSuccessMsg && (
            <Alert severity="success" sx={{ mb: 2 }} onClose={() => setActionSuccessMsg(null)}>
              {actionSuccessMsg}
            </Alert>
          )}

          {actionErrorMsg && (
            <Alert severity="error" sx={{ mb: 2 }} onClose={() => setActionErrorMsg(null)}>
              {actionErrorMsg}
            </Alert>
          )}

          {/* TAB 0: MULTILINGUAL VARIANTS LIST */}
          {activeTab === 0 && (
            <Box>
              {/* Language Filter Pills */}
              <Box sx={{ display: 'flex', gap: 1, flexWrap: 'wrap', mb: 3 }}>
                <Chip
                  label={`${t('camp.allLanguages')} (${contents.length})`}
                  color={selectedLanguageFilter === 'ALL' ? 'primary' : 'default'}
                  onClick={() => setSelectedLanguageFilter('ALL')}
                />
                {SUPPORTED_LANGUAGES.map((lang) => {
                  const count = contents.filter((c) => normalizeLanguageCode(c.language) === lang.code).length;
                  if (count === 0) return null;
                  return (
                    <Chip
                      key={lang.code}
                      data-testid={`variant-lang-pill-${lang.code}`}
                      label={`${lang.native} (${count})`}
                      color={selectedLanguageFilter === lang.code ? 'primary' : 'default'}
                      onClick={() => setSelectedLanguageFilter(lang.code)}
                      variant={selectedLanguageFilter === lang.code ? 'filled' : 'outlined'}
                    />
                  );
                })}
              </Box>

              {filteredContents.length === 0 ? (
                <Alert severity="info" sx={{ mt: 2 }}>
                  {t('camp.noVariants')}
                </Alert>
              ) : (
                <Stack spacing={2.5}>
                  {filteredContents.map((cc) => {
                    const langMeta = getLanguageMeta(cc.language);
                    const isComplianceExpanded = expandedComplianceId === cc.id;
                    const compStatus = cc.compliance_status || 'NOT_EVALUATED';
                    const apprStatus = cc.approval_status || 'DRAFT';
                    const sentimentRes = sentimentByContentId[cc.id];

                    return (
                      <Card key={cc.id} variant="outlined" sx={{ p: 2.5, borderRadius: 2 }}>
                        {/* Header Chips */}
                        <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 1.5, flexWrap: 'wrap', gap: 1 }}>
                          <Stack direction="row" spacing={1} alignItems="center" flexWrap="wrap" useFlexGap>
                            <Chip label={`${langMeta.native} (${langMeta.name})`} color="primary" size="small" />
                            <Chip label={cc.content_status} size="small" variant="outlined" />
                            {cc.demographic_target && (
                              <Chip label={`Cohort: ${cc.demographic_target}`} size="small" color="secondary" />
                            )}
                            <Chip
                              label={`Compliance: ${compStatus}`}
                              size="small"
                              color={compStatus === 'PASSED' ? 'success' : compStatus === 'FAILED' ? 'error' : compStatus === 'FLAGGED' ? 'warning' : 'default'}
                            />
                            <Chip
                              label={`Approval: ${apprStatus}`}
                              size="small"
                              color={
                                apprStatus === 'APPROVED'
                                  ? 'success'
                                  : apprStatus === 'REVISION_REQUIRED'
                                  ? 'error'
                                  : apprStatus === 'PENDING_REVIEW'
                                  ? 'info'
                                  : 'warning'
                              }
                            />
                            {cc.quality_score !== null && cc.quality_score !== undefined && (
                              <Chip label={`Quality: ${cc.quality_score}/100`} size="small" variant="outlined" />
                            )}
                          </Stack>
                          <Typography variant="caption" color="text.secondary">
                            Last edited: {new Date(cc.updated_at).toLocaleDateString()}
                          </Typography>
                        </Box>

                        {/* Subject */}
                        {cc.subject && (
                          <Typography variant="subtitle1" fontWeight={700} sx={{ mb: 1 }} dir={langMeta.dir}>
                            {cc.subject}
                          </Typography>
                        )}

                        {/* Content Body */}
                        <Box
                          dir={langMeta.dir}
                          sx={{
                            p: 2,
                            borderRadius: 1.5,
                            backgroundColor: 'background.default',
                            border: '1px solid',
                            borderColor: 'divider',
                            fontSize: '0.9rem',
                            lineHeight: 1.6,
                            whiteSpace: 'pre-wrap',
                            mb: 2,
                          }}
                        >
                          {cc.content}
                        </Box>

                        {/* Reviewer Feedback banner if present */}
                        {cc.review_feedback && (
                          <Alert
                            severity={apprStatus === 'APPROVED' ? 'success' : 'warning'}
                            sx={{ mb: 2, py: 0.5 }}
                          >
                            <strong>Reviewer Note:</strong> {cc.review_feedback}
                          </Alert>
                        )}

                        {/* Compliance Inspection Findings */}
                        {(isComplianceExpanded || cc.quality_metadata?.rule_violations) && cc.quality_metadata && (
                          <Collapse in={true}>
                            <Box sx={{ p: 2, mb: 2, borderRadius: 1.5, backgroundColor: 'action.hover' }}>
                              <Typography variant="subtitle2" fontWeight={700} sx={{ mb: 1 }}>
                                {t('camp.complianceFindings')} (Score: {cc.quality_score ?? cc.quality_metadata.overall_quality_score ?? 'N/A'}/100):
                              </Typography>
                              {cc.quality_metadata.rule_violations?.length === 0 ? (
                                <Typography variant="body2" color="success.main">
                                  ✓ Compliant with channel bounds, civic guidelines, and safety criteria.
                                </Typography>
                              ) : (
                                <Stack spacing={0.5}>
                                  {(cc.quality_metadata.rule_violations || []).map((v: string, i: number) => (
                                    <Typography key={i} variant="caption" color="error.main">
                                      • {v}
                                    </Typography>
                                  ))}
                                </Stack>
                              )}
                              {cc.quality_metadata.channel_check && (
                                <Typography variant="caption" color="text.secondary" display="block" sx={{ mt: 1 }}>
                                  Channel check ({cc.quality_metadata.channel_check.channel}): {cc.quality_metadata.channel_check.character_count} / {cc.quality_metadata.channel_check.limit} chars
                                </Typography>
                              )}
                              {cc.quality_metadata.suggested_revisions?.length > 0 && (
                                <Box sx={{ mt: 1 }}>
                                  <Typography variant="caption" fontWeight={600} color="text.secondary">
                                    Recommendations:
                                  </Typography>
                                  <Stack spacing={0.5}>
                                    {cc.quality_metadata.suggested_revisions.map((s: string, i: number) => (
                                      <Typography key={i} variant="caption" color="text.secondary">
                                        → {s}
                                      </Typography>
                                    ))}
                                  </Stack>
                                </Box>
                              )}
                            </Box>
                          </Collapse>
                        )}

                        {/* Sentiment & Reading Ease Panel */}
                        {sentimentRes && (
                          <Collapse in={true}>
                            <Box sx={{ p: 2, mb: 2, borderRadius: 1.5, backgroundColor: 'action.hover' }}>
                              <Typography variant="subtitle2" fontWeight={700} sx={{ mb: 1 }}>
                                {t('camp.toneAnalysisTitle')}:
                              </Typography>
                              <Grid container spacing={2} sx={{ mb: 1 }}>
                                <Grid item xs={6} sm={3}>
                                  <Typography variant="caption" color="text.secondary">{t('camp.detectedTone')}</Typography>
                                  <Typography variant="body2" fontWeight={600}>{sentimentRes.detected_tone} ({sentimentRes.sentiment})</Typography>
                                </Grid>
                                <Grid item xs={6} sm={3}>
                                  <Typography variant="caption" color="text.secondary">{t('camp.readingLevel')}</Typography>
                                  <Typography variant="body2" fontWeight={600}>{sentimentRes.reading_level}</Typography>
                                </Grid>
                                <Grid item xs={6} sm={3}>
                                  <Typography variant="caption" color="text.secondary">{t('camp.urgencyRating')}</Typography>
                                  <Typography variant="body2" fontWeight={600}>{sentimentRes.urgency_level}</Typography>
                                </Grid>
                                <Grid item xs={6} sm={3}>
                                  <Typography variant="caption" color="text.secondary">{t('camp.easeScore')}</Typography>
                                  <Typography variant="body2" fontWeight={600}>{sentimentRes.reading_ease_score}/100</Typography>
                                </Grid>
                              </Grid>
                              {sentimentRes.metadata?.reading_ease_limitation && (
                                <Typography variant="caption" color="info.main" display="block" sx={{ mb: 1 }}>
                                  Methodology ({sentimentRes.metadata.reading_ease_method}): {sentimentRes.metadata.reading_ease_limitation}
                                </Typography>
                              )}
                              <Typography variant="caption" fontWeight={600} color="text.secondary">
                                {t('camp.toneSuggestions')}:
                              </Typography>
                              <Stack spacing={0.5} sx={{ mt: 0.5 }}>
                                {sentimentRes.tone_improvement_suggestions.map((s, i) => (
                                  <Typography key={i} variant="caption" color="text.secondary">
                                    • {s}
                                  </Typography>
                                ))}
                              </Stack>
                            </Box>
                          </Collapse>
                        )}

                        {/* Action Buttons for Variant */}
                        <Stack direction="row" spacing={1} flexWrap="wrap" gap={1}>
                          <Button
                            size="small"
                            variant="outlined"
                            startIcon={<Pencil size={14} />}
                            onClick={() => handleOpenEditVariant(cc)}
                          >
                            {t('common.edit')}
                          </Button>

                          <Button
                            size="small"
                            variant="outlined"
                            startIcon={evaluatingContentId === cc.id ? <CircularProgress size={14} /> : <ShieldCheck size={14} />}
                            disabled={evaluatingContentId === cc.id}
                            onClick={() => handleInspectCompliance(cc)}
                          >
                            {t('camp.inspectQuality')}
                          </Button>

                          <Button
                            size="small"
                            variant="outlined"
                            startIcon={sentimentLoadingId === cc.id ? <CircularProgress size={14} /> : <Gauge size={14} />}
                            onClick={() => handleAnalyzeSentiment(cc)}
                            disabled={sentimentLoadingId === cc.id}
                          >
                            {t('camp.toneAndEase')}
                          </Button>

                          <Button
                            size="small"
                            variant="outlined"
                            color="secondary"
                            startIcon={<Users size={14} />}
                            onClick={() => {
                              setPersonalizeTargetContent(cc);
                              setPersonalizeModalOpen(true);
                            }}
                          >
                            {t('camp.demographicAdapt')}
                          </Button>

                          <Button
                            size="small"
                            variant="outlined"
                            color="info"
                            startIcon={<Languages size={14} />}
                            onClick={() => {
                              setTranslateTargetContent(cc);
                              setTranslateToLang(langMeta.code === 'ur' ? 'hi' : 'ur');
                              setTranslateModalOpen(true);
                            }}
                          >
                            {t('camp.translateVariant')}
                          </Button>

                          {/* Human Review Actions */}
                          {(apprStatus === 'DRAFT' || apprStatus === 'REVISION_REQUIRED') && (
                            <Button
                              size="small"
                              variant="contained"
                              color="primary"
                              startIcon={<Send size={14} />}
                              onClick={() => {
                                setReviewTargetContent(cc);
                                setReviewActionType('submit');
                                setReviewModalError(null);
                                setReviewModalOpen(true);
                              }}
                            >
                              {t('camp.submitReview')}
                            </Button>
                          )}

                          {canApprove && apprStatus !== 'APPROVED' && (
                            <>
                              <Button
                                size="small"
                                variant="contained"
                                color="success"
                                startIcon={<ThumbsUp size={14} />}
                                onClick={() => {
                                  setReviewTargetContent(cc);
                                  setReviewActionType('approve');
                                  setReviewModalError(null);
                                  setReviewModalOpen(true);
                                }}
                              >
                                {t('camp.approve')}
                              </Button>
                              <Button
                                size="small"
                                variant="outlined"
                                color="error"
                                startIcon={<ThumbsDown size={14} />}
                                onClick={() => {
                                  setReviewTargetContent(cc);
                                  setReviewActionType('reject');
                                  setReviewModalError(null);
                                  setReviewModalOpen(true);
                                }}
                              >
                                {t('camp.requestRevision')}
                              </Button>
                            </>
                          )}

                          {apprStatus === 'APPROVED' && (
                            <Button
                              size="small"
                              variant="contained"
                              color="secondary"
                              startIcon={<BellRing size={14} />}
                              onClick={() => handleOpenSendDemoModal(cc)}
                            >
                              {t('camp.sendDemoAlert')}
                            </Button>
                          )}
                        </Stack>
                      </Card>
                    );
                  })}
                </Stack>
              )}
            </Box>
          )}

          {/* TAB 1: AI GENERATION & FAN-OUT FORM */}
          {activeTab === 1 && (
            <Box>
              <Alert severity="info" sx={{ mb: 3 }}>
                Generate official campaign messaging using Google Gemini (`gemini-3.8-flash`) and fan-out translations across the 13 supported languages.
              </Alert>

              {isGenerating && (
                <Box sx={{ mb: 3 }}>
                  <Typography variant="body2" fontWeight={600} sx={{ mb: 1 }}>
                    {generationProgressMsg}
                  </Typography>
                  <LinearProgress
                    variant={generationProgressPct > 0 ? 'determinate' : 'indeterminate'}
                    value={generationProgressPct}
                  />
                </Box>
              )}

              <Grid container spacing={2}>
                <Grid item xs={12} sm={4}>
                  <TextField
                    select
                    fullWidth
                    size="small"
                    label="Delivery Channel Format"
                    value={channelType}
                    onChange={(e) => setChannelType(e.target.value)}
                  >
                    <MenuItem value="EMAIL">Email (Comprehensive with Subject)</MenuItem>
                    <MenuItem value="SMS">SMS (Concise &lt;160 chars)</MenuItem>
                    <MenuItem value="WHATSAPP">WhatsApp (Formatted for Mobile)</MenuItem>
                    <MenuItem value="PUSH">Push Alert (Short &lt;100 chars)</MenuItem>
                    <MenuItem value="WEB">Web Bulletin</MenuItem>
                  </TextField>
                </Grid>

                <Grid item xs={12} sm={4}>
                  <TextField
                    select
                    fullWidth
                    size="small"
                    label="Desired Communication Tone"
                    value={tone}
                    onChange={(e) => setTone(e.target.value)}
                  >
                    <MenuItem value="informative">Informative & Neutral</MenuItem>
                    <MenuItem value="urgent">Urgent & Time-Critical</MenuItem>
                    <MenuItem value="empathetic">Empathetic & Supportive</MenuItem>
                    <MenuItem value="formal">Formal & Authoritative</MenuItem>
                    <MenuItem value="accessible">Plain Language & Accessible</MenuItem>
                  </TextField>
                </Grid>

                <Grid item xs={12} sm={4}>
                  <TextField
                    select
                    fullWidth
                    size="small"
                    label="Length Guideline"
                    value={lengthFormat}
                    onChange={(e) => setLengthFormat(e.target.value)}
                  >
                    <MenuItem value="short">Short (Quick mobile update)</MenuItem>
                    <MenuItem value="medium">Medium (Standard 2-3 paras)</MenuItem>
                    <MenuItem value="long">Long (Detailed circular)</MenuItem>
                  </TextField>
                </Grid>

                <Grid item xs={12}>
                  <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 1 }}>
                    <Typography variant="subtitle2" fontWeight={700}>
                      Target Output Languages ({selectedTargetLanguages.length}/{SUPPORTED_LANGUAGES.length}):
                    </Typography>
                    <Button size="small" onClick={handleSelectAllLanguages}>
                      {t('camp.selectAllLanguages')}
                    </Button>
                  </Box>
                  <Grid container spacing={1}>
                    {SUPPORTED_LANGUAGES.map((l) => {
                      const isSelected = selectedTargetLanguages.includes(l.code);
                      return (
                        <Grid item xs={6} sm={4} md={3} key={l.code}>
                          <Card
                            variant="outlined"
                            sx={{
                              p: 0.5,
                              cursor: 'pointer',
                              backgroundColor: isSelected ? 'action.selected' : 'background.paper',
                              borderColor: isSelected ? 'primary.main' : 'divider',
                            }}
                            onClick={() => handleToggleLanguage(l.code)}
                          >
                            <FormControlLabel
                              control={<Checkbox checked={isSelected} size="small" />}
                              label={`${l.native} (${l.name})`}
                              sx={{ m: 0, '& .MuiTypography-root': { fontSize: '0.8rem' } }}
                            />
                          </Card>
                        </Grid>
                      );
                    })}
                  </Grid>
                </Grid>

                <Grid item xs={12}>
                  <TextField
                    fullWidth
                    multiline
                    rows={2}
                    size="small"
                    label="Special Instructions or Key Details (Optional)"
                    placeholder="e.g. Include emergency contact 1075, emphasize immunization booth timings from 8 AM to 5 PM..."
                    value={promptOverride}
                    onChange={(e) => setPromptOverride(e.target.value)}
                  />
                </Grid>

                <Grid item xs={12}>
                  <FormControlLabel
                    control={
                      <Checkbox
                        checked={isRegeneration}
                        onChange={(e) => setIsRegeneration(e.target.checked)}
                      />
                    }
                    label="Regeneration Mode (Revise and re-generate existing draft)"
                  />
                  {isRegeneration && (
                    <TextField
                      fullWidth
                      size="small"
                      placeholder="Explain what to improve (e.g. make tone more urgent, simplify sentence structure)..."
                      value={regenerationInstruction}
                      onChange={(e) => setRegenerationInstruction(e.target.value)}
                      sx={{ mt: 1 }}
                    />
                  )}
                </Grid>

                <Grid item xs={12}>
                  <Button
                    variant="contained"
                    color="primary"
                    startIcon={isGenerating ? <RefreshCw size={18} /> : <Sparkles size={18} />}
                    disabled={isGenerating || selectedTargetLanguages.length === 0}
                    onClick={handleGenerateAI}
                    sx={{ py: 1.2, px: 3 }}
                  >
                    {isGenerating ? 'Generating Variants...' : t('camp.generateAndTranslate')}
                  </Button>
                </Grid>
              </Grid>
            </Box>
          )}

          {/* TAB 2: TEMPLATE LIBRARY COPY */}
          {activeTab === 2 && (
            <Box>
              <Alert severity="info" sx={{ mb: 3 }}>
                Copying a reusable template creates an independent snapshot for this campaign.
              </Alert>

              <Grid container spacing={2} alignItems="center">
                <Grid item xs={12} sm={8}>
                  <TextField
                    select
                    fullWidth
                    size="small"
                    label="Available Reusable Templates"
                    value={selectedTemplateToCopy}
                    onChange={(e) => setSelectedTemplateToCopy(e.target.value)}
                  >
                    <MenuItem value="">-- Choose a template to snapshot --</MenuItem>
                    {availableTemplates.map((tpl) => {
                      const meta = getLanguageMeta(tpl.language);
                      return (
                        <MenuItem key={tpl.id} value={tpl.id}>
                          {tpl.name} ({meta.native} / {meta.name} • {tpl.category})
                        </MenuItem>
                      );
                    })}
                  </TextField>
                </Grid>
                <Grid item xs={12} sm={4}>
                  <Button
                    fullWidth
                    variant="contained"
                    color="primary"
                    disabled={!selectedTemplateToCopy}
                    onClick={async () => {
                      await onSelectTemplate(selectedTemplateToCopy);
                      setSelectedTemplateToCopy('');
                      setActiveTab(0);
                    }}
                  >
                    Copy to Campaign
                  </Button>
                </Grid>
              </Grid>
            </Box>
          )}
        </DialogContent>

        <DialogActions sx={{ px: 3, py: 2 }}>
          <Button onClick={onClose}>{t('camp.closeStudio')}</Button>
        </DialogActions>
      </Dialog>

      {/* HUMAN REVIEW MODAL */}
      <Dialog open={reviewModalOpen} onClose={() => !reviewSubmitting && setReviewModalOpen(false)} maxWidth="sm" fullWidth>
        <DialogTitle sx={{ fontWeight: 700 }}>
          {reviewActionType === 'submit'
            ? 'Submit Content for Review'
            : reviewActionType === 'approve'
            ? 'Approve Content Variant'
            : 'Request Revisions'}
        </DialogTitle>
        <DialogContent dividers>
          {reviewModalError && (
            <Alert severity="error" sx={{ mb: 2 }}>
              {reviewModalError}
            </Alert>
          )}
          <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
            Variant: <strong>{reviewTargetContent?.subject || reviewTargetContent?.language}</strong> (
            {getLanguageMeta(reviewTargetContent?.language).name})
          </Typography>
          <TextField
            fullWidth
            multiline
            rows={3}
            required={reviewActionType === 'reject'}
            label={reviewActionType === 'reject' ? 'Revision Directives (Required)' : 'Review Notes (Optional)'}
            placeholder="Enter editorial feedback or approval notes..."
            value={reviewFeedback}
            onChange={(e) => setReviewFeedback(e.target.value)}
          />
        </DialogContent>
        <DialogActions sx={{ px: 3, py: 2 }}>
          <Button onClick={() => setReviewModalOpen(false)} disabled={reviewSubmitting}>
            {t('common.cancel')}
          </Button>
          <Button
            variant="contained"
            color={reviewActionType === 'approve' ? 'success' : reviewActionType === 'reject' ? 'error' : 'primary'}
            disabled={reviewSubmitting || (reviewActionType === 'reject' && !reviewFeedback.trim())}
            onClick={handleSubmitContentReview}
          >
            {reviewSubmitting ? 'Saving...' : `Confirm ${reviewActionType.toUpperCase()}`}
          </Button>
        </DialogActions>
      </Dialog>

      {/* DEMOGRAPHIC PERSONALIZATION MODAL */}
      <Dialog open={personalizeModalOpen} onClose={() => !personalizeLoading && setPersonalizeModalOpen(false)} maxWidth="sm" fullWidth>
        <DialogTitle sx={{ fontWeight: 700 }}>Audience Demographic Adaptation</DialogTitle>
        <DialogContent dividers>
          <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
            Adapt this message for an approved target demographic profile:
          </Typography>
          <TextField
            select
            fullWidth
            size="small"
            label="Target Demographic Profile"
            value={selectedDemographic}
            onChange={(e) => setSelectedDemographic(e.target.value)}
          >
            {APPROVED_DEMOGRAPHIC_PROFILES.map((p) => (
              <MenuItem key={p.value} value={p.value}>
                {p.label} — {p.description}
              </MenuItem>
            ))}
          </TextField>
          {personalizeLoading && (
            <Box sx={{ mt: 2 }}>
              <Typography variant="caption">Adapting content...</Typography>
              <LinearProgress />
            </Box>
          )}
        </DialogContent>
        <DialogActions sx={{ px: 3, py: 2 }}>
          <Button onClick={() => setPersonalizeModalOpen(false)} disabled={personalizeLoading}>
            {t('common.cancel')}
          </Button>
          <Button
            variant="contained"
            color="secondary"
            disabled={personalizeLoading}
            onClick={handleRunPersonalization}
          >
            Generate Adapted Variant
          </Button>
        </DialogActions>
      </Dialog>

      {/* TRANSLATE VARIANT MODAL */}
      <Dialog open={translateModalOpen} onClose={() => !translateLoading && setTranslateModalOpen(false)} maxWidth="xs" fullWidth>
        <DialogTitle sx={{ fontWeight: 700 }}>Translate Content Variant</DialogTitle>
        <DialogContent dividers>
          <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
            Translate from <strong>{getLanguageMeta(translateTargetContent?.language).name}</strong> to another supported language using Google Cloud Translation (NMT):
          </Typography>
          <TextField
            select
            fullWidth
            size="small"
            label="Target Language"
            value={translateToLang}
            onChange={(e) => setTranslateToLang(e.target.value)}
          >
            {SUPPORTED_LANGUAGES.filter(
              (l) => l.code !== normalizeLanguageCode(translateTargetContent?.language)
            ).map((l) => (
              <MenuItem key={l.code} value={l.code}>
                {l.native} ({l.name})
              </MenuItem>
            ))}
          </TextField>
          {translateLoading && (
            <Box sx={{ mt: 2 }}>
              <Typography variant="caption">Translating variant...</Typography>
              <LinearProgress />
            </Box>
          )}
        </DialogContent>
        <DialogActions sx={{ px: 3, py: 2 }}>
          <Button onClick={() => setTranslateModalOpen(false)} disabled={translateLoading}>
            {t('common.cancel')}
          </Button>
          <Button
            variant="contained"
            color="primary"
            disabled={translateLoading}
            onClick={handleRunTranslateVariant}
          >
            Translate
          </Button>
        </DialogActions>
      </Dialog>

      {/* SEND DEMO IN-APP ALERT MODAL (JOURNEY D) */}
      <Dialog open={sendDemoModalOpen} onClose={() => !sendDemoLoading && setSendDemoModalOpen(false)} maxWidth="sm" fullWidth>
        <DialogTitle sx={{ fontWeight: 700 }}>Send Demo In-App Alert to Recipient</DialogTitle>
        <DialogContent dividers>
          <Alert severity="info" sx={{ mb: 2 }}>
            Local/demo in-app delivery only (external SMS/Email/WhatsApp channels belong to Milestone 3). When an approved translation matching the recipient&apos;s preferred language exists, that variant will be delivered automatically.
          </Alert>

          {loadingRecipients ? (
            <Box sx={{ py: 3, textAlign: 'center' }}>
              <CircularProgress size={24} />
            </Box>
          ) : eligibleRecipients.length === 0 ? (
            <Alert severity="warning">
              No linked Recipient accounts found in this organization&apos;s Audience Records.
            </Alert>
          ) : (
            <Stack spacing={1} sx={{ mb: 2 }}>
              <Typography variant="subtitle2" fontWeight={700}>
                Select Eligible Organization Recipients:
              </Typography>
              {eligibleRecipients.map((r) => {
                const isChecked = selectedRecipientIds.includes(r.recipient_id);
                return (
                  <Card
                    key={r.recipient_id}
                    variant="outlined"
                    sx={{ p: 1.5, cursor: 'pointer', borderColor: isChecked ? 'primary.main' : 'divider' }}
                    onClick={() => handleToggleRecipientTarget(r.recipient_id)}
                  >
                    <FormControlLabel
                      control={<Checkbox checked={isChecked} size="small" />}
                      label={
                        <Box>
                          <Typography variant="body2" fontWeight={600}>
                            {r.full_name} ({r.email})
                          </Typography>
                          <Typography variant="caption" color="text.secondary">
                            Preferred Language: {r.preferred_language_name} ({r.preferred_language})
                            {r.city ? ` • ${r.city}` : ''}
                          </Typography>
                        </Box>
                      }
                      sx={{ m: 0 }}
                    />
                  </Card>
                );
              })}
            </Stack>
          )}

          {demoDeliveries.length > 0 && (
            <Box sx={{ mt: 2 }}>
              <Typography variant="caption" fontWeight={700} color="text.secondary" display="block" sx={{ mb: 1 }}>
                Recent Demo Deliveries for This Campaign:
              </Typography>
              <Stack spacing={0.75}>
                {demoDeliveries.slice(0, 5).map((d) => (
                  <Box key={d.id} sx={{ p: 1, borderRadius: 1, bgcolor: 'action.hover', fontSize: '0.78rem' }}>
                    <strong>{d.recipient_name || d.recipient_email}</strong> — {d.status} in{' '}
                    <strong>{getLanguageMeta(d.delivered_language).native} ({d.delivered_language})</strong>
                  </Box>
                ))}
              </Stack>
            </Box>
          )}
        </DialogContent>
        <DialogActions sx={{ px: 3, py: 2 }}>
          <Button onClick={() => setSendDemoModalOpen(false)} disabled={sendDemoLoading}>
            {t('common.cancel')}
          </Button>
          <Button
            variant="contained"
            color="primary"
            disabled={sendDemoLoading || selectedRecipientIds.length === 0}
            onClick={handleDispatchDemoAlert}
            startIcon={<BellRing size={16} />}
          >
            {sendDemoLoading ? 'Delivering...' : 'Deliver Demo Alert'}
          </Button>
        </DialogActions>
      </Dialog>

      {/* Edit Variant Content Modal */}
      <Dialog
        open={editModalOpen}
        onClose={() => !editSubmitting && setEditModalOpen(false)}
        maxWidth="sm"
        fullWidth
      >
        <DialogTitle sx={{ fontWeight: 700 }}>
          Edit Variant — {editTargetContent ? `${getLanguageMeta(editTargetContent.language).native} (${getLanguageMeta(editTargetContent.language).name})` : ''}
        </DialogTitle>
        <DialogContent dividers>
          {editModalError && (
            <Alert severity="error" sx={{ mb: 2 }}>
              {editModalError}
            </Alert>
          )}
          <Stack spacing={2} sx={{ mt: 0.5 }}>
            <TextField
              fullWidth
              size="small"
              label="Subject / Headline"
              value={editSubject}
              onChange={(e) => setEditSubject(e.target.value)}
              inputProps={{ dir: getLanguageMeta(editTargetContent?.language).dir }}
            />
            <TextField
              fullWidth
              required
              multiline
              minRows={5}
              maxRows={12}
              label="Message Body"
              value={editBody}
              onChange={(e) => setEditBody(e.target.value)}
              inputProps={{ dir: getLanguageMeta(editTargetContent?.language).dir }}
            />
          </Stack>
        </DialogContent>
        <DialogActions sx={{ px: 3, py: 2 }}>
          <Button onClick={() => setEditModalOpen(false)} disabled={editSubmitting}>
            {t('common.cancel')}
          </Button>
          <Button
            variant="contained"
            color="primary"
            disabled={editSubmitting}
            onClick={handleSaveEditVariant}
          >
            {editSubmitting ? t('common.savingChanges') : t('common.saveChanges')}
          </Button>
        </DialogActions>
      </Dialog>
    </>
  );
};
