import React, { useCallback, useEffect, useState } from 'react';
import {
  Alert,
  Box,
  Button,
  Card,
  CardContent,
  Chip,
  Grid,
  Stack,
  Tab,
  Tabs,
  Typography,
} from '@mui/material';
import { PageHeader } from '@/components/PageHeader';
import { EmptyState } from '@/components/EmptyState';
import { LoadingState } from '@/components/LoadingState';
import { CheckCircle2, Globe, Lock, Mail, Radio, XCircle } from 'lucide-react';
import { useI18n } from '@/i18n';
import {
  channelsApi,
  ChannelInvitationItem,
  ChannelSubscriptionItem,
  RecipientChannelItem,
} from '@/api/channels';

const MEDIUM_LABELS: Record<string, string> = {
  EMAIL: 'Email',
  SMS: 'SMS',
  WHATSAPP: 'WhatsApp',
  PUSH: 'Push',
  WEB_BROADCAST: 'Web Broadcast',
};

export const ChannelDiscoveryShell: React.FC = () => {
  const { t } = useI18n();
  const [activeTab, setActiveTab] = useState(0);
  const [channels, setChannels] = useState<RecipientChannelItem[]>([]);
  const [subscriptions, setSubscriptions] = useState<ChannelSubscriptionItem[]>([]);
  const [invitations, setInvitations] = useState<ChannelInvitationItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [busyId, setBusyId] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [successMsg, setSuccessMsg] = useState<string | null>(null);

  const loadData = useCallback(async () => {
    setLoading(true);
    setErrorMsg(null);
    try {
      const [chanRes, subRes, invRes] = await Promise.all([
        channelsApi.discoverPortalChannels(),
        channelsApi.getSubscriptions(),
        channelsApi.getInvitations(),
      ]);
      setChannels(chanRes.results || []);
      setSubscriptions(subRes.results || []);
      setInvitations(invRes.results || []);
    } catch {
      setErrorMsg(t('common.retry'));
    } finally {
      setLoading(false);
    }
  }, [t]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const handleSubscribe = async (channelId: string) => {
    setBusyId(channelId);
    setErrorMsg(null);
    setSuccessMsg(null);
    try {
      await channelsApi.subscribe(channelId);
      setSuccessMsg(t('chan.subscribeSuccess'));
      await loadData();
    } catch (err: any) {
      setErrorMsg(err?.response?.data?.detail || t('common.retry'));
    } finally {
      setBusyId(null);
    }
  };

  const handleUnsubscribe = async (channelId: string) => {
    setBusyId(channelId);
    setErrorMsg(null);
    setSuccessMsg(null);
    try {
      await channelsApi.unsubscribe(channelId);
      setSuccessMsg(t('chan.unsubscribeSuccess'));
      await loadData();
    } catch (err: any) {
      setErrorMsg(err?.response?.data?.detail || t('common.retry'));
    } finally {
      setBusyId(null);
    }
  };

  const handleAcceptInvite = async (invitationId: string) => {
    setBusyId(invitationId);
    setErrorMsg(null);
    setSuccessMsg(null);
    try {
      await channelsApi.acceptInvitation({ invitation_id: invitationId });
      setSuccessMsg(t('chan.inviteAccepted'));
      await loadData();
    } catch (err: any) {
      setErrorMsg(err?.response?.data?.detail || t('common.retry'));
    } finally {
      setBusyId(null);
    }
  };

  const handleDeclineInvite = async (invitationId: string) => {
    setBusyId(invitationId);
    setErrorMsg(null);
    setSuccessMsg(null);
    try {
      await channelsApi.declineInvitation(invitationId);
      await loadData();
    } catch (err: any) {
      setErrorMsg(err?.response?.data?.detail || t('common.retry'));
    } finally {
      setBusyId(null);
    }
  };

  const activeSubs = subscriptions.filter((s) => s.status === 'ACTIVE');

  return (
    <Box>
      <PageHeader
        title={t('portal.channelsTitle')}
        subtitle={t('portal.channelsSubtitle')}
      />

      {errorMsg && (
        <Alert
          severity="error"
          sx={{ mb: 2 }}
          action={
            <Button size="small" onClick={loadData}>
              {t('common.retry')}
            </Button>
          }
        >
          {errorMsg}
        </Alert>
      )}

      {successMsg && (
        <Alert severity="success" sx={{ mb: 2 }} onClose={() => setSuccessMsg(null)}>
          {successMsg}
        </Alert>
      )}

      <Tabs
        value={activeTab}
        onChange={(_, val) => setActiveTab(val)}
        sx={{ mb: 3, borderBottom: 1, borderColor: 'divider' }}
      >
        <Tab label={`${t('chan.discoverTab')} (${channels.length})`} />
        <Tab label={`${t('chan.mySubscriptionsTab')} (${activeSubs.length})`} />
        <Tab label={`${t('chan.invitationsTab')} (${invitations.length})`} />
      </Tabs>

      {loading ? (
        <LoadingState message={t('common.loading')} />
      ) : activeTab === 0 ? (
        channels.length === 0 ? (
          <EmptyState
            icon={<Radio size={48} />}
            title={t('portal.noChannelsTitle')}
            description={t('portal.noChannelsDesc')}
            actionLabel={t('common.retry')}
            onAction={loadData}
          />
        ) : (
          <Grid container spacing={2.5}>
            {channels.map((ch) => (
              <Grid item xs={12} md={6} key={ch.id}>
                <Card variant="outlined" sx={{ height: '100%' }}>
                  <CardContent>
                    <Stack direction={{ xs: 'column', sm: 'row' }} justifyContent="space-between" alignItems="flex-start" gap={1} mb={1}>
                      <Box>
                        <Typography variant="subtitle1" fontWeight={700} sx={{ unicodeBidi: 'plaintext' }}>
                          {ch.name}
                        </Typography>
                        <Typography variant="caption" color="text.secondary">
                          {ch.organization_name}
                        </Typography>
                      </Box>
                      <Stack direction="row" spacing={0.75} flexWrap="wrap" useFlexGap>
                        <Chip
                          icon={ch.visibility === 'PRIVATE' ? <Lock size={12} /> : <Globe size={12} />}
                          label={ch.visibility === 'PRIVATE' ? t('chan.privateChannel') : t('chan.publicChannel')}
                          size="small"
                          variant="outlined"
                        />
                        {ch.medium_code && (
                          <Chip label={MEDIUM_LABELS[ch.medium_code] || ch.medium_code} size="small" variant="outlined" />
                        )}
                      </Stack>
                    </Stack>

                    <Typography variant="body2" color="text.secondary" sx={{ mb: 2, unicodeBidi: 'plaintext' }}>
                      {ch.description || t('portal.channelsSubtitle')}
                    </Typography>

                    <Stack direction="row" justifyContent="space-between" alignItems="center">
                      <Chip
                        label={ch.is_subscribed ? t('chan.subscribed') : t('chan.available')}
                        color={ch.is_subscribed ? 'success' : 'default'}
                        size="small"
                      />
                      {ch.is_subscribed ? (
                        <Button
                          size="small"
                          variant="outlined"
                          color="warning"
                          disabled={busyId === ch.id}
                          onClick={() => handleUnsubscribe(ch.id)}
                        >
                          {t('chan.unsubscribe')}
                        </Button>
                      ) : (
                        <Button
                          size="small"
                          variant="contained"
                          disabled={busyId === ch.id}
                          onClick={() => handleSubscribe(ch.id)}
                        >
                          {t('chan.subscribe')}
                        </Button>
                      )}
                    </Stack>
                  </CardContent>
                </Card>
              </Grid>
            ))}
          </Grid>
        )
      ) : activeTab === 1 ? (
        activeSubs.length === 0 ? (
          <EmptyState
            icon={<Radio size={48} />}
            title={t('portal.noChannelsTitle')}
            description={t('portal.noChannelsDesc')}
            actionLabel={t('portal.discoverChannels')}
            onAction={() => setActiveTab(0)}
          />
        ) : (
          <Grid container spacing={2.5}>
            {activeSubs.map((sub) => (
              <Grid item xs={12} md={6} key={sub.id}>
                <Card variant="outlined">
                  <CardContent>
                    <Stack direction="row" justifyContent="space-between" alignItems="center" mb={1}>
                      <Box>
                        <Typography variant="subtitle1" fontWeight={700}>
                          {sub.channel_name}
                        </Typography>
                        <Typography variant="caption" color="text.secondary">
                          {sub.organization_name}
                        </Typography>
                      </Box>
                      <Chip label={t('chan.subscribed')} color="success" size="small" />
                    </Stack>
                    <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
                      {sub.channel_description || t('portal.channelsSubtitle')}
                    </Typography>
                    <Button
                      size="small"
                      variant="outlined"
                      color="warning"
                      disabled={busyId === sub.channel}
                      onClick={() => handleUnsubscribe(sub.channel)}
                    >
                      {t('chan.unsubscribe')}
                    </Button>
                  </CardContent>
                </Card>
              </Grid>
            ))}
          </Grid>
        )
      ) : invitations.length === 0 ? (
        <EmptyState
          icon={<Mail size={48} />}
          title={t('chan.invitations')}
          description={t('chan.noInvites')}
          actionLabel={t('common.retry')}
          onAction={loadData}
        />
      ) : (
        <Grid container spacing={2.5}>
          {invitations.map((inv) => (
            <Grid item xs={12} md={6} key={inv.id}>
              <Card variant="outlined">
                <CardContent>
                  <Typography variant="subtitle1" fontWeight={700}>
                    {inv.channel_name}
                  </Typography>
                  <Typography variant="caption" color="text.secondary" display="block" sx={{ mb: 1.5 }}>
                    {inv.organization_name}
                  </Typography>
                  <Stack direction="row" spacing={1}>
                    <Button
                      size="small"
                      variant="contained"
                      startIcon={<CheckCircle2 size={15} />}
                      disabled={busyId === inv.id}
                      onClick={() => handleAcceptInvite(inv.id)}
                    >
                      {t('chan.acceptInvite')}
                    </Button>
                    <Button
                      size="small"
                      variant="outlined"
                      color="error"
                      startIcon={<XCircle size={15} />}
                      disabled={busyId === inv.id}
                      onClick={() => handleDeclineInvite(inv.id)}
                    >
                      {t('chan.declineInvite')}
                    </Button>
                  </Stack>
                </CardContent>
              </Card>
            </Grid>
          ))}
        </Grid>
      )}
    </Box>
  );
};
