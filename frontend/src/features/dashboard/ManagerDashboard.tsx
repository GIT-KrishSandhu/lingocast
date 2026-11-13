import React from 'react';
import { Box, Grid, Card, CardContent, Typography, Button } from '@mui/material';
import { PageHeader } from '@/components/PageHeader';
import { Megaphone, Users, PieChart, PlusCircle } from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import { useAppSelector } from '@/app/hooks';

export const ManagerDashboard: React.FC = () => {
  const navigate = useNavigate();
  const { activeOrganization } = useAppSelector((state) => state.auth);

  return (
    <Box>
      <PageHeader
        title="Campaign Manager Workspace"
        subtitle={`Planning, segmentation, and campaign lifecycle management for ${activeOrganization?.name}.`}
        action={
          <Button
            variant="contained"
            color="primary"
            startIcon={<PlusCircle size={18} />}
            onClick={() => navigate('/app/campaigns')}
          >
            Create Campaign
          </Button>
        }
      />

      {/* Campaign Lifecycle Metric Cards */}
      <Grid container spacing={3} sx={{ mb: 4 }}>
        <Grid item xs={12} sm={6} md={3}>
          <Card>
            <CardContent>
              <Typography variant="body2" color="text.secondary">
                Draft Campaigns
              </Typography>
              <Typography variant="h4" fontWeight={700} sx={{ my: 1 }}>
                0
              </Typography>
              <Typography variant="caption" color="text.secondary">
                In preparation
              </Typography>
            </CardContent>
          </Card>
        </Grid>

        <Grid item xs={12} sm={6} md={3}>
          <Card>
            <CardContent>
              <Typography variant="body2" color="text.secondary">
                In Review
              </Typography>
              <Typography variant="h4" fontWeight={700} sx={{ my: 1 }}>
                0
              </Typography>
              <Typography variant="caption" color="warning.main">
                Submitted to Admin
              </Typography>
            </CardContent>
          </Card>
        </Grid>

        <Grid item xs={12} sm={6} md={3}>
          <Card>
            <CardContent>
              <Typography variant="body2" color="text.secondary">
                Approved & Scheduled
              </Typography>
              <Typography variant="h4" fontWeight={700} sx={{ my: 1 }}>
                0
              </Typography>
              <Typography variant="caption" color="success.main">
                Ready for distribution
              </Typography>
            </CardContent>
          </Card>
        </Grid>

        <Grid item xs={12} sm={6} md={3}>
          <Card>
            <CardContent>
              <Typography variant="body2" color="text.secondary">
                Target Segments
              </Typography>
              <Typography variant="h4" fontWeight={700} sx={{ my: 1 }}>
                0
              </Typography>
              <Typography variant="caption" color="text.secondary">
                Configured rule groups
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
                Audience & Segmentation Workflow
              </Typography>
              <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
                Segment audience records by demographics, geography, language, and occupation to target awareness communications effectively.
              </Typography>
              <Box sx={{ display: 'flex', gap: 2 }}>
                <Button
                  variant="outlined"
                  startIcon={<Users size={16} />}
                  onClick={() => navigate('/app/audience')}
                >
                  Manage Audience
                </Button>
                <Button
                  variant="outlined"
                  startIcon={<PieChart size={16} />}
                  onClick={() => navigate('/app/segments')}
                >
                  Create Segments
                </Button>
              </Box>
            </CardContent>
          </Card>
        </Grid>

        <Grid item xs={12} md={6}>
          <Card sx={{ height: '100%' }}>
            <CardContent>
              <Typography variant="h6" gutterBottom fontWeight={600}>
                Campaign Planning Pipeline
              </Typography>
              <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
                Follow the approved lifecycle: DRAFT &rarr; IN_REVIEW &rarr; APPROVED &rarr; SCHEDULED/RUNNING &rarr; COMPLETED.
              </Typography>
              <Button
                variant="outlined"
                startIcon={<Megaphone size={16} />}
                onClick={() => navigate('/app/campaigns')}
              >
                Go to Campaigns
              </Button>
            </CardContent>
          </Card>
        </Grid>
      </Grid>
    </Box>
  );
};

