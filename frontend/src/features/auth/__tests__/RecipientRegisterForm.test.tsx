import { describe, it, expect } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { Provider } from 'react-redux';
import { configureStore } from '@reduxjs/toolkit';
import authReducer from '../authSlice';
import { RecipientRegisterForm } from '../RecipientRegisterForm';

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

describe('RecipientRegisterForm Component', () => {
  it('renders registration fields properly', () => {
    const store = createMockStore();
    render(
      <Provider store={store}>
        <MemoryRouter>
          <RecipientRegisterForm />
        </MemoryRouter>
      </Provider>
    );

    expect(screen.getByLabelText(/Full Name/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/Email Address/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/^Password/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/Confirm Password/i)).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Complete Registration/i })).toBeInTheDocument();
  });

  it('validates password match on submit', async () => {
    const store = createMockStore();
    render(
      <Provider store={store}>
        <MemoryRouter>
          <RecipientRegisterForm />
        </MemoryRouter>
      </Provider>
    );

    fireEvent.change(screen.getByLabelText(/Full Name/i), { target: { value: 'Test User' } });
    fireEvent.change(screen.getByLabelText(/Email Address/i), { target: { value: 'test@example.com' } });
    fireEvent.change(screen.getByLabelText(/^Password/i), { target: { value: 'Secret12345' } });
    fireEvent.change(screen.getByLabelText(/Confirm Password/i), { target: { value: 'Different12345' } });

    fireEvent.click(screen.getByRole('button', { name: /Complete Registration/i }));

    await waitFor(() => {
      expect(screen.getByText('Passwords do not match')).toBeInTheDocument();
    });
  });
});

