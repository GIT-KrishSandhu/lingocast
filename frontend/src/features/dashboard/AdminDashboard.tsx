import React from 'react';
import { Box, Grid, Card, CardContent, Typography, Button, Chip } from '@mui/material';
import { PageHeader } from '@/components/PageHeader';
import { Users, Megaphone, FileText, UserCog, CheckCircle, ShieldCheck } from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import { useAppSelector } from '@/app/hooks';

export const AdminDashboard: React.FC = () => {
  const navigate = useNavigate();
  const { activeOrganization } = useAppSelector((state) => state.auth);

  return (
    <Box>
      <PageHeader
        title={`${activeOrganization?.name || 'Organization'} — Administrator Console`}
        subtitle="Manage organization staff, approve campaigns, oversee audience records and communication policies."
        action={
          <Button
            variant="contained"
            color="primary"
            startIcon={<UserCog size={18} />}
            onClick={() => navigate('/app/team')}
          >
            Manage Team
          </Button>
        }
      />

      {/* Tenant Context Verification Card */}
      <Card sx={{ mb: 3, backgroundColor: '#f0fdf4', borderColor: '#bbf7d0' }}>
        <CardContent sx={{ display: 'flex', alignItems: 'center', gap: 2, py: 2 }}>
          <ShieldCheck size={24} color="#16a34a" />
          <Box sx={{ flex: 1 }}>
            <Typography variant="subtitle2" color="success.dark" fontWeight={600}>
              Tenant Isolation Enforced
            </Typography>
            <Typography variant="body2" color="text.secondary">
              All audience records, campaigns, segments, and staff memberships are isolated strictly to{' '}
              <strong>{activeOrganization?.name}</strong>.
            </Typography>
          </Box>
          <Chip label="Tenant Scope: Active" color="success" size="small" variant="outlined" />
        </CardContent>
      </Card>

      {/* High-level Metric Cards */}
      <Grid container spacing={3} sx={{ mb: 4 }}>
        <Grid item xs={12} sm={6} md={3}>
          <Card>
            <CardContent>
              <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 1 }}>
                <Typography variant="body2" color="text.secondary">
                  Audience Records
                </Typography>
                <Users size={20} color="#2A1A0E" />
              </Box>
              <Typography variant="h4" fontWeight={700}>
                0
              </Typography>
              <Typography variant="caption" color="text.secondary">
                Registered contacts in database
              </Typography>
            </CardContent>
          </Card>
        </Grid>

        <Grid item xs={12} sm={6} md={3}>
          <Card>
            <CardContent>
              <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 1 }}>
                <Typography variant="body2" color="text.secondary">
                  Active Campaigns
                </Typography>
                <Megaphone size={20} color="#2A1A0E" />
              </Box>
              <Typography variant="h4" fontWeight={700}>
                0
              </Typography>
              <Typography variant="caption" color="text.secondary">
                0 Pending Admin Approval
              </Typography>
            </CardContent>
          </Card>
        </Grid>

        <Grid item xs={12} sm={6} md={3}>
          <Card>
            <CardContent>
              <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 1 }}>
                <Typography variant="body2" color="text.secondary">
                  Templates Library
                </Typography>
                <FileText size={20} color="#2A1A0E" />
              </Box>
              <Typography variant="h4" fontWeight={700}>
                0
              </Typography>
              <Typography variant="caption" color="text.secondary">
                Multilingual templates
              </Typography>
            </CardContent>
          </Card>
        </Grid>

        <Grid item xs={12} sm={6} md={3}>
          <Card>
            <CardContent>
              <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 1 }}>
                <Typography variant="body2" color="text.secondary">
                  Staff Members
                </Typography>
                <UserCog size={20} color="#2A1A0E" />
              </Box>
              <Typography variant="h4" fontWeight={700}>
                Active
              </Typography>
              <Typography variant="caption" color="text.secondary">
                Admin access enabled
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
                Campaign Approval Gate
              </Typography>
              <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
                Campaign Managers submit campaigns for review. As Organization Administrator, your review and
                approval are required before campaigns can be scheduled or distributed.
              </Typography>
              <Box sx={{ p: 2, bgcolor: '#f8fafc', borderRadius: 1, border: '1px dashed #cbd5e1', textAlign: 'center' }}>
                <CheckCircle size={32} color="#94a3b8" style={{ marginBottom: 8 }} />
                <Typography variant="body2" color="text.secondary">
                  No campaigns currently awaiting review.
                </Typography>
              </Box>
            </CardContent>
          </Card>
        </Grid>

        <Grid item xs={12} md={6}>
          <Card sx={{ height: '100%' }}>
            <CardContent>
              <Typography variant="h6" gutterBottom fontWeight={600}>
                Quick Administrative Actions
              </Typography>
              <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
                Jump directly to organization modules:
              </Typography>

              <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1.5 }}>
                <Button
                  variant="outlined"
                  fullWidth
                  sx={{ justifyContent: 'flex-start', py: 1 }}
                  startIcon={<Users size={18} />}
                  onClick={() => navigate('/app/audience')}
                >
                  Manage Audience Records & Import CSV
                </Button>
                <Button
                  variant="outlined"
                  fullWidth
                  sx={{ justifyContent: 'flex-start', py: 1 }}
                  startIcon={<Megaphone size={18} />}
                  onClick={() => navigate('/app/campaigns')}
                >
                  View All Organization Campaigns
                </Button>
                <Button
                  variant="outlined"
                  fullWidth
                  sx={{ justifyContent: 'flex-start', py: 1 }}
                  startIcon={<FileText size={18} />}
                  onClick={() => navigate('/app/templates')}
                >
                  Manage Organization Templates Library
                </Button>
                <Button
                  variant="outlined"
                  fullWidth
                  sx={{ justifyContent: 'flex-start', py: 1 }}
                  startIcon={<UserCog size={18} />}
                  onClick={() => navigate('/app/team')}
                >
                  Manage Team Members & Access Roles
                </Button>
              </Box>
            </CardContent>
          </Card>
        </Grid>
      </Grid>
    </Box>
  );
};

