import React, { useEffect, useState, useCallback } from 'react';
import { Box, Typography, Card, Chip, Stack, Button, Alert } from '@mui/material';
import { PageHeader } from '@/components/PageHeader';
import { EmptyState } from '@/components/EmptyState';
import { LoadingState } from '@/components/LoadingState';
import { Mail, CheckCircle } from 'lucide-react';
import { portalApi, RecipientCommunicationItem } from '@/api/portal';
import { useAppSelector } from '@/app/hooks';
import { RecipientUser } from '@/types/auth';
import { useI18n } from '@/i18n';
import { getLanguageMeta } from '@/i18n/languages';

export const CommunicationsShell: React.FC = () => {
  const { user } = useAppSelector((state) => state.auth);
  const recipient = user as RecipientUser;
  const { t } = useI18n();

  const [items, setItems] = useState<RecipientCommunicationItem[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const loadCommunications = useCallback(async () => {
    setIsLoading(true);
    setErrorMsg(null);
    try {
      const res = await portalApi.getCommunications();
      setItems(res.results || []);
    } catch {
      setErrorMsg('Failed to load delivered communications.');
    } finally {
      setIsLoading(false);
    }
  }, []);

  // Re-fetch when recipient switches preferred_language so approved variants appear immediately!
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

  return (
    <Box>
      <PageHeader
        title={t('portal.myCommunicationsTitle')}
        subtitle={t('portal.myCommunicationsSubtitle')}
      />

      {errorMsg && (
        <Alert severity="error" sx={{ mb: 3 }} action={<Button size="small" onClick={loadCommunications}>{t('common.retry')}</Button>}>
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
            return (
              <Card key={item.id} variant="outlined" sx={{ p: 3, borderRadius: 2 }} dir={langMeta.dir}>
                <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 1.5, flexWrap: 'wrap', gap: 1 }}>
                  <Stack direction="row" spacing={1} alignItems="center" flexWrap="wrap" useFlexGap>
                    <Chip label={item.organization_name} size="small" color="primary" variant="outlined" />
                    <Chip label={`${langMeta.native} (${langMeta.name})`} size="small" color="primary" />
                    <Chip label={item.campaign_type} size="small" variant="outlined" />
                    <Chip
                      label={item.read_at ? t('portal.readStatus') : t('portal.unreadStatus')}
                      size="small"
                      color={item.read_at ? 'default' : 'secondary'}
                    />
                  </Stack>
                  <Typography variant="caption" color="text.secondary">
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

                <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 1 }}>
                  <Typography variant="caption" color="text.secondary">
                    Campaign: <strong>{item.campaign_title}</strong>
                  </Typography>
                  {!item.read_at && (
                    <Button
                      size="small"
                      variant="outlined"
                      startIcon={<CheckCircle size={15} />}
                      onClick={() => handleMarkRead(item.id)}
                    >
                      {t('portal.markAsRead')}
                    </Button>
                  )}
                </Box>
              </Card>
            );
          })}
        </Stack>
      )}

      <Box sx={{ mt: 3, p: 2, bgcolor: '#f8fafc', borderRadius: 1, border: '1px solid #e2e8f0' }}>
        <Typography variant="caption" color="text.secondary">
          {t('portal.messageFeedbackNote')}
        </Typography>
      </Box>
    </Box>
  );
};
