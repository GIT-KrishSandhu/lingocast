import React, { useEffect, useMemo } from 'react';
import { RouterProvider } from 'react-router-dom';
import { ThemeProvider, CssBaseline } from '@mui/material';
import { createAppTheme } from '@/theme';
import { router } from '@/app/router';
import { useAppDispatch } from '@/app/hooks';
import { bootstrapSessionThunk } from '@/features/auth/authSlice';
import { I18nProvider, useI18n } from '@/i18n';

const ThemedAppShell: React.FC = () => {
  const { direction } = useI18n();
  const dynamicTheme = useMemo(() => createAppTheme(direction), [direction]);

  return (
    <ThemeProvider theme={dynamicTheme}>
      <CssBaseline />
      <RouterProvider router={router} />
    </ThemeProvider>
  );
};

export const App: React.FC = () => {
  const dispatch = useAppDispatch();

  useEffect(() => {
    // Attempt to restore session on page mount
    dispatch(bootstrapSessionThunk());
  }, [dispatch]);

  return (
    <I18nProvider>
      <ThemedAppShell />
    </I18nProvider>
  );
};

export default App;

