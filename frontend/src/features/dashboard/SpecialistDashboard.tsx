import React, { useEffect, useState } from 'react';
import { Box, Grid, Card, CardContent, Typography, Button, Alert, Stack, Chip } from '@mui/material';
import { PageHeader } from '@/components/PageHeader';
import { FileText, Languages, Sparkles, Megaphone } from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import { useAppSelector } from '@/app/hooks';
import { templatesApi } from '@/api/templates';
import { campaignsApi } from '@/api/campaigns';
import { Campaign } from '@/types/campaign';
import { useI18n } from '@/i18n';
import { SUPPORTED_LANGUAGES } from '@/i18n/languages';

export const SpecialistDashboard: React.FC = () => {
  const navigate = useNavigate();
  const { activeOrganization } = useAppSelector((state) => state.auth);
  const { t } = useI18n();
  const [templateCount, setTemplateCount] = useState(0);
  const [assignedCampaigns, setAssignedCampaigns] = useState<Campaign[]>([]);

  useEffect(() => {
    let active = true;
    Promise.all([templatesApi.list(), campaignsApi.list()])
      .then(([tplRes, campRes]) => {
        if (!active) return;
        setTemplateCount(tplRes.count ?? (tplRes.results?.length || 0));
        setAssignedCampaigns(campRes.results || []);
      })
      .catch(() => {
        // Silent dashboard metric fallback if API unavailable in unit test
      });
    return () => {
      active = false;
    };
  }, [activeOrganization?.id]);

  return (
    <Box>
      <PageHeader
        title={t('dash.specialistStudio')}
        subtitle={`Multilingual templates, placeholders, and content preparation for ${activeOrganization?.name}.`}
        action={
          <Stack direction="row" spacing={1.5}>
            <Button
              variant="outlined"
              startIcon={<Megaphone size={18} />}
              onClick={() => navigate('/app/campaigns')}
            >
              {t('dash.assignedCampaigns')}
            </Button>
            <Button
              variant="contained"
              color="primary"
              startIcon={<FileText size={18} />}
              onClick={() => navigate('/app/templates')}
            >
              {t('nav.templates')}
            </Button>
          </Stack>
        }
      />

      <Alert severity="info" sx={{ mb: 3 }}>
        As a Communication Specialist, you can create and curate reusable templates and prepare, translate, analyze, and submit content for campaigns assigned to you. Campaign approval and content approval are managed by Administrators and Campaign Managers.
      </Alert>

      <Grid container spacing={3} sx={{ mb: 4 }}>
        <Grid item xs={12} sm={4}>
          <Card>
            <CardContent>
              <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 1 }}>
                <Typography variant="body2" color="text.secondary">
                  {t('dash.reusableTemplates')}
                </Typography>
                <FileText size={20} color="#2A1A0E" />
              </Box>
              <Typography variant="h4" fontWeight={700}>
                {templateCount}
              </Typography>
              <Typography variant="caption" color="text.secondary">
                Curated template library
              </Typography>
            </CardContent>
          </Card>
        </Grid>

        <Grid item xs={12} sm={4}>
          <Card>
            <CardContent>
              <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 1 }}>
                <Typography variant="body2" color="text.secondary">
                  {t('dash.languageVariants')}
                </Typography>
                <Languages size={20} color="#2A1A0E" />
              </Box>
              <Typography variant="h4" fontWeight={700}>
                {SUPPORTED_LANGUAGES.length}
              </Typography>
              <Typography variant="caption" color="text.secondary">
                Supported Indian languages (including Urdu)
              </Typography>
            </CardContent>
          </Card>
        </Grid>

        <Grid item xs={12} sm={4}>
          <Card>
            <CardContent>
              <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 1 }}>
                <Typography variant="body2" color="text.secondary">
                  {t('dash.assignedCampaigns')}
                </Typography>
                <Sparkles size={20} color="#2A1A0E" />
              </Box>
              <Typography variant="h4" fontWeight={700}>
                {assignedCampaigns.length}
              </Typography>
              <Typography variant="caption" color="text.secondary">
                {assignedCampaigns.length > 0 ? 'Ready for content preparation' : 'Awaiting assignment'}
              </Typography>
            </CardContent>
          </Card>
        </Grid>
      </Grid>

      <Grid container spacing={3}>
        <Grid item xs={12} md={6}>
          <Card sx={{ height: '100%' }}>
            <CardContent>
              <Typography variant="h6" gutterBottom fontWeight={600}>
                Assigned Campaigns & AI Content Studio
              </Typography>
              {assignedCampaigns.length === 0 ? (
                <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
                  No campaigns are currently assigned to you. Once an Administrator or Campaign Manager assigns you to a campaign, it will appear here.
                </Typography>
              ) : (
                <Stack spacing={1.5} sx={{ mb: 2 }}>
                  {assignedCampaigns.slice(0, 4).map((camp) => (
                    <Box key={camp.id} sx={{ p: 1.5, borderRadius: 1, border: '1px solid', borderColor: 'divider', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                      <Box>
                        <Typography variant="subtitle2" fontWeight={600}>
                          {camp.title}
                        </Typography>
                        <Typography variant="caption" color="text.secondary">
                          {camp.campaign_type} • {camp.contents?.length || 0} content variant(s)
                        </Typography>
                      </Box>
                      <Chip label={camp.status} size="small" color="primary" variant="outlined" />
                    </Box>
                  ))}
                </Stack>
              )}
              <Button
                variant="contained"
                startIcon={<Megaphone size={16} />}
                onClick={() => navigate('/app/campaigns')}
              >
                Open Assigned Campaigns
              </Button>
            </CardContent>
          </Card>
        </Grid>

        <Grid item xs={12} md={6}>
          <Card sx={{ height: '100%' }}>
            <CardContent>
              <Typography variant="h6" gutterBottom fontWeight={600}>
                Template Library Integration
              </Typography>
              <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
                Selecting a reusable template creates an independent copy for your campaign. Subsequent edits to the template library will not alter your campaign content.
              </Typography>
              <Button
                variant="outlined"
                startIcon={<FileText size={16} />}
                onClick={() => navigate('/app/templates')}
              >
                Open Template Library
              </Button>
            </CardContent>
          </Card>
        </Grid>
      </Grid>
    </Box>
  );
};
