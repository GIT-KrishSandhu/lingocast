import React, { useCallback, useEffect, useRef, useState } from 'react';
import {
  Alert,
  Box,
  Button,
  Checkbox,
  Chip,
  CircularProgress,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  Divider,
  FormControlLabel,
  Grid,
  Paper,
  Radio,
  RadioGroup,
  Stack,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  TextField,
  Typography,
} from '@mui/material';
import { Calendar, RefreshCw, Send, XCircle } from 'lucide-react';
import { Campaign } from '@/types/campaign';
import { useI18n } from '@/i18n';
import {
  DeliveryAttemptItem,
  DeliveryRecordItem,
  DirectoryChannelItem,
  DistributionJobItem,
  distributionsApi,
} from '@/api/distributions';

interface Props {
  open: boolean;
  campaign: Campaign | null;
  onClose: () => void;
  onDistributionUpdated?: () => Promise<void>;
}

const JOB_STATUS_COLOR: Record<string, 'default' | 'info' | 'warning' | 'success' | 'error'> = {
  QUEUED: 'info',
  SCHEDULED: 'info',
  PROCESSING: 'warning',
  COMPLETED: 'success',
  PARTIALLY_FAILED: 'warning',
  FAILED: 'error',
  CANCELLED: 'default',
};

export const CampaignDistributionDialog: React.FC<Props> = ({
  open,
  campaign,
  onClose,
  onDistributionUpdated,
}) => {
  const { t } = useI18n();
  const [channels, setChannels] = useState<DirectoryChannelItem[]>([]);
  const [selectedChannelIds, setSelectedChannelIds] = useState<string[]>([]);
  const [timingMode, setTimingMode] = useState<'NOW' | 'LATER'>('NOW');
  const [scheduledAt, setScheduledAt] = useState<string>('');
  const [jobs, setJobs] = useState<DistributionJobItem[]>([]);
  const [selectedJob, setSelectedJob] = useState<DistributionJobItem | null>(null);
  const [deliveries, setDeliveries] = useState<DeliveryRecordItem[]>([]);
  const [attemptsByDelivery, setAttemptsByDelivery] = useState<Record<string, DeliveryAttemptItem[]>>({});
  const [loading, setLoading] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [successMsg, setSuccessMsg] = useState<string | null>(null);
  const pollTimerRef = useRef<number | null>(null);

  const stopPolling = () => {
    if (pollTimerRef.current !== null) {
      window.clearTimeout(pollTimerRef.current);
      pollTimerRef.current = null;
    }
  };

  const loadJobsAndChannels = useCallback(async () => {
    if (!campaign) return;
    setLoading(true);
    setErrorMsg(null);
    try {
      const [chanList, jobList] = await Promise.all([
        distributionsApi.listDirectoryChannels(),
        distributionsApi.listCampaignJobs(campaign.id),
      ]);
      const activeChannels = (chanList || []).filter((c) => c.status === 'ACTIVE');
      setChannels(activeChannels);
      setJobs(jobList || []);
      if (activeChannels.length > 0 && selectedChannelIds.length === 0) {
        const defaultWeb = activeChannels.find((c) => c.medium_code === 'WEB_BROADCAST');
        setSelectedChannelIds([defaultWeb ? defaultWeb.id : activeChannels[0].id]);
      }
    } catch (err: any) {
      setErrorMsg(err?.response?.data?.detail || t('common.retry'));
    } finally {
      setLoading(false);
    }
  }, [campaign, selectedChannelIds.length, t]);

  useEffect(() => {
    if (open && campaign) {
      setSelectedJob(null);
      setDeliveries([]);
      setAttemptsByDelivery({});
      setSuccessMsg(null);
      loadJobsAndChannels();
    } else {
      stopPolling();
    }
    return () => stopPolling();
  }, [open, campaign, loadJobsAndChannels]);

  const toggleChannel = (id: string) => {
    setSelectedChannelIds((prev) =>
      prev.includes(id) ? prev.filter((item) => item !== id) : [...prev, id]
    );
  };

  const pollJobUntilSettled = (jobId: string, delayMs = 3000) => {
    stopPolling();
    pollTimerRef.current = window.setTimeout(async () => {
      try {
        const updated = await distributionsApi.getJob(jobId);
        setJobs((prev) => prev.map((j) => (j.id === jobId ? updated : j)));
        if (updated.status === 'QUEUED' || updated.status === 'PROCESSING') {
          pollJobUntilSettled(jobId, Math.min(Math.round(delayMs * 1.5), 15000));
        } else if (onDistributionUpdated) {
          await onDistributionUpdated();
        }
      } catch {
        stopPolling();
      }
    }, delayMs);
  };

  const handleLaunchDistribution = async () => {
    if (!campaign || selectedChannelIds.length === 0) return;
    setSubmitting(true);
    setErrorMsg(null);
    setSuccessMsg(null);
    try {
      const payload: { channel_ids: string[]; scheduled_at?: string | null } = {
        channel_ids: selectedChannelIds,
      };
      if (timingMode === 'LATER') {
        if (!scheduledAt) {
          setErrorMsg(t('dist.scheduledAt'));
          setSubmitting(false);
          return;
        }
        payload.scheduled_at = new Date(scheduledAt).toISOString();
      }

      const job = await distributionsApi.createJob(campaign.id, payload);
      setJobs((prev) => [job, ...prev]);
      setSuccessMsg(`${t('dist.jobsTitle')}: ${job.status}`);
      if (job.status === 'QUEUED' || job.status === 'PROCESSING') {
        pollJobUntilSettled(job.id, 3000);
      }
      if (onDistributionUpdated) {
        await onDistributionUpdated();
      }
    } catch (err: any) {
      setErrorMsg(err?.response?.data?.detail || t('common.retry'));
    } finally {
      setSubmitting(false);
    }
  };

  const handleCancelJob = async (jobId: string) => {
    setErrorMsg(null);
    try {
      const updated = await distributionsApi.cancelJob(jobId);
      setJobs((prev) => prev.map((j) => (j.id === jobId ? updated : j)));
    } catch (err: any) {
      setErrorMsg(err?.response?.data?.detail || t('common.retry'));
    }
  };

  const handleViewDeliveries = async (job: DistributionJobItem) => {
    setSelectedJob(job);
    setErrorMsg(null);
    try {
      const res = await distributionsApi.getJobDeliveries(job.id);
      const list = Array.isArray(res) ? res : res.results || [];
      setDeliveries(list);
    } catch (err: any) {
      setErrorMsg(err?.response?.data?.detail || t('common.retry'));
    }
  };

  const handleLoadAttempts = async (jobId: string, deliveryId: string) => {
    try {
      const list = await distributionsApi.getDeliveryAttempts(jobId, deliveryId);
      setAttemptsByDelivery((prev) => ({ ...prev, [deliveryId]: list }));
    } catch {
      // Ignore transient attempt load error
    }
  };

  return (
    <Dialog open={open} onClose={onClose} maxWidth="md" fullWidth>
      <DialogTitle>
        {t('dist.dialogTitle')}
        {campaign ? ` — ${campaign.title}` : ''}
      </DialogTitle>
      <DialogContent dividers>
        {errorMsg && (
          <Alert severity="error" sx={{ mb: 2 }} onClose={() => setErrorMsg(null)}>
            {errorMsg}
          </Alert>
        )}
        {successMsg && (
          <Alert severity="success" sx={{ mb: 2 }} onClose={() => setSuccessMsg(null)}>
            {successMsg}
          </Alert>
        )}

        {/* Channel Selection & Scheduling */}
        <Paper variant="outlined" sx={{ p: 2, mb: 3 }}>
          <Typography variant="subtitle2" fontWeight={700} gutterBottom>
            {t('dist.selectChannels')}
          </Typography>
          {loading ? (
            <CircularProgress size={24} />
          ) : (
            <Grid container spacing={1} sx={{ mb: 2 }}>
              {channels.map((ch) => (
                <Grid item xs={12} sm={6} md={4} key={ch.id}>
                  <FormControlLabel
                    control={
                      <Checkbox
                        size="small"
                        checked={selectedChannelIds.includes(ch.id)}
                        onChange={() => toggleChannel(ch.id)}
                      />
                    }
                    label={
                      <Box>
                        <Typography variant="body2" fontWeight={600}>
                          {ch.name}
                        </Typography>
                        <Typography variant="caption" color="text.secondary">
                          {ch.medium_code || ch.visibility}
                        </Typography>
                      </Box>
                    }
                  />
                </Grid>
              ))}
            </Grid>
          )}

          <Divider sx={{ my: 1.5 }} />

          <Typography variant="subtitle2" fontWeight={700} gutterBottom>
            {t('dist.scheduleMode')}
          </Typography>
          <RadioGroup
            row
            value={timingMode}
            onChange={(e) => setTimingMode(e.target.value as 'NOW' | 'LATER')}
            sx={{ mb: 1.5 }}
          >
            <FormControlLabel value="NOW" control={<Radio size="small" />} label={t('dist.sendNow')} />
            <FormControlLabel value="LATER" control={<Radio size="small" />} label={t('dist.scheduleLater')} />
          </RadioGroup>

          {timingMode === 'LATER' && (
            <TextField
              type="datetime-local"
              size="small"
              label={t('dist.scheduledAt')}
              value={scheduledAt}
              onChange={(e) => setScheduledAt(e.target.value)}
              InputLabelProps={{ shrink: true }}
              sx={{ mb: 2, minWidth: 260 }}
            />
          )}

          <Box>
            <Button
              variant="contained"
              startIcon={timingMode === 'LATER' ? <Calendar size={16} /> : <Send size={16} />}
              disabled={submitting || selectedChannelIds.length === 0}
              onClick={handleLaunchDistribution}
            >
              {t('dist.launchDistribution')}
            </Button>
          </Box>
        </Paper>

        {/* Distribution Jobs List */}
        <Stack direction="row" justifyContent="space-between" alignItems="center" mb={1}>
          <Typography variant="subtitle2" fontWeight={700}>
            {t('dist.jobsTitle')} ({jobs.length})
          </Typography>
          <Button size="small" startIcon={<RefreshCw size={14} />} onClick={loadJobsAndChannels}>
            {t('common.retry')}
          </Button>
        </Stack>

        {jobs.length === 0 ? (
          <Alert severity="info">{t('dist.noJobs')}</Alert>
        ) : (
          <TableContainer component={Paper} variant="outlined" sx={{ mb: 2 }}>
            <Table size="small">
              <TableHead>
                <TableRow>
                  <TableCell>{t('common.status')}</TableCell>
                  <TableCell>{t('dist.totalTargets')}</TableCell>
                  <TableCell>{t('dist.deliveredCount')}</TableCell>
                  <TableCell>{t('dist.failedCount')}</TableCell>
                  <TableCell align="right">{t('common.actions')}</TableCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {jobs.map((job) => (
                  <TableRow key={job.id}>
                    <TableCell>
                      <Chip
                        label={job.status}
                        size="small"
                        color={JOB_STATUS_COLOR[job.status] || 'default'}
                      />
                    </TableCell>
                    <TableCell>{job.total_targets}</TableCell>
                    <TableCell>
                      {job.sent_count > 0
                        ? `${job.delivered_count + job.sent_count} (${job.sent_count} sent)`
                        : job.delivered_count}
                    </TableCell>
                    <TableCell>{job.failed_count}</TableCell>
                    <TableCell align="right">
                      <Stack direction="row" spacing={1} justifyContent="flex-end">
                        <Button size="small" onClick={() => handleViewDeliveries(job)}>
                          {t('dist.viewDeliveries')}
                        </Button>
                        {(job.status === 'QUEUED' || job.status === 'SCHEDULED') && (
                          <Button
                            size="small"
                            color="error"
                            startIcon={<XCircle size={14} />}
                            onClick={() => handleCancelJob(job.id)}
                          >
                            {t('dist.cancelJob')}
                          </Button>
                        )}
                      </Stack>
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </TableContainer>
        )}

        {/* Selected Job Deliveries */}
        {selectedJob && (
          <Box sx={{ mt: 2 }}>
            <Typography variant="subtitle2" fontWeight={700} gutterBottom>
              {t('dist.deliveriesTitle')} ({deliveries.length})
            </Typography>
            <TableContainer component={Paper} variant="outlined">
              <Table size="small">
                <TableHead>
                  <TableRow>
                    <TableCell>{t('common.recipient')}</TableCell>
                    <TableCell>{t('chan.channelMedium')}</TableCell>
                    <TableCell>{t('common.language')}</TableCell>
                    <TableCell>{t('common.status')}</TableCell>
                    <TableCell>{t('dist.attemptCount')}</TableCell>
                    <TableCell align="right">{t('common.actions')}</TableCell>
                  </TableRow>
                </TableHead>
                <TableBody>
                  {deliveries.map((del) => (
                    <React.Fragment key={del.id}>
                      <TableRow>
                        <TableCell>{del.recipient_name || del.recipient_email || 'Target'}</TableCell>
                        <TableCell>{del.medium_code || del.channel_name}</TableCell>
                        <TableCell>{del.delivered_language}</TableCell>
                        <TableCell>
                          <Chip label={del.status} size="small" variant="outlined" />
                        </TableCell>
                        <TableCell>{del.attempt_count}</TableCell>
                        <TableCell align="right">
                          <Button
                            size="small"
                            onClick={() => handleLoadAttempts(selectedJob.id, del.id)}
                          >
                            {t('dist.attemptsTitle')}
                          </Button>
                        </TableCell>
                      </TableRow>
                      {attemptsByDelivery[del.id] && (
                        <TableRow>
                          <TableCell colSpan={6} sx={{ bgcolor: '#FAF0DF' }}>
                            {attemptsByDelivery[del.id].map((att) => (
                              <Typography key={att.id} variant="caption" display="block">
                                #{att.attempt_number}: {att.status} ({att.error_classification})
                                {att.provider_reference ? ` — ${att.provider_reference}` : ''}
                                {att.error_message ? ` — ${att.error_message}` : ''}
                              </Typography>
                            ))}
                          </TableCell>
                        </TableRow>
                      )}
                    </React.Fragment>
                  ))}
                </TableBody>
              </Table>
            </TableContainer>
          </Box>
        )}
      </DialogContent>
      <DialogActions>
        <Button onClick={onClose}>{t('common.close')}</Button>
      </DialogActions>
    </Dialog>
  );
};
