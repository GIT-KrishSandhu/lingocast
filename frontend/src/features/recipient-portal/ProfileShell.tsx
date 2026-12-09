import React, { useState, useEffect } from 'react';
import {
  Box,
  Paper,
  Grid,
  Typography,
  TextField,
  Button,
  Chip,
  MenuItem,
  Alert,
  CircularProgress,
} from '@mui/material';
import { PageHeader } from '@/components/PageHeader';
import { useAppDispatch, useAppSelector } from '@/app/hooks';
import { RecipientUser } from '@/types/auth';
import { authApi } from '@/api/auth';
import { updateUser } from '@/features/auth/authSlice';
import { Check, Save, User } from 'lucide-react';
import { SUPPORTED_LANGUAGES, normalizeLanguageCode } from '@/i18n/languages';
import { useI18n } from '@/i18n';
import { BrowserNotificationsCard } from './BrowserNotificationsCard';

export const ProfileShell: React.FC = () => {
  const dispatch = useAppDispatch();
  const { user } = useAppSelector((state) => state.auth);
  const recipient = user as RecipientUser;
  const { t } = useI18n();

  const [fullName, setFullName] = useState(recipient?.full_name || '');
  const [phone, setPhone] = useState(recipient?.phone || '');
  const [preferredLanguage, setPreferredLanguage] = useState(
    normalizeLanguageCode(recipient?.preferred_language || 'en')
  );

  // Keep profile dropdown synchronized with global navbar language selector changes
  useEffect(() => {
    if (recipient) {
      setFullName(recipient.full_name || '');
      setPhone(recipient.phone || '');
      setPreferredLanguage(normalizeLanguageCode(recipient.preferred_language || 'en'));
    }
  }, [recipient?.full_name, recipient?.phone, recipient?.preferred_language]);

  const [isSaving, setIsSaving] = useState(false);
  const [successMessage, setSuccessMessage] = useState<string | null>(null);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setSuccessMessage(null);
    setErrorMessage(null);
    setIsSaving(true);

    try {
      const response = await authApi.updateProfile({
        full_name: fullName.trim(),
        phone: phone.trim(),
        preferred_language: preferredLanguage,
      });

      dispatch(updateUser(response.user));
      setSuccessMessage(t('portal.profileSaved'));
    } catch (err: unknown) {
      const errorMsg =
        (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail ||
        'Failed to update profile. Please try again.';
      setErrorMessage(errorMsg);
    } finally {
      setIsSaving(false);
    }
  };

  return (
    <Box>
      <PageHeader
        title={t('portal.profileTitle')}
        subtitle={t('portal.profileSubtitle')}
      />

      <Paper variant="outlined" sx={{ p: 4, maxWidth: 640 }}>
        <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 3 }}>
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 1.5 }}>
            <User size={24} color="#2A1A0E" />
            <Typography variant="h6" fontWeight={600}>
              {t('portal.accountDetails')}
            </Typography>
          </Box>
          <Chip label={t('portal.verifiedAccount')} size="small" variant="outlined" color="primary" />
        </Box>

        {successMessage && (
          <Alert
            severity="success"
            icon={<Check size={18} />}
            sx={{ mb: 3 }}
            onClose={() => setSuccessMessage(null)}
          >
            {successMessage}
          </Alert>
        )}

        {errorMessage && (
          <Alert severity="error" sx={{ mb: 3 }} onClose={() => setErrorMessage(null)}>
            {errorMessage}
          </Alert>
        )}

        <Box component="form" onSubmit={handleSave} noValidate>
          <Grid container spacing={2}>
            <Grid item xs={12}>
              <TextField
                fullWidth
                required
                id="full_name"
                label={t('auth.fullName')}
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                InputLabelProps={{ shrink: true }}
              />
            </Grid>

            <Grid item xs={12}>
              <TextField
                fullWidth
                id="email"
                label={t('auth.email')}
                value={recipient?.email || ''}
                InputProps={{ readOnly: true }}
                InputLabelProps={{ shrink: true }}
                helperText="Primary email address associated with your citizen account (cannot be changed)."
              />
            </Grid>

            <Grid item xs={12} sm={6}>
              <TextField
                fullWidth
                id="phone"
                label={t('auth.phone')}
                placeholder="+91..."
                value={phone}
                onChange={(e) => setPhone(e.target.value)}
                InputLabelProps={{ shrink: true }}
              />
            </Grid>

            <Grid item xs={12} sm={6}>
              <TextField
                fullWidth
                select
                id="preferred_language"
                label={t('auth.preferredLanguage')}
                value={preferredLanguage}
                onChange={(e) => setPreferredLanguage(e.target.value)}
                InputLabelProps={{ shrink: true }}
              >
                {SUPPORTED_LANGUAGES.map((lang) => (
                  <MenuItem key={lang.code} value={lang.code}>
                    {lang.native} ({lang.name})
                  </MenuItem>
                ))}
              </TextField>
            </Grid>
          </Grid>

          <Box sx={{ mt: 4, display: 'flex', justifyContent: 'flex-end' }}>
            <Button
              type="submit"
              variant="contained"
              size="medium"
              disabled={isSaving}
              startIcon={isSaving ? <CircularProgress size={18} color="inherit" /> : <Save size={18} />}
            >
              {isSaving ? t('common.savingChanges') : t('common.saveChanges')}
            </Button>
          </Box>
        </Box>
      </Paper>

      <BrowserNotificationsCard />
    </Box>
  );
};
