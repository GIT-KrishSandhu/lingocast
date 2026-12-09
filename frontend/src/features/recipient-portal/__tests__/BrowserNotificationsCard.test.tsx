import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { ThemeProvider } from '@mui/material';
import { Provider } from 'react-redux';
import { configureStore } from '@reduxjs/toolkit';
import { I18nProvider } from '@/i18n';
import { theme } from '@/theme';
import authReducer from '@/features/auth/authSlice';
import { BrowserNotificationsCard } from '../BrowserNotificationsCard';
import { portalApi } from '@/api/portal';

vi.mock('@/api/portal', () => ({
  portalApi: {
    getPushSubscriptions: vi.fn(),
    registerPushSubscription: vi.fn(),
    deactivatePushSubscription: vi.fn(),
    deactivatePushSubscriptionByEndpoint: vi.fn(),
  },
}));

function renderCard() {
  const store = configureStore({
    reducer: { auth: authReducer },
    preloadedState: {
      auth: {
        isAuthenticated: true,
        isInitialized: true,
        isLoading: false,
        actorType: 'recipient' as const,
        user: {
          id: 'rcp-1',
          email: 'tester@gmail.com',
          full_name: 'Tester',
          preferred_language: 'en',
          actor_type: 'recipient' as const,
          is_active: true,
        },
        activeOrganization: null,
        memberships: [],
        permissions: [],
        error: null,
        fieldErrors: null,
      },
    },
  });

  return render(
    <Provider store={store}>
      <ThemeProvider theme={theme}>
        <I18nProvider>
          <BrowserNotificationsCard />
        </I18nProvider>
      </ThemeProvider>
    </Provider>
  );
}

describe('BrowserNotificationsCard', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it('shows unsupported notice when PushManager is unavailable', async () => {
    vi.mocked(portalApi.getPushSubscriptions).mockResolvedValue({
      vapid_public_key: 'BTestKey123',
      push_configured: true,
      push_mode: 'REAL_SANDBOX',
      active_count: 0,
      results: [],
    });
    // Ensure PushManager is absent in jsdom
    const originalPushManager = (window as unknown as Record<string, unknown>).PushManager;
    delete (window as unknown as Record<string, unknown>).PushManager;

    renderCard();
    await waitFor(() => {
      expect(screen.getByText(/does not support native Web Push/i)).toBeInTheDocument();
    });
    expect(screen.getByRole('button', { name: /Enable Browser Notifications/i })).toBeDisabled();

    if (originalPushManager !== undefined) {
      (window as unknown as Record<string, unknown>).PushManager = originalPushManager;
    }
  });

  it('shows denied warning when Notification.permission is denied', async () => {
    vi.mocked(portalApi.getPushSubscriptions).mockResolvedValue({
      vapid_public_key: 'BTestKey123',
      push_configured: true,
      push_mode: 'REAL_SANDBOX',
      active_count: 0,
      results: [],
    });

    Object.defineProperty(window, 'PushManager', { value: function () {}, configurable: true });
    Object.defineProperty(navigator, 'serviceWorker', {
      value: {
        getRegistration: vi.fn().mockResolvedValue(null),
      },
      configurable: true,
    });
    Object.defineProperty(window, 'Notification', {
      value: {
        permission: 'denied',
        requestPermission: vi.fn().mockResolvedValue('denied'),
      },
      configurable: true,
    });

    renderCard();
    await waitFor(() => {
      expect(screen.getByText(/permission is blocked/i)).toBeInTheDocument();
    });
    expect(screen.getByRole('button', { name: /Enable Browser Notifications/i })).toBeDisabled();
  });

  it('registers subscription after explicit click when permission is granted', async () => {
    vi.mocked(portalApi.getPushSubscriptions).mockResolvedValue({
      vapid_public_key: 'BTestKey12345678901234567890',
      push_configured: true,
      push_mode: 'REAL_SANDBOX',
      active_count: 0,
      results: [],
    });
    vi.mocked(portalApi.registerPushSubscription).mockResolvedValue({
      id: 'sub-1',
      endpoint: 'https://fcm.googleapis.com/fcm/send/sub-1',
      user_agent: 'vitest',
      is_active: true,
      last_used_at: null,
      deactivated_at: null,
      deactivation_reason: '',
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString(),
    });

    const mockSubscribe = vi.fn().mockResolvedValue({
      endpoint: 'https://fcm.googleapis.com/fcm/send/sub-1',
      toJSON: () => ({
        endpoint: 'https://fcm.googleapis.com/fcm/send/sub-1',
        keys: { p256dh: 'Bp256dhKey1234567890', auth: 'AuthKey1234567890' },
      }),
    });
    const mockReg = {
      pushManager: {
        getSubscription: vi.fn().mockResolvedValue(null),
        subscribe: mockSubscribe,
      },
    };

    Object.defineProperty(window, 'PushManager', { value: function () {}, configurable: true });
    Object.defineProperty(navigator, 'serviceWorker', {
      value: {
        getRegistration: vi.fn().mockResolvedValue(null),
        register: vi.fn().mockResolvedValue(mockReg),
        ready: Promise.resolve(mockReg),
      },
      configurable: true,
    });
    const requestPermission = vi.fn().mockResolvedValue('granted');
    Object.defineProperty(window, 'Notification', {
      value: {
        permission: 'default',
        requestPermission,
      },
      configurable: true,
    });

    renderCard();
    const enableBtn = await screen.findByRole('button', { name: /Enable Browser Notifications/i });
    expect(enableBtn).not.toBeDisabled();

    fireEvent.click(enableBtn);

    await waitFor(() => {
      expect(requestPermission).toHaveBeenCalledTimes(1);
      expect(portalApi.registerPushSubscription).toHaveBeenCalledWith(
        expect.objectContaining({
          endpoint: 'https://fcm.googleapis.com/fcm/send/sub-1',
        })
      );
    });
  });
});
