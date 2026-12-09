/**
 * LingoCast Centralized Design Tokens
 * Source of Truth: 08_BRAND/BRAND_GUIDE.md
 *
 * Dominant: #FEF3E2 (Warm Cream)
 * Secondary: #FFCB56 (Warm Yellow)
 * Accent/Info: #73A5CA (Soft Blue)
 * Neutral/Text: #2A1A0E (Deep Cocoa/Espresso)
 */
export const tokens = {
  palette: {
    primary: {
      main: '#2A1A0E',
      light: '#422c1b',
      dark: '#170e07',
      contrastText: '#FEF3E2',
    },
    secondary: {
      main: '#FFCB56',
      light: '#ffd677',
      dark: '#e5b23d',
      contrastText: '#2A1A0E',
    },
    accent: {
      main: '#73A5CA',
      light: '#91b8d6',
      dark: '#588bb0',
      contrastText: '#2A1A0E',
    },
    info: {
      main: '#73A5CA',
      light: '#91b8d6',
      dark: '#588bb0',
      contrastText: '#2A1A0E',
    },
    background: {
      default: '#FEF3E2',
      paper: '#FFFFFF',
      subtle: '#FAF0DF',
    },
    text: {
      primary: '#2A1A0E',
      secondary: '#68594E',
      disabled: '#9B8D83',
    },
    divider: '#E7DBCC',
    status: {
      success: '#2E7D32',
      warning: '#ED6C02',
      error: '#D32F2F',
      info: '#73A5CA',
    },
  },
  typography: {
    fontFamily: [
      '-apple-system',
      'BlinkMacSystemFont',
      '"Segoe UI"',
      'Roboto',
      '"Noto Sans Arabic"',
      '"Noto Nastaliq Urdu"',
      '"Helvetica Neue"',
      'Arial',
      'sans-serif',
    ].join(','),
  },
  shape: {
    borderRadius: 8,
  },
};
