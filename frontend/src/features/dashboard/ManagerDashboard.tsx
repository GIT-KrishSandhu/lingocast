import React, { useEffect, useState } from 'react';
import { Box, Grid, Card, CardContent, Typography, Button } from '@mui/material';
import { PageHeader } from '@/components/PageHeader';
import { Megaphone, Users, PieChart, PlusCircle } from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import { useAppSelector } from '@/app/hooks';
import { useI18n } from '@/i18n';
import { campaignsApi } from '@/api/campaigns';
import { segmentsApi } from '@/api/segments';

interface ManagerMetrics {
  draftCount: number | null;
  pendingReviewCount: number | null;
  approvedActiveCount: number | null;
  segmentsCount: number | null;
}

export const ManagerDashboard: React.FC = () => {
  const navigate = useNavigate();
  const { activeOrganization } = useAppSelector((state) => state.auth);
  const { t, languageMeta } = useI18n();

  const [isLoading, setIsLoading] = useState(true);
  const [metrics, setMetrics] = useState<ManagerMetrics>({
    draftCount: null,
    pendingReviewCount: null,
    approvedActiveCount: null,
    segmentsCount: null,
  });

  useEffect(() => {
    if (!activeOrganization?.id) return;
    let active = true;
    setIsLoading(true);

    Promise.allSettled([
      campaignsApi.list(),
      segmentsApi.list({ page_size: 1 }),
    ]).then(([campRes, segRes]) => {
      if (!active) return;
      let draftCount: number | null = null;
      let pendingReviewCount: number | null = null;
      let approvedActiveCount: number | null = null;
      if (campRes.status === 'fulfilled') {
        const list = campRes.value.results || [];
        draftCount = list.filter((c) => c.status === 'DRAFT').length;
        pendingReviewCount = list.filter((c) => c.status === 'IN_REVIEW').length;
        approvedActiveCount = list.filter((c) =>
          ['APPROVED', 'SCHEDULED', 'RUNNING'].includes(c.status)
        ).length;
      }
      const segmentsCount =
        segRes.status === 'fulfilled'
          ? (segRes.value.count ?? segRes.value.results?.length ?? 0)
          : null;

      setMetrics({
        draftCount,
        pendingReviewCount,
        approvedActiveCount,
        segmentsCount,
      });
      setIsLoading(false);
    });

    return () => {
      active = false;
    };
  }, [activeOrganization?.id]);

  const formatMetric = (val: number | null) => (isLoading ? '—' : val !== null ? String(val) : '—');

  return (
    <Box dir={languageMeta.dir}>
      <PageHeader
        title={t('dash.managerWorkspace')}
        subtitle={`${t('dash.managerSubtitle')} (${activeOrganization?.name || 'LingoCast'})`}
        action={
          <Button
            variant="contained"
            color="primary"
            startIcon={<PlusCircle size={18} />}
            onClick={() => navigate('/app/campaigns')}
          >
            {t('dash.createCampaign')}
          </Button>
        }
      />

      {/* Campaign Lifecycle Metric Cards */}
      <Grid container spacing={3} sx={{ mb: 4 }}>
        <Grid item xs={12} sm={6} md={3}>
          <Card sx={{ height: '100%' }}>
            <CardContent>
              <Typography variant="body2" color="text.secondary">
                {t('dash.draftCampaigns')}
              </Typography>
              <Typography variant="h4" fontWeight={700} sx={{ my: 1 }}>
                {formatMetric(metrics.draftCount)}
              </Typography>
              <Typography variant="caption" color="text.secondary">
                {t('camp.title')}
              </Typography>
            </CardContent>
          </Card>
        </Grid>

        <Grid item xs={12} sm={6} md={3}>
          <Card sx={{ height: '100%' }}>
            <CardContent>
              <Typography variant="body2" color="text.secondary">
                {t('dash.pendingApprovals')}
              </Typography>
              <Typography variant="h4" fontWeight={700} sx={{ my: 1 }}>
                {formatMetric(metrics.pendingReviewCount)}
              </Typography>
              <Typography variant="caption" color="warning.main">
                {t('dash.reviewCampaigns')}
              </Typography>
            </CardContent>
          </Card>
        </Grid>

        <Grid item xs={12} sm={6} md={3}>
          <Card sx={{ height: '100%' }}>
            <CardContent>
              <Typography variant="body2" color="text.secondary">
                {t('dash.approvedCampaigns')}
              </Typography>
              <Typography variant="h4" fontWeight={700} sx={{ my: 1 }}>
                {formatMetric(metrics.approvedActiveCount)}
              </Typography>
              <Typography variant="caption" color="success.main">
                {t('dash.approvedScheduledRunning')}
              </Typography>
            </CardContent>
          </Card>
        </Grid>

        <Grid item xs={12} sm={6} md={3}>
          <Card sx={{ height: '100%' }}>
            <CardContent>
              <Typography variant="body2" color="text.secondary">
                {t('dash.savedSegments')}
              </Typography>
              <Typography variant="h4" fontWeight={700} sx={{ my: 1 }}>
                {formatMetric(metrics.segmentsCount)}
              </Typography>
              <Typography variant="caption" color="text.secondary">
                {t('seg.title')}
              </Typography>
            </CardContent>
          </Card>
        </Grid>
      </Grid>

      {/* Core Workflow Links */}
      <Grid container spacing={3}>
        <Grid item xs={12} md={6}>
          <Card sx={{ height: '100%' }}>
            <CardContent>
              <Typography variant="h6" gutterBottom fontWeight={600}>
                {t('dash.audienceTargeting')}
              </Typography>
              <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
                {t('seg.subtitle')}
              </Typography>
              <Box sx={{ display: 'flex', gap: 1.5, flexWrap: 'wrap' }}>
                <Button
                  variant="outlined"
                  startIcon={<Users size={16} />}
                  onClick={() => navigate('/app/audience')}
                >
                  {t('dash.manageAudience')}
                </Button>
                <Button
                  variant="outlined"
                  startIcon={<PieChart size={16} />}
                  onClick={() => navigate('/app/segments')}
                >
                  {t('nav.segments')}
                </Button>
              </Box>
            </CardContent>
          </Card>
        </Grid>

        <Grid item xs={12} md={6}>
          <Card sx={{ height: '100%' }}>
            <CardContent>
              <Typography variant="h6" gutterBottom fontWeight={600}>
                {t('nav.campaigns')}
              </Typography>
              <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
                {t('camp.subtitle')}
              </Typography>
              <Button
                variant="outlined"
                startIcon={<Megaphone size={16} />}
                onClick={() => navigate('/app/campaigns')}
              >
                {t('dash.openCampaigns')}
              </Button>
            </CardContent>
          </Card>
        </Grid>
      </Grid>
    </Box>
  );
};
