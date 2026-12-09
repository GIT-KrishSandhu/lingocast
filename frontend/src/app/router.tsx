import { createBrowserRouter, Navigate } from 'react-router-dom';
import { AuthLayout } from '@/layouts/AuthLayout';
import { StaffLayout } from '@/layouts/StaffLayout';
import { RecipientLayout } from '@/layouts/RecipientLayout';
import { LoginForm } from '@/features/auth/LoginForm';
import { RecipientRegisterForm } from '@/features/auth/RecipientRegisterForm';
import { DashboardRouter } from '@/features/dashboard/DashboardRouter';
import { AudienceManagement } from '@/features/audience/AudienceManagement';
import { SegmentsManagement } from '@/features/segments/SegmentsManagement';
import { CampaignManagement } from '@/features/campaigns/CampaignManagement';
import { TemplateManagement } from '@/features/templates/TemplateManagement';
import { TeamManagement } from '@/features/team/TeamManagement';
import { AnalyticsDashboard } from '@/features/analytics/AnalyticsDashboard';
import { LandingPage } from '@/features/landing/LandingPage';
import { RecipientDashboard } from '@/features/recipient-portal/RecipientDashboard';
import { ChannelDiscoveryShell } from '@/features/recipient-portal/ChannelDiscoveryShell';
import { CommunicationsShell } from '@/features/recipient-portal/CommunicationsShell';
import { ProfileShell } from '@/features/recipient-portal/ProfileShell';
import { StaffGuard, RecipientGuard, RoleGuard, PublicOnlyGuard } from '@/permissions/guards';

export const router = createBrowserRouter([
  // Public Landing Page
  {
    path: '/',
    element: <LandingPage />,
  },

  // Public Auth Routes
  {
    element: (
      <PublicOnlyGuard>
        <AuthLayout />
      </PublicOnlyGuard>
    ),
    children: [
      {
        path: '/login',
        element: <LoginForm />,
      },
      {
        path: '/register',
        element: <RecipientRegisterForm />,
      },
    ],
  },

  // Staff Workspace Routes
  {
    path: '/app',
    element: (
      <StaffGuard>
        <StaffLayout />
      </StaffGuard>
    ),
    children: [
      {
        index: true,
        element: <Navigate to="/app/dashboard" replace />,
      },
      {
        path: 'dashboard',
        element: <DashboardRouter />,
      },
      {
        path: 'audience',
        element: (
          <RoleGuard allowedRoles={['ORG_ADMIN', 'CAMPAIGN_MANAGER']}>
            <AudienceManagement />
          </RoleGuard>
        ),
      },
      {
        path: 'segments',
        element: (
          <RoleGuard allowedRoles={['ORG_ADMIN', 'CAMPAIGN_MANAGER']}>
            <SegmentsManagement />
          </RoleGuard>
        ),
      },
      {
        path: 'campaigns',
        element: (
          <RoleGuard allowedRoles={['ORG_ADMIN', 'CAMPAIGN_MANAGER', 'COMMUNICATION_SPECIALIST']}>
            <CampaignManagement />
          </RoleGuard>
        ),
      },
      {
        path: 'templates',
        element: (
          <RoleGuard
            allowedRoles={['ORG_ADMIN', 'CAMPAIGN_MANAGER', 'COMMUNICATION_SPECIALIST']}
          >
            <TemplateManagement />
          </RoleGuard>
        ),
      },
      {
        path: 'analytics',
        element: (
          <RoleGuard
            allowedRoles={['ORG_ADMIN', 'CAMPAIGN_MANAGER', 'COMMUNICATION_SPECIALIST']}
          >
            <AnalyticsDashboard />
          </RoleGuard>
        ),
      },
      {
        path: 'team',
        element: (
          <RoleGuard allowedRoles={['ORG_ADMIN']}>
            <TeamManagement />
          </RoleGuard>
        ),
      },
    ],
  },

  // Recipient Portal Routes
  {
    path: '/portal',
    element: (
      <RecipientGuard>
        <RecipientLayout />
      </RecipientGuard>
    ),
    children: [
      {
        index: true,
        element: <RecipientDashboard />,
      },
      {
        path: 'channels',
        element: <ChannelDiscoveryShell />,
      },
      {
        path: 'communications',
        element: <CommunicationsShell />,
      },
      {
        path: 'profile',
        element: <ProfileShell />,
      },
    ],
  },

  // Catch-all
  {
    path: '*',
    element: <Navigate to="/login" replace />,
  },
]);

