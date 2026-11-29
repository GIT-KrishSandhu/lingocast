import React from 'react';
import { Box, Typography } from '@mui/material';
import { PageHeader } from '@/components/PageHeader';
import { EmptyState } from '@/components/EmptyState';
import { Radio } from 'lucide-react';
import { useI18n } from '@/i18n';

export const ChannelDiscoveryShell: React.FC = () => {
  const { t } = useI18n();

  return (
    <Box>
      <PageHeader
        title={t('portal.channelsTitle')}
        subtitle={t('portal.channelsSubtitle')}
      />

      <EmptyState
        icon={<Radio size={48} />}
        title={t('portal.noChannelsTitle')}
        description={t('portal.noChannelsDesc')}
        actionLabel={t('common.retry')}
        onAction={() => {}}
      />

      <Box sx={{ mt: 3, p: 2, bgcolor: '#f8fafc', borderRadius: 1, border: '1px solid #e2e8f0' }}>
        <Typography variant="caption" color="text.secondary">
          <strong>Channel Access:</strong> Public channels can be subscribed to freely. Private channels
          require an invitation issued to your verified email address.
        </Typography>
      </Box>
    </Box>
  );
};
