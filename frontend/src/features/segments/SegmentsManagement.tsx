import React, { useState, useEffect, useCallback } from 'react';
import {
  Box,
  Card,
  CardContent,
  Typography,
  Button,
  Grid,
  Chip,
  IconButton,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  TextField,
  MenuItem,
  ToggleButtonGroup,
  ToggleButton,
  Divider,
  Alert,
  Tooltip,
} from '@mui/material';
import {
  Plus,
  Trash2,
  Edit2,
  PieChart,
  Users,
  Search,
  CheckCircle2,
} from 'lucide-react';
import { PageHeader } from '@/components/PageHeader';
import { LoadingState } from '@/components/LoadingState';
import { EmptyState } from '@/components/EmptyState';
import { segmentsApi } from '@/api/segments';
import {
  AudienceSegment,
  SegmentCriteria,
  SegmentCondition,
  RuleGroupOperator,
} from '@/types/segment';
import { AudienceRecord } from '@/types/audience';
import { useAppSelector } from '@/app/hooks';

const INDIAN_LANGUAGES = [
  'English',
  'Hindi',
  'Bengali',
  'Telugu',
  'Marathi',
  'Tamil',
  'Urdu',
  'Gujarati',
  'Kannada',
  'Malayalam',
  'Odia',
  'Punjabi',
];

const FIELD_OPTIONS = [
  { value: 'preferred_language', label: 'Preferred Language' },
  { value: 'state', label: 'State' },
  { value: 'district', label: 'District' },
  { value: 'city', label: 'City' },
  { value: 'gender', label: 'Gender' },
  { value: 'occupation', label: 'Occupation' },
  { value: 'age', label: 'Age' },
  { value: 'is_active', label: 'Active Status' },
];

const DEFAULT_CONDITION: SegmentCondition = {
  field: 'preferred_language',
  operator: 'iexact',
  value: 'Hindi',
};

export const SegmentsManagement: React.FC = () => {
  const { activeOrganization } = useAppSelector((state) => state.auth);

  const [segments, setSegments] = useState<AudienceSegment[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [apiError, setApiError] = useState<string | null>(null);

  // Builder Modal State
  const [builderOpen, setBuilderOpen] = useState(false);
  const [editingSegment, setEditingSegment] = useState<AudienceSegment | null>(null);
  const [name, setName] = useState('');
  const [description, setDescription] = useState('');
  const [groupOperator, setGroupOperator] = useState<RuleGroupOperator>('AND');
  const [conditions, setConditions] = useState<SegmentCondition[]>([{ ...DEFAULT_CONDITION }]);
  const [formError, setFormError] = useState<string | null>(null);

  // Preview State
  const [previewCount, setPreviewCount] = useState<number | null>(null);
  const [previewSamples, setPreviewSamples] = useState<AudienceRecord[]>([]);
  const [previewLoading, setPreviewLoading] = useState(false);

  const loadSegments = useCallback(async () => {
    setIsLoading(true);
    setApiError(null);
    try {
      const data = await segmentsApi.list();
      setSegments(data.results || []);
    } catch {
      setApiError('Failed to load audience segments.');
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    loadSegments();
  }, [loadSegments]);

  // Open Builder for Create
  const handleOpenCreate = () => {
    setEditingSegment(null);
    setName('');
    setDescription('');
    setGroupOperator('AND');
    setConditions([{ ...DEFAULT_CONDITION }]);
    setPreviewCount(null);
    setPreviewSamples([]);
    setFormError(null);
    setBuilderOpen(true);
  };

  // Open Builder for Edit
  const handleOpenEdit = (seg: AudienceSegment) => {
    setEditingSegment(seg);
    setName(seg.name);
    setDescription(seg.description);
    setGroupOperator(seg.criteria?.operator || 'AND');
    setConditions(
      seg.criteria?.conditions?.length
        ? seg.criteria.conditions
        : [{ ...DEFAULT_CONDITION }]
    );
    setPreviewCount(seg.matching_count);
    setPreviewSamples([]);
    setFormError(null);
    setBuilderOpen(true);
  };

  const handleAddCondition = () => {
    setConditions((prev) => [...prev, { ...DEFAULT_CONDITION }]);
  };

  const handleRemoveCondition = (index: number) => {
    setConditions((prev) => prev.filter((_, i) => i !== index));
  };

  const handleConditionChange = (
    index: number,
    field: keyof SegmentCondition,
    value: any
  ) => {
    setConditions((prev) => {
      const updated = [...prev];
      const target = { ...updated[index], [field]: value };

      // Reset operator and value when field changes
      if (field === 'field') {
        if (value === 'age') {
          target.operator = 'gte';
          target.value = 18;
        } else if (value === 'is_active') {
          target.operator = 'exact';
          target.value = true;
        } else if (value === 'preferred_language') {
          target.operator = 'iexact';
          target.value = 'Hindi';
        } else if (value === 'gender') {
          target.operator = 'iexact';
          target.value = 'Female';
        } else {
          target.operator = 'iexact';
          target.value = '';
        }
      }

      updated[index] = target;
      return updated;
    });
  };

  const handleRunPreview = async () => {
    setPreviewLoading(true);
    setFormError(null);
    try {
      const criteria: SegmentCriteria = {
        operator: groupOperator,
        conditions: conditions.map((c) => ({
          ...c,
          value: c.field === 'age' ? Number(c.value) : c.value,
        })),
      };
      const result = await segmentsApi.preview(criteria);
      setPreviewCount(result.matching_count);
      setPreviewSamples(result.sample_records || []);
    } catch (err: any) {
      setFormError(err.response?.data?.detail || 'Failed to calculate matching preview.');
    } finally {
      setPreviewLoading(false);
    }
  };

  const handleSaveSegment = async () => {
    if (!name.trim()) {
      setFormError('Segment name is required.');
      return;
    }

    setFormError(null);
    try {
      const criteria: SegmentCriteria = {
        operator: groupOperator,
        conditions: conditions.map((c) => ({
          ...c,
          value: c.field === 'age' ? Number(c.value) : c.value,
        })),
      };

      if (editingSegment) {
        await segmentsApi.update(editingSegment.id, {
          name: name.trim(),
          description: description.trim(),
          criteria,
        });
      } else {
        await segmentsApi.create({
          name: name.trim(),
          description: description.trim(),
          criteria,
        });
      }

      setBuilderOpen(false);
      loadSegments();
    } catch (err: any) {
      setFormError(
        err.response?.data?.name?.[0] ||
        err.response?.data?.detail ||
        'Failed to save segment. Please check rules.'
      );
    }
  };

  const handleDelete = async (id: string) => {
    if (window.confirm('Are you sure you want to delete this audience segment?')) {
      try {
        await segmentsApi.delete(id);
        loadSegments();
      } catch {
        setApiError('Failed to delete segment.');
      }
    }
  };

  const getOperatorsForField = (field: string) => {
    if (field === 'age') {
      return [
        { value: 'gte', label: 'Greater than or equal (>=)' },
        { value: 'lte', label: 'Less than or equal (<=)' },
        { value: 'exact', label: 'Equals (=)' },
      ];
    }
    if (field === 'is_active') {
      return [{ value: 'exact', label: 'Is' }];
    }
    return [
      { value: 'iexact', label: 'Equals (case-insensitive)' },
      { value: 'icontains', label: 'Contains' },
      { value: 'in', label: 'In List (comma separated)' },
    ];
  };

  return (
    <Box>
      <PageHeader
        title="Audience Segments"
        subtitle={`Target rule groups and cohort builder for ${activeOrganization?.name}.`}
        breadcrumbs={[
          { label: 'Workspace', path: '/app/dashboard' },
          { label: 'Audience Segments' },
        ]}
        action={
          <Button
            variant="contained"
            startIcon={<Plus size={18} />}
            onClick={handleOpenCreate}
          >
            Create Segment
          </Button>
        }
      />

      {apiError && (
        <Alert severity="error" sx={{ mb: 3 }} action={<Button size="small" onClick={loadSegments}>Retry</Button>}>
          {apiError}
        </Alert>
      )}

      {isLoading ? (
        <LoadingState message="Loading saved audience segments..." />
      ) : segments.length === 0 ? (
        <EmptyState
          icon={<PieChart size={48} />}
          title="No Saved Audience Segments"
          description="Create custom targeting rules combining language, location, demographics, and age with AND/OR logic to target awareness campaigns."
          actionLabel="Create First Segment"
          onAction={handleOpenCreate}
        />
      ) : (
        <Grid container spacing={3}>
          {segments.map((seg) => (
            <Grid item xs={12} md={6} key={seg.id}>
              <Card sx={{ height: '100%', display: 'flex', flexDirection: 'column' }}>
                <CardContent sx={{ flex: 1 }}>
                  <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', mb: 1 }}>
                    <Typography variant="h6" fontWeight={700}>
                      {seg.name}
                    </Typography>
                    <Box>
                      <Tooltip title="Edit Segment">
                        <IconButton size="small" onClick={() => handleOpenEdit(seg)}>
                          <Edit2 size={16} />
                        </IconButton>
                      </Tooltip>
                      <Tooltip title="Delete Segment">
                        <IconButton size="small" color="error" onClick={() => handleDelete(seg.id)}>
                          <Trash2 size={16} />
                        </IconButton>
                      </Tooltip>
                    </Box>
                  </Box>

                  {seg.description && (
                    <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
                      {seg.description}
                    </Typography>
                  )}

                  {/* Matching Audience Counter */}
                  <Box
                    sx={{
                      p: 1.5,
                      borderRadius: 1,
                      backgroundColor: 'background.default',
                      display: 'flex',
                      alignItems: 'center',
                      gap: 1.5,
                      mb: 2,
                      border: '1px solid',
                      borderColor: 'divider',
                    }}
                  >
                    <Users size={20} color="#2A1A0E" />
                    <Box sx={{ flex: 1 }}>
                      <Typography variant="caption" color="text.secondary" display="block">
                        Matching Audience Records
                      </Typography>
                      <Typography variant="subtitle1" fontWeight={700}>
                        {seg.matching_count} Contacts
                      </Typography>
                    </Box>
                    <Chip
                      label={`Logic: ${seg.criteria?.operator || 'AND'}`}
                      size="small"
                      color="secondary"
                      variant="filled"
                    />
                  </Box>

                  {/* Rule summary chips */}
                  <Typography variant="caption" color="text.secondary" display="block" sx={{ mb: 0.5 }}>
                    Targeting Conditions:
                  </Typography>
                  <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 0.8 }}>
                    {seg.criteria?.conditions?.map((c, i) => (
                      <Chip
                        key={i}
                        size="small"
                        variant="outlined"
                        label={`${c.field.replace('_', ' ')} ${c.operator} "${c.value}"`}
                        sx={{ fontSize: '0.75rem' }}
                      />
                    ))}
                    {(!seg.criteria?.conditions || seg.criteria.conditions.length === 0) && (
                      <Typography variant="caption" color="text.secondary">
                        All organization audience records (No restrictions)
                      </Typography>
                    )}
                  </Box>
                </CardContent>
              </Card>
            </Grid>
          ))}
        </Grid>
      )}

      {/* Dynamic Segment Builder Dialog */}
      <Dialog open={builderOpen} onClose={() => setBuilderOpen(false)} maxWidth="md" fullWidth>
        <DialogTitle sx={{ fontWeight: 700 }}>
          {editingSegment ? 'Edit Audience Segment' : 'Create Audience Segment'}
        </DialogTitle>
        <DialogContent dividers>
          {formError && (
            <Alert severity="error" sx={{ mb: 2 }}>
              {formError}
            </Alert>
          )}

          <Grid container spacing={2} sx={{ mb: 3 }}>
            <Grid item xs={12} sm={6}>
              <TextField
                fullWidth
                required
                label="Segment Name"
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="e.g. Maharashtra Rural Youth"
              />
            </Grid>
            <Grid item xs={12} sm={6}>
              <TextField
                fullWidth
                label="Description"
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                placeholder="Brief description of targeting criteria"
              />
            </Grid>
          </Grid>

          <Divider sx={{ my: 2 }} />

          {/* Rule Group Operator Selector */}
          <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', mb: 2 }}>
            <Typography variant="subtitle2" fontWeight={600}>
              Logical Rule Evaluation:
            </Typography>
            <ToggleButtonGroup
              size="small"
              value={groupOperator}
              exclusive
              onChange={(_, val) => val && setGroupOperator(val)}
              color="primary"
            >
              <ToggleButton value="AND" sx={{ px: 2, fontWeight: 600 }}>
                Match ALL (AND)
              </ToggleButton>
              <ToggleButton value="OR" sx={{ px: 2, fontWeight: 600 }}>
                Match ANY (OR)
              </ToggleButton>
            </ToggleButtonGroup>
          </Box>

          {/* Dynamic Condition Rows */}
          <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1.5, mb: 3 }}>
            {conditions.map((cond, idx) => (
              <Box
                key={idx}
                sx={{
                  p: 2,
                  borderRadius: 1,
                  backgroundColor: 'background.default',
                  border: '1px solid',
                  borderColor: 'divider',
                  display: 'flex',
                  alignItems: 'center',
                  gap: 1.5,
                  flexWrap: { xs: 'wrap', sm: 'nowrap' },
                }}
              >
                <Typography variant="caption" sx={{ minWidth: 24, fontWeight: 700 }}>
                  #{idx + 1}
                </Typography>

                {/* Field */}
                <TextField
                  select
                  size="small"
                  label="Field"
                  value={cond.field}
                  onChange={(e) => handleConditionChange(idx, 'field', e.target.value)}
                  sx={{ minWidth: 160 }}
                >
                  {FIELD_OPTIONS.map((f) => (
                    <MenuItem key={f.value} value={f.value}>
                      {f.label}
                    </MenuItem>
                  ))}
                </TextField>

                {/* Operator */}
                <TextField
                  select
                  size="small"
                  label="Operator"
                  value={cond.operator}
                  onChange={(e) => handleConditionChange(idx, 'operator', e.target.value)}
                  sx={{ minWidth: 160 }}
                >
                  {getOperatorsForField(cond.field).map((op) => (
                    <MenuItem key={op.value} value={op.value}>
                      {op.label}
                    </MenuItem>
                  ))}
                </TextField>

                {/* Value Input */}
                {cond.field === 'preferred_language' ? (
                  <TextField
                    select
                    size="small"
                    label="Language"
                    value={cond.value}
                    onChange={(e) => handleConditionChange(idx, 'value', e.target.value)}
                    sx={{ flex: 1, minWidth: 140 }}
                  >
                    {INDIAN_LANGUAGES.map((l) => (
                      <MenuItem key={l} value={l}>
                        {l}
                      </MenuItem>
                    ))}
                  </TextField>
                ) : cond.field === 'gender' ? (
                  <TextField
                    select
                    size="small"
                    label="Gender"
                    value={cond.value}
                    onChange={(e) => handleConditionChange(idx, 'value', e.target.value)}
                    sx={{ flex: 1, minWidth: 140 }}
                  >
                    <MenuItem value="Male">Male</MenuItem>
                    <MenuItem value="Female">Female</MenuItem>
                    <MenuItem value="Other">Other</MenuItem>
                  </TextField>
                ) : cond.field === 'is_active' ? (
                  <TextField
                    select
                    size="small"
                    label="Status"
                    value={cond.value}
                    onChange={(e) => handleConditionChange(idx, 'value', e.target.value === 'true')}
                    sx={{ flex: 1, minWidth: 140 }}
                  >
                    <MenuItem value="true">Active</MenuItem>
                    <MenuItem value="false">Inactive</MenuItem>
                  </TextField>
                ) : (
                  <TextField
                    size="small"
                    label="Value"
                    type={cond.field === 'age' ? 'number' : 'text'}
                    value={cond.value}
                    onChange={(e) => handleConditionChange(idx, 'value', e.target.value)}
                    placeholder={cond.field === 'state' ? 'e.g. Maharashtra' : 'Enter value...'}
                    sx={{ flex: 1, minWidth: 140 }}
                  />
                )}

                <IconButton
                  size="small"
                  color="error"
                  disabled={conditions.length === 1}
                  onClick={() => handleRemoveCondition(idx)}
                >
                  <Trash2 size={18} />
                </IconButton>
              </Box>
            ))}

            <Button
              variant="outlined"
              size="small"
              startIcon={<Plus size={16} />}
              onClick={handleAddCondition}
              sx={{ alignSelf: 'flex-start' }}
            >
              Add Condition
            </Button>
          </Box>

          <Divider sx={{ my: 2 }} />

          {/* Interactive Server-Side Preview Box */}
          <Box
            sx={{
              p: 2.5,
              borderRadius: 2,
              backgroundColor: previewCount !== null ? '#f0fdf4' : 'background.paper',
              border: '1px solid',
              borderColor: previewCount !== null ? '#bbf7d0' : 'divider',
            }}
          >
            <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <Box>
                <Typography variant="subtitle2" fontWeight={700}>
                  Audience Reach Preview
                </Typography>
                <Typography variant="body2" color="text.secondary">
                  Calculates real-time matching audience records directly in PostgreSQL database.
                </Typography>
              </Box>

              <Button
                variant="outlined"
                color="primary"
                startIcon={<Search size={16} />}
                onClick={handleRunPreview}
                disabled={previewLoading}
              >
                {previewLoading ? 'Evaluating...' : 'Evaluate Preview'}
              </Button>
            </Box>

            {previewCount !== null && (
              <Box sx={{ mt: 2, pt: 2, borderTop: '1px solid #dcfce7' }}>
                <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                  <CheckCircle2 size={20} color="#16a34a" />
                  <Typography variant="h6" fontWeight={700} color="success.dark">
                    {previewCount} Matching Contacts
                  </Typography>
                </Box>

                {previewSamples.length > 0 && (
                  <Box sx={{ mt: 1, display: 'flex', flexWrap: 'wrap', gap: 0.8 }}>
                    {previewSamples.map((rec) => (
                      <Chip
                        key={rec.id}
                        size="small"
                        label={`${rec.full_name} (${rec.city || rec.state || rec.preferred_language})`}
                        variant="outlined"
                        sx={{ fontSize: '0.75rem', bgcolor: '#ffffff' }}
                      />
                    ))}
                  </Box>
                )}
              </Box>
            )}
          </Box>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setBuilderOpen(false)}>Cancel</Button>
          <Button variant="contained" onClick={handleSaveSegment}>
            {editingSegment ? 'Save Changes' : 'Create Segment'}
          </Button>
        </DialogActions>
      </Dialog>
    </Box>
  );
};

