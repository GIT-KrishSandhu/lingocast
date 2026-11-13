import React from 'react';
import { Box, Typography, Button, Paper } from '@mui/material';
import { ShieldAlert } from 'lucide-react';
import { useNavigate } from 'react-router-dom';

interface UnauthorizedStateProps {
  title?: string;
  message?: string;
}

export const UnauthorizedState: React.FC<UnauthorizedStateProps> = ({
  title = 'Access Denied',
  message = 'You do not have permission to view this page under your current active role.',
}) => {
  const navigate = useNavigate();

  return (
    <Box sx={{ maxWidth: 600, mx: 'auto', mt: 6, p: 2 }}>
      <Paper
        variant="outlined"
        sx={{
          p: 4,
          textAlign: 'center',
          borderColor: 'divider',
        }}
      >
        <Box sx={{ display: 'flex', justifyContent: 'center', mb: 2, color: 'warning.main' }}>
          <ShieldAlert size={48} />
        </Box>
        <Typography variant="h5" gutterBottom fontWeight={600}>
          {title}
        </Typography>
        <Typography variant="body1" color="text.secondary" sx={{ mb: 3 }}>
          {message}
        </Typography>
        <Box sx={{ display: 'flex', gap: 2, justifyContent: 'center' }}>
          <Button variant="outlined" onClick={() => navigate(-1)}>
            Go Back
          </Button>
          <Button variant="contained" onClick={() => navigate('/app/dashboard')}>
            Return to Dashboard
          </Button>
        </Box>
      </Paper>
    </Box>
  );
};

