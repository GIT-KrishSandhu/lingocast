import React from 'react';
import { Navigate, useLocation } from 'react-router-dom';
import { useAppSelector } from '@/app/hooks';
import { StaffRole } from '@/types/auth';
import { AppPermission, hasPermission } from './permissions';
import { UnauthorizedState } from '@/components/UnauthorizedState';
import { LoadingState } from '@/components/LoadingState';

/**
 * Ensures user is authenticated as a Staff member.
 * Redirects unauthenticated users to /login.
 * Redirects recipients to /portal.
 */
export const StaffGuard: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { isAuthenticated, actorType, isInitialized, isLoading } = useAppSelector(
    (state) => state.auth
  );
  const location = useLocation();

  if (!isInitialized && isLoading) {
    return <LoadingState message="Restoring staff session..." />;
  }

  if (!isAuthenticated) {
    return <Navigate to="/login" state={{ from: location }} replace />;
  }

  if (actorType !== 'staff') {
    return <Navigate to="/portal" replace />;
  }

  return <>{children}</>;
};

/**
 * Ensures user is authenticated as a Registered Recipient.
 * Redirects unauthenticated users to /login.
 * Redirects staff members to /app/dashboard.
 */
export const RecipientGuard: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { isAuthenticated, actorType, isInitialized, isLoading } = useAppSelector(
    (state) => state.auth
  );
  const location = useLocation();

  if (!isInitialized && isLoading) {
    return <LoadingState message="Restoring recipient session..." />;
  }

  if (!isAuthenticated) {
    return <Navigate to="/login" state={{ from: location }} replace />;
  }

  if (actorType !== 'recipient') {
    return <Navigate to="/app/dashboard" replace />;
  }

  return <>{children}</>;
};

/**
 * Enforces role-based or permission-based access inside the staff workspace.
 */
interface RoleGuardProps {
  children: React.ReactNode;
  allowedRoles?: StaffRole[];
  requiredPermission?: AppPermission;
}

export const RoleGuard: React.FC<RoleGuardProps> = ({
  children,
  allowedRoles,
  requiredPermission,
}) => {
  const { activeOrganization, permissions } = useAppSelector((state) => state.auth);

  if (!activeOrganization) {
    return (
      <UnauthorizedState
        title="Organization Required"
        message="Please select an active organization to access this workspace."
      />
    );
  }

  if (allowedRoles && !allowedRoles.includes(activeOrganization.role)) {
    return (
      <UnauthorizedState
        title="Access Restricted"
        message={`This section requires one of the following roles: ${allowedRoles.join(
          ', '
        )}. Your current role is ${activeOrganization.role}.`}
      />
    );
  }

  if (requiredPermission && !hasPermission(permissions, requiredPermission)) {
    return (
      <UnauthorizedState
        title="Insufficient Permissions"
        message={`You do not have the required permission (${requiredPermission}) in this organization.`}
      />
    );
  }

  return <>{children}</>;
};

/**
 * Public route guard: redirects authenticated users to their respective home.
 */
export const PublicOnlyGuard: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { isAuthenticated, actorType, isInitialized, isLoading } = useAppSelector(
    (state) => state.auth
  );

  if (!isInitialized && isLoading) {
    return <LoadingState message="Checking session..." />;
  }

  if (isAuthenticated) {
    if (actorType === 'staff') {
      return <Navigate to="/app/dashboard" replace />;
    }
    if (actorType === 'recipient') {
      return <Navigate to="/portal" replace />;
    }
  }

  return <>{children}</>;
};

