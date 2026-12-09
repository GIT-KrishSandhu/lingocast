import React, { useEffect, useState } from 'react';
import { Box, Grid, Card, CardContent, Typography, Button, Alert } from '@mui/material';
import { PageHeader } from '@/components/PageHeader';
import { Users, Megaphone, FileText, UserCog, CheckCircle, BarChart3 } from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import { useAppSelector } from '@/app/hooks';
import { useI18n } from '@/i18n';
import { audienceApi } from '@/api/audience';
import { campaignsApi } from '@/api/campaigns';
import { templatesApi } from '@/api/templates';
import { organizationsApi } from '@/api/organizations';
import { tokens } from '@/theme/tokens';

interface AdminMetrics {
  audienceCount: number | null;
  activeCampaignsCount: number | null;
  pendingReviewCount: number | null;
  templatesCount: number | null;
  staffCount: number | null;
}

export const AdminDashboard: React.FC = () => {
  const navigate = useNavigate();
  const { activeOrganization } = useAppSelector((state) => state.auth);
  const { t, languageMeta } = useI18n();

  const [isLoading, setIsLoading] = useState(true);
  const [metrics, setMetrics] = useState<AdminMetrics>({
    audienceCount: null,
    activeCampaignsCount: null,
    pendingReviewCount: null,
    templatesCount: null,
    staffCount: null,
  });

  useEffect(() => {
    if (!activeOrganization?.id) return;
    let active = true;
    setIsLoading(true);

    Promise.allSettled([
      audienceApi.list({ page_size: 1 }),
      campaignsApi.list(),
      templatesApi.list(),
      organizationsApi.listStaff(activeOrganization.id),
    ]).then(([audRes, campRes, tplRes, staffRes]) => {
      if (!active) return;
      const audienceCount =
        audRes.status === 'fulfilled'
          ? (audRes.value.count ?? audRes.value.results?.length ?? 0)
          : null;

      let activeCampaignsCount: number | null = null;
      let pendingReviewCount: number | null = null;
      if (campRes.status === 'fulfilled') {
        const list = campRes.value.results || [];
        activeCampaignsCount = list.filter((c) =>
          ['APPROVED', 'SCHEDULED', 'RUNNING'].includes(c.status)
        ).length;
        pendingReviewCount = list.filter((c) => c.status === 'IN_REVIEW').length;
      }

      const templatesCount =
        tplRes.status === 'fulfilled'
          ? (tplRes.value.count ?? tplRes.value.results?.length ?? 0)
          : null;

      const staffCount =
        staffRes.status === 'fulfilled'
          ? staffRes.value.filter((m) => m.status === 'ACTIVE').length
          : null;

      setMetrics({
        audienceCount,
        activeCampaignsCount,
        pendingReviewCount,
        templatesCount,
        staffCount,
      });
      setIsLoading(false);
    });

    return () => {
      active = false;
    };
  }, [activeOrganization?.id]);

  const formatMetric = (val: number | null) => {
    if (isLoading) return '—';
    return val !== null ? String(val) : '—';
  };

  return (
    <Box dir={languageMeta.dir}>
      <PageHeader
        title={`${activeOrganization?.name || 'LingoCast'} — ${t('dash.adminConsole')}`}
        subtitle={t('dash.adminSubtitle')}
        action={
          <Button
            variant="contained"
            color="primary"
            startIcon={<UserCog size={18} />}
            onClick={() => navigate('/app/team')}
          >
            {t('dash.manageTeam')}
          </Button>
        }
      />

      {/* Tenant Isolation Notice */}
      <Alert severity="success" sx={{ mb: 3 }}>
        <strong>{t('dash.tenantIsolationTitle')}</strong> — {activeOrganization?.name} ({t('dash.tenantActive')})
      </Alert>

      {/* Organization-Scoped KPI Cards */}
      <Grid container spacing={3} sx={{ mb: 4 }}>
        <Grid item xs={12} sm={6} md={3}>
          <Card sx={{ height: '100%' }}>
            <CardContent>
              <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 1 }}>
                <Typography variant="body2" color="text.secondary">
                  {t('nav.audience')}
                </Typography>
                <Users size={20} color={tokens.palette.primary.main} />
              </Box>
              <Typography variant="h4" fontWeight={700}>
                {formatMetric(metrics.audienceCount)}
              </Typography>
              <Typography variant="caption" color="text.secondary">
                {t('dash.totalAudience')}
              </Typography>
            </CardContent>
          </Card>
        </Grid>

        <Grid item xs={12} sm={6} md={3}>
          <Card sx={{ height: '100%' }}>
            <CardContent>
              <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 1 }}>
                <Typography variant="body2" color="text.secondary">
                  {t('dash.activeCampaigns')}
                </Typography>
                <Megaphone size={20} color={tokens.palette.primary.main} />
              </Box>
              <Typography variant="h4" fontWeight={700}>
                {formatMetric(metrics.activeCampaignsCount)}
              </Typography>
              <Typography variant="caption" color="text.secondary">
                {t('dash.approvedScheduledRunning')}
              </Typography>
            </CardContent>
          </Card>
        </Grid>

        <Grid item xs={12} sm={6} md={3}>
          <Card sx={{ height: '100%' }}>
            <CardContent>
              <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 1 }}>
                <Typography variant="body2" color="text.secondary">
                  {t('nav.templates')}
                </Typography>
                <FileText size={20} color={tokens.palette.primary.main} />
              </Box>
              <Typography variant="h4" fontWeight={700}>
                {formatMetric(metrics.templatesCount)}
              </Typography>
              <Typography variant="caption" color="text.secondary">
                {t('dash.reusableTemplates')}
              </Typography>
            </CardContent>
          </Card>
        </Grid>

        <Grid item xs={12} sm={6} md={3}>
          <Card sx={{ height: '100%' }}>
            <CardContent>
              <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 1 }}>
                <Typography variant="body2" color="text.secondary">
                  {t('dash.staffMembers')}
                </Typography>
                <UserCog size={20} color={tokens.palette.primary.main} />
              </Box>
              <Typography variant="h4" fontWeight={700}>
                {formatMetric(metrics.staffCount)}
              </Typography>
              <Typography variant="caption" color="text.secondary">
                {t('dash.activeStaffCount')}
              </Typography>
            </CardContent>
          </Card>
        </Grid>
      </Grid>

      {/* Admin Action Center */}
      <Grid container spacing={3}>
        <Grid item xs={12} md={6}>
          <Card sx={{ height: '100%' }}>
            <CardContent sx={{ display: 'flex', flexDirection: 'column', height: '100%', justifyContent: 'space-between' }}>
              <Box>
                <Typography variant="h6" gutterBottom fontWeight={600}>
                  {t('dash.reviewCampaigns')}
                </Typography>
                <Box
                  sx={{
                    p: 3,
                    mt: 1,
                    bgcolor: tokens.palette.background.subtle,
                    borderRadius: 1.5,
                    border: '1px solid',
                    borderColor: 'divider',
                    textAlign: 'center',
                  }}
                >
                  <CheckCircle size={28} color={tokens.palette.text.secondary} style={{ marginBottom: 8 }} />
                  <Typography variant="h5" fontWeight={700}>
                    {formatMetric(metrics.pendingReviewCount)}
                  </Typography>
                  <Typography variant="body2" color="text.secondary">
                    {t('dash.pendingApprovals')}
                  </Typography>
                </Box>
              </Box>
              <Button
                variant="outlined"
                fullWidth
                sx={{ mt: 2 }}
                startIcon={<Megaphone size={16} />}
                onClick={() => navigate('/app/campaigns')}
              >
                {t('dash.openCampaigns')}
              </Button>
            </CardContent>
          </Card>
        </Grid>

        <Grid item xs={12} md={6}>
          <Card sx={{ height: '100%' }}>
            <CardContent>
              <Typography variant="h6" gutterBottom fontWeight={600}>
                {t('dash.quickActions')}
              </Typography>

              <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1.25, mt: 1.5 }}>
                <Button
                  variant="outlined"
                  fullWidth
                  sx={{ justifyContent: 'flex-start', py: 1 }}
                  startIcon={<Users size={18} />}
                  onClick={() => navigate('/app/audience')}
                >
                  {t('dash.manageAudience')}
                </Button>
                <Button
                  variant="outlined"
                  fullWidth
                  sx={{ justifyContent: 'flex-start', py: 1 }}
                  startIcon={<Megaphone size={18} />}
                  onClick={() => navigate('/app/campaigns')}
                >
                  {t('dash.openCampaigns')}
                </Button>
                <Button
                  variant="outlined"
                  fullWidth
                  sx={{ justifyContent: 'flex-start', py: 1 }}
                  startIcon={<FileText size={18} />}
                  onClick={() => navigate('/app/templates')}
                >
                  {t('dash.manageTemplates')}
                </Button>
                <Button
                  variant="outlined"
                  fullWidth
                  sx={{ justifyContent: 'flex-start', py: 1 }}
                  startIcon={<BarChart3 size={18} />}
                  onClick={() => navigate('/app/analytics')}
                >
                  {t('nav.analytics')}
                </Button>
              </Box>
            </CardContent>
          </Card>
        </Grid>
      </Grid>
    </Box>
  );
};
