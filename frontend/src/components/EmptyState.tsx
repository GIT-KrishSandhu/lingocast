import React from 'react';
import { Box, Typography, Button, Paper } from '@mui/material';
import { FolderOpen } from 'lucide-react';

interface EmptyStateProps {
  title: string;
  description: string;
  actionLabel?: string;
  onAction?: () => void;
  icon?: React.ReactNode;
}

export const EmptyState: React.FC<EmptyStateProps> = ({
  title,
  description,
  actionLabel,
  onAction,
  icon,
}) => {
  return (
    <Paper
      variant="outlined"
      sx={{
        p: 5,
        my: 3,
        textAlign: 'center',
        backgroundColor: '#fafbfc',
        borderStyle: 'dashed',
      }}
    >
      <Box sx={{ color: 'text.secondary', mb: 2, display: 'flex', justifyContent: 'center' }}>
        {icon || <FolderOpen size={48} strokeWidth={1.5} />}
      </Box>
      <Typography variant="h6" color="text.primary" gutterBottom>
        {title}
      </Typography>
      <Typography variant="body2" color="text.secondary" sx={{ maxWidth: 480, mx: 'auto', mb: 3 }}>
        {description}
      </Typography>
      {actionLabel && onAction && (
        <Button variant="contained" color="primary" onClick={onAction}>
          {actionLabel}
        </Button>
      )}
    </Paper>
  );
};

