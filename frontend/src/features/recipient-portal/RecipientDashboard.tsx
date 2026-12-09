import React, { useEffect, useState } from 'react';
import { Box, Grid, Card, CardContent, Typography, Button, Paper, Chip, Stack } from '@mui/material';
import { PageHeader } from '@/components/PageHeader';
import { Radio, Mail, Globe, ArrowRight, ShieldCheck } from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import { useAppSelector } from '@/app/hooks';
import { RecipientUser } from '@/types/auth';
import { useI18n } from '@/i18n';
import { getLanguageMeta } from '@/i18n/languages';
import { tokens } from '@/theme/tokens';
import { portalApi, RecipientCommunicationItem } from '@/api/portal';
import { channelsApi } from '@/api/channels';

export const RecipientDashboard: React.FC = () => {
  const navigate = useNavigate();
  const { user } = useAppSelector((state) => state.auth);
  const recipient = user as RecipientUser;
  const { t, languageMeta } = useI18n();

  const [commsCount, setCommsCount] = useState(0);
  const [unreadCount, setUnreadCount] = useState(0);
  const [subscribedCount, setSubscribedCount] = useState(0);
  const [recentItems, setRecentItems] = useState<RecipientCommunicationItem[]>([]);

  useEffect(() => {
    let active = true;
    portalApi
      .getCommunications()
      .then((res) => {
        if (!active) return;
        setCommsCount(res.count || 0);
        setUnreadCount(res.unread_count || 0);
        setRecentItems(res.results || []);
      })
      .catch(() => {
        // Keep clean fallback count
      });
    channelsApi
      .getSubscriptions()
      .then((res) => {
        if (!active) return;
        setSubscribedCount(res.active_count || 0);
      })
      .catch(() => {
        // Keep clean fallback count
      });
    return () => {
      active = false;
    };
  }, [recipient?.preferred_language]);

  const activePrefMeta = getLanguageMeta(recipient?.preferred_language || languageMeta.code);

  return (
    <Box>
      <PageHeader
        title={`${t('portal.welcome')}, ${recipient?.full_name || 'Citizen'}`}
        subtitle={t('portal.dashboardSubtitle')}
      />

      {/* Recipient Identity Model Banner */}
      <Card sx={{ mb: 4, backgroundColor: tokens.palette.background.subtle, borderColor: 'divider' }}>
        <CardContent sx={{ display: 'flex', alignItems: 'center', gap: 2, py: 2, flexWrap: 'wrap' }}>
          <ShieldCheck size={24} color={tokens.palette.primary.main} />
          <Box sx={{ flex: 1 }}>
            <Typography variant="subtitle2" fontWeight={600}>
              {t('portal.unifiedTitle')}
            </Typography>
            <Typography variant="body2" color="text.secondary">
              {t('portal.unifiedDesc')}
            </Typography>
          </Box>
          <Chip
            icon={<Globe size={14} />}
            label={`${t('portal.languageBadge')}: ${activePrefMeta.native} (${activePrefMeta.name})`}
            size="small"
            color="primary"
            variant="outlined"
          />
        </CardContent>
      </Card>

      {/* Summary Cards */}
      <Grid container spacing={3} sx={{ mb: 4 }}>
        <Grid item xs={12} sm={6}>
          <Card>
            <CardContent>
              <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 1 }}>
                <Typography variant="body2" color="text.secondary">
                  {t('portal.subscribedChannels')}
                </Typography>
                <Radio size={20} color="#2A1A0E" />
              </Box>
              <Typography variant="h4" fontWeight={700}>
                {subscribedCount}
              </Typography>
              <Typography variant="caption" color="text.secondary">
                {t('portal.activePublicChannels')}
              </Typography>
              <Box sx={{ mt: 2 }}>
                <Button
                  size="small"
                  variant="outlined"
                  endIcon={<ArrowRight size={14} />}
                  onClick={() => navigate('/portal/channels')}
                >
                  {t('portal.discoverChannels')}
                </Button>
              </Box>
            </CardContent>
          </Card>
        </Grid>

        <Grid item xs={12} sm={6}>
          <Card>
            <CardContent>
              <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 1 }}>
                <Typography variant="body2" color="text.secondary">
                  {t('portal.communicationsReceived')}
                </Typography>
                <Mail size={20} color="#2A1A0E" />
              </Box>
              <Stack direction="row" spacing={1.5} alignItems="center">
                <Typography variant="h4" fontWeight={700}>
                  {commsCount}
                </Typography>
                {unreadCount > 0 && (
                  <Chip label={`${unreadCount} ${t('portal.unreadStatus')}`} size="small" color="secondary" />
                )}
              </Stack>
              <Typography variant="caption" color="text.secondary">
                {t('portal.announcementsAndAlerts')}
              </Typography>
              <Box sx={{ mt: 2 }}>
                <Button
                  size="small"
                  variant="outlined"
                  endIcon={<ArrowRight size={14} />}
                  onClick={() => navigate('/portal/communications')}
                >
                  {t('portal.viewMessages')}
                </Button>
              </Box>
            </CardContent>
          </Card>
        </Grid>
      </Grid>

      {/* Recent Alerts Feed */}
      <Paper variant="outlined" sx={{ p: 3 }}>
        <Typography variant="h6" fontWeight={600} gutterBottom>
          {t('portal.recentAlertsTitle')}
        </Typography>
        {recentItems.length === 0 ? (
          <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
            {t('portal.noUnreadAlerts')}
          </Typography>
        ) : (
          <Stack spacing={2}>
            {recentItems.slice(0, 3).map((item) => {
              const itemMeta = getLanguageMeta(item.language);
              return (
                <Card key={item.id} variant="outlined" sx={{ p: 2 }} dir={itemMeta.dir}>
                  <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 1, flexWrap: 'wrap', gap: 1 }}>
                    <Typography variant="subtitle1" fontWeight={700}>
                      {item.subject}
                    </Typography>
                    <Chip label={`${itemMeta.native} (${itemMeta.name})`} size="small" color="primary" variant="outlined" />
                  </Box>
                  <Typography variant="body2" sx={{ whiteSpace: 'pre-wrap', mb: 1 }}>
                    {item.body}
                  </Typography>
                  <Typography variant="caption" color="text.secondary">
                    {item.organization_name} • {new Date(item.sent_at).toLocaleString()}
                  </Typography>
                </Card>
              );
            })}
          </Stack>
        )}
      </Paper>
    </Box>
  );
};
