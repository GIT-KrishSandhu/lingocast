import React, { useState } from 'react';
import {
  Box,
  TextField,
  Button,
  Typography,
  Link as MuiLink,
  Alert,
  MenuItem,
  InputAdornment,
  IconButton,
} from '@mui/material';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import * as z from 'zod';
import { Link as RouterLink, useNavigate } from 'react-router-dom';
import { Eye, EyeOff, UserPlus } from 'lucide-react';
import { useAppDispatch, useAppSelector } from '@/app/hooks';
import { registerRecipientThunk, clearAuthErrors } from './authSlice';
import { SUPPORTED_LANGUAGES } from '@/i18n/languages';
import { useI18n } from '@/i18n';

const registerSchema = z
  .object({
    full_name: z.string().min(2, 'Full name must be at least 2 characters'),
    email: z.string().min(1, 'Email is required').email('Invalid email address'),
    phone: z.string().optional(),
    preferred_language: z.string().min(1, 'Preferred language is required'),
    password: z.string().min(8, 'Password must be at least 8 characters'),
    confirmPassword: z.string().min(1, 'Please confirm your password'),
  })
  .refine((data) => data.password === data.confirmPassword, {
    message: 'Passwords do not match',
    path: ['confirmPassword'],
  });

type RegisterFormData = z.infer<typeof registerSchema>;

export const RecipientRegisterForm: React.FC = () => {
  const dispatch = useAppDispatch();
  const navigate = useNavigate();
  const { isLoading, error, fieldErrors } = useAppSelector((state) => state.auth);
  const { t } = useI18n();

  const [showPassword, setShowPassword] = useState(false);

  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<RegisterFormData>({
    resolver: zodResolver(registerSchema),
    defaultValues: {
      full_name: '',
      email: '',
      phone: '',
      preferred_language: 'en',
      password: '',
      confirmPassword: '',
    },
  });

  const onSubmit = async (data: RegisterFormData) => {
    dispatch(clearAuthErrors());
    const result = await dispatch(
      registerRecipientThunk({
        full_name: data.full_name,
        email: data.email,
        phone: data.phone,
        preferred_language: data.preferred_language,
        password: data.password,
      })
    );

    if (registerRecipientThunk.fulfilled.match(result)) {
      navigate('/portal');
    }
  };

  return (
    <Box component="form" onSubmit={handleSubmit(onSubmit)} noValidate>
      <Typography variant="h5" component="h2" fontWeight={600} gutterBottom>
        {t('auth.createAccount')}
      </Typography>
      <Typography variant="body2" color="text.secondary" sx={{ mb: 3 }}>
        {t('auth.registerSubtitle')}
      </Typography>

      {error && (
        <Alert severity="error" sx={{ mb: 2 }}>
          {error}
        </Alert>
      )}

      <TextField
        margin="normal"
        required
        fullWidth
        id="full_name"
        label={t('auth.fullName')}
        autoComplete="name"
        autoFocus
        InputLabelProps={{ shrink: true }}
        error={!!errors.full_name || !!fieldErrors?.full_name}
        helperText={errors.full_name?.message || fieldErrors?.full_name?.[0]}
        {...register('full_name')}
      />

      <TextField
        margin="normal"
        required
        fullWidth
        id="email"
        label={t('auth.email')}
        autoComplete="email"
        InputLabelProps={{ shrink: true }}
        error={!!errors.email || !!fieldErrors?.email}
        helperText={errors.email?.message || fieldErrors?.email?.[0]}
        {...register('email')}
      />

      <TextField
        margin="normal"
        fullWidth
        id="phone"
        label={t('auth.phone')}
        placeholder="+91..."
        autoComplete="tel"
        InputLabelProps={{ shrink: true }}
        error={!!errors.phone || !!fieldErrors?.phone}
        helperText={errors.phone?.message || fieldErrors?.phone?.[0]}
        {...register('phone')}
      />

      <TextField
        margin="normal"
        select
        required
        fullWidth
        id="preferred_language"
        label={t('auth.preferredLanguage')}
        defaultValue="en"
        InputLabelProps={{ shrink: true }}
        error={!!errors.preferred_language || !!fieldErrors?.preferred_language}
        helperText={errors.preferred_language?.message || fieldErrors?.preferred_language?.[0]}
        {...register('preferred_language')}
      >
        {SUPPORTED_LANGUAGES.map((lang) => (
          <MenuItem key={lang.code} value={lang.code}>
            {lang.native} ({lang.name})
          </MenuItem>
        ))}
      </TextField>

      <TextField
        margin="normal"
        required
        fullWidth
        label={t('auth.password')}
        type={showPassword ? 'text' : 'password'}
        id="password"
        autoComplete="new-password"
        InputLabelProps={{ shrink: true }}
        error={!!errors.password || !!fieldErrors?.password}
        helperText={errors.password?.message || fieldErrors?.password?.[0]}
        {...register('password')}
        InputProps={{
          endAdornment: (
            <InputAdornment position="end">
              <IconButton
                aria-label="toggle password visibility"
                onClick={() => setShowPassword(!showPassword)}
                edge="end"
              >
                {showPassword ? <EyeOff size={18} /> : <Eye size={18} />}
              </IconButton>
            </InputAdornment>
          ),
        }}
      />

      <TextField
        margin="normal"
        required
        fullWidth
        label={t('auth.confirmPassword')}
        type={showPassword ? 'text' : 'password'}
        id="confirmPassword"
        InputLabelProps={{ shrink: true }}
        error={!!errors.confirmPassword}
        helperText={errors.confirmPassword?.message}
        {...register('confirmPassword')}
      />

      <Button
        type="submit"
        fullWidth
        variant="contained"
        size="large"
        disabled={isLoading}
        startIcon={<UserPlus size={18} />}
        sx={{ mt: 3, mb: 2 }}
      >
        {isLoading ? t('auth.creatingAccount') : t('auth.completeRegistration')}
      </Button>

      <Box sx={{ textAlign: 'center', mt: 2 }}>
        <Typography variant="body2" color="text.secondary">
          {t('auth.alreadyRegistered')}{' '}
          <MuiLink component={RouterLink} to="/login" fontWeight={600} underline="hover">
            {t('auth.signInToAccount')}
          </MuiLink>
        </Typography>
      </Box>
    </Box>
  );
};

