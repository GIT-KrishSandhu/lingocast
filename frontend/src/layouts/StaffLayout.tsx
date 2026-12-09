import React, { useState } from 'react';
import {
  Box,
  AppBar,
  Toolbar,
  Typography,
  IconButton,
  Drawer,
  List,
  ListItem,
  ListItemButton,
  ListItemIcon,
  ListItemText,
  Button,
  Divider,
  useMediaQuery,
  useTheme,
  Chip,
} from '@mui/material';
import {
  LayoutDashboard,
  Users,
  PieChart,
  Megaphone,
  FileText,
  BarChart3,
  UserCog,
  LogOut,
  Menu,
} from 'lucide-react';
import { Outlet, useLocation, useNavigate } from 'react-router-dom';
import { useAppDispatch, useAppSelector } from '@/app/hooks';
import { logoutThunk } from '@/features/auth/authSlice';
import { OrgSwitcher } from '@/features/organizations/OrgSwitcher';
import { StaffRole } from '@/types/auth';
import { LanguageSelector } from '@/components/LanguageSelector';
import { useI18n } from '@/i18n';
import { TranslationKey } from '@/i18n/dictionaries/en';

const DRAWER_WIDTH = 250;

interface NavItem {
  labelKey: TranslationKey;
  path: string;
  icon: React.ReactNode;
  allowedRoles: StaffRole[];
}

const NAV_ITEMS: NavItem[] = [
  {
    labelKey: 'nav.dashboard',
    path: '/app/dashboard',
    icon: <LayoutDashboard size={20} />,
    allowedRoles: ['ORG_ADMIN', 'CAMPAIGN_MANAGER', 'COMMUNICATION_SPECIALIST'],
  },
  {
    labelKey: 'nav.audience',
    path: '/app/audience',
    icon: <Users size={20} />,
    allowedRoles: ['ORG_ADMIN', 'CAMPAIGN_MANAGER'],
  },
  {
    labelKey: 'nav.segments',
    path: '/app/segments',
    icon: <PieChart size={20} />,
    allowedRoles: ['ORG_ADMIN', 'CAMPAIGN_MANAGER'],
  },
  {
    labelKey: 'nav.campaigns',
    path: '/app/campaigns',
    icon: <Megaphone size={20} />,
    allowedRoles: ['ORG_ADMIN', 'CAMPAIGN_MANAGER', 'COMMUNICATION_SPECIALIST'],
  },
  {
    labelKey: 'nav.templates',
    path: '/app/templates',
    icon: <FileText size={20} />,
    allowedRoles: ['ORG_ADMIN', 'CAMPAIGN_MANAGER', 'COMMUNICATION_SPECIALIST'],
  },
  {
    labelKey: 'nav.analytics',
    path: '/app/analytics',
    icon: <BarChart3 size={20} />,
    allowedRoles: ['ORG_ADMIN', 'CAMPAIGN_MANAGER', 'COMMUNICATION_SPECIALIST'],
  },
  {
    labelKey: 'nav.team',
    path: '/app/team',
    icon: <UserCog size={20} />,
    allowedRoles: ['ORG_ADMIN'],
  },
];

export const StaffLayout: React.FC = () => {
  const theme = useTheme();
  const isMobile = useMediaQuery(theme.breakpoints.down('md'));
  const [mobileOpen, setMobileOpen] = useState(false);

  const dispatch = useAppDispatch();
  const navigate = useNavigate();
  const location = useLocation();
  const { user, activeOrganization } = useAppSelector((state) => state.auth);
  const { t, isRtl } = useI18n();

  const currentRole = activeOrganization?.role;

  const handleDrawerToggle = () => {
    setMobileOpen(!mobileOpen);
  };

  const handleLogout = () => {
    dispatch(logoutThunk()).then(() => {
      navigate('/login');
    });
  };

  // Filter navigation items by active role in organization
  const visibleNavItems = NAV_ITEMS.filter((item) =>
    currentRole ? item.allowedRoles.includes(currentRole) : false
  );

  const drawerContent = (
    <Box sx={{ display: 'flex', flexDirection: 'column', height: '100%' }}>
      <Box sx={{ p: 2, display: 'flex', alignItems: 'center', gap: 1.5 }}>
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
            {t('app.staffWorkspace')}
          </Typography>
        </Box>
      </Box>
      <Divider />

      <List sx={{ px: 1, py: 1.5, flex: 1 }}>
        {visibleNavItems.map((item) => {
          const isSelected = location.pathname.startsWith(item.path);
          return (
            <ListItem key={item.path} disablePadding sx={{ mb: 0.5 }}>
              <ListItemButton
                selected={isSelected}
                onClick={() => {
                  navigate(item.path);
                  if (isMobile) setMobileOpen(false);
                }}
                sx={{
                  borderRadius: 1,
                  py: 1,
                  '&.Mui-selected': {
                    backgroundColor: 'primary.light',
                    color: 'primary.contrastText',
                    '&:hover': {
                      backgroundColor: 'primary.light',
                    },
                    '& .MuiListItemIcon-root': {
                      color: 'primary.contrastText',
                    },
                  },
                }}
              >
                <ListItemIcon sx={{ minWidth: 38, color: isSelected ? 'inherit' : 'text.secondary' }}>
                  {item.icon}
                </ListItemIcon>
                <ListItemText
                  primary={t(item.labelKey)}
                  primaryTypographyProps={{ fontSize: '0.875rem', fontWeight: isSelected ? 600 : 500 }}
                />
              </ListItemButton>
            </ListItem>
          );
        })}
      </List>

      <Divider />
      <Box sx={{ p: 2, backgroundColor: 'background.paper' }}>
        <Typography variant="caption" color="text.secondary" display="block">
          {t('common.activeRole')}
        </Typography>
        <Chip
          label={currentRole ? currentRole.replace('_', ' ') : 'No Role'}
          size="small"
          color="primary"
          variant="outlined"
          sx={{ mt: 0.5, fontWeight: 600, fontSize: '0.75rem' }}
        />
      </Box>
    </Box>
  );

  return (
    <Box sx={{ display: 'flex', minHeight: '100vh', backgroundColor: 'background.default' }}>
      {/* Top Application Bar */}
      <AppBar
        position="fixed"
        sx={{
          width: { md: `calc(100% - ${DRAWER_WIDTH}px)` },
          marginInlineStart: { md: `${DRAWER_WIDTH}px` },
          insetInlineStart: 0,
          borderTop: '2px solid',
          borderTopColor: 'secondary.main',
        }}
      >
        <Toolbar sx={{ justifyContent: 'space-between', gap: 2 }}>
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
            {isMobile && (
              <IconButton
                color="inherit"
                aria-label="open drawer"
                edge="start"
                onClick={handleDrawerToggle}
                sx={{ marginInlineEnd: 1 }}
              >
                <Menu size={20} />
              </IconButton>
            )}
            <OrgSwitcher />
          </Box>

          <Box sx={{ display: 'flex', alignItems: 'center', gap: 1.5 }}>
            <LanguageSelector />
            <Box sx={{ textAlign: 'end', display: { xs: 'none', sm: 'block' } }}>
              <Typography variant="body2" fontWeight={600}>
                {user?.full_name}
              </Typography>
              <Typography variant="caption" color="text.secondary">
                {user?.email}
              </Typography>
            </Box>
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

      {/* Navigation Drawer */}
      <Box
        component="nav"
        sx={{ width: { md: DRAWER_WIDTH }, flexShrink: { md: 0 } }}
        aria-label="staff navigation"
      >
        {/* Mobile drawer */}
        {isMobile ? (
          <Drawer
            variant="temporary"
            anchor={isRtl ? 'right' : 'left'}
            open={mobileOpen}
            onClose={handleDrawerToggle}
            ModalProps={{ keepMounted: true }}
            sx={{
              display: { xs: 'block', md: 'none' },
              '& .MuiDrawer-paper': { boxSizing: 'border-box', width: DRAWER_WIDTH },
            }}
          >
            {drawerContent}
          </Drawer>
        ) : (
          <Drawer
            variant="permanent"
            anchor={isRtl ? 'right' : 'left'}
            sx={{
              display: { xs: 'none', md: 'block' },
              '& .MuiDrawer-paper': { boxSizing: 'border-box', width: DRAWER_WIDTH },
            }}
            open
          >
            {drawerContent}
          </Drawer>
        )}
      </Box>

      {/* Main Workspace Content */}
      <Box
        component="main"
        sx={{
          flexGrow: 1,
          p: { xs: 2, sm: 3 },
          width: { xs: '100%', md: `calc(100% - ${DRAWER_WIDTH}px)` },
          maxWidth: '100%',
          overflowX: 'hidden',
          mt: '64px',
        }}
      >
        <Outlet />
      </Box>
    </Box>
  );
};

