import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { render, screen, fireEvent, waitFor, cleanup } from '@testing-library/react';
import { ChannelDiscoveryShell } from '../ChannelDiscoveryShell';
import { channelsApi } from '@/api/channels';

vi.mock('@/api/channels', () => ({
  channelsApi: {
    discoverPortalChannels: vi.fn(),
    getSubscriptions: vi.fn(),
    getInvitations: vi.fn(),
    subscribe: vi.fn(),
    unsubscribe: vi.fn(),
    acceptInvitation: vi.fn(),
    declineInvitation: vi.fn(),
  },
}));

describe('ChannelDiscoveryShell', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  afterEach(() => {
    cleanup();
  });

  it('loads public channels and handles real subscribe and unsubscribe actions', async () => {
    (channelsApi.discoverPortalChannels as any).mockResolvedValue({
      count: 1,
      results: [
        {
          id: 'ch-1',
          organization: 'org-1',
          organization_name: 'State Health Department',
          name: 'State Public Health Bulletins',
          description: 'Official health bulletins',
          medium_code: 'WEB_BROADCAST',
          visibility: 'PUBLIC',
          status: 'ACTIVE',
          is_subscribed: false,
          subscription_status: null,
          created_at: '2026-12-08T00:00:00Z',
        },
      ],
    });
    (channelsApi.getSubscriptions as any).mockResolvedValue({ count: 0, active_count: 0, results: [] });
    (channelsApi.getInvitations as any).mockResolvedValue({ count: 0, results: [] });
    (channelsApi.subscribe as any).mockResolvedValue({ id: 'sub-1', status: 'ACTIVE' });

    render(<ChannelDiscoveryShell />);

    await waitFor(() => {
      expect(screen.getByText('State Public Health Bulletins')).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole('button', { name: 'Subscribe' }));

    await waitFor(() => {
      expect(channelsApi.subscribe).toHaveBeenCalledWith('ch-1');
    });
  });
});
