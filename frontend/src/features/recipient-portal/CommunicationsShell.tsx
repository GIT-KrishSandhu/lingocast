import React, { useEffect, useState, useCallback } from 'react';
import {
  Box,
  Typography,
  Card,
  Chip,
  Stack,
  Button,
  Alert,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  FormControl,
  InputLabel,
  Select,
  MenuItem,
  TextField,
  Divider,
  CircularProgress,
} from '@mui/material';
import { PageHeader } from '@/components/PageHeader';
import { EmptyState } from '@/components/EmptyState';
import { LoadingState } from '@/components/LoadingState';
import { Mail, CheckCircle, MessageSquare, ThumbsUp } from 'lucide-react';
import {
  portalApi,
  RecipientCommunicationItem,
  RecipientFeedbackItem,
  FeedbackCategory,
} from '@/api/portal';
import { useAppSelector } from '@/app/hooks';
import { RecipientUser } from '@/types/auth';
import { useI18n } from '@/i18n';
import { getLanguageMeta } from '@/i18n/languages';
import { tokens } from '@/theme/tokens';

const CAMPAIGN_TYPE_LABELS: Record<string, string> = {
  AWARENESS: 'Awareness',
  EMERGENCY: 'Emergency',
  EDUCATIONAL: 'Educational',
  ORGANIZATIONAL: 'Organizational',
};

const MAX_COMMENT_LENGTH = 2000;

const RTL_SAFE_BUTTON_ICON_SX = {
  '& .MuiButton-startIcon': {
    marginInlineEnd: 1,
    marginInlineStart: -0.5,
    marginRight: 0,
    marginLeft: 0,
  },
} as const;

export const CommunicationsShell: React.FC = () => {
  const { user } = useAppSelector((state) => state.auth);
  const recipient = user as RecipientUser;
  const { t, languageMeta } = useI18n();

  const [items, setItems] = useState<RecipientCommunicationItem[]>([]);
  const [feedbackItems, setFeedbackItems] = useState<RecipientFeedbackItem[]>([]);
  const [acknowledgedIds, setAcknowledgedIds] = useState<Record<string, boolean>>({});
  const [acknowledgingId, setAcknowledgingId] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [actionSuccessMsg, setActionSuccessMsg] = useState<string | null>(null);

  // Feedback modal state
  const [feedbackTarget, setFeedbackTarget] = useState<RecipientCommunicationItem | null>(null);
  const [category, setCategory] = useState<FeedbackCategory>('GENERAL');
  const [comment, setComment] = useState('');
  const [submissionId, setSubmissionId] = useState('');
  const [isSubmittingFeedback, setIsSubmittingFeedback] = useState(false);
  const [feedbackError, setFeedbackError] = useState<string | null>(null);

  const loadCommunications = useCallback(async () => {
    setIsLoading(true);
    setErrorMsg(null);
    try {
      const [commsRes, fbRes] = await Promise.all([
        portalApi.getCommunications(),
        portalApi.getFeedback().catch(() => ({ count: 0, results: [] })),
      ]);
      setItems(commsRes.results || []);
      setAcknowledgedIds(
        (commsRes.results || []).reduce<Record<string, boolean>>((acc, item) => {
          if (item.is_acknowledged) acc[item.id] = true;
          return acc;
        }, {})
      );
      setFeedbackItems(fbRes.results || []);
    } catch {
      setErrorMsg(t('portal.loadError'));
    } finally {
      setIsLoading(false);
    }
  }, [t]);

  useEffect(() => {
    loadCommunications();
  }, [loadCommunications, recipient?.preferred_language]);

  const handleMarkRead = async (id: string) => {
    try {
      const res = await portalApi.markCommunicationRead(id);
      setItems((prev) =>
        prev.map((item) => (item.id === id ? { ...item, read_at: res.read_at } : item))
      );
    } catch {
      // Ignore transient error on read receipt
    }
  };

  const handleAcknowledge = async (item: RecipientCommunicationItem) => {
    if (acknowledgedIds[item.id] || acknowledgingId === item.id) return;
    setAcknowledgingId(item.id);
    try {
      await portalApi.recordEngagement({
        event_type: 'PARTICIPATION',
        delivery_id: item.id,
        dedup_key: `participate:${item.id}`,
        metadata: { channel_medium: item.channel_medium, language: item.language },
      });
      setAcknowledgedIds((prev) => ({ ...prev, [item.id]: true }));
    } catch {
      setErrorMsg(t('portal.engagementError'));
    } finally {
      setAcknowledgingId(null);
    }
  };

  const openFeedbackDialog = (item: RecipientCommunicationItem) => {
    setFeedbackTarget(item);
    setCategory('GENERAL');
    setComment('');
    setFeedbackError(null);
    setActionSuccessMsg(null);
    const uniqueKey =
      typeof crypto !== 'undefined' && typeof crypto.randomUUID === 'function'
        ? crypto.randomUUID()
        : `fb-${Date.now()}-${Math.random().toString(36).slice(2, 8)}`;
    setSubmissionId(uniqueKey);
  };

  const closeFeedbackDialog = () => {
    if (isSubmittingFeedback) return;
    setFeedbackTarget(null);
    setFeedbackError(null);
  };

  const handleSubmitFeedback = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!feedbackTarget || isSubmittingFeedback) return;

    const trimmed = comment.trim();
    if (trimmed.length > MAX_COMMENT_LENGTH) {
      setFeedbackError(t('portal.feedbackCommentTooLong'));
      return;
    }

    setIsSubmittingFeedback(true);
    setFeedbackError(null);
    try {
      const created = await portalApi.submitFeedback({
        category,
        comment: trimmed,
        delivery_id: feedbackTarget.id,
        campaign_id: feedbackTarget.campaign_id,
        language: recipient?.preferred_language || languageMeta.code || feedbackTarget.language,
        client_submission_id: submissionId,
      });
      setFeedbackItems((prev) => {
        const exists = prev.some((fb) => fb.id === created.id);
        return exists ? prev : [created, ...prev];
      });
      setFeedbackTarget(null);
      setActionSuccessMsg(t('portal.feedbackSubmittedSuccess'));
    } catch (err: unknown) {
      const maybeAxios = err as { response?: { data?: { detail?: string } } };
      setFeedbackError(maybeAxios?.response?.data?.detail || t('portal.feedbackSubmitError'));
    } finally {
      setIsSubmittingFeedback(false);
    }
  };

  const getCategoryLabel = (cat: FeedbackCategory) => {
    switch (cat) {
      case 'QUESTION':
        return t('portal.feedbackCategoryQuestion');
      case 'COMPLAINT':
        return t('portal.feedbackCategoryComplaint');
      case 'SUGGESTION':
        return t('portal.feedbackCategorySuggestion');
      default:
        return t('portal.feedbackCategoryGeneral');
    }
  };

  const getSentimentChip = (fb: RecipientFeedbackItem) => {
    const analysis = fb.analysis;
    if (!analysis) return null;
    if (analysis.status === 'PENDING' || analysis.status === 'PROCESSING') {
      return <Chip label={t('portal.sentimentPending')} size="small" variant="outlined" color="info" />;
    }
    if (analysis.status === 'FAILED') {
      return <Chip label={t('portal.sentimentUnavailable')} size="small" variant="outlined" />;
    }
    if (analysis.status === 'SKIPPED') {
      return null;
    }
    if (analysis.sentiment_label === 'POSITIVE') {
      return <Chip label={t('portal.sentimentPositive')} size="small" color="success" variant="outlined" />;
    }
    if (analysis.sentiment_label === 'NEGATIVE') {
      return <Chip label={t('portal.sentimentNegative')} size="small" color="error" variant="outlined" />;
    }
    return <Chip label={t('portal.sentimentNeutral')} size="small" color="default" variant="outlined" />;
  };

  return (
    <Box dir={languageMeta.dir}>
      <PageHeader
        title={t('portal.myCommunicationsTitle')}
        subtitle={t('portal.myCommunicationsSubtitle')}
      />

      {actionSuccessMsg && (
        <Alert severity="success" sx={{ mb: 3 }} onClose={() => setActionSuccessMsg(null)}>
          {actionSuccessMsg}
        </Alert>
      )}

      {errorMsg && (
        <Alert
          severity="error"
          sx={{ mb: 3 }}
          action={
            <Button size="small" onClick={loadCommunications}>
              {t('common.retry')}
            </Button>
          }
        >
          {errorMsg}
        </Alert>
      )}

      {isLoading ? (
        <LoadingState message={t('common.loading')} />
      ) : items.length === 0 ? (
        <EmptyState
          icon={<Mail size={48} />}
          title={t('portal.noCommunicationsTitle')}
          description={t('portal.noCommunicationsDesc')}
        />
      ) : (
        <Stack spacing={2.5}>
          {items.map((item) => {
            const langMeta = getLanguageMeta(item.language);
            const itemFeedback = feedbackItems.filter(
              (fb) =>
                fb.delivery_record === item.id ||
                fb.legacy_delivery_record === item.id ||
                fb.campaign === item.campaign_id
            );
            const isAck = Boolean(item.is_acknowledged || acknowledgedIds[item.id]);

            return (
              <Card key={item.id} variant="outlined" sx={{ p: 3, borderRadius: 2 }} dir={langMeta.dir}>
                <Box
                  sx={{
                    display: 'flex',
                    justifyContent: 'space-between',
                    alignItems: 'center',
                    mb: 1.5,
                    flexWrap: 'wrap',
                    gap: 1,
                  }}
                >
                  <Stack direction="row" spacing={1} alignItems="center" flexWrap="wrap" useFlexGap>
                    <Chip label={item.organization_name} size="small" color="primary" variant="outlined" />
                    <Chip label={`${langMeta.native} (${langMeta.name})`} size="small" color="primary" />
                    <Chip label={CAMPAIGN_TYPE_LABELS[item.campaign_type] || item.campaign_type} size="small" variant="outlined" />
                    <Chip
                      label={item.read_at ? t('portal.readStatus') : t('portal.unreadStatus')}
                      size="small"
                      color={item.read_at ? 'default' : 'secondary'}
                    />
                  </Stack>
                  <Typography variant="caption" color="text.secondary" dir="ltr" sx={{ unicodeBidi: 'isolate' }}>
                    {new Date(item.sent_at).toLocaleString()}
                  </Typography>
                </Box>

                {!item.is_preferred_language_match && (
                  <Alert severity="info" sx={{ mb: 2, py: 0.5 }}>
                    {t('portal.fallbackNotice')} ({langMeta.name})
                  </Alert>
                )}

                <Typography variant="h6" fontWeight={700} sx={{ mb: 1 }}>
                  {item.subject}
                </Typography>

                <Box
                  sx={{
                    p: 2,
                    borderRadius: 1.5,
                    backgroundColor: 'background.default',
                    border: '1px solid',
                    borderColor: 'divider',
                    whiteSpace: 'pre-wrap',
                    fontSize: '0.95rem',
                    lineHeight: 1.65,
                    mb: 2,
                  }}
                >
                  {item.body}
                </Box>

                <Box
                  sx={{
                    display: 'flex',
                    justifyContent: 'space-between',
                    alignItems: 'center',
                    flexWrap: 'wrap',
                    gap: 1,
                  }}
                >
                  <Typography variant="caption" color="text.secondary">
                    {t('portal.campaignLabel')}: <strong>{item.campaign_title}</strong>
                  </Typography>
                  <Stack direction="row" spacing={1} flexWrap="wrap" useFlexGap>
                    {!item.read_at && (
                      <Button
                        size="small"
                        variant="outlined"
                        startIcon={<CheckCircle size={15} />}
                        sx={RTL_SAFE_BUTTON_ICON_SX}
                        onClick={() => handleMarkRead(item.id)}
                      >
                        {t('portal.markAsRead')}
                      </Button>
                    )}
                    <Button
                      size="small"
                      variant={isAck ? 'contained' : 'outlined'}
                      color={isAck ? 'success' : 'primary'}
                      startIcon={<ThumbsUp size={15} />}
                      sx={RTL_SAFE_BUTTON_ICON_SX}
                      disabled={isAck || acknowledgingId === item.id}
                      onClick={() => handleAcknowledge(item)}
                    >
                      {isAck ? t('portal.acknowledged') : t('portal.acknowledgeAction')}
                    </Button>
                    <Button
                      size="small"
                      variant="outlined"
                      startIcon={<MessageSquare size={15} />}
                      sx={RTL_SAFE_BUTTON_ICON_SX}
                      onClick={() => openFeedbackDialog(item)}
                    >
                      {t('portal.shareFeedback')}
                    </Button>
                  </Stack>
                </Box>

                {itemFeedback.length > 0 && (
                  <Box sx={{ mt: 2 }}>
                    <Divider sx={{ mb: 1.5 }} />
                    <Typography variant="caption" fontWeight={700} color="text.secondary" display="block" sx={{ mb: 1 }}>
                      {t('portal.yourFeedbackHistory')}
                    </Typography>
                    <Stack spacing={1}>
                      {itemFeedback.slice(0, 3).map((fb) => (
                        <Box
                          key={fb.id}
                          sx={{
                            p: 1.25,
                            borderRadius: 1,
                            bgcolor: 'background.default',
                            border: '1px solid',
                            borderColor: 'divider',
                          }}
                        >
                          <Stack direction="row" spacing={1} alignItems="center" flexWrap="wrap" useFlexGap sx={{ mb: fb.comment ? 0.5 : 0 }}>
                            <Chip label={getCategoryLabel(fb.category)} size="small" variant="outlined" />
                            {getSentimentChip(fb)}
                            <Typography variant="caption" color="text.secondary" dir="ltr" sx={{ unicodeBidi: 'isolate' }}>
                              {new Date(fb.created_at).toLocaleString()}
                            </Typography>
                          </Stack>
                          {fb.comment && (
                            <Typography variant="body2" color="text.primary" sx={{ unicodeBidi: 'plaintext' }}>
                              {fb.comment}
                            </Typography>
                          )}
                        </Box>
                      ))}
                    </Stack>
                  </Box>
                )}
              </Card>
            );
          })}
        </Stack>
      )}

      <Box sx={{ mt: 3, p: 2, bgcolor: tokens.palette.background.subtle, borderRadius: 1, border: '1px solid', borderColor: 'divider' }}>
        <Typography variant="caption" color="text.secondary">
          {t('portal.messageFeedbackNote')}
        </Typography>
      </Box>

      <Dialog
        open={Boolean(feedbackTarget)}
        onClose={closeFeedbackDialog}
        fullWidth
        maxWidth="sm"
        dir={languageMeta.dir}
      >
        <form onSubmit={handleSubmitFeedback}>
          <DialogTitle>{t('portal.feedbackDialogTitle')}</DialogTitle>
          <DialogContent dividers>
            {feedbackTarget && (
              <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
                {t('portal.feedbackDialogSubtitle')}: <strong>{feedbackTarget.campaign_title}</strong>
              </Typography>
            )}
            {feedbackError && (
              <Alert severity="error" sx={{ mb: 2 }}>
                {feedbackError}
              </Alert>
            )}
            <Stack spacing={2.5} sx={{ mt: 0.5 }}>
              <FormControl fullWidth size="small">
                <InputLabel id="feedback-category-label">{t('portal.feedbackCategoryLabel')}</InputLabel>
                <Select
                  labelId="feedback-category-label"
                  value={category}
                  label={t('portal.feedbackCategoryLabel')}
                  onChange={(e) => setCategory(e.target.value as FeedbackCategory)}
                >
                  <MenuItem value="GENERAL">{t('portal.feedbackCategoryGeneral')}</MenuItem>
                  <MenuItem value="QUESTION">{t('portal.feedbackCategoryQuestion')}</MenuItem>
                  <MenuItem value="COMPLAINT">{t('portal.feedbackCategoryComplaint')}</MenuItem>
                  <MenuItem value="SUGGESTION">{t('portal.feedbackCategorySuggestion')}</MenuItem>
                </Select>
              </FormControl>

              <TextField
                label={t('portal.feedbackCommentLabel')}
                placeholder={t('portal.feedbackCommentPlaceholder')}
                multiline
                minRows={3}
                maxRows={6}
                fullWidth
                value={comment}
                onChange={(e) => setComment(e.target.value)}
                inputProps={{ maxLength: MAX_COMMENT_LENGTH }}
                helperText={`${comment.length} / ${MAX_COMMENT_LENGTH}`}
              />
            </Stack>
          </DialogContent>
          <DialogActions>
            <Button onClick={closeFeedbackDialog} disabled={isSubmittingFeedback}>
              {t('common.cancel')}
            </Button>
            <Button
              type="submit"
              variant="contained"
              disabled={isSubmittingFeedback}
              startIcon={isSubmittingFeedback ? <CircularProgress size={16} color="inherit" /> : undefined}
            >
              {isSubmittingFeedback ? t('portal.feedbackSubmitting') : t('portal.feedbackSubmit')}
            </Button>
          </DialogActions>
        </form>
      </Dialog>
    </Box>
  );
};
