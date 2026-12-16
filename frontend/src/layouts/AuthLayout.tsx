import React from 'react';
import { Box, Chip, Container, Paper, Stack, Typography } from '@mui/material';
import { keyframes } from '@mui/system';
import { Link as RouterLink, Outlet } from 'react-router-dom';
import { BarChart3, Languages, Radio, Send, ShieldCheck } from 'lucide-react';
import { LanguageSelector } from '@/components/LanguageSelector';
import { useI18n } from '@/i18n';
import { SUPPORTED_LANGUAGES } from '@/i18n/languages';
import { tokens } from '@/theme/tokens';

const floatSlow = keyframes`
  0%, 100% {
    transform: translate3d(0, 0px, 0);
  }
  50% {
    transform: translate3d(0, -10px, 0);
  }
`;

const floatReverse = keyframes`
  0%, 100% {
    transform: translate3d(0, 0px, 0);
  }
  50% {
    transform: translate3d(0, 10px, 0);
  }
`;

const glowDrift = keyframes`
  0%, 100% {
    transform: translate3d(0, 0, 0) scale(1);
  }
  50% {
    transform: translate3d(16px, -12px, 0) scale(1.05);
  }
`;

const pulseRing = keyframes`
  0% {
    transform: scale(0.92);
    opacity: 0.55;
  }
  70% {
    transform: scale(1.38);
    opacity: 0;
  }
  100% {
    transform: scale(1.38);
    opacity: 0;
  }
`;

const cardEnter = keyframes`
  from {
    opacity: 0;
    transform: translate3d(0, 12px, 0);
  }
  to {
    opacity: 1;
    transform: translate3d(0, 0, 0);
  }
`;

const FLOATING_SCRIPT_PILLS = [
  { label: 'हिन्दी', top: '11%', insetInlineStart: '47%', duration: '12s', delay: '0s', reverse: false },
  { label: 'اردو', bottom: '10%', insetInlineStart: '46%', duration: '14s', delay: '1.2s', reverse: true },
  { label: 'தமிழ்', top: '44%', insetInlineEnd: '1.5%', duration: '13s', delay: '0.8s', reverse: false },
  { label: 'मराठी', bottom: '14%', insetInlineEnd: '2%', duration: '11.5s', delay: '1.6s', reverse: true },
];

export const AuthLayout: React.FC = () => {
  const { t, languageMeta } = useI18n();

  return (
    <Box
      dir={languageMeta.dir}
      sx={{
        minHeight: '100vh',
        display: 'flex',
        flexDirection: 'column',
        justifyContent: 'space-between',
        backgroundColor: 'background.default',
        position: 'relative',
        overflow: 'hidden',
      }}
    >
      {/* Ambient Brand Background Layer */}
      <Box
        aria-hidden="true"
        sx={{
          position: 'absolute',
          inset: 0,
          pointerEvents: 'none',
          zIndex: 0,
          overflow: 'hidden',
        }}
      >
        {/* Subtle warm dot-grid texture */}
        <Box
          sx={{
            position: 'absolute',
            inset: 0,
            backgroundImage: `radial-gradient(${tokens.palette.primary.main}14 1px, transparent 1px)`,
            backgroundSize: '26px 26px',
            maskImage: 'radial-gradient(ellipse 85% 80% at 50% 45%, #000 45%, transparent 100%)',
          }}
        />

        {/* Top-start warm saffron glow */}
        <Box
          sx={{
            position: 'absolute',
            top: '-14%',
            insetInlineStart: '-8%',
            width: { xs: 340, md: 560 },
            height: { xs: 340, md: 560 },
            borderRadius: '50%',
            background: `radial-gradient(circle, ${tokens.palette.secondary.main}44 0%, ${tokens.palette.secondary.main}14 48%, transparent 72%)`,
            animation: `${glowDrift} 18s ease-in-out infinite`,
            '@media (prefers-reduced-motion: reduce)': {
              animation: 'none',
            },
          }}
        />

        {/* Bottom-end civic blue glow */}
        <Box
          sx={{
            position: 'absolute',
            bottom: '-18%',
            insetInlineEnd: '-8%',
            width: { xs: 360, md: 600 },
            height: { xs: 360, md: 600 },
            borderRadius: '50%',
            background: `radial-gradient(circle, ${tokens.palette.accent.main}36 0%, ${tokens.palette.accent.main}12 50%, transparent 74%)`,
            animation: `${glowDrift} 22s ease-in-out infinite reverse`,
            '@media (prefers-reduced-motion: reduce)': {
              animation: 'none',
            },
          }}
        />

        {/* Subtle geometric broadcast arcs */}
        <Box
          component="svg"
          viewBox="0 0 1200 800"
          preserveAspectRatio="xMidYMid slice"
          sx={{
            position: 'absolute',
            inset: 0,
            width: '100%',
            height: '100%',
            opacity: 0.45,
          }}
        >
          <circle
            cx="230"
            cy="420"
            r="240"
            fill="none"
            stroke={tokens.palette.secondary.main}
            strokeWidth="1.25"
            strokeDasharray="6 8"
            opacity="0.55"
          />
          <circle
            cx="230"
            cy="420"
            r="360"
            fill="none"
            stroke={tokens.palette.accent.main}
            strokeWidth="1"
            opacity="0.35"
          />
          <circle
            cx="1020"
            cy="190"
            r="220"
            fill="none"
            stroke={tokens.palette.accent.main}
            strokeWidth="1.25"
            strokeDasharray="4 10"
            opacity="0.35"
          />
        </Box>

        {/* Subtle floating native script pills in clear open background zones */}
        {FLOATING_SCRIPT_PILLS.map((pill) => (
          <Box
            key={pill.label}
            sx={{
              display: { xs: 'none', xl: 'inline-flex' },
              position: 'absolute',
              top: pill.top,
              bottom: pill.bottom,
              insetInlineStart: pill.insetInlineStart,
              insetInlineEnd: pill.insetInlineEnd,
              px: 1.5,
              py: 0.45,
              borderRadius: 999,
              backgroundColor: 'rgba(255, 250, 242, 0.55)',
              border: '1px solid rgba(42, 26, 14, 0.08)',
              color: 'rgba(104, 89, 78, 0.55)',
              fontSize: '0.76rem',
              fontWeight: 500,
              letterSpacing: '0.01em',
              backdropFilter: 'blur(3px)',
              animation: `${pill.reverse ? floatReverse : floatSlow} ${pill.duration} ease-in-out ${pill.delay} infinite`,
              '@media (prefers-reduced-motion: reduce)': {
                animation: 'none',
              },
            }}
          >
            {pill.label}
          </Box>
        ))}
      </Box>

      {/* Top Navigation Bar */}
      <Box
        component="header"
        sx={{
          position: 'relative',
          zIndex: 2,
          width: '100%',
          px: { xs: 2, sm: 4 },
          py: 2,
        }}
      >
        <Container
          maxWidth="lg"
          sx={{
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
            px: { xs: 0, sm: 1 },
          }}
        >
          <Box
            component={RouterLink}
            to="/"
            aria-label={t('app.name')}
            sx={{
              display: 'inline-flex',
              alignItems: 'center',
              textDecoration: 'none',
              borderRadius: 1.5,
              p: 0.5,
              transition: 'opacity 0.2s ease',
              '&:hover': { opacity: 0.85 },
            }}
          >
            <Box
              component="img"
              src="/lingocast-logo.png"
              alt={t('app.name')}
              sx={{
                height: { xs: 36, sm: 42 },
                width: 'auto',
                maxWidth: 190,
                display: 'block',
              }}
            />
          </Box>

          <LanguageSelector />
        </Container>
      </Box>

      {/* Main Split Content */}
      <Container
        maxWidth="lg"
        sx={{
          position: 'relative',
          zIndex: 1,
          flex: 1,
          display: 'flex',
          alignItems: 'center',
          py: { xs: 1.5, md: 2 },
        }}
      >
        <Box
          sx={{
            width: '100%',
            display: 'grid',
            gridTemplateColumns: { xs: '1fr', md: '1.05fr 0.95fr' },
            gap: { xs: 3, md: 5 },
            alignItems: 'center',
          }}
        >
          {/* Left Editorial & Visual Showcase Column (Desktop) */}
          <Box
            sx={{
              display: { xs: 'none', md: 'flex' },
              flexDirection: 'column',
              gap: 2.5,
              pe: 2,
            }}
          >
            <Box>
              <Box
                sx={{
                  width: 40,
                  height: 3,
                  borderRadius: 2,
                  backgroundColor: tokens.palette.secondary.dark,
                  mb: 1.5,
                }}
              />
              <Typography
                variant="h4"
                component="h1"
                sx={{
                  fontWeight: 700,
                  lineHeight: 1.2,
                  color: 'text.primary',
                  mb: 1.25,
                }}
              >
                {t('landing.heroTagline')}
              </Typography>
              <Typography variant="body1" color="text.secondary" sx={{ lineHeight: 1.6 }}>
                {t('app.platformSubtitle')}
              </Typography>
            </Box>

            {/* Civic Broadcast & 13-Language Showcase Card */}
            <Paper
              elevation={0}
              sx={{
                p: 2.25,
                borderRadius: 3,
                backgroundColor: 'rgba(255, 255, 255, 0.82)',
                backdropFilter: 'blur(8px)',
                border: `1px solid ${tokens.palette.divider}`,
                boxShadow: '0 10px 30px -10px rgba(42, 26, 14, 0.08)',
              }}
            >
              <Stack direction="row" spacing={2} alignItems="center" sx={{ mb: 2.25 }}>
                <Box
                  sx={{
                    position: 'relative',
                    width: 44,
                    height: 44,
                    borderRadius: '50%',
                    backgroundColor: tokens.palette.secondary.main,
                    color: tokens.palette.primary.main,
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    flexShrink: 0,
                  }}
                >
                  <Box
                    sx={{
                      position: 'absolute',
                      inset: 0,
                      borderRadius: '50%',
                      border: `2px solid ${tokens.palette.secondary.dark}`,
                      animation: `${pulseRing} 2.8s cubic-bezier(0.24, 0, 0.38, 1) infinite`,
                      '@media (prefers-reduced-motion: reduce)': {
                        animation: 'none',
                        display: 'none',
                      },
                    }}
                  />
                  <Radio size={20} />
                </Box>
                <Box>
                  <Typography variant="subtitle2" fontWeight={700} color="text.primary">
                    {t('landing.languagesTitle')}
                  </Typography>
                  <Typography variant="caption" color="text.secondary">
                    {t('landing.languagesSubtitle')}
                  </Typography>
                </Box>
              </Stack>

              <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 0.75, mb: 2.5 }}>
                {SUPPORTED_LANGUAGES.map((lang, idx) => (
                  <Chip
                    key={lang.code}
                    label={lang.native}
                    size="small"
                    variant="outlined"
                    sx={{
                      height: 24,
                      fontSize: '0.73rem',
                      fontWeight: 600,
                      borderColor:
                        idx % 3 === 0
                          ? `${tokens.palette.secondary.dark}88`
                          : idx % 3 === 1
                            ? `${tokens.palette.accent.main}88`
                            : tokens.palette.divider,
                      backgroundColor:
                        idx % 3 === 0
                          ? `${tokens.palette.secondary.main}22`
                          : idx % 3 === 1
                            ? `${tokens.palette.accent.main}18`
                            : tokens.palette.background.subtle,
                      color: 'text.primary',
                    }}
                  />
                ))}
              </Box>

              <Stack spacing={1.25}>
                {[
                  { icon: Languages, text: t('landing.cap3Title'), bg: `${tokens.palette.secondary.main}2E` },
                  { icon: Send, text: t('landing.cap5Title'), bg: `${tokens.palette.accent.main}26` },
                  { icon: BarChart3, text: t('landing.cap6Title'), bg: tokens.palette.background.subtle },
                ].map(({ icon: Icon, text, bg }) => (
                  <Stack key={text} direction="row" spacing={1.5} alignItems="center">
                    <Box
                      sx={{
                        width: 28,
                        height: 28,
                        borderRadius: 1.5,
                        backgroundColor: bg,
                        color: 'text.primary',
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: 'center',
                        flexShrink: 0,
                      }}
                    >
                      <Icon size={15} />
                    </Box>
                    <Typography variant="body2" fontWeight={500} color="text.primary">
                      {text}
                    </Typography>
                  </Stack>
                ))}
              </Stack>
            </Paper>
          </Box>

          {/* Right Auth Form Card */}
          <Box sx={{ width: '100%', maxWidth: 480, mx: 'auto' }}>
            <Box sx={{ display: { xs: 'block', md: 'none' }, textAlign: 'center', mb: 2.5 }}>
              <Typography variant="body2" color="text.secondary" sx={{ px: 1 }}>
                {t('app.platformSubtitle')}
              </Typography>
            </Box>

            <Paper
              elevation={0}
              sx={{
                borderRadius: 3,
                backgroundColor: 'background.paper',
                border: `1px solid ${tokens.palette.divider}`,
                boxShadow:
                  '0 18px 42px -12px rgba(42, 26, 14, 0.10), 0 4px 12px -2px rgba(42, 26, 14, 0.04)',
                overflow: 'hidden',
                animation: `${cardEnter} 0.38s cubic-bezier(0.22, 1, 0.36, 1)`,
                '@media (prefers-reduced-motion: reduce)': {
                  animation: 'none',
                },
              }}
            >
              {/* Brand Top Accent Rule */}
              <Box
                aria-hidden="true"
                sx={{
                  height: 4,
                  width: '100%',
                  background: `linear-gradient(90deg, ${tokens.palette.secondary.main} 0%, ${tokens.palette.secondary.main} 58%, ${tokens.palette.accent.main} 58%, ${tokens.palette.accent.main} 100%)`,
                }}
              />
              <Box sx={{ p: { xs: 2.5, sm: 3.25 } }}>
                <Outlet />
              </Box>
            </Paper>
          </Box>
        </Box>
      </Container>

      {/* Footer */}
      <Box
        component="footer"
        sx={{
          position: 'relative',
          zIndex: 1,
          py: 2,
          px: 2,
          textAlign: 'center',
        }}
      >
        <Stack
          direction="row"
          spacing={0.75}
          alignItems="center"
          justifyContent="center"
          sx={{ color: 'text.secondary' }}
        >
          <ShieldCheck size={14} />
          <Typography variant="caption" color="text.secondary">
            {t('landing.footerTitle')}
          </Typography>
        </Stack>
      </Box>
    </Box>
  );
};
