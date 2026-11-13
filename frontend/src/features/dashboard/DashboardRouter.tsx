import React from 'react';
import { useAppSelector } from '@/app/hooks';
import { AdminDashboard } from './AdminDashboard';
import { ManagerDashboard } from './ManagerDashboard';
import { SpecialistDashboard } from './SpecialistDashboard';
import { UnauthorizedState } from '@/components/UnauthorizedState';

export const DashboardRouter: React.FC = () => {
  const { activeOrganization } = useAppSelector((state) => state.auth);

  if (!activeOrganization) {
    return (
      <UnauthorizedState
        title="No Active Organization"
        message="Please select an organization membership to view your staff dashboard."
      />
    );
  }

  switch (activeOrganization.role) {
    case 'ORG_ADMIN':
      return <AdminDashboard />;
    case 'CAMPAIGN_MANAGER':
      return <ManagerDashboard />;
    case 'COMMUNICATION_SPECIALIST':
      return <SpecialistDashboard />;
    default:
      return (
        <UnauthorizedState
          title="Unrecognized Role"
          message={`Your role (${activeOrganization.role}) does not have an assigned dashboard view.`}
        />
      );
  }
};

