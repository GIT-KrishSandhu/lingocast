import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { Provider } from 'react-redux';
import { configureStore } from '@reduxjs/toolkit';
import authReducer from '@/features/auth/authSlice';
import { TemplateManagement } from '../TemplateManagement';
import { templatesApi } from '@/api/templates';

vi.mock('@/api/templates', () => ({
  templatesApi: {
    list: vi.fn(),
    get: vi.fn(),
    create: vi.fn(),
    update: vi.fn(),
    delete: vi.fn(),
    preview: vi.fn(),
    renderPreviewRaw: vi.fn(),
    getCatalog: vi.fn(),
  },
}));

const createMockStore = () => {
  return configureStore({
    reducer: {
      auth: authReducer,
    },
    preloadedState: {
      auth: {
        isAuthenticated: true,
        actorType: 'staff',
        activeOrganization: {
          id: 'org-health-001',
          name: 'State Health Department',
          role: 'COMMUNICATION_SPECIALIST',
        },
        memberships: [],
        permissions: ['templates.manage'],
      } as any,
    },
  });
};

describe('TemplateManagement Component', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    (templatesApi.getCatalog as any).mockResolvedValue({
      catalog: [
        { placeholder: '{{ recipient_name }}', token: 'recipient_name', description: 'Recipient full name' },
        { placeholder: '{{ organization_name }}', token: 'organization_name', description: 'Organization name' },
      ],
    });
  });

  it('renders templates list with category, language and preview snippets', async () => {
    (templatesApi.list as any).mockResolvedValueOnce({
      count: 1,
      results: [
        {
          id: 'tpl-1',
          name: 'Polio Advisory Hindi',
          description: 'Rural immunization outreach alert',
          category: 'AWARENESS',
          channel_types: ['SMS', 'WHATSAPP'],
          language: 'Hindi',
          subject: 'Health Advisory from {{ organization_name }}',
          body_template: 'Dear {{ recipient_name }}, please attend the camp.',
          placeholders: ['organization_name', 'recipient_name'],
          is_active: true,
          created_at: '2026-03-01T10:00:00Z',
        },
      ],
    });

    render(
      <Provider store={createMockStore()}>
        <MemoryRouter>
          <TemplateManagement />
        </MemoryRouter>
      </Provider>
    );

    await waitFor(() => {
      expect(screen.getByText('Polio Advisory Hindi')).toBeInTheDocument();
      expect(screen.getByText('Public Awareness Drive')).toBeInTheDocument();
      expect(screen.getByText('हिन्दी (Hindi)')).toBeInTheDocument();
      expect(screen.getByText(/Dear \{\{ recipient_name \}\}/i)).toBeInTheDocument();
    });
  });

  it('renders empty state when no templates exist', async () => {
    (templatesApi.list as any).mockResolvedValueOnce({
      count: 0,
      results: [],
    });

    render(
      <Provider store={createMockStore()}>
        <MemoryRouter>
          <TemplateManagement />
        </MemoryRouter>
      </Provider>
    );

    await waitFor(() => {
      expect(screen.getByText('No Templates Defined')).toBeInTheDocument();
      expect(screen.getByText('Create First Template')).toBeInTheDocument();
    });
  });

  it('opens template creation dialog with placeholder insertion helpers', async () => {
    (templatesApi.list as any).mockResolvedValueOnce({
      count: 0,
      results: [],
    });

    render(
      <Provider store={createMockStore()}>
        <MemoryRouter>
          <TemplateManagement />
        </MemoryRouter>
      </Provider>
    );

    await waitFor(() => {
      expect(screen.getByText('Create Template')).toBeInTheDocument();
    });

    fireEvent.click(screen.getByText('Create Template'));

    expect(screen.getByText('Create Communication Template')).toBeInTheDocument();
    expect(screen.getByText('Click to Insert Whitelisted Placeholders:')).toBeInTheDocument();
    expect(screen.getByText('{{ recipient_name }}')).toBeInTheDocument();

    // Language field is a Material UI Select dropdown (combobox) rather than a raw textbox
    expect(screen.getByRole('combobox', { name: /language/i })).toBeInTheDocument();
  });

  it('opens preview dialog with interpolated values on preview action', async () => {
    (templatesApi.list as any).mockResolvedValueOnce({
      count: 1,
      results: [
        {
          id: 'tpl-1',
          name: 'Emergency Heat Alert',
          category: 'EMERGENCY',
          channel_types: ['SMS'],
          language: 'English',
          subject: 'Heat Alert',
          body_template: 'Stay hydrated {{ recipient_name }} in {{ city }}.',
          placeholders: ['recipient_name', 'city'],
          is_active: true,
          created_at: '2026-03-01T10:00:00Z',
        },
      ],
    });
    (templatesApi.preview as any).mockResolvedValueOnce({
      rendered_subject: 'Heat Alert',
      rendered_body: 'Stay hydrated Aarav Sharma in Mumbai.',
      placeholders_used: ['recipient_name', 'city'],
      context: { recipient_name: 'Aarav Sharma', city: 'Mumbai' },
    });

    render(
      <Provider store={createMockStore()}>
        <MemoryRouter>
          <TemplateManagement />
        </MemoryRouter>
      </Provider>
    );

    await waitFor(() => {
      expect(screen.getByText('Emergency Heat Alert')).toBeInTheDocument();
    });

    const previewBtn = screen.getByRole('button', { name: /preview with sample values/i });
    fireEvent.click(previewBtn);

    await waitFor(() => {
      expect(templatesApi.preview).toHaveBeenCalledWith('tpl-1');
      expect(screen.getByText('Template Preview with Sample Data')).toBeInTheDocument();
      expect(screen.getByText('Stay hydrated Aarav Sharma in Mumbai.')).toBeInTheDocument();
    });
  });
});

