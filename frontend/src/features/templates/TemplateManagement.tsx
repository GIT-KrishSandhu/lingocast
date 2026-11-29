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
  Stack,
  InputAdornment,
  FormGroup,
  FormControlLabel,
  Checkbox,
} from '@mui/material';
import {
  Plus,
  Edit2,
  Trash2,
  Search,
  Eye,
  FileText,
  Copy,
  Layers,
  Sparkles,
} from 'lucide-react';
import { PageHeader } from '@/components/PageHeader';
import { EmptyState } from '@/components/EmptyState';
import { LoadingState } from '@/components/LoadingState';
import { useAppSelector } from '@/app/hooks';
import { templatesApi } from '@/api/templates';
import { CommunicationTemplate, TemplatePreviewResponse, PlaceholderCatalogItem } from '@/types/template';
import { CampaignType } from '@/types/campaign';
import { SUPPORTED_LANGUAGES, normalizeLanguageCode, getLanguageMeta } from '@/i18n/languages';
import { useI18n } from '@/i18n';

const CATEGORY_LABELS: Record<CampaignType, string> = {
  AWARENESS: 'Public Awareness Drive',
  EMERGENCY: 'Emergency Alert',
  EDUCATIONAL: 'Educational Notification',
  ORGANIZATIONAL: 'Organizational Announcement',
};

const CATEGORY_COLORS: Record<CampaignType, 'primary' | 'error' | 'info' | 'secondary'> = {
  AWARENESS: 'primary',
  EMERGENCY: 'error',
  EDUCATIONAL: 'info',
  ORGANIZATIONAL: 'secondary',
};

const AVAILABLE_CHANNELS = ['EMAIL', 'SMS', 'WHATSAPP', 'WEB', 'PUSH'];

export const TemplateManagement: React.FC = () => {
  const { activeOrganization } = useAppSelector((state) => state.auth);
  const { t } = useI18n();

  const [templates, setTemplates] = useState<CommunicationTemplate[]>([]);
  const [catalog, setCatalog] = useState<PlaceholderCatalogItem[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [apiError, setApiError] = useState<string | null>(null);

  // Filters
  const [searchTerm, setSearchTerm] = useState('');
  const [categoryFilter, setCategoryFilter] = useState('');
  const [languageFilter, setLanguageFilter] = useState('');

  // Create / Edit Dialog State
  const [dialogOpen, setDialogOpen] = useState(false);
  const [editingTemplate, setEditingTemplate] = useState<CommunicationTemplate | null>(null);
  const [name, setName] = useState('');
  const [description, setDescription] = useState('');
  const [category, setCategory] = useState<CampaignType>('AWARENESS');
  const [channelTypes, setChannelTypes] = useState<string[]>(['EMAIL']);
  const [language, setLanguage] = useState('en');
  const [subject, setSubject] = useState('');
  const [bodyTemplate, setBodyTemplate] = useState('');
  const [formError, setFormError] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  // Standalone Preview Modal State
  const [previewOpen, setPreviewOpen] = useState(false);
  const [previewTemplateId, setPreviewTemplateId] = useState<string | null>(null);
  const [previewTargetLang, setPreviewTargetLang] = useState<string>('en');
  const [previewData, setPreviewData] = useState<TemplatePreviewResponse | null>(null);
  const [previewLoading, setPreviewLoading] = useState(false);
  const [previewError, setPreviewError] = useState<string | null>(null);

  // Dialog In-line Preview State
  const [dialogPreview, setDialogPreview] = useState<TemplatePreviewResponse | null>(null);
  const [dialogPreviewLoading, setDialogPreviewLoading] = useState(false);

  const loadData = useCallback(async () => {
    setIsLoading(true);
    setApiError(null);
    try {
      const [templatesResp, catalogResp] = await Promise.all([
        templatesApi.list({
          search: searchTerm || undefined,
          category: categoryFilter || undefined,
          language: languageFilter || undefined,
        }),
        templatesApi.getCatalog(),
      ]);
      setTemplates(templatesResp.results || []);
      setCatalog(catalogResp.catalog || []);
    } catch {
      setApiError('Failed to load communication templates. Please check backend connection.');
    } finally {
      setIsLoading(false);
    }
  }, [searchTerm, categoryFilter, languageFilter]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const handleOpenCreate = () => {
    setEditingTemplate(null);
    setName('');
    setDescription('');
    setCategory('AWARENESS');
    setChannelTypes(['EMAIL', 'SMS']);
    setLanguage('en');
    setSubject('');
    setBodyTemplate('');
    setFormError(null);
    setDialogPreview(null);
    setDialogOpen(true);
  };

  const handleOpenEdit = (template: CommunicationTemplate) => {
    setEditingTemplate(template);
    setName(template.name);
    setDescription(template.description || '');
    setCategory(template.category);
    setChannelTypes(template.channel_types || ['EMAIL']);
    setLanguage(normalizeLanguageCode(template.language));
    setSubject(template.subject || '');
    setBodyTemplate(template.body_template);
    setFormError(null);
    setDialogPreview(null);
    setDialogOpen(true);
  };

  const handleSaveTemplate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!name.trim()) {
      setFormError('Template name is required.');
      return;
    }
    if (!bodyTemplate.trim()) {
      setFormError('Body content template is required.');
      return;
    }

    setIsSubmitting(true);
    setFormError(null);

    const payload = {
      name: name.trim(),
      description: description.trim(),
      category,
      channel_types: channelTypes,
      language: language.trim(),
      subject: subject.trim(),
      body_template: bodyTemplate.trim(),
    };

    try {
      if (editingTemplate) {
        await templatesApi.update(editingTemplate.id, payload);
      } else {
        await templatesApi.create(payload);
      }
      setDialogOpen(false);
      loadData();
    } catch (err: any) {
      const fieldErrors = err?.response?.data?.field_errors;
      if (fieldErrors) {
        const firstErr = Object.values(fieldErrors)[0];
        setFormError(Array.isArray(firstErr) ? firstErr[0] : String(firstErr));
      } else {
        setFormError(err?.response?.data?.detail || 'Failed to save communication template.');
      }
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleDelete = async (id: string) => {
    if (window.confirm('Are you sure you want to delete this reusable communication template?')) {
      try {
        await templatesApi.delete(id);
        loadData();
      } catch (err: any) {
        setApiError(err?.response?.data?.detail || 'Failed to delete template.');
      }
    }
  };

  const handleOpenPreviewModal = async (templateId: string, templateLang?: string) => {
    const initialLang = normalizeLanguageCode(templateLang);
    setPreviewTemplateId(templateId);
    setPreviewTargetLang(initialLang);
    setPreviewError(null);
    setPreviewLoading(true);
    setPreviewOpen(true);
    try {
      const resp = await templatesApi.preview(templateId);
      setPreviewData(resp);
      if (resp.preview_language) {
        setPreviewTargetLang(normalizeLanguageCode(resp.preview_language));
      }
    } catch {
      setApiError('Failed to render template preview.');
      setPreviewOpen(false);
    } finally {
      setPreviewLoading(false);
    }
  };

  const handleTranslateStandalonePreview = async (targetLangCode: string) => {
    if (!previewTemplateId) return;
    setPreviewTargetLang(targetLangCode);
    setPreviewError(null);
    setPreviewLoading(true);
    try {
      const resp = await templatesApi.preview(previewTemplateId, {}, targetLangCode);
      setPreviewData(resp);
    } catch (err: any) {
      setPreviewError(
        err?.response?.data?.detail ||
          `Unable to translate preview to ${getLanguageMeta(targetLangCode).name}.`
      );
    } finally {
      setPreviewLoading(false);
    }
  };

  const handleRunDialogPreview = async () => {
    if (!bodyTemplate.trim()) {
      setFormError('Please enter body content before generating a preview.');
      return;
    }
    setDialogPreviewLoading(true);
    try {
      const resp = await templatesApi.renderPreviewRaw({
        subject,
        body_template: bodyTemplate,
        language,
      });
      setDialogPreview(resp);
      setFormError(null);
    } catch (err: any) {
      setFormError(err?.response?.data?.detail || 'Preview rendering failed.');
    } finally {
      setDialogPreviewLoading(false);
    }
  };

  const insertPlaceholder = (token: string) => {
    const placeholderText = `{{ ${token} }}`;
    setBodyTemplate((prev) => `${prev} ${placeholderText}`);
  };

  const toggleChannel = (channel: string) => {
    setChannelTypes((prev) =>
      prev.includes(channel) ? prev.filter((c) => c !== channel) : [...prev, channel]
    );
  };

  return (
    <Box>
      <PageHeader
        title={t('tpl.title')}
        subtitle={`Reusable, multilingual message templates with dynamic placeholders for ${activeOrganization?.name}.`}
        breadcrumbs={[
          { label: t('nav.workspace'), path: '/app/dashboard' },
          { label: t('nav.templates') },
        ]}
        action={
          <Button
            variant="contained"
            startIcon={<Plus size={18} />}
            onClick={handleOpenCreate}
          >
            {t('tpl.createTemplate')}
          </Button>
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
          <Grid item xs={12} sm={6}>
            <TextField
              fullWidth
              size="small"
              placeholder="Search templates by name, subject, or content..."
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
          <Grid item xs={6} sm={3}>
            <TextField
              select
              fullWidth
              size="small"
              label="Category"
              value={categoryFilter}
              onChange={(e) => setCategoryFilter(e.target.value)}
            >
              <MenuItem value="">All Categories</MenuItem>
              <MenuItem value="AWARENESS">Public Awareness Drive</MenuItem>
              <MenuItem value="EMERGENCY">Emergency Alert</MenuItem>
              <MenuItem value="EDUCATIONAL">Educational Notification</MenuItem>
              <MenuItem value="ORGANIZATIONAL">Organizational Announcement</MenuItem>
            </TextField>
          </Grid>
          <Grid item xs={6} sm={3}>
            <TextField
              select
              fullWidth
              size="small"
              label={t('common.language')}
              value={languageFilter}
              onChange={(e) => setLanguageFilter(e.target.value)}
            >
              <MenuItem value="">All Languages</MenuItem>
              {SUPPORTED_LANGUAGES.map((lang) => (
                <MenuItem key={lang.code} value={lang.code}>
                  {lang.native} ({lang.name})
                </MenuItem>
              ))}
            </TextField>
          </Grid>
        </Grid>
      </Card>

      {/* Templates Grid */}
      {isLoading ? (
        <LoadingState message="Loading reusable communication templates..." />
      ) : templates.length === 0 ? (
        <EmptyState
          icon={<FileText size={48} />}
          title="No Templates Defined"
          description="Create reusable message templates with safe variables for recipient and organization information across multi-channel distribution."
          actionLabel="Create First Template"
          onAction={handleOpenCreate}
        />
      ) : (
        <Grid container spacing={3}>
          {templates.map((tpl) => (
            <Grid item xs={12} md={6} key={tpl.id}>
              <Card sx={{ height: '100%', display: 'flex', flexDirection: 'column', p: 3, borderLeft: '4px solid', borderColor: `${CATEGORY_COLORS[tpl.category]}.main` }}>
                <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', mb: 1.5 }}>
                  <Box>
                    <Typography variant="h6" fontWeight={700}>
                      {tpl.name}
                    </Typography>
                    <Stack direction="row" spacing={1} sx={{ mt: 0.5, flexWrap: 'wrap', gap: 0.5 }}>
                      <Chip
                        label={CATEGORY_LABELS[tpl.category]}
                        size="small"
                        color={CATEGORY_COLORS[tpl.category]}
                        variant="outlined"
                      />
                      <Chip
                        label={`${getLanguageMeta(tpl.language).native} (${getLanguageMeta(tpl.language).name})`}
                        size="small"
                        color="secondary"
                      />
                    </Stack>
                  </Box>
                  <Box>
                    <Tooltip title="Preview with Sample Values">
                      <IconButton size="small" onClick={() => handleOpenPreviewModal(tpl.id, tpl.language)}>
                        <Eye size={18} />
                      </IconButton>
                    </Tooltip>
                    <Tooltip title="Edit Template">
                      <IconButton size="small" onClick={() => handleOpenEdit(tpl)}>
                        <Edit2 size={18} />
                      </IconButton>
                    </Tooltip>
                    <Tooltip title="Delete Template">
                      <IconButton size="small" color="error" onClick={() => handleDelete(tpl.id)}>
                        <Trash2 size={18} />
                      </IconButton>
                    </Tooltip>
                  </Box>
                </Box>

                {tpl.description && (
                  <Typography variant="body2" color="text.secondary" sx={{ mb: 1.5 }}>
                    {tpl.description}
                  </Typography>
                )}

                {tpl.subject && (
                  <Typography variant="body2" fontWeight={600} sx={{ mb: 1 }}>
                    Subject: {tpl.subject}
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
                    mb: 2,
                    flex: 1,
                    whiteSpace: 'pre-wrap',
                  }}
                >
                  {tpl.body_template.length > 200
                    ? `${tpl.body_template.slice(0, 200)}...`
                    : tpl.body_template}
                </Box>

                {/* Channels & Placeholders */}
                <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1 }}>
                  <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.5, flexWrap: 'wrap' }}>
                    <Layers size={14} color="#73A5CA" />
                    <Typography variant="caption" color="text.secondary" fontWeight={600}>
                      Channels:
                    </Typography>
                    {(tpl.channel_types || []).map((ch) => (
                      <Chip key={ch} label={ch} size="small" sx={{ fontSize: '0.68rem', height: 20 }} />
                    ))}
                  </Box>

                  {tpl.placeholders && tpl.placeholders.length > 0 && (
                    <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.5, flexWrap: 'wrap' }}>
                      <Sparkles size={14} color="#FFCB56" />
                      <Typography variant="caption" color="text.secondary" fontWeight={600}>
                        Variables:
                      </Typography>
                      {tpl.placeholders.map((ph) => (
                        <Chip
                          key={ph}
                          label={`{{ ${ph} }}`}
                          size="small"
                          variant="outlined"
                          sx={{ fontSize: '0.68rem', height: 20 }}
                        />
                      ))}
                    </Box>
                  )}
                </Box>
              </Card>
            </Grid>
          ))}
        </Grid>
      )}

      {/* Create / Edit Dialog */}
      <Dialog open={dialogOpen} onClose={() => setDialogOpen(false)} maxWidth="md" fullWidth>
        <form onSubmit={handleSaveTemplate}>
          <DialogTitle sx={{ fontWeight: 700 }}>
            {editingTemplate ? 'Edit Communication Template' : 'Create Communication Template'}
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
                  label="Template Name"
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  placeholder="e.g. Polio Advisory Alert — Marathi"
                />
              </Grid>
              <Grid item xs={12} sm={4}>
                <TextField
                  select
                  fullWidth
                  required
                  label="Category"
                  value={category}
                  onChange={(e) => setCategory(e.target.value as CampaignType)}
                >
                  <MenuItem value="AWARENESS">Public Awareness Drive</MenuItem>
                  <MenuItem value="EMERGENCY">Emergency Alert</MenuItem>
                  <MenuItem value="EDUCATIONAL">Educational Notification</MenuItem>
                  <MenuItem value="ORGANIZATIONAL">Organizational Announcement</MenuItem>
                </TextField>
              </Grid>

              <Grid item xs={12} sm={6}>
                <TextField
                  select
                  fullWidth
                  required
                  label={t('common.language')}
                  value={language}
                  onChange={(e) => setLanguage(e.target.value)}
                  inputProps={{ 'data-testid': 'template-language-select' }}
                >
                  {SUPPORTED_LANGUAGES.map((lang) => (
                    <MenuItem key={lang.code} value={lang.code}>
                      {lang.native} ({lang.name})
                    </MenuItem>
                  ))}
                </TextField>
              </Grid>
              <Grid item xs={12} sm={6}>
                <TextField
                  fullWidth
                  label="Subject Line (Optional for SMS)"
                  value={subject}
                  onChange={(e) => setSubject(e.target.value)}
                  placeholder="e.g. Health Advisory from {{ organization_name }}"
                />
              </Grid>

              <Grid item xs={12}>
                <Typography variant="caption" fontWeight={700} display="block" sx={{ mb: 0.5 }}>
                  Supported Communication Channels:
                </Typography>
                <FormGroup row>
                  {AVAILABLE_CHANNELS.map((ch) => (
                    <FormControlLabel
                      key={ch}
                      control={
                        <Checkbox
                          size="small"
                          checked={channelTypes.includes(ch)}
                          onChange={() => toggleChannel(ch)}
                        />
                      }
                      label={<Typography variant="body2">{ch}</Typography>}
                    />
                  ))}
                </FormGroup>
              </Grid>

              <Grid item xs={12}>
                <TextField
                  fullWidth
                  required
                  multiline
                  rows={4}
                  label="Body Template"
                  value={bodyTemplate}
                  onChange={(e) => setBodyTemplate(e.target.value)}
                  placeholder="Dear {{ recipient_name }}, {{ organization_name }} invites you to..."
                />
              </Grid>
            </Grid>

            {/* Quick-Insert Whitelisted Placeholders */}
            <Box sx={{ mt: 2, p: 2, borderRadius: 1, backgroundColor: 'action.hover' }}>
              <Typography variant="caption" fontWeight={700} display="block" sx={{ mb: 1 }}>
                Click to Insert Whitelisted Placeholders:
              </Typography>
              <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 1 }}>
                {catalog.map((cat) => (
                  <Chip
                    key={cat.token}
                    label={cat.placeholder}
                    size="small"
                    onClick={() => insertPlaceholder(cat.token)}
                    icon={<Copy size={12} />}
                    clickable
                    color="primary"
                    variant="outlined"
                  />
                ))}
              </Box>
            </Box>

            <Box sx={{ mt: 2, display: 'flex', justifyContent: 'flex-end' }}>
              <Button
                size="small"
                variant="outlined"
                startIcon={<Eye size={16} />}
                onClick={handleRunDialogPreview}
                disabled={dialogPreviewLoading}
              >
                {dialogPreviewLoading ? 'Rendering...' : 'Live Preview'}
              </Button>
            </Box>

            {/* In-Dialog Preview Box */}
            {dialogPreview && (
              <Box sx={{ mt: 2, p: 2, borderRadius: 1, backgroundColor: '#f0fdf4', border: '1px solid #bbf7d0' }}>
                <Typography variant="subtitle2" fontWeight={700} color="success.dark">
                  Live Preview Output:
                </Typography>
                {dialogPreview.rendered_subject && (
                  <Typography variant="body2" fontWeight={600} sx={{ mt: 0.5 }}>
                    Subject: {dialogPreview.rendered_subject}
                  </Typography>
                )}
                <Typography variant="body2" sx={{ mt: 1, whiteSpace: 'pre-wrap' }}>
                  {dialogPreview.rendered_body}
                </Typography>
              </Box>
            )}
          </DialogContent>
          <DialogActions sx={{ px: 3, py: 2 }}>
            <Button onClick={() => setDialogOpen(false)}>Cancel</Button>
            <Button type="submit" variant="contained" disabled={isSubmitting}>
              {editingTemplate ? 'Save Changes' : 'Create Template'}
            </Button>
          </DialogActions>
        </form>
      </Dialog>

      {/* Standalone Preview Modal */}
      <Dialog open={previewOpen} onClose={() => setPreviewOpen(false)} maxWidth="sm" fullWidth>
        <DialogTitle sx={{ fontWeight: 700 }}>{t('tpl.previewModalTitle')}</DialogTitle>
        <DialogContent dividers>
          {previewData && (
            <Box sx={{ mb: 2.5, display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: 1.5 }}>
              <Stack direction="row" spacing={1} alignItems="center">
                <Chip
                  size="small"
                  color="primary"
                  label={`Template: ${previewData.template_language_name || getLanguageMeta(previewData.template_language).name}`}
                />
                <Chip
                  size="small"
                  color={previewData.is_translated_preview ? 'success' : 'default'}
                  variant="outlined"
                  label={`Showing: ${previewData.preview_language_name || getLanguageMeta(previewTargetLang).name}${previewData.is_translated_preview ? ' (Translated)' : ' (Original)'}`}
                />
              </Stack>

              <TextField
                select
                size="small"
                label={t('tpl.previewLanguage')}
                value={previewTargetLang}
                onChange={(e) => handleTranslateStandalonePreview(e.target.value)}
                sx={{ minWidth: 190 }}
              >
                {SUPPORTED_LANGUAGES.map((lang) => (
                  <MenuItem key={lang.code} value={lang.code}>
                    {lang.native} ({lang.name})
                  </MenuItem>
                ))}
              </TextField>
            </Box>
          )}

          {previewError && (
            <Alert severity="warning" sx={{ mb: 2 }}>
              {previewError} — Displaying original template content accurately instead of mislabeling language.
            </Alert>
          )}

          {previewLoading ? (
            <LoadingState message="Rendering template preview..." />
          ) : previewData ? (
            <Box dir={getLanguageMeta(previewData.preview_language || previewTargetLang).dir}>
              {previewData.rendered_subject && (
                <Box sx={{ mb: 2 }}>
                  <Typography variant="caption" color="text.secondary" display="block">
                    Rendered Subject
                  </Typography>
                  <Typography variant="subtitle1" fontWeight={700}>
                    {previewData.rendered_subject}
                  </Typography>
                </Box>
              )}

              <Box sx={{ mb: 2 }}>
                <Typography variant="caption" color="text.secondary" display="block">
                  Rendered Body
                </Typography>
                <Box
                  sx={{
                    p: 2,
                    borderRadius: 1,
                    backgroundColor: 'background.default',
                    border: '1px solid',
                    borderColor: 'divider',
                    whiteSpace: 'pre-wrap',
                    fontSize: '0.9rem',
                  }}
                >
                  {previewData.rendered_body}
                </Box>
              </Box>

              <Divider sx={{ my: 2 }} />

              <Typography variant="caption" color="text.secondary" display="block" sx={{ mb: 1 }}>
                Sample Context Applied:
              </Typography>
              <Stack direction="row" spacing={1} flexWrap="wrap" useFlexGap>
                {Object.entries(previewData.context || {}).map(([k, v]) => (
                  <Chip
                    key={k}
                    label={`${k}: ${v}`}
                    size="small"
                    variant="outlined"
                    sx={{ fontSize: '0.72rem' }}
                  />
                ))}
              </Stack>
            </Box>
          ) : (
            <Alert severity="error">Unable to display template preview.</Alert>
          )}
        </DialogContent>
        <DialogActions sx={{ px: 3, py: 2 }}>
          <Button onClick={() => setPreviewOpen(false)}>{t('common.close')}</Button>
        </DialogActions>
      </Dialog>
    </Box>
  );
};

