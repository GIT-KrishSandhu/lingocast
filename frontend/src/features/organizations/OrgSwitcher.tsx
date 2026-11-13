import React from 'react';
import {
  Box,
  Typography,
  Select,
  MenuItem,
  FormControl,
  SelectChangeEvent,
  Chip,
} from '@mui/material';
import { Building2 } from 'lucide-react';
import { useAppDispatch, useAppSelector } from '@/app/hooks';
import { selectActiveOrgThunk } from '@/features/auth/authSlice';

export const OrgSwitcher: React.FC = () => {
  const dispatch = useAppDispatch();
  const { activeOrganization, memberships, isLoading } = useAppSelector((state) => state.auth);

  if (!activeOrganization) return null;

  const handleOrgChange = (event: SelectChangeEvent<string>) => {
    const selectedOrgId = event.target.value;
    if (selectedOrgId && selectedOrgId !== activeOrganization.id) {
      dispatch(selectActiveOrgThunk(selectedOrgId));
    }
  };

  // If user only belongs to 1 organization, show static chip
  if (memberships.length <= 1) {
    return (
      <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
        <Building2 size={18} color="#64748b" />
        <Typography variant="body2" fontWeight={600} color="text.primary">
          {activeOrganization.name}
        </Typography>
        <Chip
          label={activeOrganization.role.replace('_', ' ')}
          size="small"
          variant="outlined"
          sx={{ fontSize: '0.75rem', height: 22 }}
        />
      </Box>
    );
  }

  // Multiple organizations: allow switching strictly among verified memberships
  return (
    <Box sx={{ display: 'flex', alignItems: 'center', gap: 1.5 }}>
      <Building2 size={18} color="#64748b" />
      <FormControl size="small" sx={{ minWidth: 200 }}>
        <Select
          value={activeOrganization.id}
          onChange={handleOrgChange}
          disabled={isLoading}
          sx={{
            height: 36,
            fontSize: '0.875rem',
            backgroundColor: '#ffffff',
            fontWeight: 500,
          }}
          aria-label="Active Organization Selector"
        >
          {memberships.map((membership) => (
            <MenuItem key={membership.organization_id} value={membership.organization_id}>
              <Box sx={{ display: 'flex', justifyContent: 'space-between', width: '100%', gap: 1 }}>
                <span>{membership.organization_name}</span>
                <Typography variant="caption" color="text.secondary">
                  ({membership.role.replace('_', ' ')})
                </Typography>
              </Box>
            </MenuItem>
          ))}
        </Select>
      </FormControl>
    </Box>
  );
};

