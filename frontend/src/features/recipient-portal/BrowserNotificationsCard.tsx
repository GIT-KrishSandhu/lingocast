import React, { useCallback, useEffect, useState } from 'react';
import {
  Alert,
  Box,
  Button,
  Chip,
  CircularProgress,
  Paper,
  Stack,
  Typography,
} from '@mui/material';
import { Bell, BellOff, Check } from 'lucide-react';
import { portalApi, PushSubscriptionItem } from '@/api/portal';
import { useI18n } from '@/i18n';

function urlBase64ToUint8Array(base64String: string): Uint8Array {
  const padding = '='.repeat((4 - (base64String.length % 4)) % 4);
  const base64 = (base64String + padding).replace(/-/g, '+').replace(/_/g, '/');
  const rawData = window.atob(base64);
  const outputArray = new Uint8Array(rawData.length);
  for (let i = 0; i < rawData.length; i += 1) {
    outputArray[i] = rawData.charCodeAt(i);
  }
  return outputArray;
}

function isWebPushSupported(): boolean {
  return (
    typeof window !== 'undefined' &&
    typeof navigator !== 'undefined' &&
    'serviceWorker' in navigator &&
    'PushManager' in window &&
    typeof Notification !== 'undefined'
  );
}

const RTL_SAFE_ICON_SX = {
  '& .MuiButton-startIcon': {
    marginInlineEnd: 1,
    marginInlineStart: -0.5,
    marginRight: 0,
    marginLeft: 0,
  },
} as const;

export const BrowserNotificationsCard: React.FC = () => {
  const { t } = useI18n();
  const supported = isWebPushSupported();

  const [isLoading, setIsLoading] = useState(true);
  const [isWorking, setIsWorking] = useState(false);
  const [vapidPublicKey, setVapidPublicKey] = useState('');
  const [pushConfigured, setPushConfigured] = useState(false);
  const [subscriptions, setSubscriptions] = useState<PushSubscriptionItem[]>([]);
  const [permission, setPermission] = useState<NotificationPermission>(
    supported ? Notification.permission : 'denied'
  );
  const [browserEndpoint, setBrowserEndpoint] = useState<string | null>(null);
  const [successMsg, setSuccessMsg] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const loadState = useCallback(async () => {
    setIsLoading(true);
    try {
      const data = await portalApi.getPushSubscriptions();
      setVapidPublicKey(data.vapid_public_key || '');
      setPushConfigured(Boolean(data.push_configured && data.vapid_public_key));
      setSubscriptions(data.results || []);

      if (supported) {
        setPermission(Notification.permission);
        const reg = await navigator.serviceWorker.getRegistration('/sw.js');
        if (reg) {
          const existing = await reg.pushManager.getSubscription();
          setBrowserEndpoint(existing ? existing.endpoint : null);
        } else {
          setBrowserEndpoint(null);
        }
      }
    } catch {
      setErrorMsg(t('portal.pushError'));
    } finally {
      setIsLoading(false);
    }
  }, [supported, t]);

  useEffect(() => {
    void loadState();
  }, [loadState]);

  const activeSubscriptions = subscriptions.filter((sub) => sub.is_active);
  const isCurrentBrowserSubscribed = Boolean(
    browserEndpoint && activeSubscriptions.some((sub) => sub.endpoint === browserEndpoint)
  );
  const hasPermissionRevoked = Boolean(
    supported && activeSubscriptions.length > 0 && permission !== 'granted'
  );

  const handleEnable = async () => {
    setSuccessMsg(null);
    setErrorMsg(null);

    if (!supported) {
      setErrorMsg(t('portal.pushUnsupported'));
      return;
    }
    if (!pushConfigured || !vapidPublicKey) {
      setErrorMsg(t('portal.pushNotConfigured'));
      return;
    }

    setIsWorking(true);
    try {
      const result = await Notification.requestPermission();
      setPermission(result);
      if (result !== 'granted') {
        setErrorMsg(t('portal.pushPermissionDenied'));
        return;
      }

      const registration = await navigator.serviceWorker.register('/sw.js');
      await navigator.serviceWorker.ready;

      let subscription = await registration.pushManager.getSubscription();
      if (!subscription) {
        const applicationServerKey = urlBase64ToUint8Array(vapidPublicKey);
        subscription = await registration.pushManager.subscribe({
          userVisibleOnly: true,
          applicationServerKey: applicationServerKey as unknown as BufferSource,
        });
      }

      const json = subscription.toJSON();
      if (!json.endpoint || !json.keys?.p256dh || !json.keys?.auth) {
        setErrorMsg(t('portal.pushError'));
        return;
      }

      await portalApi.registerPushSubscription({
        endpoint: json.endpoint,
        keys: {
          p256dh: json.keys.p256dh,
          auth: json.keys.auth,
        },
        user_agent: navigator.userAgent,
      });

      setBrowserEndpoint(json.endpoint);
      setSuccessMsg(t('portal.pushEnabledSuccess'));
      await loadState();
    } catch {
      setErrorMsg(t('portal.pushError'));
    } finally {
      setIsWorking(false);
    }
  };

  const handleDisable = async () => {
    setSuccessMsg(null);
    setErrorMsg(null);
    setIsWorking(true);
    try {
      let endpointToDisable = browserEndpoint;
      if (supported) {
        const reg = await navigator.serviceWorker.getRegistration('/sw.js');
        const sub = reg ? await reg.pushManager.getSubscription() : null;
        if (sub) {
          endpointToDisable = sub.endpoint;
          await sub.unsubscribe();
        }
      }

      if (endpointToDisable) {
        await portalApi.deactivatePushSubscriptionByEndpoint(endpointToDisable);
      } else if (activeSubscriptions.length > 0) {
        await portalApi.deactivatePushSubscription(activeSubscriptions[0].id);
      }

      setBrowserEndpoint(null);
      setSuccessMsg(t('portal.pushDisabledSuccess'));
      await loadState();
    } catch {
      setErrorMsg(t('portal.pushError'));
    } finally {
      setIsWorking(false);
    }
  };

  const isActiveForRecipient = isCurrentBrowserSubscribed || (activeSubscriptions.length > 0 && permission === 'granted');

  return (
    <Paper variant="outlined" sx={{ p: 4, maxWidth: 640, mt: 3 }}>
      <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 2, flexWrap: 'wrap', gap: 1 }}>
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 1.5 }}>
          <Bell size={22} color="#2A1A0E" />
          <Typography variant="h6" fontWeight={600}>
            {t('portal.pushTitle')}
          </Typography>
        </Box>
        <Chip
          label={isActiveForRecipient ? t('portal.pushActiveStatus') : t('portal.pushInactiveStatus')}
          size="small"
          color={isActiveForRecipient ? 'success' : 'default'}
          variant="outlined"
        />
      </Box>

      <Typography variant="body2" color="text.secondary" sx={{ mb: 2.5 }}>
        {t('portal.pushPurposeDesc')}
      </Typography>

      {successMsg && (
        <Alert severity="success" icon={<Check size={18} />} sx={{ mb: 2 }} onClose={() => setSuccessMsg(null)}>
          {successMsg}
        </Alert>
      )}

      {errorMsg && (
        <Alert severity="error" sx={{ mb: 2 }} onClose={() => setErrorMsg(null)}>
          {errorMsg}
        </Alert>
      )}

      {!supported && (
        <Alert severity="info" sx={{ mb: 2 }}>
          {t('portal.pushUnsupported')}
        </Alert>
      )}

      {supported && permission === 'denied' && !hasPermissionRevoked && (
        <Alert severity="warning" sx={{ mb: 2 }}>
          {t('portal.pushPermissionDenied')}
        </Alert>
      )}

      {hasPermissionRevoked && (
        <Alert severity="warning" sx={{ mb: 2 }}>
          {t('portal.pushPermissionRevoked')}
        </Alert>
      )}

      {supported && !isLoading && !pushConfigured && (
        <Alert severity="info" sx={{ mb: 2 }}>
          {t('portal.pushNotConfigured')}
        </Alert>
      )}

      <Stack direction="row" spacing={1.5} sx={{ mt: 2, flexWrap: 'wrap', gap: 1 }}>
        {!isActiveForRecipient && (
          <Button
            variant="contained"
            disabled={!supported || !pushConfigured || permission === 'denied' || isLoading || isWorking}
            onClick={() => void handleEnable()}
            startIcon={isWorking ? <CircularProgress size={16} color="inherit" /> : <Bell size={16} />}
            sx={RTL_SAFE_ICON_SX}
          >
            {isWorking ? t('portal.pushEnabling') : t('portal.pushEnableAction')}
          </Button>
        )}

        {(isActiveForRecipient || activeSubscriptions.length > 0) && (
          <Button
            variant="outlined"
            color="secondary"
            disabled={isLoading || isWorking}
            onClick={() => void handleDisable()}
            startIcon={isWorking ? <CircularProgress size={16} color="inherit" /> : <BellOff size={16} />}
            sx={RTL_SAFE_ICON_SX}
          >
            {isWorking ? t('portal.pushDisabling') : t('portal.pushDisableAction')}
          </Button>
        )}
      </Stack>
    </Paper>
  );
};
