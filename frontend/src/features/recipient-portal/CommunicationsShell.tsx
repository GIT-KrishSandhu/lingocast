import React from 'react';
import { Box, Typography } from '@mui/material';
import { PageHeader } from '@/components/PageHeader';
import { EmptyState } from '@/components/EmptyState';
import { Mail } from 'lucide-react';

export const CommunicationsShell: React.FC = () => {
  return (
    <Box>
      <PageHeader
        title="My Communications"
        subtitle="View announcements, public advisories, and emergency messages delivered to you."
      />

      <EmptyState
        icon={<Mail size={48} />}
        title="No Communications Received"
        description="When campaigns and alerts are distributed to your subscribed channels or targeted audience profiles, they will be archived here for your review."
      />

      <Box sx={{ mt: 3, p: 2, bgcolor: '#f8fafc', borderRadius: 1, border: '1px solid #e2e8f0' }}>
        <Typography variant="caption" color="text.secondary">
          <strong>Message Feedback:</strong> Messages delivered to your portal allow you to submit inquiries
          or feedback directly back to the organizing department.
        </Typography>
      </Box>
    </Box>
  );
};

