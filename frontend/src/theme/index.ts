import { createTheme } from '@mui/material/styles';
import { tokens } from './tokens';

export const createAppTheme = (direction: 'ltr' | 'rtl' = 'ltr') =>
  createTheme({
    direction,
    palette: {
    mode: 'light',
    primary: tokens.palette.primary,
    secondary: tokens.palette.secondary,
    info: tokens.palette.info,
    background: {
      default: tokens.palette.background.default,
      paper: tokens.palette.background.paper,
    },
    text: tokens.palette.text,
    divider: tokens.palette.divider,
    success: { main: tokens.palette.status.success },
    warning: { main: tokens.palette.status.warning },
    error: { main: tokens.palette.status.error },
  },
  typography: {
    fontFamily: tokens.typography.fontFamily,
    button: {
      textTransform: 'none',
      fontWeight: 600,
    },
    h4: {
      fontWeight: 700,
      letterSpacing: '-0.02em',
      color: tokens.palette.text.primary,
    },
    h5: {
      fontWeight: 700,
      letterSpacing: '-0.01em',
      color: tokens.palette.text.primary,
    },
    h6: {
      fontWeight: 600,
      color: tokens.palette.text.primary,
    },
  },
  shape: {
    borderRadius: tokens.shape.borderRadius,
  },
  components: {
    MuiButton: {
      defaultProps: {
        disableElevation: true,
      },
      styleOverrides: {
        root: {
          borderRadius: 8,
          fontWeight: 600,
        },
        containedPrimary: {
          backgroundColor: tokens.palette.primary.main,
          color: tokens.palette.primary.contrastText,
          '&:hover': {
            backgroundColor: tokens.palette.primary.light,
          },
        },
        containedSecondary: {
          backgroundColor: tokens.palette.secondary.main,
          color: tokens.palette.secondary.contrastText,
          '&:hover': {
            backgroundColor: tokens.palette.secondary.dark,
          },
        },
      },
    },
    MuiCard: {
      defaultProps: {
        variant: 'outlined',
      },
      styleOverrides: {
        root: {
          borderColor: tokens.palette.divider,
          borderRadius: 8,
          backgroundColor: '#FFFFFF',
        },
      },
    },
    MuiAppBar: {
      defaultProps: {
        elevation: 0,
        color: 'inherit',
      },
      styleOverrides: {
        root: {
          borderBottom: `1px solid ${tokens.palette.divider}`,
          backgroundColor: '#FFFFFF',
        },
      },
    },
    MuiDrawer: {
      styleOverrides: {
        paper: {
          borderRight: `1px solid ${tokens.palette.divider}`,
          backgroundColor: '#FFFFFF',
        },
      },
    },
    MuiChip: {
      styleOverrides: {
        root: {
          fontWeight: 500,
        },
      },
    },
  },
});

export const theme = createAppTheme('ltr');
