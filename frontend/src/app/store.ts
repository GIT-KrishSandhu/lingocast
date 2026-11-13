import { configureStore } from '@reduxjs/toolkit';
import authReducer from '@/features/auth/authSlice';
import { setSessionExpiredCallback } from '@/api/client';

export const store = configureStore({
  reducer: {
    auth: authReducer,
  },
});

// Configure callback when API client encounters unrecoverable session expiry
setSessionExpiredCallback(() => {
  store.dispatch({ type: 'auth/forceLogout' });
});

export type RootState = ReturnType<typeof store.getState>;
export type AppDispatch = typeof store.dispatch;

