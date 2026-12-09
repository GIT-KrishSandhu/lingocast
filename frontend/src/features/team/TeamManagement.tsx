import React, { useState, useEffect, useCallback, useMemo } from 'react';
import {
  Box,
  Paper,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Typography,
  Chip,
  Button,
  IconButton,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  TextField,
  MenuItem,
  Alert,
  CircularProgress,
  InputAdornment,
  Grid,
  Card,
  CardContent,
  Tooltip,
} from '@mui/material';
import { PageHeader } from '@/components/PageHeader';
import { useAppSelector } from '@/app/hooks';
import { useI18n } from '@/i18n';
import { organizationsApi } from '@/api/organizations';
import { StaffMemberDetail, StaffRole, MembershipStatus } from '@/types/auth';
import {
  UserPlus,
  Search,
  Shield,
  Megaphone,
  FileText,
  UserCheck,
  UserX,
  Users,
  RefreshCw,
} from 'lucide-react';

const ROLE_DISPLAY_NAMES: Record<StaffRole, string> = {
  ORG_ADMIN: 'Organization Administrator',
  CAMPAIGN_MANAGER: 'Campaign Manager',
  COMMUNICATION_SPECIALIST: 'Communication Specialist',
};

const ROLE_ICONS: Record<StaffRole, React.ReactNode> = {
  ORG_ADMIN: <Shield size={14} />,
  CAMPAIGN_MANAGER: <Megaphone size={14} />,
  COMMUNICATION_SPECIALIST: <FileText size={14} />,
};

export const TeamManagement: React.FC = () => {
  const { activeOrganization, user } = useAppSelector((state) => state.auth);
  const { t } = useI18n();

  const [staffList, setStaffList] = useState<StaffMemberDetail[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [successMessage, setSuccessMessage] = useState<string | null>(null);
  const [searchQuery, setSearchQuery] = useState('');

  // Add Staff Modal State
  const [isAddModalOpen, setIsAddModalOpen] = useState(false);
  const [newFullName, setNewFullName] = useState('');
  const [newEmail, setNewEmail] = useState('');
  const [newRole, setNewRole] = useState<StaffRole>('CAMPAIGN_MANAGER');
  const [newPassword, setNewPassword] = useState('Password123!');
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [modalError, setModalError] = useState<string | null>(null);

  // Edit Role Modal State
  const [editingMember, setEditingMember] = useState<StaffMemberDetail | null>(null);
  const [editRole, setEditRole] = useState<StaffRole>('CAMPAIGN_MANAGER');
  const [isUpdatingRole, setIsUpdatingRole] = useState(false);

  const fetchStaff = useCallback(async () => {
    if (!activeOrganization?.id) return;
    setIsLoading(true);
    setErrorMessage(null);
    try {
      const data = await organizationsApi.listStaff(activeOrganization.id);
      setStaffList(data);
    } catch (err: unknown) {
      const msg =
        (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail ||
        'Failed to load organization staff members.';
      setErrorMessage(msg);
    } finally {
      setIsLoading(false);
    }
  }, [activeOrganization?.id]);

  useEffect(() => {
    fetchStaff();
  }, [fetchStaff]);

  const handleOpenAddModal = () => {
    setNewFullName('');
    setNewEmail('');
    setNewRole('CAMPAIGN_MANAGER');
    setNewPassword('Password123!');
    setModalError(null);
    setIsAddModalOpen(true);
  };

  const handleCloseAddModal = () => {
    if (!isSubmitting) {
      setIsAddModalOpen(false);
    }
  };

  const handleAddStaffSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!activeOrganization?.id) return;

    if (!newFullName.trim() || !newEmail.trim()) {
      setModalError('Please provide both full name and email address.');
      return;
    }

    setIsSubmitting(true);
    setModalError(null);

    try {
      await organizationsApi.provisionStaff(activeOrganization.id, {
        full_name: newFullName.trim(),
        email: newEmail.trim().toLowerCase(),
        role: newRole,
        password: newPassword,
      });

      setSuccessMessage(`Staff member "${newFullName.trim()}" added successfully.`);
      setIsAddModalOpen(false);
      await fetchStaff();
    } catch (err: unknown) {
      const msg =
        (err as { response?: { data?: { detail?: string; email?: string[] } } })?.response?.data
          ?.detail ||
        (err as { response?: { data?: { email?: string[] } } })?.response?.data?.email?.[0] ||
        'Failed to add staff member. Please check input values.';
      setModalError(msg);
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleToggleStatus = async (member: StaffMemberDetail) => {
    if (!activeOrganization?.id) return;
    if (member.id === user?.id) {
      setErrorMessage('You cannot deactivate your own active administrator account.');
      return;
    }

    const nextStatus: MembershipStatus = member.status === 'ACTIVE' ? 'INACTIVE' : 'ACTIVE';
    try {
      await organizationsApi.updateStaff(activeOrganization.id, member.membership_id, {
        status: nextStatus,
      });
      setSuccessMessage(
        `Staff member "${member.full_name}" is now ${nextStatus === 'ACTIVE' ? 'Active' : 'Inactive'}.`
      );
      await fetchStaff();
    } catch (err: unknown) {
      const msg =
        (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail ||
        'Failed to update staff status.';
      setErrorMessage(msg);
    }
  };

  const handleOpenEditRole = (member: StaffMemberDetail) => {
    setEditingMember(member);
    setEditRole(member.role);
  };

  const handleSaveEditRole = async () => {
    if (!activeOrganization?.id || !editingMember) return;
    setIsUpdatingRole(true);
    try {
      await organizationsApi.updateStaff(activeOrganization.id, editingMember.membership_id, {
        role: editRole,
      });
      setSuccessMessage(`Role for "${editingMember.full_name}" updated to ${ROLE_DISPLAY_NAMES[editRole]}.`);
      setEditingMember(null);
      await fetchStaff();
    } catch (err: unknown) {
      const msg =
        (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail ||
        'Failed to update staff role.';
      setErrorMessage(msg);
    } finally {
      setIsUpdatingRole(false);
    }
  };

  // Filtered list based on search
  const filteredStaff = useMemo(() => {
    const q = searchQuery.toLowerCase().trim();
    if (!q) return staffList;
    return staffList.filter(
      (m) =>
        m.full_name.toLowerCase().includes(q) ||
        m.email.toLowerCase().includes(q) ||
        ROLE_DISPLAY_NAMES[m.role]?.toLowerCase().includes(q)
    );
  }, [staffList, searchQuery]);

  // Metric counts
  const adminCount = staffList.filter((m) => m.role === 'ORG_ADMIN' && m.status === 'ACTIVE').length;
  const managerCount = staffList.filter((m) => m.role === 'CAMPAIGN_MANAGER' && m.status === 'ACTIVE').length;
  const specialistCount = staffList.filter((m) => m.role === 'COMMUNICATION_SPECIALIST' && m.status === 'ACTIVE').length;

  return (
    <Box>
      <PageHeader
        title={t('team.title')}
        subtitle={`${t('team.subtitle')} (${activeOrganization?.name || 'LingoCast'})`}
        breadcrumbs={[
          { label: t('nav.workspace'), path: '/app/dashboard' },
          { label: t('nav.team') },
        ]}
        action={
          <Button
            variant="contained"
            color="primary"
            startIcon={<UserPlus size={18} />}
            onClick={handleOpenAddModal}
          >
            {t('team.addMember')}
          </Button>
        }
      />

      {/* Overview Cards */}
      <Grid container spacing={3} sx={{ mb: 4 }}>
        <Grid item xs={12} sm={6} md={3}>
          <Card>
            <CardContent>
              <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 1 }}>
                <Typography variant="body2" color="text.secondary">
                  Total Staff
                </Typography>
                <Users size={20} color="#2A1A0E" />
              </Box>
              <Typography variant="h4" fontWeight={700}>
                {staffList.length}
              </Typography>
              <Typography variant="caption" color="text.secondary">
                Organization members
              </Typography>
            </CardContent>
          </Card>
        </Grid>

        <Grid item xs={12} sm={6} md={3}>
          <Card>
            <CardContent>
              <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 1 }}>
                <Typography variant="body2" color="text.secondary">
                  Administrators
                </Typography>
                <Shield size={20} color="#2A1A0E" />
              </Box>
              <Typography variant="h4" fontWeight={700}>
                {adminCount}
              </Typography>
              <Typography variant="caption" color="text.secondary">
                Full organization access
              </Typography>
            </CardContent>
          </Card>
        </Grid>

        <Grid item xs={12} sm={6} md={3}>
          <Card>
            <CardContent>
              <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 1 }}>
                <Typography variant="body2" color="text.secondary">
                  Campaign Managers
                </Typography>
                <Megaphone size={20} color="#2A1A0E" />
              </Box>
              <Typography variant="h4" fontWeight={700}>
                {managerCount}
              </Typography>
              <Typography variant="caption" color="text.secondary">
                Audience & campaign planning
              </Typography>
            </CardContent>
          </Card>
        </Grid>

        <Grid item xs={12} sm={6} md={3}>
          <Card>
            <CardContent>
              <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 1 }}>
                <Typography variant="body2" color="text.secondary">
                  Specialists
                </Typography>
                <FileText size={20} color="#2A1A0E" />
              </Box>
              <Typography variant="h4" fontWeight={700}>
                {specialistCount}
              </Typography>
              <Typography variant="caption" color="text.secondary">
                Templates & content preparation
              </Typography>
            </CardContent>
          </Card>
        </Grid>
      </Grid>

      {/* Notifications */}
      {successMessage && (
        <Alert severity="success" sx={{ mb: 3 }} onClose={() => setSuccessMessage(null)}>
          {successMessage}
        </Alert>
      )}

      {errorMessage && (
        <Alert severity="error" sx={{ mb: 3 }} onClose={() => setErrorMessage(null)}>
          {errorMessage}
        </Alert>
      )}

      {/* Search & Actions Bar */}
      <Paper variant="outlined" sx={{ p: 2, mb: 3 }}>
        <Box sx={{ display: 'flex', gap: 2, alignItems: 'center' }}>
          <TextField
            size="small"
            placeholder="Search by name, email, or role..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            InputProps={{
              startAdornment: (
                <InputAdornment position="start">
                  <Search size={18} style={{ opacity: 0.65 }} />
                </InputAdornment>
              ),
            }}
            sx={{ flex: 1, maxWidth: 400 }}
          />
          <Box sx={{ flex: 1 }} />
          <Tooltip title={t('team.refreshList')}>
            <IconButton onClick={fetchStaff} disabled={isLoading}>
              <RefreshCw size={18} />
            </IconButton>
          </Tooltip>
        </Box>
      </Paper>

      {/* Staff Table */}
      <TableContainer component={Paper} variant="outlined">
        <Table>
          <TableHead sx={{ backgroundColor: '#FEF3E2' }}>
            <TableRow>
              <TableCell sx={{ fontWeight: 600 }}>{t('team.staffMember')}</TableCell>
              <TableCell sx={{ fontWeight: 600 }}>{t('team.role')}</TableCell>
              <TableCell sx={{ fontWeight: 600 }}>{t('common.status')}</TableCell>
              <TableCell sx={{ fontWeight: 600 }}>{t('team.joined')}</TableCell>
              <TableCell align="right" sx={{ fontWeight: 600 }}>
                {t('common.actions')}
              </TableCell>
            </TableRow>
          </TableHead>
          <TableBody>
            {isLoading ? (
              <TableRow>
                <TableCell colSpan={5} align="center" sx={{ py: 6 }}>
                  <CircularProgress size={32} />
                  <Typography variant="body2" color="text.secondary" sx={{ mt: 1 }}>
                    Loading staff directory...
                  </Typography>
                </TableCell>
              </TableRow>
            ) : filteredStaff.length === 0 ? (
              <TableRow>
                <TableCell colSpan={5} align="center" sx={{ py: 6 }}>
                  <Typography variant="body1" fontWeight={500}>
                    No staff members found.
                  </Typography>
                  <Typography variant="body2" color="text.secondary" sx={{ mt: 0.5 }}>
                    {searchQuery
                      ? 'Try adjusting your search criteria.'
                      : 'Click "Add Staff Member" to invite team members.'}
                  </Typography>
                </TableCell>
              </TableRow>
            ) : (
              filteredStaff.map((member) => {
                const isCurrentUser = member.id === user?.id;
                return (
                  <TableRow key={member.membership_id} hover>
                    <TableCell>
                      <Typography variant="subtitle2" fontWeight={600}>
                        {member.full_name} {isCurrentUser && '(You)'}
                      </Typography>
                      <Typography variant="body2" color="text.secondary">
                        {member.email}
                      </Typography>
                    </TableCell>
                    <TableCell>
                      <Chip
                        icon={ROLE_ICONS[member.role] as React.ReactElement}
                        label={ROLE_DISPLAY_NAMES[member.role]}
                        size="small"
                        variant="outlined"
                        color={
                          member.role === 'ORG_ADMIN'
                            ? 'primary'
                            : member.role === 'CAMPAIGN_MANAGER'
                            ? 'warning'
                            : 'info'
                        }
                      />
                    </TableCell>
                    <TableCell>
                      <Chip
                        label={member.status}
                        size="small"
                        color={member.status === 'ACTIVE' ? 'success' : 'default'}
                        variant={member.status === 'ACTIVE' ? 'filled' : 'outlined'}
                      />
                    </TableCell>
                    <TableCell>
                      <Typography variant="body2" color="text.secondary">
                        {new Date(member.created_at).toLocaleDateString()}
                      </Typography>
                    </TableCell>
                    <TableCell align="right">
                      <Box sx={{ display: 'flex', gap: 1, justifyContent: 'flex-end' }}>
                        <Button
                          size="small"
                          variant="outlined"
                          onClick={() => handleOpenEditRole(member)}
                        >
                          Change Role
                        </Button>
                        {isCurrentUser ? (
                          <Tooltip title="Cannot deactivate your own account">
                            <Box component="span">
                              <IconButton size="small" disabled>
                                <UserX size={18} />
                              </IconButton>
                            </Box>
                          </Tooltip>
                        ) : (
                          <Tooltip
                            title={
                              member.status === 'ACTIVE'
                                ? 'Deactivate Staff Access'
                                : 'Activate Staff Access'
                            }
                          >
                            <IconButton
                              size="small"
                              color={member.status === 'ACTIVE' ? 'default' : 'success'}
                              onClick={() => handleToggleStatus(member)}
                            >
                              {member.status === 'ACTIVE' ? <UserX size={18} /> : <UserCheck size={18} />}
                            </IconButton>
                          </Tooltip>
                        )}
                      </Box>
                    </TableCell>
                  </TableRow>
                );
              })
            )}
          </TableBody>
        </Table>
      </TableContainer>

      {/* Add Staff Dialog */}
      <Dialog open={isAddModalOpen} onClose={handleCloseAddModal} maxWidth="sm" fullWidth>
        <Box component="form" onSubmit={handleAddStaffSubmit} noValidate>
          <DialogTitle sx={{ fontWeight: 600 }}>Add Staff Member</DialogTitle>
          <DialogContent dividers>
            <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
              Provision a new staff account or grant access to an existing staff user in {activeOrganization?.name}.
            </Typography>

            {modalError && (
              <Alert severity="error" sx={{ mb: 2 }}>
                {modalError}
              </Alert>
            )}

            <TextField
              margin="normal"
              required
              fullWidth
              id="new_full_name"
              label="Full Name"
              placeholder="e.g. Ramesh Chandra"
              value={newFullName}
              onChange={(e) => setNewFullName(e.target.value)}
              InputLabelProps={{ shrink: true }}
              autoFocus
            />

            <TextField
              margin="normal"
              required
              fullWidth
              id="new_email"
              label="Email Address"
              type="email"
              placeholder="e.g. ramesh@example.org"
              value={newEmail}
              onChange={(e) => setNewEmail(e.target.value)}
              InputLabelProps={{ shrink: true }}
            />

            <TextField
              margin="normal"
              select
              required
              fullWidth
              id="new_role"
              label="Assigned Role"
              value={newRole}
              onChange={(e) => setNewRole(e.target.value as StaffRole)}
              InputLabelProps={{ shrink: true }}
              helperText="Determines permissions across audience, campaigns, and templates."
            >
              <MenuItem value="CAMPAIGN_MANAGER">
                Campaign Manager — Plans campaigns & manages audience segments
              </MenuItem>
              <MenuItem value="COMMUNICATION_SPECIALIST">
                Communication Specialist — Curates templates & prepares campaign content
              </MenuItem>
              <MenuItem value="ORG_ADMIN">
                Organization Administrator — Full admin authority & campaign approvals
              </MenuItem>
            </TextField>

            <TextField
              margin="normal"
              fullWidth
              id="new_password"
              label="Initial Password"
              value={newPassword}
              onChange={(e) => setNewPassword(e.target.value)}
              InputLabelProps={{ shrink: true }}
              helperText="Temporary password for the user's first login."
            />
          </DialogContent>
          <DialogActions sx={{ p: 2 }}>
            <Button onClick={handleCloseAddModal} disabled={isSubmitting}>
              Cancel
            </Button>
            <Button
              type="submit"
              variant="contained"
              disabled={isSubmitting}
              startIcon={isSubmitting ? <CircularProgress size={16} color="inherit" /> : <UserPlus size={16} />}
            >
              {isSubmitting ? 'Adding...' : 'Add Member'}
            </Button>
          </DialogActions>
        </Box>
      </Dialog>

      {/* Edit Role Dialog */}
      <Dialog open={Boolean(editingMember)} onClose={() => setEditingMember(null)} maxWidth="xs" fullWidth>
        <DialogTitle sx={{ fontWeight: 600 }}>Change Staff Role</DialogTitle>
        <DialogContent dividers>
          <Typography variant="body2" sx={{ mb: 2 }}>
            Update assigned role for <strong>{editingMember?.full_name}</strong>:
          </Typography>
          <TextField
            select
            fullWidth
            id="edit_role"
            label="Assigned Role"
            value={editRole}
            onChange={(e) => setEditRole(e.target.value as StaffRole)}
            InputLabelProps={{ shrink: true }}
          >
            <MenuItem value="CAMPAIGN_MANAGER">Campaign Manager</MenuItem>
            <MenuItem value="COMMUNICATION_SPECIALIST">Communication Specialist</MenuItem>
            <MenuItem value="ORG_ADMIN">Organization Administrator</MenuItem>
          </TextField>
        </DialogContent>
        <DialogActions sx={{ p: 2 }}>
          <Button onClick={() => setEditingMember(null)} disabled={isUpdatingRole}>
            Cancel
          </Button>
          <Button
            variant="contained"
            onClick={handleSaveEditRole}
            disabled={isUpdatingRole}
          >
            {isUpdatingRole ? 'Updating...' : 'Save Role'}
          </Button>
        </DialogActions>
      </Dialog>
    </Box>
  );
};
