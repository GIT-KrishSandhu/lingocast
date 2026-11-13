import React from 'react';
import { Box, Typography } from '@mui/material';
import { PageHeader } from '@/components/PageHeader';
import { EmptyState } from '@/components/EmptyState';
import { Radio } from 'lucide-react';

export const ChannelDiscoveryShell: React.FC = () => {
  return (
    <Box>
      <PageHeader
        title="Publishing Channels"
        subtitle="Discover and subscribe to public awareness channels published by authorized organizations."
      />

      <EmptyState
        icon={<Radio size={48} />}
        title="No Channels Subscribed Yet"
        description="Public awareness channels from state departments, universities, and NGOs will be listed here. You will be able to subscribe to receive announcements directly via your preferred mediums."
        actionLabel="Refresh Directory"
        onAction={() => {}}
      />

      <Box sx={{ mt: 3, p: 2, bgcolor: '#f8fafc', borderRadius: 1, border: '1px solid #e2e8f0' }}>
        <Typography variant="caption" color="text.secondary">
          <strong>Channel Access Model:</strong> Public publishing channels can be subscribed to freely. Private
          or restricted institutional channels require an invitation token issued to your verified email address.
        </Typography>
      </Box>
    </Box>
  );
};
