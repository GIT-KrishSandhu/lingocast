import React from 'react';
import { Box, Button } from '@mui/material';
import { PageHeader } from '@/components/PageHeader';
import { EmptyState } from '@/components/EmptyState';
import { PieChart, Plus } from 'lucide-react';
import { useAppSelector } from '@/app/hooks';

export const SegmentsShell: React.FC = () => {
  const { activeOrganization } = useAppSelector((state) => state.auth);

  return (
    <Box>
      <PageHeader
        title="Audience Segments"
        subtitle={`Target rule groups and cohort builder for ${activeOrganization?.name}.`}
        breadcrumbs={[
          { label: 'Workspace', path: '/app/dashboard' },
          { label: 'Audience Segments' },
        ]}
        action={
          <Button variant="contained" startIcon={<Plus size={18} />} disabled>
            Create Segment
          </Button>
        }
      />

      <EmptyState
        icon={<PieChart size={48} />}
        title="No Saved Segments Found"
        description="Segments allow combining demographic, geographic, language, and occupation criteria with AND/OR logic to preview matching counts."
        actionLabel="Define New Segment (Milestone 1 Task 4)"
        onAction={() => {}}
      />
    </Box>
  );
};

