import React from 'react';
import { Box, Button } from '@mui/material';
import { PageHeader } from '@/components/PageHeader';
import { EmptyState } from '@/components/EmptyState';
import { FileText, Plus } from 'lucide-react';
import { useAppSelector } from '@/app/hooks';

export const TemplatesShell: React.FC = () => {
  const { activeOrganization } = useAppSelector((state) => state.auth);

  return (
    <Box>
      <PageHeader
        title="Templates Library"
        subtitle={`Reusable multilingual templates and content placeholders for ${activeOrganization?.name}.`}
        breadcrumbs={[
          { label: 'Workspace', path: '/app/dashboard' },
          { label: 'Templates Library' },
        ]}
        action={
          <Button variant="contained" startIcon={<Plus size={18} />} disabled>
            Create Template
          </Button>
        }
      />

      <EmptyState
        icon={<FileText size={48} />}
        title="No Templates in Library"
        description="Standardized templates with category, subject, language variants, and placeholders (e.g. {{name}}, {{city}}). Selecting a template safely copies content into campaigns."
        actionLabel="Create Reusable Template (Milestone 1 Task 5)"
        onAction={() => {}}
      />
    </Box>
  );
};

