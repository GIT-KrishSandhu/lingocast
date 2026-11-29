import React, { useState } from 'react';
import {
  Button,
  Menu,
  MenuItem,
  ListItemText,
  ListItemIcon,
  Typography,
  Chip,
  Snackbar,
  Alert,
  Box,
  CircularProgress,
} from '@mui/material';
import { Globe, Check, ChevronDown } from 'lucide-react';
import { SUPPORTED_LANGUAGES } from '@/i18n/languages';
import { useI18n, hasCompleteDictionary } from '@/i18n';

export const LanguageSelector: React.FC = () => {
  const {
    language,
    languageMeta,
    isSavingLanguage,
    languageError,
    clearLanguageError,
    t,
    changeLanguage,
  } = useI18n();
  const [anchorEl, setAnchorEl] = useState<null | HTMLElement>(null);
  const open = Boolean(anchorEl);

  const handleOpen = (event: React.MouseEvent<HTMLButtonElement>) => {
    setAnchorEl(event.currentTarget);
  };

  const handleClose = () => {
    setAnchorEl(null);
  };

  const handleSelect = async (code: string) => {
    handleClose();
    if (code !== language) {
      await changeLanguage(code);
    }
  };

  return (
    <>
      <Button
        id="global-language-selector-btn"
        aria-label={t('common.selectLanguage')}
        aria-controls={open ? 'global-language-menu' : undefined}
        aria-haspopup="true"
        aria-expanded={open ? 'true' : undefined}
        variant="outlined"
        size="small"
        onClick={handleOpen}
        disabled={isSavingLanguage}
        startIcon={isSavingLanguage ? <CircularProgress size={14} /> : <Globe size={16} />}
        endIcon={<ChevronDown size={14} />}
        sx={{
          borderColor: 'divider',
          color: 'text.primary',
          backgroundColor: 'background.paper',
          px: 1.5,
          minWidth: 110,
          justifyContent: 'space-between',
        }}
      >
        <Typography variant="body2" fontWeight={600} component="span">
          {languageMeta.native}
        </Typography>
      </Button>

      <Menu
        id="global-language-menu"
        anchorEl={anchorEl}
        open={open}
        onClose={handleClose}
        MenuListProps={{
          'aria-labelledby': 'global-language-selector-btn',
          dense: true,
        }}
        PaperProps={{
          sx: { maxHeight: 380, minWidth: 240 },
        }}
      >
        {SUPPORTED_LANGUAGES.map((lang) => {
          const isSelected = lang.code === language;
          const dictReady = hasCompleteDictionary(lang.code);
          return (
            <MenuItem
              key={lang.code}
              selected={isSelected}
              onClick={() => handleSelect(lang.code)}
              data-testid={`lang-option-${lang.code}`}
            >
              <ListItemIcon sx={{ minWidth: 28 }}>
                {isSelected ? <Check size={16} /> : null}
              </ListItemIcon>
              <ListItemText
                secondaryTypographyProps={{ component: 'div' }}
                primary={
                  <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 1 }}>
                    <Typography variant="body2" fontWeight={isSelected ? 700 : 500}>
                      {lang.native}
                    </Typography>
                    <Typography variant="caption" color="text.secondary">
                      {lang.name}
                    </Typography>
                  </Box>
                }
                secondary={
                  !dictReady ? (
                    <Chip
                      label="UI translation pending (English fallback)"
                      size="small"
                      sx={{ height: 18, fontSize: '0.65rem', mt: 0.25 }}
                    />
                  ) : lang.dir === 'rtl' ? (
                    <Typography variant="caption" color="primary.main" sx={{ fontSize: '0.68rem' }}>
                      RTL Supported
                    </Typography>
                  ) : null
                }
              />
            </MenuItem>
          );
        })}
      </Menu>

      <Snackbar
        open={Boolean(languageError)}
        autoHideDuration={5000}
        onClose={clearLanguageError}
        anchorOrigin={{ vertical: 'top', horizontal: 'center' }}
      >
        <Alert severity="error" onClose={clearLanguageError} variant="filled">
          {languageError}
        </Alert>
      </Snackbar>
    </>
  );
};
