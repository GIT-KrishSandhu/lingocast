import { describe, it, expect } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { Provider } from 'react-redux';
import { configureStore } from '@reduxjs/toolkit';
import authReducer from '../authSlice';
import { LoginForm } from '../LoginForm';

const createMockStore = (initialAuthState: Record<string, unknown> = {}) => {
  return configureStore({
    reducer: {
      auth: authReducer,
    },
    preloadedState: {
      auth: {
        isAuthenticated: false,
        isInitialized: true,
        isLoading: false,
        actorType: null,
        user: null,
        activeOrganization: null,
        memberships: [],
        permissions: [],
        error: null,
        fieldErrors: null,
        ...initialAuthState,
      } as any,
    },
  });
};

describe('LoginForm Component', () => {
  it('renders login form with email and password inputs', () => {
    const store = createMockStore();
    render(
      <Provider store={store}>
        <MemoryRouter>
          <LoginForm />
        </MemoryRouter>
      </Provider>
    );

    expect(screen.getByLabelText(/Email Address/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/^Password/i)).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Sign In/i })).toBeInTheDocument();
  });

  it('displays validation errors when submitting empty form', async () => {
    const store = createMockStore();
    render(
      <Provider store={store}>
        <MemoryRouter>
          <LoginForm />
        </MemoryRouter>
      </Provider>
    );

    const submitBtn = screen.getByRole('button', { name: /Sign In/i });
    fireEvent.click(submitBtn);

    await waitFor(() => {
      expect(screen.getByText('Email is required')).toBeInTheDocument();
      expect(screen.getByText('Password is required')).toBeInTheDocument();
    });
  });

  it('displays API error alert when error exists in state', () => {
    const store = createMockStore({
      error: 'Invalid email or password',
    });

    render(
      <Provider store={store}>
        <MemoryRouter>
          <LoginForm />
        </MemoryRouter>
      </Provider>
    );

    expect(screen.getByText('Invalid email or password')).toBeInTheDocument();
  });

  it('populates fields when clicking quick test account chip', async () => {
    const store = createMockStore();
    render(
      <Provider store={store}>
        <MemoryRouter>
          <LoginForm />
        </MemoryRouter>
      </Provider>
    );

    const orgAdminChip = screen.getByText('Org Admin');
    fireEvent.click(orgAdminChip);

    const emailInput = screen.getByLabelText(/Email Address/i) as HTMLInputElement;
    expect(emailInput.value).toBe('admin.health@synthetic.lingocast.local');
  });
});

