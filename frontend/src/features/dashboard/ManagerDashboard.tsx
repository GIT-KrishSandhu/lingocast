import React from 'react';
import { Box, Grid, Card, CardContent, Typography, Button } from '@mui/material';
import { PageHeader } from '@/components/PageHeader';
import { Megaphone, Users, PieChart, PlusCircle } from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import { useAppSelector } from '@/app/hooks';
import { useI18n } from '@/i18n';

export const ManagerDashboard: React.FC = () => {
  const navigate = useNavigate();
  const { activeOrganization } = useAppSelector((state) => state.auth);
  const { t } = useI18n();

  return (
    <Box>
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
          <Card>
            <CardContent>
              <Typography variant="body2" color="text.secondary">
                {t('dash.draftCampaigns')}
              </Typography>
              <Typography variant="h4" fontWeight={700} sx={{ my: 1 }}>
                0
              </Typography>
              <Typography variant="caption" color="text.secondary">
                {t('camp.title')}
              </Typography>
            </CardContent>
          </Card>
        </Grid>

        <Grid item xs={12} sm={6} md={3}>
          <Card>
            <CardContent>
              <Typography variant="body2" color="text.secondary">
                {t('dash.pendingApprovals')}
              </Typography>
              <Typography variant="h4" fontWeight={700} sx={{ my: 1 }}>
                0
              </Typography>
              <Typography variant="caption" color="warning.main">
                {t('dash.reviewCampaigns')}
              </Typography>
            </CardContent>
          </Card>
        </Grid>

        <Grid item xs={12} sm={6} md={3}>
          <Card>
            <CardContent>
              <Typography variant="body2" color="text.secondary">
                {t('dash.approvedCampaigns')}
              </Typography>
              <Typography variant="h4" fontWeight={700} sx={{ my: 1 }}>
                0
              </Typography>
              <Typography variant="caption" color="success.main">
                {t('dash.activeCampaigns')}
              </Typography>
            </CardContent>
          </Card>
        </Grid>

        <Grid item xs={12} sm={6} md={3}>
          <Card>
            <CardContent>
              <Typography variant="body2" color="text.secondary">
                {t('dash.savedSegments')}
              </Typography>
              <Typography variant="h4" fontWeight={700} sx={{ my: 1 }}>
                0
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
              <Box sx={{ display: 'flex', gap: 2 }}>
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
                  {t('dash.openSegments')}
                </Button>
              </Box>
            </CardContent>
          </Card>
        </Grid>

        <Grid item xs={12} md={6}>
          <Card sx={{ height: '100%' }}>
            <CardContent>
              <Typography variant="h6" gutterBottom fontWeight={600}>
                {t('dash.campaignPipeline')}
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

