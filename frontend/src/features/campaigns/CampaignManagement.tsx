import React, { useState, useEffect, useCallback } from 'react';
import {
  Box,
  Button,
  Card,
  Chip,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  Grid,
  IconButton,
  MenuItem,
  TextField,
  Typography,
  Alert,
  Tooltip,
  Divider,
  FormControlLabel,
  Checkbox,
  Stack,
  InputAdornment,
} from '@mui/material';
import {
  Plus,
  Edit2,
  Trash2,
  Search,
  Calendar,
  Send,
  CheckCircle,
  XCircle,
  AlertTriangle,
  UserCheck,
  Megaphone,
  Layers,
  Users,
  FileText,
} from 'lucide-react';
import { PageHeader } from '@/components/PageHeader';
import { EmptyState } from '@/components/EmptyState';
import { LoadingState } from '@/components/LoadingState';
import { useAppSelector } from '@/app/hooks';
import { campaignsApi } from '@/api/campaigns';
import { segmentsApi } from '@/api/segments';
import { templatesApi } from '@/api/templates';
import { organizationsApi, StaffMembership } from '@/api/organizations';
import { Campaign, CampaignType, CampaignStatus } from '@/types/campaign';
import { AudienceSegment } from '@/types/segment';
import { CommunicationTemplate, CampaignContent } from '@/types/template';

const CAMPAIGN_TYPE_LABELS: Record<CampaignType, string> = {
  AWARENESS: 'Public Awareness Drive',
  EMERGENCY: 'Emergency Alert',
  EDUCATIONAL: 'Educational Notification',
  ORGANIZATIONAL: 'Organizational Announcement',
};

const CAMPAIGN_TYPE_COLORS: Record<CampaignType, 'primary' | 'error' | 'info' | 'secondary'> = {
  AWARENESS: 'primary',
  EMERGENCY: 'error',
  EDUCATIONAL: 'info',
  ORGANIZATIONAL: 'secondary',
};

const STATUS_CHIP_COLORS: Record<CampaignStatus, 'default' | 'warning' | 'success' | 'error' | 'info'> = {
  DRAFT: 'default',
  IN_REVIEW: 'warning',
  APPROVED: 'success',
  REJECTED: 'error',
  SCHEDULED: 'info',
  RUNNING: 'info',
  COMPLETED: 'default',
  CANCELLED: 'default',
};

export const CampaignManagement: React.FC = () => {
  const { activeOrganization } = useAppSelector((state) => state.auth);
  const userRole = activeOrganization?.role;

  const canManage = userRole === 'ORG_ADMIN' || userRole === 'CAMPAIGN_MANAGER';
  const isAdmin = userRole === 'ORG_ADMIN';

  const [campaigns, setCampaigns] = useState<Campaign[]>([]);
  const [segments, setSegments] = useState<AudienceSegment[]>([]);
  const [staffList, setStaffList] = useState<StaffMembership[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [apiError, setApiError] = useState<string | null>(null);

  // Filters
  const [searchTerm, setSearchTerm] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [typeFilter, setTypeFilter] = useState('');

  // Create / Edit Dialog State
  const [dialogOpen, setDialogOpen] = useState(false);
  const [editingCampaign, setEditingCampaign] = useState<Campaign | null>(null);
  const [title, setTitle] = useState('');
  const [description, setDescription] = useState('');
  const [campaignType, setCampaignType] = useState<CampaignType>('AWARENESS');
  const [objectives, setObjectives] = useState('');
  const [startsAt, setStartsAt] = useState('');
  const [endsAt, setEndsAt] = useState('');
  const [selectedSegmentIds, setSelectedSegmentIds] = useState<string[]>([]);
  const [formError, setFormError] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  // Review Dialog State
  const [reviewDialogOpen, setReviewDialogOpen] = useState(false);
  const [reviewCampaign, setReviewCampaign] = useState<Campaign | null>(null);
  const [rejectionReason, setRejectionReason] = useState('');
  const [reviewError, setReviewError] = useState<string | null>(null);

  // Specialist Assignment Dialog State
  const [assignDialogOpen, setAssignDialogOpen] = useState(false);
  const [assignCampaign, setAssignCampaign] = useState<Campaign | null>(null);

  // Campaign Content Dialog State
  const [contentDialogOpen, setContentDialogOpen] = useState(false);
  const [activeCampaignForContent, setActiveCampaignForContent] = useState<Campaign | null>(null);
  const [campaignContents, setCampaignContents] = useState<CampaignContent[]>([]);
  const [availableTemplates, setAvailableTemplates] = useState<CommunicationTemplate[]>([]);
  const [selectedTemplateToCopy, setSelectedTemplateToCopy] = useState('');
  const [contentActionMessage, setContentActionMessage] = useState<string | null>(null);
  const [contentLoading, setContentLoading] = useState(false);

  const loadData = useCallback(async () => {
    setIsLoading(true);
    setApiError(null);
    try {
      const [campaignsData, segmentsData] = await Promise.all([
        campaignsApi.list({
          search: searchTerm || undefined,
          status: statusFilter || undefined,
          campaign_type: typeFilter || undefined,
        }),
        segmentsApi.list(),
      ]);
      setCampaigns(campaignsData.results || []);
      setSegments(segmentsData.results || []);

      if (activeOrganization?.id) {
        try {
          const staff = await organizationsApi.listStaff(activeOrganization.id);
          setStaffList(staff);
        } catch {
          // Non-blocking staff list fetch
        }
      }
    } catch {
      setApiError('Failed to load campaigns. Please verify backend connection.');
    } finally {
      setIsLoading(false);
    }
  }, [searchTerm, statusFilter, typeFilter, activeOrganization?.id]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const handleOpenCreate = () => {
    setEditingCampaign(null);
    setTitle('');
    setDescription('');
    setCampaignType('AWARENESS');
    setObjectives('');
    setStartsAt('');
    setEndsAt('');
    setSelectedSegmentIds([]);
    setFormError(null);
    setDialogOpen(true);
  };

  const handleOpenEdit = (campaign: Campaign) => {
    setEditingCampaign(campaign);
    setTitle(campaign.title);
    setDescription(campaign.description || '');
    setCampaignType(campaign.campaign_type);
    setObjectives(campaign.objectives || '');
    setStartsAt(campaign.starts_at ? campaign.starts_at.slice(0, 16) : '');
    setEndsAt(campaign.ends_at ? campaign.ends_at.slice(0, 16) : '');
    setSelectedSegmentIds(campaign.segments.map((s) => s.id));
    setFormError(null);
    setDialogOpen(true);
  };

  const handleSaveCampaign = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!title.trim()) {
      setFormError('Campaign title is required.');
      return;
    }

    if (startsAt && endsAt && new Date(endsAt) < new Date(startsAt)) {
      setFormError('End date and time cannot be earlier than start date.');
      return;
    }

    setIsSubmitting(true);
    setFormError(null);

    const payload = {
      title: title.trim(),
      description: description.trim(),
      campaign_type: campaignType,
      objectives: objectives.trim(),
      starts_at: startsAt ? new Date(startsAt).toISOString() : null,
      ends_at: endsAt ? new Date(endsAt).toISOString() : null,
      segment_ids: selectedSegmentIds,
    };

    try {
      if (editingCampaign) {
        await campaignsApi.update(editingCampaign.id, payload);
      } else {
        await campaignsApi.create(payload);
      }
      setDialogOpen(false);
      loadData();
    } catch (err: any) {
      const fieldErrors = err?.response?.data?.field_errors;
      if (fieldErrors) {
        const firstErr = Object.values(fieldErrors)[0];
        setFormError(Array.isArray(firstErr) ? firstErr[0] : String(firstErr));
      } else {
        setFormError(err?.response?.data?.detail || 'Failed to save campaign.');
      }
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleDelete = async (id: string) => {
    if (window.confirm('Are you sure you want to delete this draft campaign?')) {
      try {
        await campaignsApi.delete(id);
        loadData();
      } catch (err: any) {
        setApiError(err?.response?.data?.detail || 'Failed to delete campaign.');
      }
    }
  };

  const handleSubmitForReview = async (id: string) => {
    try {
      await campaignsApi.submitForReview(id);
      loadData();
    } catch (err: any) {
      setApiError(err?.response?.data?.detail || 'Failed to submit campaign for review.');
    }
  };

  const handleOpenReview = (campaign: Campaign) => {
    setReviewCampaign(campaign);
    setRejectionReason('');
    setReviewError(null);
    setReviewDialogOpen(true);
  };

  const handleApprove = async () => {
    if (!reviewCampaign) return;
    try {
      await campaignsApi.approve(reviewCampaign.id);
      setReviewDialogOpen(false);
      loadData();
    } catch (err: any) {
      setReviewError(err?.response?.data?.detail || 'Failed to approve campaign.');
    }
  };

  const handleReject = async () => {
    if (!reviewCampaign) return;
    if (!rejectionReason.trim()) {
      setReviewError('Please specify the reason for campaign rejection.');
      return;
    }
    try {
      await campaignsApi.reject(reviewCampaign.id, rejectionReason.trim());
      setReviewDialogOpen(false);
      loadData();
    } catch (err: any) {
      setReviewError(err?.response?.data?.detail || 'Failed to reject campaign.');
    }
  };

  const handleToggleSegment = (segmentId: string) => {
    setSelectedSegmentIds((prev) =>
      prev.includes(segmentId) ? prev.filter((id) => id !== segmentId) : [...prev, segmentId]
    );
  };

  const handleToggleAssignment = async (campaignId: string, membershipId: string, isAssigned: boolean) => {
    try {
      if (isAssigned) {
        await campaignsApi.unassignStaff(campaignId, membershipId);
      } else {
        await campaignsApi.assignStaff(campaignId, membershipId);
      }
      loadData();
    } catch (err: any) {
      setApiError(err?.response?.data?.detail || 'Failed to update assignment.');
    }
  };

  const handleOpenContentDialog = async (camp: Campaign) => {
    setActiveCampaignForContent(camp);
    setContentDialogOpen(true);
    setContentLoading(true);
    setContentActionMessage(null);
    try {
      const [contents, templatesList] = await Promise.all([
        templatesApi.getCampaignContents(camp.id),
        templatesApi.list({ category: camp.campaign_type }),
      ]);
      setCampaignContents(contents);
      setAvailableTemplates(templatesList.results);
    } catch {
      setApiError('Failed to load campaign contents.');
    } finally {
      setContentLoading(false);
    }
  };

  const handleSelectTemplateForCampaign = async () => {
    if (!activeCampaignForContent || !selectedTemplateToCopy) return;
    try {
      const resp = await templatesApi.selectTemplateForCampaign(
        activeCampaignForContent.id,
        selectedTemplateToCopy
      );
      setCampaignContents((prev) => [...prev, resp.content]);
      setContentActionMessage(
        'Template selected! Content copied independently into this campaign. Later changes to the template library will not affect this campaign.'
      );
      setSelectedTemplateToCopy('');
      loadData();
    } catch (err: any) {
      setApiError(err?.response?.data?.detail || 'Failed to select template.');
    }
  };

  return (
    <Box>
      <PageHeader
        title="Awareness Campaigns"
        subtitle={`Planning, review, and execution of public awareness initiatives for ${activeOrganization?.name}.`}
        breadcrumbs={[
          { label: 'Workspace', path: '/app/dashboard' },
          { label: 'Campaigns' },
        ]}
        action={
          canManage ? (
            <Button
              variant="contained"
              startIcon={<Plus size={18} />}
              onClick={handleOpenCreate}
            >
              New Campaign
            </Button>
          ) : undefined
        }
      />

      {apiError && (
        <Alert severity="error" sx={{ mb: 3 }} action={<Button size="small" onClick={loadData}>Retry</Button>}>
          {apiError}
        </Alert>
      )}

      {/* Filter and Search Bar */}
      <Card sx={{ p: 2, mb: 3 }}>
        <Grid container spacing={2} alignItems="center">
          <Grid item xs={12} sm={5}>
            <TextField
              fullWidth
              size="small"
              placeholder="Search campaigns by title, description or objectives..."
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              InputProps={{
                startAdornment: (
                  <InputAdornment position="start">
                    <Search size={18} />
                  </InputAdornment>
                ),
              }}
            />
          </Grid>
          <Grid item xs={6} sm={3.5}>
            <TextField
              select
              fullWidth
              size="small"
              label="Status"
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
            >
              <MenuItem value="">All Statuses</MenuItem>
              <MenuItem value="DRAFT">Draft</MenuItem>
              <MenuItem value="IN_REVIEW">In Review</MenuItem>
              <MenuItem value="APPROVED">Approved</MenuItem>
              <MenuItem value="REJECTED">Rejected</MenuItem>
            </TextField>
          </Grid>
          <Grid item xs={6} sm={3.5}>
            <TextField
              select
              fullWidth
              size="small"
              label="Campaign Type"
              value={typeFilter}
              onChange={(e) => setTypeFilter(e.target.value)}
            >
              <MenuItem value="">All Categories</MenuItem>
              <MenuItem value="AWARENESS">Public Awareness Drive</MenuItem>
              <MenuItem value="EMERGENCY">Emergency Alert</MenuItem>
              <MenuItem value="EDUCATIONAL">Educational Notification</MenuItem>
              <MenuItem value="ORGANIZATIONAL">Organizational Announcement</MenuItem>
            </TextField>
          </Grid>
        </Grid>
      </Card>

      {/* Campaigns List */}
      {isLoading ? (
        <LoadingState message="Loading campaign initiatives..." />
      ) : campaigns.length === 0 ? (
        <EmptyState
          icon={<Megaphone size={48} />}
          title="No Campaigns Found"
          description="Plan public awareness drives, emergency alerts, educational notifications, or announcements targeted to defined audience segments."
          actionLabel={canManage ? 'Draft First Campaign' : undefined}
          onAction={canManage ? handleOpenCreate : undefined}
        />
      ) : (
        <Grid container spacing={3}>
          {campaigns.map((camp) => {
            const isDraft = camp.status === 'DRAFT';
            const isInReview = camp.status === 'IN_REVIEW';
            const isApproved = camp.status === 'APPROVED';
            const isRejected = camp.status === 'REJECTED';

            const totalReach = camp.segments.reduce((acc, s) => acc + (s.matching_count || 0), 0);

            return (
              <Grid item xs={12} key={camp.id}>
                <Card sx={{ p: 3, borderLeft: '4px solid', borderColor: `${CAMPAIGN_TYPE_COLORS[camp.campaign_type]}.main` }}>
                  <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', flexWrap: 'wrap', gap: 1, mb: 1.5 }}>
                    <Box>
                      <Stack direction="row" spacing={1} alignItems="center" sx={{ mb: 0.5 }}>
                        <Typography variant="h6" fontWeight={700}>
                          {camp.title}
                        </Typography>
                        <Chip
                          label={CAMPAIGN_TYPE_LABELS[camp.campaign_type]}
                          size="small"
                          color={CAMPAIGN_TYPE_COLORS[camp.campaign_type]}
                          variant="outlined"
                        />
                        <Chip
                          label={camp.status.replace('_', ' ')}
                          size="small"
                          color={STATUS_CHIP_COLORS[camp.status]}
                        />
                      </Stack>
                      <Typography variant="caption" color="text.secondary">
                        Created by {camp.created_by_name || 'Staff Member'} on {new Date(camp.created_at).toLocaleDateString()}
                      </Typography>
                    </Box>

                    {/* Action Controls */}
                    <Stack direction="row" spacing={1}>
                      {canManage && (isDraft || isRejected) && (
                        <Button
                          variant="contained"
                          color="primary"
                          size="small"
                          startIcon={<Send size={15} />}
                          onClick={() => handleSubmitForReview(camp.id)}
                        >
                          Submit for Review
                        </Button>
                      )}

                      {isAdmin && isInReview && (
                        <Button
                          variant="contained"
                          color="warning"
                          size="small"
                          startIcon={<AlertTriangle size={15} />}
                          onClick={() => handleOpenReview(camp)}
                        >
                          Review & Decide
                        </Button>
                      )}

                      {canManage && (isDraft || isRejected) && (
                        <Tooltip title="Edit Campaign">
                          <IconButton size="small" onClick={() => handleOpenEdit(camp)}>
                            <Edit2 size={16} />
                          </IconButton>
                        </Tooltip>
                      )}

                      {canManage && isDraft && (
                        <Tooltip title="Delete Draft">
                          <IconButton size="small" color="error" onClick={() => handleDelete(camp.id)}>
                            <Trash2 size={16} />
                          </IconButton>
                        </Tooltip>
                      )}

                      {canManage && (
                        <Tooltip title="Manage Specialist Assignments">
                          <IconButton
                            size="small"
                            color="info"
                            onClick={() => {
                              setAssignCampaign(camp);
                              setAssignDialogOpen(true);
                            }}
                          >
                            <UserCheck size={16} />
                          </IconButton>
                        </Tooltip>
                      )}

                      <Button
                        variant="outlined"
                        size="small"
                        startIcon={<FileText size={15} />}
                        onClick={() => handleOpenContentDialog(camp)}
                      >
                        Content ({camp.contents?.length || 0})
                      </Button>
                    </Stack>
                  </Box>

                  {/* Description & Objectives */}
                  {camp.description && (
                    <Typography variant="body2" sx={{ mb: 1 }}>
                      {camp.description}
                    </Typography>
                  )}
                  {camp.objectives && (
                    <Typography variant="body2" color="text.secondary" sx={{ mb: 2, fontStyle: 'italic' }}>
                      Objectives: {camp.objectives}
                    </Typography>
                  )}

                  {/* Dates & Timeline */}
                  {(camp.starts_at || camp.ends_at) && (
                    <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, mb: 2, color: 'text.secondary' }}>
                      <Calendar size={16} />
                      <Typography variant="caption">
                        Timeline: {camp.starts_at ? new Date(camp.starts_at).toLocaleDateString() : 'Immediate'} — {camp.ends_at ? new Date(camp.ends_at).toLocaleDateString() : 'Ongoing'}
                      </Typography>
                    </Box>
                  )}

                  {/* Rejection Alert if Rejected */}
                  {isRejected && camp.rejection_reason && (
                    <Alert severity="error" sx={{ mb: 2 }}>
                      <Typography variant="subtitle2" fontWeight={700}>
                        Revision Requested by Administrator:
                      </Typography>
                      <Typography variant="body2">{camp.rejection_reason}</Typography>
                    </Alert>
                  )}

                  {/* Approval Banner if Approved */}
                  {isApproved && (
                    <Alert severity="success" sx={{ mb: 2 }}>
                      Approved by {camp.approved_by_name || 'Organization Administrator'} on{' '}
                      {camp.reviewed_at ? new Date(camp.reviewed_at).toLocaleDateString() : 'Record'}. Ready for content preparation.
                    </Alert>
                  )}

                  <Divider sx={{ my: 1.5 }} />

                  {/* Target Audience Segments & Reach */}
                  <Grid container spacing={2} alignItems="center">
                    <Grid item xs={12} md={7}>
                      <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, flexWrap: 'wrap' }}>
                        <Layers size={16} color="#73A5CA" />
                        <Typography variant="caption" fontWeight={600} color="text.secondary">
                          Target Segments ({camp.segments.length}):
                        </Typography>
                        {camp.segments.length === 0 ? (
                          <Typography variant="caption" color="text.secondary">
                            No segments linked yet.
                          </Typography>
                        ) : (
                          camp.segments.map((seg) => (
                            <Chip
                              key={seg.id}
                              label={`${seg.name} (${seg.matching_count || 0})`}
                              size="small"
                              variant="outlined"
                              sx={{ fontSize: '0.75rem' }}
                            />
                          ))
                        )}
                      </Box>
                    </Grid>

                    <Grid item xs={12} md={5}>
                      <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: { xs: 'flex-start', md: 'flex-end' }, gap: 1 }}>
                        <Users size={16} color="#2A1A0E" />
                        <Typography variant="caption" fontWeight={700}>
                          Estimated Reach: {totalReach.toLocaleString()} Citizens
                        </Typography>
                        {camp.assignments.length > 0 && (
                          <Chip
                            label={`${camp.assignments.length} Specialist${camp.assignments.length > 1 ? 's' : ''} Assigned`}
                            size="small"
                            color="info"
                            sx={{ ml: 1, fontSize: '0.72rem' }}
                          />
                        )}
                      </Box>
                    </Grid>
                  </Grid>
                </Card>
              </Grid>
            );
          })}
        </Grid>
      )}

      {/* Create / Edit Campaign Dialog */}
      <Dialog open={dialogOpen} onClose={() => setDialogOpen(false)} maxWidth="md" fullWidth>
        <form onSubmit={handleSaveCampaign}>
          <DialogTitle sx={{ fontWeight: 700 }}>
            {editingCampaign ? 'Edit Campaign Initiative' : 'Plan New Awareness Campaign'}
          </DialogTitle>
          <DialogContent dividers>
            {formError && (
              <Alert severity="error" sx={{ mb: 2 }}>
                {formError}
              </Alert>
            )}

            <Grid container spacing={2}>
              <Grid item xs={12} sm={8}>
                <TextField
                  fullWidth
                  required
                  label="Campaign Title"
                  value={title}
                  onChange={(e) => setTitle(e.target.value)}
                  placeholder="e.g. Statewide Polio Immunization Campaign 2026"
                />
              </Grid>
              <Grid item xs={12} sm={4}>
                <TextField
                  select
                  fullWidth
                  required
                  label="Category / Type"
                  value={campaignType}
                  onChange={(e) => setCampaignType(e.target.value as CampaignType)}
                >
                  <MenuItem value="AWARENESS">Public Awareness Drive</MenuItem>
                  <MenuItem value="EMERGENCY">Emergency Alert</MenuItem>
                  <MenuItem value="EDUCATIONAL">Educational Notification</MenuItem>
                  <MenuItem value="ORGANIZATIONAL">Organizational Announcement</MenuItem>
                </TextField>
              </Grid>

              <Grid item xs={12}>
                <TextField
                  fullWidth
                  multiline
                  rows={2}
                  label="Campaign Description"
                  value={description}
                  onChange={(e) => setDescription(e.target.value)}
                  placeholder="Explain the background and key message of this campaign..."
                />
              </Grid>

              <Grid item xs={12}>
                <TextField
                  fullWidth
                  multiline
                  rows={2}
                  label="Initiative Objectives"
                  value={objectives}
                  onChange={(e) => setObjectives(e.target.value)}
                  placeholder="Specific measurable outcomes (e.g. Notify 50,000 households in rural zones)..."
                />
              </Grid>

              <Grid item xs={12} sm={6}>
                <TextField
                  fullWidth
                  type="datetime-local"
                  label="Campaign Start"
                  InputLabelProps={{ shrink: true }}
                  value={startsAt}
                  onChange={(e) => setStartsAt(e.target.value)}
                />
              </Grid>
              <Grid item xs={12} sm={6}>
                <TextField
                  fullWidth
                  type="datetime-local"
                  label="Campaign End"
                  InputLabelProps={{ shrink: true }}
                  value={endsAt}
                  onChange={(e) => setEndsAt(e.target.value)}
                />
              </Grid>
            </Grid>

            <Divider sx={{ my: 3 }} />

            {/* Target Audience Segment Multi-Select */}
            <Typography variant="subtitle2" fontWeight={700} sx={{ mb: 1 }}>
              Target Audience Segments:
            </Typography>
            <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
              Select one or more saved audience segments to target with this campaign initiative.
            </Typography>

            {segments.length === 0 ? (
              <Alert severity="info">
                No audience segments defined yet. You can create saved segments under the Audience Segments tab.
              </Alert>
            ) : (
              <Grid container spacing={1}>
                {segments.map((seg) => {
                  const isChecked = selectedSegmentIds.includes(seg.id);
                  return (
                    <Grid item xs={12} sm={6} key={seg.id}>
                      <Card
                        variant="outlined"
                        sx={{
                          p: 1.5,
                          cursor: 'pointer',
                          borderColor: isChecked ? 'primary.main' : 'divider',
                          backgroundColor: isChecked ? 'action.hover' : 'background.paper',
                        }}
                        onClick={() => handleToggleSegment(seg.id)}
                      >
                        <FormControlLabel
                          control={<Checkbox checked={isChecked} onChange={() => handleToggleSegment(seg.id)} />}
                          label={
                            <Box>
                              <Typography variant="subtitle2" fontWeight={600}>
                                {seg.name}
                              </Typography>
                              <Typography variant="caption" color="text.secondary">
                                {seg.matching_count || 0} matching contacts
                              </Typography>
                            </Box>
                          }
                          sx={{ m: 0, width: '100%' }}
                        />
                      </Card>
                    </Grid>
                  );
                })}
              </Grid>
            )}
          </DialogContent>
          <DialogActions sx={{ px: 3, py: 2 }}>
            <Button onClick={() => setDialogOpen(false)}>Cancel</Button>
            <Button type="submit" variant="contained" disabled={isSubmitting}>
              {editingCampaign ? 'Save Changes' : 'Create Campaign'}
            </Button>
          </DialogActions>
        </form>
      </Dialog>

      {/* Review Dialog for Org Admins */}
      <Dialog open={reviewDialogOpen} onClose={() => setReviewDialogOpen(false)} maxWidth="sm" fullWidth>
        <DialogTitle sx={{ fontWeight: 700 }}>Campaign Review & Approval</DialogTitle>
        <DialogContent dividers>
          {reviewError && (
            <Alert severity="error" sx={{ mb: 2 }}>
              {reviewError}
            </Alert>
          )}

          {reviewCampaign && (
            <Box sx={{ mb: 3 }}>
              <Typography variant="h6" fontWeight={700}>
                {reviewCampaign.title}
              </Typography>
              <Typography variant="caption" color="text.secondary" display="block" sx={{ mb: 1 }}>
                Submitted by {reviewCampaign.created_by_name || 'Staff'} • Category:{' '}
                {CAMPAIGN_TYPE_LABELS[reviewCampaign.campaign_type]}
              </Typography>
              <Typography variant="body2" sx={{ mb: 1 }}>
                {reviewCampaign.description || 'No description provided.'}
              </Typography>
              <Typography variant="body2" color="text.secondary">
                Targeting {reviewCampaign.segments.length} segment(s) with an estimated reach of{' '}
                {reviewCampaign.segments.reduce((acc, s) => acc + (s.matching_count || 0), 0)} citizens.
              </Typography>
            </Box>
          )}

          <Divider sx={{ my: 2 }} />

          <Typography variant="subtitle2" fontWeight={700} sx={{ mb: 1 }}>
            Rejection Feedback (Required only if rejecting):
          </Typography>
          <TextField
            fullWidth
            multiline
            rows={3}
            placeholder="Provide specific feedback or required revisions for the Campaign Manager..."
            value={rejectionReason}
            onChange={(e) => setRejectionReason(e.target.value)}
          />
        </DialogContent>
        <DialogActions sx={{ px: 3, py: 2 }}>
          <Button onClick={() => setReviewDialogOpen(false)}>Cancel</Button>
          <Button
            variant="outlined"
            color="error"
            startIcon={<XCircle size={16} />}
            onClick={handleReject}
          >
            Reject with Feedback
          </Button>
          <Button
            variant="contained"
            color="success"
            startIcon={<CheckCircle size={16} />}
            onClick={handleApprove}
          >
            Approve Campaign
          </Button>
        </DialogActions>
      </Dialog>

      {/* Specialist Assignment Dialog */}
      <Dialog open={assignDialogOpen} onClose={() => setAssignDialogOpen(false)} maxWidth="sm" fullWidth>
        <DialogTitle sx={{ fontWeight: 700 }}>Assign Communication Specialists</DialogTitle>
        <DialogContent dividers>
          <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
            Assign communication specialists to collaborate on content preparation for{' '}
            <strong>{assignCampaign?.title}</strong>.
          </Typography>

          {staffList.length === 0 ? (
            <Alert severity="info">No other staff members found in this organization.</Alert>
          ) : (
            <Stack spacing={1}>
              {staffList.map((member) => {
                const isAssigned = assignCampaign?.assignments.some((a) => a.id === member.id) ?? false;
                return (
                  <Card key={member.id} variant="outlined" sx={{ p: 1.5 }}>
                    <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                      <Box>
                        <Typography variant="subtitle2" fontWeight={600}>
                          {member.full_name}
                        </Typography>
                        <Typography variant="caption" color="text.secondary">
                          {member.email} • {member.role.replace('_', ' ')}
                        </Typography>
                      </Box>
                      <Button
                        size="small"
                        variant={isAssigned ? 'outlined' : 'contained'}
                        color={isAssigned ? 'error' : 'primary'}
                        onClick={() => assignCampaign && handleToggleAssignment(assignCampaign.id, member.id, isAssigned)}
                      >
                        {isAssigned ? 'Remove' : 'Assign'}
                      </Button>
                    </Box>
                  </Card>
                );
              })}
            </Stack>
          )}
        </DialogContent>
        <DialogActions sx={{ px: 3, py: 2 }}>
          <Button onClick={() => setAssignDialogOpen(false)}>Done</Button>
        </DialogActions>
      </Dialog>

      {/* Campaign Content & Template Selection Dialog */}
      <Dialog
        open={contentDialogOpen}
        onClose={() => setContentDialogOpen(false)}
        maxWidth="md"
        fullWidth
      >
        <DialogTitle sx={{ fontWeight: 700 }}>
          Campaign Content & Message Variants: {activeCampaignForContent?.title}
        </DialogTitle>
        <DialogContent dividers>
          <Alert severity="info" sx={{ mb: 3 }}>
            <strong>Campaign Content Copy Architecture:</strong> Selecting a reusable template copies its content into an independent campaign-specific record. Later changes to the template library will not affect this campaign.
          </Alert>

          {contentActionMessage && (
            <Alert severity="success" sx={{ mb: 2 }}>
              {contentActionMessage}
            </Alert>
          )}

          {/* Select Reusable Template Selector */}
          <Box sx={{ p: 2, mb: 3, borderRadius: 1, backgroundColor: 'action.hover' }}>
            <Typography variant="subtitle2" fontWeight={700} sx={{ mb: 1 }}>
              Select Reusable Template to Copy:
            </Typography>
            <Grid container spacing={2} alignItems="center">
              <Grid item xs={12} sm={8}>
                <TextField
                  select
                  fullWidth
                  size="small"
                  label="Available Reusable Templates"
                  value={selectedTemplateToCopy}
                  onChange={(e) => setSelectedTemplateToCopy(e.target.value)}
                >
                  <MenuItem value="">-- Choose a template to snapshot --</MenuItem>
                  {availableTemplates.map((tpl) => (
                    <MenuItem key={tpl.id} value={tpl.id}>
                      {tpl.name} ({tpl.language} • {tpl.category})
                    </MenuItem>
                  ))}
                </TextField>
              </Grid>
              <Grid item xs={12} sm={4}>
                <Button
                  fullWidth
                  variant="contained"
                  color="primary"
                  disabled={!selectedTemplateToCopy}
                  onClick={handleSelectTemplateForCampaign}
                >
                  Copy to Campaign
                </Button>
              </Grid>
            </Grid>
          </Box>

          <Divider sx={{ my: 2 }} />

          <Typography variant="subtitle2" fontWeight={700} sx={{ mb: 1 }}>
            Campaign Message Copies ({campaignContents.length}):
          </Typography>

          {contentLoading ? (
            <LoadingState message="Loading campaign content..." />
          ) : campaignContents.length === 0 ? (
            <Typography variant="body2" color="text.secondary">
              No message content created yet. Select a template above or draft custom content.
            </Typography>
          ) : (
            <Stack spacing={2}>
              {campaignContents.map((cc) => (
                <Card key={cc.id} variant="outlined" sx={{ p: 2 }}>
                  <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 1 }}>
                    <Stack direction="row" spacing={1} alignItems="center">
                      <Chip label={cc.language} size="small" color="primary" />
                      <Chip label={cc.content_status} size="small" variant="outlined" />
                    </Stack>
                    <Typography variant="caption" color="text.secondary">
                      Last edited: {new Date(cc.updated_at).toLocaleDateString()}
                    </Typography>
                  </Box>

                  {cc.subject && (
                    <Typography variant="subtitle2" fontWeight={600} sx={{ mb: 0.5 }}>
                      Subject: {cc.subject}
                    </Typography>
                  )}

                  <Box
                    sx={{
                      p: 1.5,
                      borderRadius: 1,
                      backgroundColor: 'background.default',
                      border: '1px solid',
                      borderColor: 'divider',
                      fontFamily: 'monospace',
                      fontSize: '0.82rem',
                      whiteSpace: 'pre-wrap',
                    }}
                  >
                    {cc.content}
                  </Box>
                </Card>
              ))}
            </Stack>
          )}
        </DialogContent>
        <DialogActions sx={{ px: 3, py: 2 }}>
          <Button onClick={() => setContentDialogOpen(false)}>Close</Button>
        </DialogActions>
      </Dialog>
    </Box>
  );
};
