import React from 'react';
import { Box, Grid, Card, CardContent, Typography, Button, Chip } from '@mui/material';
import { PageHeader } from '@/components/PageHeader';
import { Users, Megaphone, FileText, UserCog, CheckCircle, ShieldCheck } from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import { useAppSelector } from '@/app/hooks';
import { useI18n } from '@/i18n';

export const AdminDashboard: React.FC = () => {
  const navigate = useNavigate();
  const { activeOrganization } = useAppSelector((state) => state.auth);
  const { t } = useI18n();

  return (
    <Box>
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

      {/* Tenant Context Verification Card */}
      <Card sx={{ mb: 3, backgroundColor: '#f0fdf4', borderColor: '#bbf7d0' }}>
        <CardContent sx={{ display: 'flex', alignItems: 'center', gap: 2, py: 2 }}>
          <ShieldCheck size={24} color="#16a34a" />
          <Box sx={{ flex: 1 }}>
            <Typography variant="subtitle2" color="success.dark" fontWeight={600}>
              {t('dash.tenantIsolationTitle')}
            </Typography>
            <Typography variant="body2" color="text.secondary">
              {t('dash.adminSubtitle')} (<strong>{activeOrganization?.name}</strong>)
            </Typography>
          </Box>
          <Chip label={t('dash.tenantActive')} color="success" size="small" variant="outlined" />
        </CardContent>
      </Card>

      {/* High-level Metric Cards */}
      <Grid container spacing={3} sx={{ mb: 4 }}>
        <Grid item xs={12} sm={6} md={3}>
          <Card>
            <CardContent>
              <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 1 }}>
                <Typography variant="body2" color="text.secondary">
                  {t('nav.audience')}
                </Typography>
                <Users size={20} color="#2A1A0E" />
              </Box>
              <Typography variant="h4" fontWeight={700}>
                0
              </Typography>
              <Typography variant="caption" color="text.secondary">
                {t('dash.totalAudience')}
              </Typography>
            </CardContent>
          </Card>
        </Grid>

        <Grid item xs={12} sm={6} md={3}>
          <Card>
            <CardContent>
              <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 1 }}>
                <Typography variant="body2" color="text.secondary">
                  {t('dash.activeCampaigns')}
                </Typography>
                <Megaphone size={20} color="#2A1A0E" />
              </Box>
              <Typography variant="h4" fontWeight={700}>
                0
              </Typography>
              <Typography variant="caption" color="text.secondary">
                {t('dash.pendingApprovals')}
              </Typography>
            </CardContent>
          </Card>
        </Grid>

        <Grid item xs={12} sm={6} md={3}>
          <Card>
            <CardContent>
              <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 1 }}>
                <Typography variant="body2" color="text.secondary">
                  {t('nav.templates')}
                </Typography>
                <FileText size={20} color="#2A1A0E" />
              </Box>
              <Typography variant="h4" fontWeight={700}>
                0
              </Typography>
              <Typography variant="caption" color="text.secondary">
                {t('dash.reusableTemplates')}
              </Typography>
            </CardContent>
          </Card>
        </Grid>

        <Grid item xs={12} sm={6} md={3}>
          <Card>
            <CardContent>
              <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 1 }}>
                <Typography variant="body2" color="text.secondary">
                  {t('dash.staffMembers')}
                </Typography>
                <UserCog size={20} color="#2A1A0E" />
              </Box>
              <Typography variant="h4" fontWeight={700}>
                {t('aud.active')}
              </Typography>
              <Typography variant="caption" color="text.secondary">
                {t('dash.tenantActive')}
              </Typography>
            </CardContent>
          </Card>
        </Grid>
      </Grid>

      {/* Admin Action Center */}
      <Grid container spacing={3}>
        <Grid item xs={12} md={6}>
          <Card sx={{ height: '100%' }}>
            <CardContent>
              <Typography variant="h6" gutterBottom fontWeight={600}>
                {t('dash.reviewCampaigns')}
              </Typography>
              <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
                {t('dash.adminSubtitle')}
              </Typography>
              <Box sx={{ p: 2, bgcolor: '#f8fafc', borderRadius: 1, border: '1px dashed #cbd5e1', textAlign: 'center' }}>
                <CheckCircle size={32} color="#94a3b8" style={{ marginBottom: 8 }} />
                <Typography variant="body2" color="text.secondary">
                  {t('dash.pendingApprovals')}: 0
                </Typography>
              </Box>
            </CardContent>
          </Card>
        </Grid>

        <Grid item xs={12} md={6}>
          <Card sx={{ height: '100%' }}>
            <CardContent>
              <Typography variant="h6" gutterBottom fontWeight={600}>
                {t('dash.quickActions')}
              </Typography>
              <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
                {t('nav.workspace')}
              </Typography>

              <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1.5 }}>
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
                  startIcon={<UserCog size={18} />}
                  onClick={() => navigate('/app/team')}
                >
                  {t('dash.manageTeam')}
                </Button>
              </Box>
            </CardContent>
          </Card>
        </Grid>
      </Grid>
    </Box>
  );
};

