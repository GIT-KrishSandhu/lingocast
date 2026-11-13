import React from 'react';
import { Box, Button } from '@mui/material';
import { PageHeader } from '@/components/PageHeader';
import { EmptyState } from '@/components/EmptyState';
import { UserCog, UserPlus } from 'lucide-react';
import { useAppSelector } from '@/app/hooks';

export const TeamShell: React.FC = () => {
  const { activeOrganization } = useAppSelector((state) => state.auth);

  return (
    <Box>
      <PageHeader
        title="Team & Access Control"
        subtitle={`Staff user provisioning and membership roles for ${activeOrganization?.name}.`}
        breadcrumbs={[
          { label: 'Workspace', path: '/app/dashboard' },
          { label: 'Team & Access' },
        ]}
        action={
          <Button variant="contained" startIcon={<UserPlus size={18} />} disabled>
            Invite Staff Member
          </Button>
        }
      />

      <EmptyState
        icon={<UserCog size={48} />}
        title="Staff Membership Directory"
        description="Organization Administrators provision staff users and assign tenant-scoped roles (Campaign Manager, Communication Specialist). Staff registration is not public."
        actionLabel="Add Staff Member (Milestone 1 Task 2)"
        onAction={() => {}}
      />
    </Box>
  );
};

