import React from 'react';
import { Box, Button } from '@mui/material';
import { PageHeader } from '@/components/PageHeader';
import { EmptyState } from '@/components/EmptyState';
import { Users, Upload } from 'lucide-react';
import { useAppSelector } from '@/app/hooks';

export const AudienceShell: React.FC = () => {
  const { activeOrganization } = useAppSelector((state) => state.auth);

  return (
    <Box>
      <PageHeader
        title="Audience Records"
        subtitle={`Organization audience repository for ${activeOrganization?.name}.`}
        breadcrumbs={[
          { label: 'Workspace', path: '/app/dashboard' },
          { label: 'Audience Records' },
        ]}
        action={
          <Button variant="contained" startIcon={<Upload size={18} />} disabled>
            Import CSV
          </Button>
        }
      />

      <EmptyState
        icon={<Users size={48} />}
        title="No Audience Records Created"
        description="Audience records are owned by your organization and isolated from other tenants. In Milestone 1, you can import audience contacts via CSV with duplicate detection."
        actionLabel="Prepare Import (Milestone 1 Task 3)"
        onAction={() => {}}
      />
    </Box>
  );
};

