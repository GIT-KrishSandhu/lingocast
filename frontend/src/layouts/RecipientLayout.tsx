import React from 'react';
import {
  Box,
  AppBar,
  Toolbar,
  Typography,
  Container,
  Button,
  Tabs,
  Tab,
  Chip,
  Paper,
} from '@mui/material';
import { LogOut, Radio, Mail, User, Home } from 'lucide-react';
import { Outlet, useLocation, useNavigate } from 'react-router-dom';
import { useAppDispatch, useAppSelector } from '@/app/hooks';
import { logoutThunk } from '@/features/auth/authSlice';
import { RecipientUser } from '@/types/auth';
import { LanguageSelector } from '@/components/LanguageSelector';
import { useI18n } from '@/i18n';

export const RecipientLayout: React.FC = () => {
  const dispatch = useAppDispatch();
  const navigate = useNavigate();
  const location = useLocation();
  const { user } = useAppSelector((state) => state.auth);
  const { t, isDictionaryAvailable, languageMeta } = useI18n();

  const recipient = user as RecipientUser;

  const handleLogout = () => {
    dispatch(logoutThunk()).then(() => {
      navigate('/login');
    });
  };

  const currentTab = () => {
    if (location.pathname === '/portal/channels') return 1;
    if (location.pathname === '/portal/communications') return 2;
    if (location.pathname === '/portal/profile') return 3;
    return 0;
  };

  const handleTabChange = (_: React.SyntheticEvent, newValue: number) => {
    if (newValue === 0) navigate('/portal');
    if (newValue === 1) navigate('/portal/channels');
    if (newValue === 2) navigate('/portal/communications');
    if (newValue === 3) navigate('/portal/profile');
  };

  return (
    <Box sx={{ minHeight: '100vh', backgroundColor: 'background.default', display: 'flex', flexDirection: 'column' }}>
      {/* Recipient App Bar */}
      <AppBar
        position="sticky"
        sx={{
          borderTop: '2px solid',
          borderTopColor: 'secondary.main',
        }}
      >
        <Toolbar sx={{ justifyContent: 'space-between' }}>
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 1.5 }}>
            <Box
              component="img"
              src="/lingocast-mark.png"
              alt="LingoCast"
              sx={{ height: 28, width: 28 }}
            />
            <Box>
              <Typography variant="subtitle1" fontWeight={700} lineHeight={1.2}>
                {t('app.name')}
              </Typography>
              <Typography variant="caption" color="text.secondary">
                {t('app.citizenPortal')}
              </Typography>
            </Box>
          </Box>

          <Box sx={{ display: 'flex', alignItems: 'center', gap: 1.5 }}>
            <Box sx={{ textAlign: 'end', display: { xs: 'none', sm: 'block' } }}>
              <Typography variant="body2" fontWeight={600}>
                {recipient?.full_name}
              </Typography>
              {!isDictionaryAvailable && (
                <Typography variant="caption" color="warning.main" display="block">
                  {languageMeta.name} UI pending (English fallback)
                </Typography>
              )}
            </Box>

            <LanguageSelector />

            <Chip
              label={t('common.recipient')}
              size="small"
              color="secondary"
              variant="outlined"
              sx={{ display: { xs: 'none', sm: 'inline-flex' } }}
            />

            <Button
              variant="outlined"
              size="small"
              color="primary"
              startIcon={<LogOut size={16} />}
              onClick={handleLogout}
              sx={{ whiteSpace: 'nowrap', flexShrink: 0 }}
            >
              {t('common.signOut')}
            </Button>
          </Box>
        </Toolbar>
      </AppBar>

      {/* Recipient Portal Navigation Tabs */}
      <Paper square elevation={0} sx={{ borderBottom: 1, borderColor: 'divider', px: 2 }}>
        <Container maxWidth="lg" disableGutters>
          <Tabs
            value={currentTab()}
            onChange={handleTabChange}
            aria-label="recipient portal navigation"
            textColor="primary"
            indicatorColor="primary"
            variant="scrollable"
            scrollButtons="auto"
          >
            <Tab icon={<Home size={16} />} iconPosition="start" label={t('portal.overview')} />
            <Tab icon={<Radio size={16} />} iconPosition="start" label={t('portal.channels')} />
            <Tab icon={<Mail size={16} />} iconPosition="start" label={t('portal.communications')} />
            <Tab icon={<User size={16} />} iconPosition="start" label={t('portal.profile')} />
          </Tabs>
        </Container>
      </Paper>

      {/* Portal Main Content Container */}
      <Container maxWidth="lg" sx={{ py: 4, flex: 1 }}>
        <Outlet />
      </Container>

      {/* Accessible Footer */}
      <Box component="footer" sx={{ py: 3, textAlign: 'center', borderTop: 1, borderColor: 'divider', mt: 'auto', bgcolor: 'background.paper' }}>
        <Typography variant="caption" color="text.secondary">
          {t('app.recipientFooter')}
        </Typography>
      </Box>
    </Box>
  );
};

