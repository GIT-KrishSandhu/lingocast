import React from 'react';
import { Box, Paper, Grid, Typography, TextField, Button, Chip } from '@mui/material';
import { PageHeader } from '@/components/PageHeader';
import { useAppSelector } from '@/app/hooks';
import { RecipientUser } from '@/types/auth';

export const ProfileShell: React.FC = () => {
  const { user } = useAppSelector((state) => state.auth);
  const recipient = user as RecipientUser;

  return (
    <Box>
      <PageHeader
        title="Recipient Profile"
        subtitle="Manage your contact details and preferred delivery languages across all subscribed channels."
      />

      <Paper variant="outlined" sx={{ p: 4, maxWidth: 640 }}>
        <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 3 }}>
          <Typography variant="h6" fontWeight={600}>
            Account Details
          </Typography>
          <Chip label="Global Identity" size="small" variant="outlined" color="primary" />
        </Box>

        <Grid container spacing={2}>
          <Grid item xs={12}>
            <TextField
              fullWidth
              label="Full Name"
              value={recipient?.full_name || ''}
              InputProps={{ readOnly: true }}
            />
          </Grid>
          <Grid item xs={12}>
            <TextField
              fullWidth
              label="Email Address"
              value={recipient?.email || ''}
              InputProps={{ readOnly: true }}
              helperText="Your global account identifier across all organizations."
            />
          </Grid>
          <Grid item xs={12} sm={6}>
            <TextField
              fullWidth
              label="Phone Number"
              value={recipient?.phone || 'Not provided'}
              InputProps={{ readOnly: true }}
            />
          </Grid>
          <Grid item xs={12} sm={6}>
            <TextField
              fullWidth
              label="Preferred Language"
              value={recipient?.preferred_language || 'English'}
              InputProps={{ readOnly: true }}
            />
          </Grid>
        </Grid>

        <Box sx={{ mt: 3, display: 'flex', justifyContent: 'flex-end' }}>
          <Button variant="contained" disabled>
            Save Profile (Ready for Backend)
          </Button>
        </Box>
      </Paper>
    </Box>
  );
};

