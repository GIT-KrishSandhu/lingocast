import React from 'react';
import { Box, Typography, Button, Paper } from '@mui/material';
import { AlertCircle } from 'lucide-react';

interface ErrorStateProps {
  title?: string;
  message: string;
  onRetry?: () => void;
  fieldErrors?: Record<string, string[]>;
}

export const ErrorState: React.FC<ErrorStateProps> = ({
  title = 'An error occurred',
  message,
  onRetry,
  fieldErrors,
}) => {
  return (
    <Paper
      variant="outlined"
      sx={{
        p: 3,
        my: 2,
        borderColor: 'error.main',
        backgroundColor: '#fef2f2',
      }}
      role="alert"
    >
      <Box sx={{ display: 'flex', alignItems: 'flex-start', gap: 2 }}>
        <AlertCircle size={24} color="#ef4444" style={{ flexShrink: 0, marginTop: 2 }} />
        <Box sx={{ flex: 1 }}>
          <Typography variant="subtitle1" fontWeight={600} color="error.dark">
            {title}
          </Typography>
          <Typography variant="body2" color="text.secondary" sx={{ mt: 0.5 }}>
            {message}
          </Typography>

          {fieldErrors && Object.keys(fieldErrors).length > 0 && (
            <Box component="ul" sx={{ mt: 1, pl: 2, color: 'error.dark', fontSize: '0.875rem' }}>
              {Object.entries(fieldErrors).map(([field, errors]) => (
                <li key={field}>
                  <strong>{field}:</strong> {errors.join(', ')}
                </li>
              ))}
            </Box>
          )}

          {onRetry && (
            <Button
              variant="outlined"
              color="error"
              size="small"
              onClick={onRetry}
              sx={{ mt: 2 }}
            >
              Retry Action
            </Button>
          )}
        </Box>
      </Box>
    </Paper>
  );
};

