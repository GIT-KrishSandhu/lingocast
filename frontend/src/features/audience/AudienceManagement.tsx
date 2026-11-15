import React, { useState, useEffect, useCallback } from 'react';
import {
  Box,
  Card,
  CardContent,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  TablePagination,
  TextField,
  Button,
  Chip,
  IconButton,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  Grid,
  MenuItem,
  Typography,
  Alert,
  Tooltip,
  InputAdornment,
} from '@mui/material';
import {
  Search,
  Plus,
  Upload,
  Edit2,
  Trash2,
  CheckCircle,
  XCircle,
  UserCheck,
  RefreshCw,
  FileSpreadsheet,
} from 'lucide-react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import * as z from 'zod';
import { PageHeader } from '@/components/PageHeader';
import { LoadingState } from '@/components/LoadingState';
import { EmptyState } from '@/components/EmptyState';
import { audienceApi } from '@/api/audience';
import { AudienceRecord, AudienceRecordInput, AudienceImportResult } from '@/types/audience';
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

const audienceSchema = z.object({
  full_name: z.string().min(2, 'Full name must be at least 2 characters'),
  email: z.string().min(1, 'Email is required').email('Invalid email address'),
  phone: z.string().optional(),
  age: z.coerce.number().min(1).max(120).nullable().optional(),
  gender: z.string().optional(),
  occupation: z.string().optional(),
  preferred_language: z.string().min(1, 'Preferred language is required'),
  state: z.string().optional(),
  district: z.string().optional(),
  city: z.string().optional(),
});

type AudienceFormData = z.infer<typeof audienceSchema>;

export const AudienceManagement: React.FC = () => {
  const { activeOrganization } = useAppSelector((state) => state.auth);

  // Table state
  const [records, setRecords] = useState<AudienceRecord[]>([]);
  const [totalCount, setTotalCount] = useState(0);
  const [page, setPage] = useState(0);
  const [rowsPerPage, setRowsPerPage] = useState(10);
  const [search, setSearch] = useState('');
  const [languageFilter, setLanguageFilter] = useState('');
  const [statusFilter, setStatusFilter] = useState<string>('all');
  const [isLoading, setIsLoading] = useState(true);
  const [apiError, setApiError] = useState<string | null>(null);

  // Dialog state
  const [formDialogOpen, setFormDialogOpen] = useState(false);
  const [editingRecord, setEditingRecord] = useState<AudienceRecord | null>(null);
  const [importDialogOpen, setImportDialogOpen] = useState(false);
  const [importFile, setImportFile] = useState<File | null>(null);
  const [importText, setImportText] = useState('');
  const [importLoading, setImportLoading] = useState(false);
  const [importResult, setImportResult] = useState<AudienceImportResult | null>(null);

  // Form handling
  const {
    register,
    handleSubmit,
    reset,
    formState: { errors, isSubmitting },
    setError,
  } = useForm<AudienceFormData>({
    resolver: zodResolver(audienceSchema),
    defaultValues: {
      full_name: '',
      email: '',
      phone: '',
      age: null,
      gender: '',
      occupation: '',
      preferred_language: 'English',
      state: '',
      district: '',
      city: '',
    },
  });

  const loadAudience = useCallback(async () => {
    setIsLoading(true);
    setApiError(null);
    try {
      const params: Record<string, unknown> = {
        page: page + 1,
        page_size: rowsPerPage,
      };
      if (search.trim()) params.search = search.trim();
      if (languageFilter) params.preferred_language = languageFilter;
      if (statusFilter === 'active') params.is_active = true;
      if (statusFilter === 'inactive') params.is_active = false;

      const data = await audienceApi.list(params);
      setRecords(data.results || []);
      setTotalCount(data.count || 0);
    } catch {
      setApiError('Failed to load audience records. Please check backend connection.');
    } finally {
      setIsLoading(false);
    }
  }, [page, rowsPerPage, search, languageFilter, statusFilter]);

  useEffect(() => {
    loadAudience();
  }, [loadAudience]);

  // Open Form Dialog for Create
  const handleOpenCreate = () => {
    setEditingRecord(null);
    reset({
      full_name: '',
      email: '',
      phone: '',
      age: null,
      gender: '',
      occupation: '',
      preferred_language: 'English',
      state: '',
      district: '',
      city: '',
    });
    setFormDialogOpen(true);
  };

  // Open Form Dialog for Edit
  const handleOpenEdit = (rec: AudienceRecord) => {
    setEditingRecord(rec);
    reset({
      full_name: rec.full_name,
      email: rec.email,
      phone: rec.phone || '',
      age: rec.age || null,
      gender: rec.gender || '',
      occupation: rec.occupation || '',
      preferred_language: rec.preferred_language || 'English',
      state: rec.state || '',
      district: rec.district || '',
      city: rec.city || '',
    });
    setFormDialogOpen(true);
  };

  const onSubmitForm = async (data: AudienceFormData) => {
    try {
      const payload: AudienceRecordInput = {
        full_name: data.full_name,
        email: data.email,
        phone: data.phone,
        age: data.age || null,
        gender: data.gender,
        occupation: data.occupation,
        preferred_language: data.preferred_language,
        state: data.state,
        district: data.district,
        city: data.city,
      };

      if (editingRecord) {
        await audienceApi.update(editingRecord.id, payload);
      } else {
        await audienceApi.create(payload);
      }
      setFormDialogOpen(false);
      loadAudience();
    } catch (err: any) {
      if (err.response?.data?.field_errors?.email) {
        setError('email', { message: err.response.data.field_errors.email[0] });
      } else {
        setError('root', { message: err.response?.data?.detail || 'Failed to save audience record.' });
      }
    }
  };

  const handleToggleStatus = async (id: string, currentStatus: boolean) => {
    try {
      await audienceApi.toggleStatus(id, !currentStatus);
      loadAudience();
    } catch {
      setApiError('Failed to update status.');
    }
  };

  const handleDelete = async (id: string) => {
    if (window.confirm('Are you sure you want to remove this audience record?')) {
      try {
        await audienceApi.delete(id);
        loadAudience();
      } catch {
        setApiError('Failed to delete audience record.');
      }
    }
  };

  const handleImportSubmit = async () => {
    if (!importFile && !importText.trim()) return;
    setImportLoading(true);
    setImportResult(null);
    try {
      const result = await audienceApi.importCsv(importFile || importText);
      setImportResult(result);
      loadAudience();
    } catch (err: any) {
      setImportResult({
        total_rows: 0,
        created_count: 0,
        skipped_count: 0,
        duplicate_count: 0,
        linked_count: 0,
        error_count: 1,
        row_errors: [{ row: 0, email: '', error: err.response?.data?.detail || 'Import failed.' }],
      });
    } finally {
      setImportLoading(false);
    }
  };

  return (
    <Box>
      <PageHeader
        title="Audience Records"
        subtitle={`Centralized contact and recipient repository for ${activeOrganization?.name}.`}
        breadcrumbs={[
          { label: 'Workspace', path: '/app/dashboard' },
          { label: 'Audience Records' },
        ]}
        action={
          <Box sx={{ display: 'flex', gap: 1.5 }}>
            <Button
              variant="outlined"
              startIcon={<Upload size={18} />}
              onClick={() => {
                setImportResult(null);
                setImportFile(null);
                setImportText('');
                setImportDialogOpen(true);
              }}
            >
              Import CSV
            </Button>
            <Button
              variant="contained"
              startIcon={<Plus size={18} />}
              onClick={handleOpenCreate}
            >
              Add Contact
            </Button>
          </Box>
        }
      />

      {apiError && (
        <Alert severity="error" sx={{ mb: 3 }} action={<Button size="small" onClick={loadAudience}>Retry</Button>}>
          {apiError}
        </Alert>
      )}

      {/* Filter and Search Bar */}
      <Card sx={{ mb: 3 }}>
        <CardContent sx={{ py: 2 }}>
          <Grid container spacing={2} alignItems="center">
            <Grid item xs={12} sm={5}>
              <TextField
                fullWidth
                size="small"
                placeholder="Search by name, email, phone, city..."
                value={search}
                onChange={(e) => {
                  setSearch(e.target.value);
                  setPage(0);
                }}
                InputProps={{
                  startAdornment: (
                    <InputAdornment position="start">
                      <Search size={18} color="#68594E" />
                    </InputAdornment>
                  ),
                }}
              />
            </Grid>

            <Grid item xs={6} sm={3}>
              <TextField
                select
                fullWidth
                size="small"
                label="Language"
                value={languageFilter}
                onChange={(e) => {
                  setLanguageFilter(e.target.value);
                  setPage(0);
                }}
              >
                <MenuItem value="">All Languages</MenuItem>
                {INDIAN_LANGUAGES.map((lang) => (
                  <MenuItem key={lang} value={lang}>
                    {lang}
                  </MenuItem>
                ))}
              </TextField>
            </Grid>

            <Grid item xs={6} sm={2}>
              <TextField
                select
                fullWidth
                size="small"
                label="Status"
                value={statusFilter}
                onChange={(e) => {
                  setStatusFilter(e.target.value);
                  setPage(0);
                }}
              >
                <MenuItem value="all">All Status</MenuItem>
                <MenuItem value="active">Active</MenuItem>
                <MenuItem value="inactive">Inactive</MenuItem>
              </TextField>
            </Grid>

            <Grid item xs={12} sm={2} sx={{ textAlign: 'right' }}>
              <Button
                variant="outlined"
                size="small"
                startIcon={<RefreshCw size={16} />}
                onClick={loadAudience}
              >
                Refresh
              </Button>
            </Grid>
          </Grid>
        </CardContent>
      </Card>

      {/* Main Table or Loading/Empty State */}
      {isLoading ? (
        <LoadingState message="Loading audience records from database..." />
      ) : records.length === 0 ? (
        <EmptyState
          icon={<FileSpreadsheet size={48} />}
          title="No Audience Records Found"
          description={
            search || languageFilter || statusFilter !== 'all'
              ? 'No contacts match the specified filter criteria. Clear filters to see all contacts.'
              : 'Your organization currently has no audience contacts. Add your first contact manually or import a batch via CSV.'
          }
          actionLabel="Add First Contact"
          onAction={handleOpenCreate}
        />
      ) : (
        <Card>
          <TableContainer>
            <Table aria-label="audience records table">
              <TableHead sx={{ backgroundColor: 'background.default' }}>
                <TableRow>
                  <TableCell sx={{ fontWeight: 600 }}>Full Name</TableCell>
                  <TableCell sx={{ fontWeight: 600 }}>Email Address</TableCell>
                  <TableCell sx={{ fontWeight: 600 }}>Phone</TableCell>
                  <TableCell sx={{ fontWeight: 600 }}>Location</TableCell>
                  <TableCell sx={{ fontWeight: 600 }}>Language</TableCell>
                  <TableCell sx={{ fontWeight: 600 }}>Recipient Account</TableCell>
                  <TableCell sx={{ fontWeight: 600 }}>Status</TableCell>
                  <TableCell align="right" sx={{ fontWeight: 600 }}>Actions</TableCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {records.map((rec) => (
                  <TableRow key={rec.id} hover>
                    <TableCell sx={{ fontWeight: 600 }}>{rec.full_name}</TableCell>
                    <TableCell>{rec.email}</TableCell>
                    <TableCell>{rec.phone || '—'}</TableCell>
                    <TableCell>
                      {[rec.city, rec.state].filter(Boolean).join(', ') || '—'}
                    </TableCell>
                    <TableCell>
                      <Chip label={rec.preferred_language} size="small" variant="outlined" />
                    </TableCell>
                    <TableCell>
                      {rec.recipient ? (
                        <Tooltip title={`Linked to citizen account ${rec.recipient_email || rec.email}`}>
                          <Chip
                            icon={<UserCheck size={14} />}
                            label="Linked Citizen"
                            size="small"
                            color="success"
                            variant="outlined"
                          />
                        </Tooltip>
                      ) : (
                        <Typography variant="caption" color="text.secondary">
                          Unlinked
                        </Typography>
                      )}
                    </TableCell>
                    <TableCell>
                      <Chip
                        label={rec.is_active ? 'Active' : 'Inactive'}
                        size="small"
                        color={rec.is_active ? 'success' : 'default'}
                        variant={rec.is_active ? 'filled' : 'outlined'}
                      />
                    </TableCell>
                    <TableCell align="right">
                      <Tooltip title={rec.is_active ? 'Deactivate' : 'Activate'}>
                        <IconButton
                          size="small"
                          color={rec.is_active ? 'warning' : 'success'}
                          onClick={() => handleToggleStatus(rec.id, rec.is_active)}
                        >
                          {rec.is_active ? <XCircle size={18} /> : <CheckCircle size={18} />}
                        </IconButton>
                      </Tooltip>
                      <Tooltip title="Edit Contact">
                        <IconButton size="small" onClick={() => handleOpenEdit(rec)}>
                          <Edit2 size={18} />
                        </IconButton>
                      </Tooltip>
                      <Tooltip title="Remove Record">
                        <IconButton size="small" color="error" onClick={() => handleDelete(rec.id)}>
                          <Trash2 size={18} />
                        </IconButton>
                      </Tooltip>
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </TableContainer>
          <TablePagination
            component="div"
            count={totalCount}
            page={page}
            onPageChange={(_, newPage) => setPage(newPage)}
            rowsPerPage={rowsPerPage}
            onRowsPerPageChange={(e) => {
              setRowsPerPage(parseInt(e.target.value, 10));
              setPage(0);
            }}
          />
        </Card>
      )}

      {/* Add / Edit Contact Dialog */}
      <Dialog open={formDialogOpen} onClose={() => setFormDialogOpen(false)} maxWidth="sm" fullWidth>
        <DialogTitle>{editingRecord ? 'Edit Audience Contact' : 'Add New Audience Contact'}</DialogTitle>
        <Box component="form" onSubmit={handleSubmit(onSubmitForm)} noValidate>
          <DialogContent dividers>
            {errors.root && (
              <Alert severity="error" sx={{ mb: 2 }}>
                {errors.root.message}
              </Alert>
            )}

            <Grid container spacing={2}>
              <Grid item xs={12}>
                <TextField
                  fullWidth
                  required
                  label="Full Name"
                  error={!!errors.full_name}
                  helperText={errors.full_name?.message}
                  {...register('full_name')}
                />
              </Grid>

              <Grid item xs={12} sm={6}>
                <TextField
                  fullWidth
                  required
                  label="Email Address"
                  error={!!errors.email}
                  helperText={errors.email?.message}
                  {...register('email')}
                />
              </Grid>

              <Grid item xs={12} sm={6}>
                <TextField fullWidth label="Phone" placeholder="+91..." InputLabelProps={{ shrink: true }} {...register('phone')} />
              </Grid>

              <Grid item xs={12} sm={4}>
                <TextField fullWidth type="number" label="Age" {...register('age')} />
              </Grid>

              <Grid item xs={12} sm={4}>
                <TextField select fullWidth label="Gender" defaultValue="" {...register('gender')}>
                  <MenuItem value="">Unspecified</MenuItem>
                  <MenuItem value="Male">Male</MenuItem>
                  <MenuItem value="Female">Female</MenuItem>
                  <MenuItem value="Other">Other</MenuItem>
                </TextField>
              </Grid>

              <Grid item xs={12} sm={4}>
                <TextField
                  select
                  fullWidth
                  required
                  label="Language"
                  defaultValue="English"
                  {...register('preferred_language')}
                >
                  {INDIAN_LANGUAGES.map((l) => (
                    <MenuItem key={l} value={l}>
                      {l}
                    </MenuItem>
                  ))}
                </TextField>
              </Grid>

              <Grid item xs={12}>
                <TextField fullWidth label="Occupation" {...register('occupation')} />
              </Grid>

              <Grid item xs={12} sm={4}>
                <TextField fullWidth label="City" {...register('city')} />
              </Grid>
              <Grid item xs={12} sm={4}>
                <TextField fullWidth label="District" {...register('district')} />
              </Grid>
              <Grid item xs={12} sm={4}>
                <TextField fullWidth label="State" {...register('state')} />
              </Grid>
            </Grid>
          </DialogContent>
          <DialogActions>
            <Button onClick={() => setFormDialogOpen(false)}>Cancel</Button>
            <Button type="submit" variant="contained" disabled={isSubmitting}>
              {isSubmitting ? 'Saving...' : editingRecord ? 'Save Changes' : 'Create Contact'}
            </Button>
          </DialogActions>
        </Box>
      </Dialog>

      {/* CSV Import Dialog */}
      <Dialog open={importDialogOpen} onClose={() => setImportDialogOpen(false)} maxWidth="md" fullWidth>
        <DialogTitle>Import Audience Contacts from CSV</DialogTitle>
        <DialogContent dividers>
          <Typography variant="body2" color="text.secondary" paragraph>
            Upload a standard CSV file or paste raw CSV text. Required columns: <code>full_name</code>,{' '}
            <code>email</code>. Optional columns: <code>phone</code>, <code>age</code>, <code>gender</code>,{' '}
            <code>occupation</code>, <code>preferred_language</code>, <code>state</code>, <code>district</code>,{' '}
            <code>city</code>.
          </Typography>

          <Box sx={{ mb: 3 }}>
            <Button variant="outlined" component="label" startIcon={<Upload size={18} />}>
              Choose CSV File
              <input
                type="file"
                accept=".csv"
                hidden
                onChange={(e) => {
                  if (e.target.files && e.target.files[0]) {
                    setImportFile(e.target.files[0]);
                  }
                }}
              />
            </Button>
            {importFile && (
              <Typography variant="caption" sx={{ ml: 2, fontWeight: 600 }}>
                Selected: {importFile.name}
              </Typography>
            )}
          </Box>

          <Typography variant="caption" color="text.secondary" display="block" sx={{ mb: 1 }}>
            Or paste raw CSV text directly:
          </Typography>
          <TextField
            fullWidth
            multiline
            rows={5}
            placeholder="full_name,email,phone,preferred_language,city
Aarav Gupta,aarav@example.org,+919876543211,Hindi,Mumbai"
            value={importText}
            onChange={(e) => setImportText(e.target.value)}
            disabled={!!importFile}
            sx={{ fontFamily: 'monospace', fontSize: '0.875rem' }}
          />

          {/* Import Result Feedback */}
          {importResult && (
            <Box sx={{ mt: 3 }}>
              <Alert
                severity={importResult.created_count > 0 ? 'success' : 'warning'}
                sx={{ mb: 2 }}
              >
                Import complete: <strong>{importResult.created_count}</strong> created,{' '}
                <strong>{importResult.duplicate_count}</strong> duplicates skipped,{' '}
                <strong>{importResult.linked_count}</strong> linked to citizen accounts,{' '}
                <strong>{importResult.error_count}</strong> invalid rows.
              </Alert>

              {importResult.row_errors.length > 0 && (
                <Card variant="outlined" sx={{ p: 2, bgcolor: '#fef2f2', borderColor: '#fca5a5' }}>
                  <Typography variant="subtitle2" color="error.dark" gutterBottom>
                    Validation & Error Details:
                  </Typography>
                  <Box component="ul" sx={{ m: 0, pl: 2, fontSize: '0.875rem', color: 'error.dark' }}>
                    {importResult.row_errors.slice(0, 10).map((err, i) => (
                      <li key={i}>
                        Row {err.row}: {err.email ? `(${err.email}) ` : ''}{err.error}
                      </li>
                    ))}
                    {importResult.row_errors.length > 10 && (
                      <li>...and {importResult.row_errors.length - 10} more errors.</li>
                    )}
                  </Box>
                </Card>
              )}
            </Box>
          )}
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setImportDialogOpen(false)}>Close</Button>
          <Button
            variant="contained"
            disabled={(!importFile && !importText.trim()) || importLoading}
            onClick={handleImportSubmit}
          >
            {importLoading ? 'Importing Batch...' : 'Start Import'}
          </Button>
        </DialogActions>
      </Dialog>
    </Box>
  );
};
