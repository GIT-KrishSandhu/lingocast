import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { render, screen, fireEvent, waitFor, cleanup } from '@testing-library/react';
import { Provider } from 'react-redux';
import { configureStore } from '@reduxjs/toolkit';
import authReducer, { updateUser } from '@/features/auth/authSlice';
import { I18nProvider, useI18n, hasCompleteDictionary, getMissingTranslationKeys } from '@/i18n';
import { SUPPORTED_LANGUAGES } from '@/i18n/languages';
import { LanguageSelector } from '@/components/LanguageSelector';
import { authApi } from '@/api/auth';

vi.mock('@/api/auth', () => ({
  authApi: {
    updateProfile: vi.fn(),
  },
}));

const TestHarness = () => {
  const { language, direction, isRtl, isDictionaryAvailable, t } = useI18n();
  return (
    <div>
      <LanguageSelector />
      <div data-testid="active-lang">{language}</div>
      <div data-testid="active-dir">{direction}</div>
      <div data-testid="active-rtl">{String(isRtl)}</div>
      <div data-testid="dict-ready">{String(isDictionaryAvailable)}</div>
      <div data-testid="sign-in-label">{t('common.signIn')}</div>
    </div>
  );
};

const createAuthStore = (opts: {
  isAuthenticated: boolean;
  user?: Record<string, unknown> | null;
}) =>
  configureStore({
    reducer: { auth: authReducer },
    preloadedState: {
      auth: {
        isAuthenticated: opts.isAuthenticated,
        actorType: opts.isAuthenticated ? 'recipient' : null,
        user: opts.user ?? null,
        activeOrganization: null,
        memberships: [],
        permissions: [],
        accessToken: opts.isAuthenticated ? 'tok' : null,
        refreshToken: null,
        loading: false,
        error: null,
      } as any,
    },
  });

describe('I18nProvider & LanguageSelector', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    sessionStorage.clear();
    document.documentElement.dir = 'ltr';
    document.documentElement.lang = 'en';
  });

  afterEach(() => {
    cleanup();
  });

  it('switches to Urdu (RTL) and sets document dir=rtl and translated UI text', async () => {
    (authApi.updateProfile as any).mockResolvedValueOnce({
      user: { id: 'u1', email: 'citizen@example.org', preferred_language: 'ur' },
    });
    const store = createAuthStore({
      isAuthenticated: true,
      user: { id: 'u1', email: 'citizen@example.org', preferred_language: 'en' },
    });

    render(
      <Provider store={store}>
        <I18nProvider>
          <TestHarness />
        </I18nProvider>
      </Provider>
    );

    expect(screen.getByTestId('active-dir')).toHaveTextContent('ltr');
    expect(screen.getByTestId('sign-in-label')).toHaveTextContent('Sign In');

    fireEvent.click(screen.getByRole('button', { name: /select language/i }));
    fireEvent.click(screen.getByTestId('lang-option-ur'));

    await waitFor(() => {
      expect(authApi.updateProfile).toHaveBeenCalledWith({ preferred_language: 'ur' });
      expect(screen.getByTestId('active-lang')).toHaveTextContent('ur');
      expect(screen.getByTestId('active-dir')).toHaveTextContent('rtl');
      expect(screen.getByTestId('active-rtl')).toHaveTextContent('true');
      expect(document.documentElement.dir).toBe('rtl');
      expect(document.documentElement.lang).toBe('ur');
      expect(screen.getByTestId('sign-in-label').textContent).not.toBe('Sign In');
    });
  });

  it('provides complete 13-language dictionary parity with zero missing or empty keys and renders Tamil UI', async () => {
    (authApi.updateProfile as any).mockResolvedValueOnce({
      user: { id: 'u1', email: 'citizen@example.org', preferred_language: 'ta' },
    });
    const store = createAuthStore({
      isAuthenticated: true,
      user: { id: 'u1', email: 'citizen@example.org', preferred_language: 'en' },
    });

    expect(SUPPORTED_LANGUAGES).toHaveLength(13);
    for (const lang of SUPPORTED_LANGUAGES) {
      expect(hasCompleteDictionary(lang.code)).toBe(true);
      expect(getMissingTranslationKeys(lang.code)).toEqual([]);
    }

    render(
      <Provider store={store}>
        <I18nProvider>
          <TestHarness />
        </I18nProvider>
      </Provider>
    );

    fireEvent.click(screen.getByRole('button', { name: /select language/i }));
    fireEvent.click(screen.getByTestId('lang-option-ta'));

    await waitFor(() => {
      expect(screen.getByTestId('active-lang')).toHaveTextContent('ta');
      expect(screen.getByTestId('dict-ready')).toHaveTextContent('true');
      expect(screen.getByTestId('active-dir')).toHaveTextContent('ltr');
      expect(screen.getByTestId('sign-in-label')).toHaveTextContent('உள்நுழைய');
    });
  });

  it('reverts active language and displays error alert if PATCH /me/ fails', async () => {
    (authApi.updateProfile as any).mockRejectedValueOnce({
      response: { data: { detail: 'Server rejected preference update.' } },
    });
    const store = createAuthStore({
      isAuthenticated: true,
      user: { id: 'u1', email: 'citizen@example.org', preferred_language: 'en' },
    });

    render(
      <Provider store={store}>
        <I18nProvider>
          <TestHarness />
        </I18nProvider>
      </Provider>
    );

    fireEvent.click(screen.getByRole('button', { name: /select language/i }));
    fireEvent.click(screen.getByTestId('lang-option-hi'));

    await waitFor(() => {
      expect(screen.getByTestId('active-lang')).toHaveTextContent('en');
      expect(screen.getByText('Server rejected preference update.')).toBeInTheDocument();
    });
  });

  it('isolates language preferences per authenticated user without leaking across sessions', async () => {
    const store = createAuthStore({
      isAuthenticated: true,
      user: { id: 'u-urdu', email: 'urdu@example.org', preferred_language: 'Urdu' },
    });

    render(
      <Provider store={store}>
        <I18nProvider>
          <TestHarness />
        </I18nProvider>
      </Provider>
    );

    await waitFor(() => {
      expect(screen.getByTestId('active-lang')).toHaveTextContent('ur');
      expect(document.documentElement.dir).toBe('rtl');
    });

    store.dispatch(updateUser({ id: 'u-hindi', email: 'hindi@example.org', preferred_language: 'hi' } as any));

    await waitFor(() => {
      expect(screen.getByTestId('active-lang')).toHaveTextContent('hi');
      expect(document.documentElement.dir).toBe('ltr');
    });
  });
});
