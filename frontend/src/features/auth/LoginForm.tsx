import React, { useState } from 'react';
import {
  Box,
  TextField,
  Button,
  Typography,
  Link as MuiLink,
  Alert,
  Divider,
  Chip,
  InputAdornment,
  IconButton,
} from '@mui/material';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import * as z from 'zod';
import { Link as RouterLink, useNavigate, useLocation } from 'react-router-dom';
import { Eye, EyeOff, LogIn } from 'lucide-react';
import { useAppDispatch, useAppSelector } from '@/app/hooks';
import { loginThunk, clearAuthErrors } from './authSlice';
import { LoginRequest } from '@/types/auth';
import { useI18n } from '@/i18n';

const loginSchema = z.object({
  email: z.string().min(1, 'Email is required').email('Invalid email address'),
  password: z.string().min(1, 'Password is required'),
});

export const LoginForm: React.FC = () => {
  const dispatch = useAppDispatch();
  const navigate = useNavigate();
  const location = useLocation();
  const { isLoading, error, fieldErrors } = useAppSelector((state) => state.auth);
  const { t } = useI18n();

  const [showPassword, setShowPassword] = useState(false);

  const {
    register,
    handleSubmit,
    setValue,
    formState: { errors },
  } = useForm<LoginRequest>({
    resolver: zodResolver(loginSchema),
    defaultValues: {
      email: '',
      password: '',
    },
  });

  const onSubmit = async (data: LoginRequest) => {
    dispatch(clearAuthErrors());
    const result = await dispatch(loginThunk(data));
    if (loginThunk.fulfilled.match(result)) {
      const payload = result.payload;
      const from = (location.state as { from?: { pathname: string } })?.from?.pathname;

      if (payload.actor_type === 'staff') {
        navigate(from && from.startsWith('/app') ? from : '/app/dashboard');
      } else {
        navigate(from && from.startsWith('/portal') ? from : '/portal');
      }
    }
  };

  // Helper function to quickly populate demo credentials for local testing
  const setDemoCredentials = (email: string) => {
    setValue('email', email, { shouldValidate: true, shouldDirty: true, shouldTouch: true });
    const demoPass = import.meta.env.VITE_DEMO_PASSWORD || '';
    if (demoPass) {
      setValue('password', demoPass, { shouldValidate: true, shouldDirty: true, shouldTouch: true });
    }
    dispatch(clearAuthErrors());
  };

  return (
    <Box component="form" onSubmit={handleSubmit(onSubmit)} noValidate>
      <Typography variant="h5" component="h2" fontWeight={600} gutterBottom>
        {t('auth.welcomeBack')}
      </Typography>
      <Typography variant="body2" color="text.secondary" sx={{ mb: 3 }}>
        {t('auth.signInPrompt')}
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
        id="email"
        label={t('auth.email')}
        autoComplete="email"
        autoFocus
        InputLabelProps={{ shrink: true }}
        placeholder="e.g. name@example.org"
        error={!!errors.email || !!fieldErrors?.email}
        helperText={errors.email?.message || fieldErrors?.email?.[0]}
        {...register('email')}
      />

      <TextField
        margin="normal"
        required
        fullWidth
        label={t('auth.password')}
        type={showPassword ? 'text' : 'password'}
        id="password"
        autoComplete="current-password"
        InputLabelProps={{ shrink: true }}
        placeholder="Enter your password"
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

      <Button
        type="submit"
        fullWidth
        variant="contained"
        size="large"
        disabled={isLoading}
        startIcon={<LogIn size={18} />}
        sx={{ mt: 3, mb: 2 }}
      >
        {isLoading ? t('common.loading') : t('common.signIn')}
      </Button>

      <Box sx={{ textAlign: 'center', mt: 2 }}>
        <Typography variant="body2" color="text.secondary">
          {t('auth.noAccount')}{' '}
          <MuiLink component={RouterLink} to="/register" fontWeight={600} underline="hover">
            {t('auth.registerAsRecipient')}
          </MuiLink>
        </Typography>
      </Box>

      {/* Quick Demo Credentials */}
      <Divider sx={{ my: 3 }}>
        <Chip label={t('auth.demoProfiles')} size="small" sx={{ fontSize: '0.75rem' }} />
      </Divider>

      <Typography variant="caption" color="text.secondary" display="block" sx={{ mb: 1, textAlign: 'center' }}>
        {t('auth.quickDemoSignIn')}
      </Typography>

      <Box
        sx={{
          display: 'grid',
          gridTemplateColumns: { xs: '1fr', sm: '1fr 1fr' },
          gap: 1,
        }}
      >
        <Chip
          label="Org Admin"
          clickable
          variant="outlined"
          size="small"
          onClick={() => setDemoCredentials('admin.health@synthetic.lingocast.local')}
        />
        <Chip
          label="Campaign Manager"
          clickable
          variant="outlined"
          size="small"
          onClick={() => setDemoCredentials('manager.health@synthetic.lingocast.local')}
        />
        <Chip
          label="Comm Specialist"
          clickable
          variant="outlined"
          size="small"
          onClick={() => setDemoCredentials('specialist1.health@synthetic.lingocast.local')}
        />
        <Chip
          label="Registered Recipient"
          clickable
          variant="outlined"
          size="small"
          onClick={() => setDemoCredentials('citizen.003@synthetic.lingocast.local')}
        />
      </Box>
    </Box>
  );
};

