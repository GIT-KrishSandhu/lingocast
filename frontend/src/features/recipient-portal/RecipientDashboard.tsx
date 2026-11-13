import React from 'react';
import { Box, Grid, Card, CardContent, Typography, Button, Paper, Chip } from '@mui/material';
import { PageHeader } from '@/components/PageHeader';
import { Radio, Mail, Globe, ArrowRight, ShieldCheck } from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import { useAppSelector } from '@/app/hooks';
import { RecipientUser } from '@/types/auth';

export const RecipientDashboard: React.FC = () => {
  const navigate = useNavigate();
  const { user } = useAppSelector((state) => state.auth);
  const recipient = user as RecipientUser;

  return (
    <Box>
      <PageHeader
        title={`Welcome, ${recipient?.full_name || 'Citizen'}`}
        subtitle="Manage your public awareness channel subscriptions and view verified communications in your preferred language."
      />

      {/* Recipient Identity Model Banner */}
      <Card sx={{ mb: 4, backgroundColor: '#f8fafc', borderColor: '#e2e8f0' }}>
        <CardContent sx={{ display: 'flex', alignItems: 'center', gap: 2, py: 2 }}>
          <ShieldCheck size={24} color="#2A1A0E" />
          <Box sx={{ flex: 1 }}>
            <Typography variant="subtitle2" fontWeight={600}>
              Global Citizen Identity
            </Typography>
            <Typography variant="body2" color="text.secondary">
              Your recipient account operates across government departments, universities, and healthcare agencies without requiring multiple logins.
            </Typography>
          </Box>
          <Chip
            icon={<Globe size={14} />}
            label={`Language: ${recipient?.preferred_language || 'English'}`}
            size="small"
            color="primary"
            variant="outlined"
          />
        </CardContent>
      </Card>

      {/* Summary Cards */}
      <Grid container spacing={3} sx={{ mb: 4 }}>
        <Grid item xs={12} sm={6}>
          <Card>
            <CardContent>
              <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 1 }}>
                <Typography variant="body2" color="text.secondary">
                  Subscribed Channels
                </Typography>
                <Radio size={20} color="#2A1A0E" />
              </Box>
              <Typography variant="h4" fontWeight={700}>
                0
              </Typography>
              <Typography variant="caption" color="text.secondary">
                Active public & verified channels
              </Typography>
              <Box sx={{ mt: 2 }}>
                <Button
                  size="small"
                  variant="outlined"
                  endIcon={<ArrowRight size={14} />}
                  onClick={() => navigate('/portal/channels')}
                >
                  Discover Channels
                </Button>
              </Box>
            </CardContent>
          </Card>
        </Grid>

        <Grid item xs={12} sm={6}>
          <Card>
            <CardContent>
              <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 1 }}>
                <Typography variant="body2" color="text.secondary">
                  Communications Received
                </Typography>
                <Mail size={20} color="#2A1A0E" />
              </Box>
              <Typography variant="h4" fontWeight={700}>
                0
              </Typography>
              <Typography variant="caption" color="text.secondary">
                Announcements & emergency alerts
              </Typography>
              <Box sx={{ mt: 2 }}>
                <Button
                  size="small"
                  variant="outlined"
                  endIcon={<ArrowRight size={14} />}
                  onClick={() => navigate('/portal/communications')}
                >
                  View Messages
                </Button>
              </Box>
            </CardContent>
          </Card>
        </Grid>
      </Grid>

      {/* Recent Alerts Feed Placeholder */}
      <Paper variant="outlined" sx={{ p: 3 }}>
        <Typography variant="h6" fontWeight={600} gutterBottom>
          Recent Public Alerts & Announcements
        </Typography>
        <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
          You have no unread public service announcements. As verified publishing channels broadcast alerts,
          they will appear here personalized in your preferred language ({recipient?.preferred_language || 'English'}).
        </Typography>
      </Paper>
    </Box>
  );
};

