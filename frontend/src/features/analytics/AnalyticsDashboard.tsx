import React, { useEffect, useState, useCallback } from 'react';
import {
  Box,
  Grid,
  Card,
  CardContent,
  Typography,
  FormControl,
  InputLabel,
  Select,
  MenuItem,
  TextField,
  Button,
  Alert,
  Chip,
  Stack,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Paper,
} from '@mui/material';
import {
  ResponsiveContainer,
  LineChart,
  Line,
  BarChart,
  Bar,
  PieChart,
  Pie,
  Cell,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
} from 'recharts';
import { BarChart3, Send, MousePointerClick, MailOpen, MessageSquareHeart, RotateCcw } from 'lucide-react';
import { PageHeader } from '@/components/PageHeader';
import { LoadingState } from '@/components/LoadingState';
import { EmptyState } from '@/components/EmptyState';
import { analyticsApi, CampaignAnalyticsResponse } from '@/api/analytics';
import { campaignsApi } from '@/api/campaigns';
import { Campaign } from '@/types/campaign';
import { useI18n } from '@/i18n';
import { useAppSelector } from '@/app/hooks';

const SENTIMENT_COLORS = {
  positive: '#16a34a',
  neutral: '#73A5CA',
  negative: '#dc2626',
};

const MEDIUM_DISPLAY_LABELS: Record<string, string> = {
  EMAIL: 'Email',
  SMS: 'SMS',
  WHATSAPP: 'WhatsApp',
  PUSH: 'Push',
  WEB_BROADCAST: 'Web Broadcast',
  PUBLISHING: 'Publishing',
};

export const AnalyticsDashboard: React.FC = () => {
  const { t, languageMeta } = useI18n();
  const { activeOrganization } = useAppSelector((state) => state.auth);

  const [campaigns, setCampaigns] = useState<Campaign[]>([]);
  const [selectedCampaignId, setSelectedCampaignId] = useState<string>('');
  const [startDate, setStartDate] = useState<string>('');
  const [endDate, setEndDate] = useState<string>('');

  const [data, setData] = useState<CampaignAnalyticsResponse | null>(null);
  const [isLoading, setIsLoading] = useState<boolean>(true);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  useEffect(() => {
    setSelectedCampaignId('');
    let active = true;
    campaignsApi
      .list()
      .then((res) => {
        if (!active) return;
        setCampaigns(res.results || []);
      })
      .catch(() => {
        // Keep campaign filter gracefully empty if list fails
      });
    return () => {
      active = false;
    };
  }, [activeOrganization?.id]);

  const loadAnalytics = useCallback(async () => {
    if (startDate && endDate && startDate > endDate) {
      setErrorMsg(t('analytics.invalidDateRange'));
      setIsLoading(false);
      return;
    }
    setIsLoading(true);
    setErrorMsg(null);
    try {
      const res = await analyticsApi.getAnalytics({
        campaignId: selectedCampaignId || undefined,
        startDate: startDate || undefined,
        endDate: endDate || undefined,
      });
      setData(res);
    } catch {
      setErrorMsg(t('analytics.loadError'));
    } finally {
      setIsLoading(false);
    }
  }, [activeOrganization?.id, selectedCampaignId, startDate, endDate, t]);

  useEffect(() => {
    loadAnalytics();
  }, [loadAnalytics]);

  const handleResetFilters = () => {
    setSelectedCampaignId('');
    setStartDate('');
    setEndDate('');
    setErrorMsg(null);
  };

  const hasAnyData = Boolean(
    data &&
      (data.delivery_metrics.total_intended > 0 ||
        data.engagement_metrics.total_events > 0 ||
        data.feedback_sentiment.total_feedback > 0)
  );

  const sentimentPieData = data
    ? [
        { name: t('analytics.positive'), value: data.feedback_sentiment.sentiment.positive, color: SENTIMENT_COLORS.positive },
        { name: t('analytics.neutral'), value: data.feedback_sentiment.sentiment.neutral, color: SENTIMENT_COLORS.neutral },
        { name: t('analytics.negative'), value: data.feedback_sentiment.sentiment.negative, color: SENTIMENT_COLORS.negative },
      ].filter((item) => item.value > 0)
    : [];

  const channelChartData = data
    ? data.channel_reach.map((ch) => ({
        ...ch,
        medium_label: MEDIUM_DISPLAY_LABELS[ch.medium_code] || ch.channel_name || ch.medium_code,
      }))
    : [];

  return (
    <Box dir={languageMeta.dir}>
      <PageHeader
        title={t('analytics.title')}
        subtitle={`${activeOrganization?.name || 'LingoCast'} — ${t('analytics.subtitle')}`}
        action={
          <Button
            variant="outlined"
            size="small"
            startIcon={<RotateCcw size={16} />}
            onClick={handleResetFilters}
            sx={{
              '& .MuiButton-startIcon': {
                marginInlineEnd: 1,
                marginInlineStart: -0.5,
                marginRight: 0,
                marginLeft: 0,
              },
            }}
          >
            {t('analytics.clearFilters')}
          </Button>
        }
      />

      {/* Filter Bar */}
      <Card sx={{ mb: 3 }}>
        <CardContent>
          <Grid container spacing={2} alignItems="center">
            <Grid item xs={12} md={4}>
              <FormControl fullWidth size="small">
                <InputLabel id="analytics-campaign-label">{t('analytics.campaignFilter')}</InputLabel>
                <Select
                  labelId="analytics-campaign-label"
                  value={selectedCampaignId}
                  label={t('analytics.campaignFilter')}
                  onChange={(e) => setSelectedCampaignId(e.target.value)}
                >
                  <MenuItem value="">{t('analytics.allCampaigns')}</MenuItem>
                  {campaigns.map((camp) => (
                    <MenuItem key={camp.id} value={camp.id}>
                      {camp.title}
                    </MenuItem>
                  ))}
                </Select>
              </FormControl>
            </Grid>
            <Grid item xs={12} sm={6} md={4}>
              <TextField
                label={t('analytics.startDate')}
                type="date"
                size="small"
                fullWidth
                InputLabelProps={{ shrink: true }}
                value={startDate}
                onChange={(e) => setStartDate(e.target.value)}
              />
            </Grid>
            <Grid item xs={12} sm={6} md={4}>
              <TextField
                label={t('analytics.endDate')}
                type="date"
                size="small"
                fullWidth
                InputLabelProps={{ shrink: true }}
                value={endDate}
                onChange={(e) => setEndDate(e.target.value)}
              />
            </Grid>
          </Grid>
        </CardContent>
      </Card>

      {errorMsg && (
        <Alert
          severity="error"
          sx={{ mb: 3 }}
          action={
            <Button size="small" onClick={loadAnalytics}>
              {t('common.retry')}
            </Button>
          }
        >
          {errorMsg}
        </Alert>
      )}

      {isLoading ? (
        <LoadingState message={t('common.loading')} />
      ) : !data || !hasAnyData ? (
        <EmptyState
          icon={<BarChart3 size={48} />}
          title={t('analytics.emptyTitle')}
          description={t('analytics.emptyDesc')}
        />
      ) : (
        <Stack spacing={3}>
          {/* KPI Summary Cards */}
          <Grid container spacing={2.5}>
            <Grid item xs={12} sm={6} md={3}>
              <Card sx={{ height: '100%' }}>
                <CardContent>
                  <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 1 }}>
                    <Typography variant="body2" color="text.secondary">
                      {t('analytics.deliverySuccessRate')}
                    </Typography>
                    <Send size={20} color="#2A1A0E" />
                  </Box>
                  <Typography variant="h4" fontWeight={700}>
                    {data.delivery_metrics.delivery_success_rate}%
                  </Typography>
                  <Typography variant="caption" color="text.secondary" display="block">
                    {data.delivery_metrics.delivered_count} / {data.delivery_metrics.denominator} {t('analytics.deliveredOfIntended')}
                  </Typography>
                  {data.delivery_metrics.simulated_only && (
                    <Chip label={t('analytics.simulatedBadge')} size="small" variant="outlined" sx={{ mt: 1 }} />
                  )}
                </CardContent>
              </Card>
            </Grid>

            <Grid item xs={12} sm={6} md={3}>
              <Card sx={{ height: '100%' }}>
                <CardContent>
                  <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 1 }}>
                    <Typography variant="body2" color="text.secondary">
                      {t('analytics.openRate')}
                    </Typography>
                    <MailOpen size={20} color="#73A5CA" />
                  </Box>
                  <Typography variant="h4" fontWeight={700}>
                    {data.engagement_metrics.open_rate}%
                  </Typography>
                  <Typography variant="caption" color="text.secondary" display="block">
                    {data.engagement_metrics.unique_opens} / {data.engagement_metrics.open_rate_denominator} {t('analytics.uniqueOpensOfDelivered')}
                  </Typography>
                </CardContent>
              </Card>
            </Grid>

            <Grid item xs={12} sm={6} md={3}>
              <Card sx={{ height: '100%' }}>
                <CardContent>
                  <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 1 }}>
                    <Typography variant="body2" color="text.secondary">
                      {t('analytics.clickThroughRate')}
                    </Typography>
                    <MousePointerClick size={20} color="#2A1A0E" />
                  </Box>
                  <Typography variant="h4" fontWeight={700}>
                    {data.engagement_metrics.click_through_rate}%
                  </Typography>
                  <Typography variant="caption" color="text.secondary" display="block">
                    {data.engagement_metrics.unique_clicks} / {data.engagement_metrics.ctr_denominator} {t('analytics.uniqueClicksOfDelivered')}
                  </Typography>
                </CardContent>
              </Card>
            </Grid>

            <Grid item xs={12} sm={6} md={3}>
              <Card sx={{ height: '100%' }}>
                <CardContent>
                  <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 1 }}>
                    <Typography variant="body2" color="text.secondary">
                      {t('analytics.responsesParticipation')}
                    </Typography>
                    <MessageSquareHeart size={20} color="#2A1A0E" />
                  </Box>
                  <Typography variant="h4" fontWeight={700}>
                    {data.engagement_metrics.responses + data.engagement_metrics.participations}
                  </Typography>
                  <Typography variant="caption" color="text.secondary" display="block">
                    {t('analytics.responses')}: {data.engagement_metrics.responses} · {t('analytics.participations')}: {data.engagement_metrics.participations}
                  </Typography>
                  <Typography variant="caption" color="text.secondary" display="block">
                    {t('analytics.uniqueEngaged')}: {data.engagement_metrics.unique_engaged_recipients}
                  </Typography>
                </CardContent>
              </Card>
            </Grid>
          </Grid>

          {/* Engagement Trends & Feedback Sentiment */}
          <Grid container spacing={3}>
            <Grid item xs={12} lg={8}>
              <Card sx={{ height: '100%' }}>
                <CardContent>
                  <Typography variant="h6" fontWeight={600} gutterBottom>
                    {t('analytics.engagementTrendsTitle')}
                  </Typography>
                  {data.engagement_trends.length === 0 ? (
                    <Typography variant="body2" color="text.secondary" sx={{ py: 4 }}>
                      {t('analytics.noTrendData')}
                    </Typography>
                  ) : (
                    <Box sx={{ width: '100%', height: 280 }}>
                      <ResponsiveContainer width="100%" height="100%">
                        <LineChart data={data.engagement_trends} margin={{ top: 16, right: 20, left: 4, bottom: 8 }}>
                          <CartesianGrid strokeDasharray="3 3" />
                          <XAxis dataKey="date" padding={{ left: 12, right: 12 }} />
                          <YAxis allowDecimals={false} />
                          <Tooltip />
                          <Legend />
                          <Line type="monotone" dataKey="OPEN" name={t('analytics.opens')} stroke="#73A5CA" strokeWidth={2} />
                          <Line type="monotone" dataKey="CLICK" name={t('analytics.clicks')} stroke="#FFCB56" strokeWidth={2} />
                          <Line type="monotone" dataKey="PARTICIPATION" name={t('analytics.participations')} stroke="#2A1A0E" strokeWidth={2} />
                          <Line type="monotone" dataKey="RESPONSE" name={t('analytics.responses')} stroke="#16a34a" strokeWidth={2} />
                        </LineChart>
                      </ResponsiveContainer>
                    </Box>
                  )}
                </CardContent>
              </Card>
            </Grid>

            <Grid item xs={12} lg={4}>
              <Card sx={{ height: '100%' }}>
                <CardContent>
                  <Typography variant="h6" fontWeight={600} gutterBottom>
                    {t('analytics.sentimentTitle')}
                  </Typography>
                  <Typography variant="caption" color="text.secondary" display="block" sx={{ mb: 1.5 }}>
                    {t('analytics.sentimentCoverage')}: {data.feedback_sentiment.sentiment.coverage_pct}% ({data.feedback_sentiment.sentiment.completed_count}/{data.feedback_sentiment.total_feedback})
                  </Typography>
                  {sentimentPieData.length === 0 ? (
                    <Typography variant="body2" color="text.secondary" sx={{ py: 4 }}>
                      {t('analytics.noCompletedSentiment')}
                    </Typography>
                  ) : (
                    <Box sx={{ width: '100%', height: 220 }}>
                      <ResponsiveContainer width="100%" height="100%">
                        <PieChart>
                          <Pie data={sentimentPieData} dataKey="value" nameKey="name" cx="50%" cy="50%" outerRadius={68} paddingAngle={2} label>
                            {sentimentPieData.map((entry) => (
                              <Cell key={entry.name} fill={entry.color} />
                            ))}
                          </Pie>
                          <Tooltip />
                          <Legend />
                        </PieChart>
                      </ResponsiveContainer>
                    </Box>
                  )}
                  <Stack direction="row" spacing={1} flexWrap="wrap" useFlexGap sx={{ mt: 1.5 }}>
                    <Chip label={`${t('analytics.pendingAnalysis')}: ${data.feedback_sentiment.sentiment.pending}`} size="small" variant="outlined" />
                    <Chip label={`${t('analytics.skippedAnalysis')}: ${data.feedback_sentiment.sentiment.skipped}`} size="small" variant="outlined" />
                    <Chip label={`${t('analytics.failedAnalysis')}: ${data.feedback_sentiment.sentiment.failed}`} size="small" variant="outlined" color="error" />
                  </Stack>
                </CardContent>
              </Card>
            </Grid>
          </Grid>

          {/* Channel-wise Reach */}
          <Card>
            <CardContent>
              <Typography variant="h6" fontWeight={600} gutterBottom>
                {t('analytics.channelReachTitle')}
              </Typography>
              {data.channel_reach.length === 0 ? (
                <Typography variant="body2" color="text.secondary">
                  {t('analytics.noChannelData')}
                </Typography>
              ) : (
                <Grid container spacing={3}>
                  <Grid item xs={12} lg={6}>
                    <Box sx={{ width: '100%', height: 260 }}>
                      <ResponsiveContainer width="100%" height="100%">
                        <BarChart data={channelChartData} margin={{ top: 12, right: 16, left: 4, bottom: 8 }}>
                          <CartesianGrid strokeDasharray="3 3" />
                          <XAxis dataKey="medium_label" />
                          <YAxis allowDecimals={false} />
                          <Tooltip />
                          <Legend />
                          <Bar dataKey="intended_count" name={t('analytics.intended')} fill="#FFCB56" />
                          <Bar dataKey="delivered_count" name={t('analytics.delivered')} fill="#73A5CA" />
                          <Bar dataKey="failed_count" name={t('analytics.failed')} fill="#dc2626" />
                        </BarChart>
                      </ResponsiveContainer>
                    </Box>
                  </Grid>
                  <Grid item xs={12} lg={6}>
                    <TableContainer component={Paper} variant="outlined">
                      <Table size="small">
                        <TableHead>
                          <TableRow>
                            <TableCell>{t('analytics.channelCol')}</TableCell>
                            <TableCell align="right">{t('analytics.intended')}</TableCell>
                            <TableCell align="right">{t('analytics.delivered')}</TableCell>
                            <TableCell align="right">{t('analytics.failed')}</TableCell>
                            <TableCell align="right">{t('analytics.opens')}</TableCell>
                          </TableRow>
                        </TableHead>
                        <TableBody>
                          {data.channel_reach.map((ch) => (
                            <TableRow key={ch.channel_id}>
                              <TableCell>{ch.channel_name}</TableCell>
                              <TableCell align="right">{ch.intended_count}</TableCell>
                              <TableCell align="right">{ch.delivered_count}</TableCell>
                              <TableCell align="right">{ch.failed_count}</TableCell>
                              <TableCell align="right">{ch.open_count}</TableCell>
                            </TableRow>
                          ))}
                        </TableBody>
                      </Table>
                    </TableContainer>
                  </Grid>
                </Grid>
              )}
            </CardContent>
          </Card>

          {/* Language-wise Analytics */}
          <Card>
            <CardContent>
              <Typography variant="h6" fontWeight={600} gutterBottom>
                {t('analytics.languageAnalyticsTitle')}
              </Typography>
              <Typography variant="caption" color="text.secondary" display="block" sx={{ mb: 2 }}>
                {t('analytics.languageSourceNote')}
              </Typography>
              {data.language_analytics.items.length === 0 ? (
                <Typography variant="body2" color="text.secondary">
                  {t('analytics.noLanguageData')}
                </Typography>
              ) : (
                <TableContainer component={Paper} variant="outlined">
                  <Table size="small">
                    <TableHead>
                      <TableRow>
                        <TableCell>{t('analytics.languageCol')}</TableCell>
                        <TableCell align="right">{t('analytics.intended')}</TableCell>
                        <TableCell align="right">{t('analytics.delivered')}</TableCell>
                        <TableCell align="right">{t('analytics.feedbackCount')}</TableCell>
                        <TableCell align="right">{t('analytics.positive')}</TableCell>
                        <TableCell align="right">{t('analytics.neutral')}</TableCell>
                        <TableCell align="right">{t('analytics.negative')}</TableCell>
                      </TableRow>
                    </TableHead>
                    <TableBody>
                      {data.language_analytics.items.map((lang) => (
                        <TableRow key={lang.language}>
                          <TableCell>
                            {lang.language_name} ({lang.language})
                          </TableCell>
                          <TableCell align="right">{lang.intended_deliveries}</TableCell>
                          <TableCell align="right">{lang.delivered_count}</TableCell>
                          <TableCell align="right">{lang.feedback_count}</TableCell>
                          <TableCell align="right">{lang.positive_feedback}</TableCell>
                          <TableCell align="right">{lang.neutral_feedback}</TableCell>
                          <TableCell align="right">{lang.negative_feedback}</TableCell>
                        </TableRow>
                      ))}
                    </TableBody>
                  </Table>
                </TableContainer>
              )}
            </CardContent>
          </Card>
        </Stack>
      )}
    </Box>
  );
};
