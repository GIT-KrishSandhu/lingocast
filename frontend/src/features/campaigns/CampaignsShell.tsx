import React from 'react';
import { Box, Button } from '@mui/material';
import { PageHeader } from '@/components/PageHeader';
import { EmptyState } from '@/components/EmptyState';
import { Megaphone, Plus } from 'lucide-react';
import { useAppSelector } from '@/app/hooks';

export const CampaignsShell: React.FC = () => {
  const { activeOrganization } = useAppSelector((state) => state.auth);

  return (
    <Box>
      <PageHeader
        title="Awareness Campaigns"
        subtitle={`Planning, review, and execution of public awareness initiatives for ${activeOrganization?.name}.`}
        breadcrumbs={[
          { label: 'Workspace', path: '/app/dashboard' },
          { label: 'Campaigns' },
        ]}
        action={
          <Button variant="contained" startIcon={<Plus size={18} />} disabled>
            New Campaign
          </Button>
        }
      />

      <EmptyState
        icon={<Megaphone size={48} />}
        title="No Campaigns Scheduled"
        description="Campaigns support Awareness, Emergency, Educational, and Organizational categories across multi-channel distribution."
        actionLabel="Draft First Campaign (Milestone 1 Task 4)"
        onAction={() => {}}
      />
    </Box>
  );
};

