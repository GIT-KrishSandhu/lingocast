import React, { useState } from 'react';
import {
  AppBar,
  Box,
  Button,
  Card,
  CardContent,
  Chip,
  Container,
  Divider,
  Grid,
  LinearProgress,
  Stack,
  ToggleButton,
  ToggleButtonGroup,
  Toolbar,
  Typography,
} from '@mui/material';
import {
  ArrowRight,
  BarChart3,
  CheckCircle2,
  Globe,
  Languages,
  LogIn,
  Mail,
  Megaphone,
  MessageSquareHeart,
  Send,
  Sparkles,
  UserPlus,
  Users,
} from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import { useAppSelector } from '@/app/hooks';
import { useI18n } from '@/i18n';
import { SUPPORTED_LANGUAGES } from '@/i18n/languages';
import { LanguageSelector } from '@/components/LanguageSelector';
import { tokens } from '@/theme/tokens';

type PreviewLang = 'en' | 'hi' | 'ur';

const ILLUSTRATIVE_PREVIEW_VARIANTS: Record<
  PreviewLang,
  { label: string; dir: 'ltr' | 'rtl'; subject: string; body: string }
> = {
  en: {
    label: 'English',
    dir: 'ltr',
    subject: 'Boil drinking water during heavy monsoon alerts',
    body: 'Residents in river-basin blocks are advised to boil water before drinking and contact local health centers for free chlorine tablets.',
  },
  hi: {
    label: 'हिन्दी',
    dir: 'ltr',
    subject: 'भारी मानसून चेतावनी के दौरान पीने का पानी उबालें',
    body: 'नदी तटीय क्षेत्रों के निवासियों को सलाह दी जाती है कि पीने से पहले पानी उबालें और निःशुल्क क्लोरीन टैबलेट के लिए स्वास्थ्य केंद्र से संपर्क करें।',
  },
  ur: {
    label: 'اردو',
    dir: 'rtl',
    subject: 'شدید مون سون الرٹ کے دوران پینے کا پانی ابالیں',
    body: 'نشیبی علاقوں کے رہائشیوں کو مشورہ دیا جاتا ہے کہ پینے سے پہلے پانی ابالیں اور مفت کلورین گولیوں کے لیے مقامی صحت مرکز سے رابطہ کریں۔',
  },
};

const ILLUSTRATIVE_CHANNELS = [
  { name: 'Email', pct: 92 },
  { name: 'SMS', pct: 88 },
  { name: 'WhatsApp', pct: 85 },
  { name: 'Push', pct: 79 },
  { name: 'Web Broadcast', pct: 95 },
];

export const LandingPage: React.FC = () => {
  const navigate = useNavigate();
  const { isAuthenticated, actorType, isInitialized, isLoading } = useAppSelector((state) => state.auth);
  const { t, languageMeta } = useI18n();
  const [previewLang, setPreviewLang] = useState<PreviewLang>('en');

  const isSessionPending = !isInitialized && isLoading;
  const activePreview = ILLUSTRATIVE_PREVIEW_VARIANTS[previewLang];

  const renderPrimaryCta = (fullWidthMobile = false) => {
    if (isSessionPending) {
      return (
        <Button variant="contained" color="primary" disabled size="large" sx={{ width: fullWidthMobile ? { xs: '100%', sm: 'auto' } : 'auto' }}>
          {t('common.loading')}
        </Button>
      );
    }
    if (isAuthenticated && actorType === 'staff') {
      return (
        <Button
          variant="contained"
          color="primary"
          size="large"
          endIcon={<ArrowRight size={18} />}
          onClick={() => navigate('/app/dashboard')}
          sx={{ width: fullWidthMobile ? { xs: '100%', sm: 'auto' } : 'auto' }}
        >
          {t('landing.goToDashboard')}
        </Button>
      );
    }
    if (isAuthenticated && actorType === 'recipient') {
      return (
        <Button
          variant="contained"
          color="primary"
          size="large"
          endIcon={<ArrowRight size={18} />}
          onClick={() => navigate('/portal')}
          sx={{ width: fullWidthMobile ? { xs: '100%', sm: 'auto' } : 'auto' }}
        >
          {t('landing.openPortal')}
        </Button>
      );
    }
    return (
      <Button
        variant="contained"
        color="primary"
        size="large"
        startIcon={<UserPlus size={18} />}
        onClick={() => navigate('/register')}
        sx={{ width: fullWidthMobile ? { xs: '100%', sm: 'auto' } : 'auto' }}
      >
        {t('landing.heroPrimaryRegister')}
      </Button>
    );
  };

  return (
    <Box
      dir={languageMeta.dir}
      sx={{
        minHeight: '100vh',
        backgroundColor: 'background.default',
        display: 'flex',
        flexDirection: 'column',
        overflowX: 'hidden',
      }}
    >
      {/* Section A — Top Navigation */}
      <AppBar
        position="sticky"
        sx={{
          borderTop: '2px solid',
          borderTopColor: 'secondary.main',
          backgroundColor: 'background.paper',
        }}
      >
        <Container maxWidth="lg">
          <Toolbar disableGutters sx={{ justifyContent: 'space-between', gap: 1.5, minHeight: 68 }}>
            <Box
              component="img"
              src="/lingocast-logo.png"
              alt="LingoCast"
              sx={{ height: { xs: 26, sm: 34 }, width: 'auto', maxWidth: { xs: 125, sm: 165 }, flexShrink: 0 }}
            />

            <Stack direction="row" spacing={{ xs: 0.75, sm: 1.5 }} alignItems="center">
              <LanguageSelector />
              {!isSessionPending && !isAuthenticated && (
                <>
                  <Button
                    variant="outlined"
                    size="small"
                    color="primary"
                    startIcon={<LogIn size={15} />}
                    onClick={() => navigate('/login')}
                    sx={{ whiteSpace: 'nowrap' }}
                  >
                    {t('common.signIn')}
                  </Button>
                  <Button
                    variant="contained"
                    size="small"
                    color="primary"
                    onClick={() => navigate('/register')}
                    sx={{ display: { xs: 'none', sm: 'inline-flex' }, whiteSpace: 'nowrap' }}
                  >
                    {t('landing.navRegister')}
                  </Button>
                </>
              )}
              {!isSessionPending && isAuthenticated && (
                <Button
                  variant="contained"
                  size="small"
                  color="primary"
                  onClick={() => navigate(actorType === 'staff' ? '/app/dashboard' : '/portal')}
                  sx={{ whiteSpace: 'nowrap' }}
                >
                  {actorType === 'staff' ? t('landing.goToDashboard') : t('landing.openPortal')}
                </Button>
              )}
            </Stack>
          </Toolbar>
        </Container>
      </AppBar>

      {/* Main Content */}
      <Box component="main" sx={{ flex: 1 }}>
        {/* Section B & C — Split Editorial Hero + Illustrative Product Preview */}
        <Container maxWidth="lg" sx={{ py: { xs: 5, md: 8 } }}>
          <Grid container spacing={{ xs: 4, md: 6 }} alignItems="center">
            <Grid item xs={12} md={6}>
              <Chip
                icon={<Globe size={14} />}
                label={t('landing.languagesTitle')}
                size="small"
                sx={{
                  mb: 2,
                  backgroundColor: tokens.palette.background.subtle,
                  border: '1px solid',
                  borderColor: 'divider',
                  fontWeight: 600,
                }}
              />
              <Typography
                variant="h3"
                component="h1"
                fontWeight={700}
                sx={{
                  fontSize: { xs: '1.85rem', sm: '2.35rem', md: '2.65rem' },
                  lineHeight: 1.2,
                  color: 'text.primary',
                  mb: 2,
                  overflowWrap: 'break-word',
                }}
              >
                {t('landing.heroTagline')}
              </Typography>
              <Typography
                variant="body1"
                color="text.secondary"
                sx={{ fontSize: { xs: '0.975rem', md: '1.05rem' }, lineHeight: 1.65, mb: 3.5 }}
              >
                {t('landing.heroSubtitle')}
              </Typography>

              <Stack direction={{ xs: 'column', sm: 'row' }} spacing={1.5} alignItems={{ xs: 'stretch', sm: 'center' }}>
                {renderPrimaryCta(true)}
                {!isSessionPending && !isAuthenticated && (
                  <Button
                    variant="outlined"
                    color="primary"
                    size="large"
                    startIcon={<LogIn size={18} />}
                    onClick={() => navigate('/login')}
                    sx={{ width: { xs: '100%', sm: 'auto' } }}
                  >
                    {t('landing.heroSecondarySignIn')}
                  </Button>
                )}
              </Stack>
            </Grid>

            {/* Section C — Illustrative Product Preview (Static synthetic sample only) */}
            <Grid item xs={12} md={6}>
              <Card
                variant="outlined"
                sx={{
                  borderRadius: 2,
                  borderColor: 'divider',
                  backgroundColor: 'background.paper',
                }}
              >
                <CardContent sx={{ p: { xs: 2.5, sm: 3 } }}>
                  <Stack
                    direction={{ xs: 'column', sm: 'row' }}
                    justifyContent="space-between"
                    alignItems={{ xs: 'flex-start', sm: 'center' }}
                    gap={1}
                    sx={{ mb: 2 }}
                  >
                    <Chip
                      label={t('landing.previewBadge')}
                      size="small"
                      color="secondary"
                      sx={{ fontWeight: 700 }}
                    />
                    <Chip
                      label={t('landing.previewSimulated')}
                      size="small"
                      variant="outlined"
                      color="info"
                    />
                  </Stack>

                  <Typography variant="subtitle1" fontWeight={700} sx={{ mb: 1 }}>
                    {t('landing.previewCampaignTitle')}
                  </Typography>

                  <Stack direction="row" spacing={1} flexWrap="wrap" useFlexGap sx={{ mb: 2 }}>
                    <Chip label={t('landing.previewTarget')} size="small" variant="outlined" />
                    <Chip
                      icon={<CheckCircle2 size={14} />}
                      label={t('landing.previewCompliance')}
                      size="small"
                      color="success"
                      variant="outlined"
                    />
                  </Stack>

                  <ToggleButtonGroup
                    size="small"
                    exclusive
                    value={previewLang}
                    onChange={(_e, val) => val && setPreviewLang(val)}
                    aria-label="preview language selector"
                    sx={{ mb: 1.5 }}
                  >
                    <ToggleButton value="en">English</ToggleButton>
                    <ToggleButton value="hi">हिन्दी</ToggleButton>
                    <ToggleButton value="ur">اردو</ToggleButton>
                  </ToggleButtonGroup>

                  <Box
                    dir={activePreview.dir}
                    sx={{
                      p: 2,
                      mb: 2.5,
                      borderRadius: 1.5,
                      backgroundColor: tokens.palette.background.subtle,
                      border: '1px solid',
                      borderColor: 'divider',
                    }}
                  >
                    <Typography variant="subtitle2" fontWeight={700} sx={{ mb: 0.5 }}>
                      {activePreview.subject}
                    </Typography>
                    <Typography variant="body2" color="text.secondary" sx={{ lineHeight: 1.6 }}>
                      {activePreview.body}
                    </Typography>
                  </Box>

                  <Typography variant="caption" fontWeight={700} color="text.secondary" display="block" sx={{ mb: 1 }}>
                    {t('landing.previewChannelsTitle')}
                  </Typography>
                  <Stack spacing={1}>
                    {ILLUSTRATIVE_CHANNELS.map((ch) => (
                      <Box key={ch.name} sx={{ display: 'flex', alignItems: 'center', gap: 1.5 }}>
                        <Typography variant="caption" sx={{ minWidth: 96, fontWeight: 600 }}>
                          {ch.name}
                        </Typography>
                        <LinearProgress
                          variant="determinate"
                          value={ch.pct}
                          color="info"
                          sx={{ flex: 1, height: 6, borderRadius: 3 }}
                        />
                      </Box>
                    ))}
                  </Stack>

                  <Typography variant="caption" color="text.secondary" display="block" sx={{ mt: 2 }}>
                    {t('landing.previewSummary')}
                  </Typography>
                </CardContent>
              </Card>
            </Grid>
          </Grid>
        </Container>

        <Divider />

        {/* Section D — How LingoCast Works */}
        <Box sx={{ backgroundColor: 'background.paper', py: { xs: 5, md: 7 } }}>
          <Container maxWidth="lg">
            <Typography variant="h4" component="h2" fontWeight={700} sx={{ mb: 4 }}>
              {t('landing.howItWorksTitle')}
            </Typography>
            <Grid container spacing={3}>
              {[
                { num: '01', title: t('landing.step1Title'), desc: t('landing.step1Desc'), icon: <Users size={20} /> },
                { num: '02', title: t('landing.step2Title'), desc: t('landing.step2Desc'), icon: <Sparkles size={20} /> },
                { num: '03', title: t('landing.step3Title'), desc: t('landing.step3Desc'), icon: <Send size={20} /> },
                { num: '04', title: t('landing.step4Title'), desc: t('landing.step4Desc'), icon: <BarChart3 size={20} /> },
              ].map((step) => (
                <Grid item xs={12} sm={6} md={3} key={step.num}>
                  <Card sx={{ height: '100%', borderTop: '3px solid', borderTopColor: 'secondary.main' }}>
                    <CardContent>
                      <Stack direction="row" justifyContent="space-between" alignItems="center" sx={{ mb: 1.5 }}>
                        <Typography variant="overline" fontWeight={700} color="text.secondary">
                          {step.num}
                        </Typography>
                        <Box sx={{ color: 'primary.main' }}>{step.icon}</Box>
                      </Stack>
                      <Typography variant="h6" fontWeight={700} sx={{ mb: 1 }}>
                        {step.title}
                      </Typography>
                      <Typography variant="body2" color="text.secondary" sx={{ lineHeight: 1.6 }}>
                        {step.desc}
                      </Typography>
                    </CardContent>
                  </Card>
                </Grid>
              ))}
            </Grid>
          </Container>
        </Box>

        <Divider />

        {/* Section E — Key Capabilities */}
        <Container maxWidth="lg" sx={{ py: { xs: 5, md: 7 } }}>
          <Typography variant="h4" component="h2" fontWeight={700} sx={{ mb: 4 }}>
            {t('landing.capabilitiesTitle')}
          </Typography>
          <Grid container spacing={2.5}>
            {[
              { title: t('landing.cap1Title'), desc: t('landing.cap1Desc'), icon: <Users size={18} /> },
              { title: t('landing.cap2Title'), desc: t('landing.cap2Desc'), icon: <Sparkles size={18} /> },
              { title: t('landing.cap3Title'), desc: t('landing.cap3Desc'), icon: <Languages size={18} /> },
              { title: t('landing.cap4Title'), desc: t('landing.cap4Desc'), icon: <Megaphone size={18} /> },
              { title: t('landing.cap5Title'), desc: t('landing.cap5Desc'), icon: <Mail size={18} /> },
              { title: t('landing.cap6Title'), desc: t('landing.cap6Desc'), icon: <BarChart3 size={18} /> },
              { title: t('landing.cap7Title'), desc: t('landing.cap7Desc'), icon: <MessageSquareHeart size={18} /> },
            ].map((cap) => (
              <Grid item xs={12} sm={6} md={4} key={cap.title}>
                <Card sx={{ height: '100%' }}>
                  <CardContent>
                    <Stack direction="row" spacing={1.25} alignItems="center" sx={{ mb: 1 }}>
                      <Box sx={{ color: 'info.dark', display: 'flex' }}>{cap.icon}</Box>
                      <Typography variant="subtitle1" fontWeight={700}>
                        {cap.title}
                      </Typography>
                    </Stack>
                    <Typography variant="body2" color="text.secondary" sx={{ lineHeight: 1.6 }}>
                      {cap.desc}
                    </Typography>
                  </CardContent>
                </Card>
              </Grid>
            ))}
          </Grid>
        </Container>

        <Divider />

        {/* Section F — 13-Language Showcase */}
        <Box sx={{ backgroundColor: 'background.paper', py: { xs: 5, md: 6 } }}>
          <Container maxWidth="lg">
            <Typography variant="h5" component="h2" fontWeight={700} sx={{ mb: 1 }}>
              {t('landing.languagesTitle')}
            </Typography>
            <Typography variant="body2" color="text.secondary" sx={{ mb: 3 }}>
              {t('landing.languagesSubtitle')}
            </Typography>
            <Stack direction="row" spacing={1} flexWrap="wrap" useFlexGap>
              {SUPPORTED_LANGUAGES.map((lang) => (
                <Chip
                  key={lang.code}
                  dir={lang.dir}
                  label={`${lang.native} · ${lang.name}`}
                  variant="outlined"
                  sx={{
                    backgroundColor: tokens.palette.background.subtle,
                    borderColor: 'divider',
                    fontWeight: 600,
                    py: 0.5,
                  }}
                />
              ))}
            </Stack>
          </Container>
        </Box>

        <Divider />

        {/* Section G — Final CTA */}
        <Container maxWidth="md" sx={{ py: { xs: 5, md: 7 }, textAlign: 'center' }}>
          <Typography variant="h4" component="h2" fontWeight={700} sx={{ mb: 1.5 }}>
            {t('landing.ctaTitle')}
          </Typography>
          <Typography variant="body1" color="text.secondary" sx={{ mb: 3 }}>
            {t('landing.ctaSubtitle')}
          </Typography>
          <Stack direction={{ xs: 'column', sm: 'row' }} spacing={1.5} justifyContent="center">
            {renderPrimaryCta(false)}
            {!isSessionPending && !isAuthenticated && (
              <Button variant="outlined" color="primary" size="large" onClick={() => navigate('/login')}>
                {t('common.signIn')}
              </Button>
            )}
          </Stack>
        </Container>
      </Box>

      {/* Footer */}
      <Box
        component="footer"
        sx={{
          py: 3,
          px: 2,
          borderTop: '1px solid',
          borderColor: 'divider',
          backgroundColor: 'background.paper',
        }}
      >
        <Container maxWidth="lg">
          <Stack
            direction={{ xs: 'column', sm: 'row' }}
            justifyContent="space-between"
            alignItems="center"
            gap={2}
          >
            <Stack direction="row" spacing={1.5} alignItems="center">
              <Box component="img" src="/lingocast-mark.png" alt="LingoCast" sx={{ height: 24, width: 24 }} />
              <Typography variant="caption" color="text.secondary">
                {t('landing.footerTitle')}
              </Typography>
            </Stack>
            <Stack direction="row" spacing={2}>
              <Button size="small" color="primary" onClick={() => navigate('/login')}>
                {t('common.signIn')}
              </Button>
              <Button size="small" color="primary" onClick={() => navigate('/register')}>
                {t('landing.navRegister')}
              </Button>
            </Stack>
          </Stack>
        </Container>
      </Box>
    </Box>
  );
};
