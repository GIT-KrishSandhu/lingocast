import React from 'react';
import { Box, Container, Typography, Paper } from '@mui/material';
import { Outlet } from 'react-router-dom';
import { LanguageSelector } from '@/components/LanguageSelector';
import { useI18n } from '@/i18n';

export const AuthLayout: React.FC = () => {
  const { t } = useI18n();

  return (
    <Box
      sx={{
        minHeight: '100vh',
        display: 'flex',
        flexDirection: 'column',
        justifyContent: 'center',
        alignItems: 'center',
        backgroundColor: 'background.default',
        py: 4,
        px: 2,
        position: 'relative',
      }}
    >
      <Box sx={{ position: 'absolute', top: 16, insetInlineEnd: 24 }}>
        <LanguageSelector />
      </Box>

      <Container maxWidth="sm">
        <Box sx={{ textAlign: 'center', mb: 3 }}>
          <Box
            component="img"
            src="/lingocast-logo.png"
            alt="LingoCast"
            sx={{
              height: 48,
              width: 'auto',
              maxWidth: 220,
              mb: 1.5,
            }}
          />
          <Typography variant="body2" color="text.secondary" sx={{ px: 2 }}>
            {t('app.platformSubtitle')}
          </Typography>
        </Box>

        <Paper
          variant="outlined"
          sx={{
            p: { xs: 3, sm: 4 },
            borderRadius: 2,
            backgroundColor: 'background.paper',
            borderColor: 'divider',
          }}
        >
          <Outlet />
        </Paper>

        <Box sx={{ textAlign: 'center', mt: 3 }}>
          <Typography variant="caption" color="text.secondary">
            Secure multi-tenant communication platform for government, education and public service.
          </Typography>
        </Box>
      </Container>
    </Box>
  );
};
