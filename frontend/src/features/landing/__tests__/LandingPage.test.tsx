import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { render, screen, fireEvent, cleanup } from '@testing-library/react';
import { Provider } from 'react-redux';
import { configureStore } from '@reduxjs/toolkit';
import { MemoryRouter } from 'react-router-dom';
import authReducer from '@/features/auth/authSlice';
import { I18nProvider } from '@/i18n';
import { LandingPage } from '../LandingPage';

const mockNavigate = vi.fn();

vi.mock('react-router-dom', async () => {
  const actual = await vi.importActual<typeof import('react-router-dom')>('react-router-dom');
  return {
    ...actual,
    useNavigate: () => mockNavigate,
  };
});

function renderLanding(authOverrides: Record<string, unknown> = {}) {
  const store = configureStore({
    reducer: { auth: authReducer },
    preloadedState: {
      auth: {
        user: null,
        actorType: null,
        isAuthenticated: false,
        isInitialized: true,
        isLoading: false,
        error: null,
        fieldErrors: {},
        organizations: [],
        memberships: [],
        permissions: [],
        activeOrganization: null,
        ...authOverrides,
      },
    },
  });

  return render(
    <Provider store={store}>
      <I18nProvider>
        <MemoryRouter>
          <LandingPage />
        </MemoryRouter>
      </I18nProvider>
    </Provider>
  );
}

describe('LandingPage Stage 3', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  afterEach(() => {
    cleanup();
  });

  it('renders unauthenticated visitor view with approved tagline, sections, preview disclosure, and auth navigation', () => {
    renderLanding();

    expect(
      screen.getByText('Multilingual public communication, from planning to meaningful engagement.')
    ).toBeInTheDocument();
    expect(screen.getByText('Illustrative Product Preview')).toBeInTheDocument();
    expect(screen.getByText('Simulated Channels')).toBeInTheDocument();
    expect(screen.getByText('How LingoCast Works')).toBeInTheDocument();
    expect(screen.getByText('Platform Capabilities')).toBeInTheDocument();
    expect(screen.getByText('Ready to explore LingoCast?')).toBeInTheDocument();

    // All 13 languages showcase
    expect(screen.getByText('हिन्दी · Hindi')).toBeInTheDocument();
    expect(screen.getByText('اردو · Urdu')).toBeInTheDocument();
    expect(screen.getByText('অসমীয়া · Assamese')).toBeInTheDocument();

    fireEvent.click(screen.getAllByRole('button', { name: 'Register as Recipient' })[0]);
    expect(mockNavigate).toHaveBeenCalledWith('/register');

    fireEvent.click(screen.getAllByRole('button', { name: 'Sign In' })[0]);
    expect(mockNavigate).toHaveBeenCalledWith('/login');
  });

  it('switches illustrative product preview language between English, Hindi, and Urdu RTL', () => {
    renderLanding();

    fireEvent.click(screen.getByRole('button', { name: 'اردو' }));
    expect(screen.getByText('شدید مون سون الرٹ کے دوران پینے کا پانی ابالیں')).toBeInTheDocument();
  });

  it('adapts primary action for authenticated staff user to /app/dashboard', () => {
    renderLanding({
      isAuthenticated: true,
      actorType: 'staff',
      user: {
        id: 's1',
        email: 'admin@synthetic.local',
        full_name: 'Admin',
        actor_type: 'staff',
        preferred_language: 'en',
        is_active: true,
      },
    });

    const dashButtons = screen.getAllByRole('button', { name: 'Go to Dashboard' });
    expect(dashButtons.length).toBeGreaterThanOrEqual(1);
    fireEvent.click(dashButtons[0]);
    expect(mockNavigate).toHaveBeenCalledWith('/app/dashboard');
  });

  it('adapts primary action for authenticated recipient to /portal', () => {
    renderLanding({
      isAuthenticated: true,
      actorType: 'recipient',
      user: {
        id: 'r1',
        email: 'citizen@synthetic.local',
        full_name: 'Citizen',
        actor_type: 'recipient',
        preferred_language: 'en',
        phone_number: '',
        is_active: true,
      },
    });

    const portalButtons = screen.getAllByRole('button', { name: 'Open Citizen Portal' });
    expect(portalButtons.length).toBeGreaterThanOrEqual(1);
    fireEvent.click(portalButtons[0]);
    expect(mockNavigate).toHaveBeenCalledWith('/portal');
  });

  it('shows neutral loading state while session restoration is pending', () => {
    renderLanding({ isInitialized: false, isLoading: true });
    expect(screen.getAllByRole('button', { name: 'Loading...' })[0]).toBeDisabled();
    expect(screen.queryByRole('button', { name: 'Register as Recipient' })).not.toBeInTheDocument();
  });

  it('renders Urdu RTL layout and Urdu tagline when language is ur', () => {
    const { container } = renderLanding({
      isAuthenticated: true,
      actorType: 'recipient',
      user: {
        id: 'r1',
        email: 'citizen@synthetic.local',
        full_name: 'Citizen',
        actor_type: 'recipient',
        preferred_language: 'ur',
        phone_number: '',
        is_active: true,
      },
    });

    expect(container.querySelector('[dir="rtl"]')).not.toBeNull();
    expect(
      screen.getByText('منصوبہ بندی سے بامعنی شمولیت تک کثیر لسانی عوامی ابلاغ۔')
    ).toBeInTheDocument();
  });
});
