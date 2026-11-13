import React, { useEffect } from 'react';
import { RouterProvider } from 'react-router-dom';
import { ThemeProvider, CssBaseline } from '@mui/material';
import { theme } from '@/theme';
import { router } from '@/app/router';
import { useAppDispatch } from '@/app/hooks';
import { bootstrapSessionThunk } from '@/features/auth/authSlice';

export const App: React.FC = () => {
  const dispatch = useAppDispatch();

  useEffect(() => {
    // Attempt to restore session on page mount
    dispatch(bootstrapSessionThunk());
  }, [dispatch]);

  return (
    <ThemeProvider theme={theme}>
      <CssBaseline />
      <RouterProvider router={router} />
    </ThemeProvider>
  );
};

export default App;

