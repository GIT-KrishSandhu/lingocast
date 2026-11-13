import axios, { AxiosError, InternalAxiosRequestConfig } from 'axios';
import { setupMockAdapter } from './mock/mockAdapter';

// In-memory token storage to avoid insecure localStorage persistence of access tokens
let currentAccessToken: string | null = null;
let currentActiveOrgId: string | null = null;
let onSessionExpiredCallback: (() => void) | null = null;

export const setAccessToken = (token: string | null) => {
  currentAccessToken = token;
};

export const getAccessToken = () => currentAccessToken;

export const setActiveOrgHeader = (orgId: string | null) => {
  currentActiveOrgId = orgId;
};

export const setSessionExpiredCallback = (cb: () => void) => {
  onSessionExpiredCallback = cb;
};

export const apiClient = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || '/api/v1',
  headers: {
    'Content-Type': 'application/json',
  },
  timeout: 10000,
});

// Configure isolated mock adapter in development if enabled or no backend base URL set
const shouldUseMock =
  import.meta.env.VITE_USE_MOCK_API === 'true' ||
  (import.meta.env.DEV && !import.meta.env.VITE_API_BASE_URL);

if (shouldUseMock) {
  setupMockAdapter(apiClient);
}

// Request Interceptor: Attach JWT & Active Organization ID
apiClient.interceptors.request.use((config: InternalAxiosRequestConfig) => {
  if (currentAccessToken && !config.headers.Authorization) {
    config.headers.Authorization = `Bearer ${currentAccessToken}`;
  }

  if (currentActiveOrgId && !config.headers['X-Organization-ID']) {
    config.headers['X-Organization-ID'] = currentActiveOrgId;
  }

  return config;
});

// Response Interceptor: Handle Token Refresh and Session Expiry
let isRefreshing = false;
let failedQueue: Array<{
  resolve: (value?: unknown) => void;
  reject: (reason?: unknown) => void;
}> = [];

const processQueue = (error: unknown, token: string | null = null) => {
  failedQueue.forEach((prom) => {
    if (error) {
      prom.reject(error);
    } else {
      prom.resolve(token);
    }
  });
  failedQueue = [];
};

apiClient.interceptors.response.use(
  (response) => response,
  async (error: AxiosError) => {
    const originalRequest = error.config as InternalAxiosRequestConfig & { _retry?: boolean };

    // Avoid infinite refresh loops on auth endpoints themselves
    if (
      error.response?.status === 401 &&
      originalRequest &&
      !originalRequest._retry &&
      !originalRequest.url?.includes('/auth/token/') &&
      !originalRequest.url?.includes('/auth/token/refresh/')
    ) {
      if (isRefreshing) {
        return new Promise((resolve, reject) => {
          failedQueue.push({ resolve, reject });
        })
          .then((token) => {
            if (originalRequest.headers) {
              originalRequest.headers.Authorization = `Bearer ${token}`;
            }
            return apiClient(originalRequest);
          })
          .catch((err) => Promise.reject(err));
      }

      originalRequest._retry = true;
      isRefreshing = true;

      const storedRefreshToken = sessionStorage.getItem('refresh_token');
      if (!storedRefreshToken) {
        isRefreshing = false;
        if (onSessionExpiredCallback) onSessionExpiredCallback();
        return Promise.reject(error);
      }

      try {
        const refreshResponse = await axios.post<{ access: string }>(
          `${apiClient.defaults.baseURL}/auth/token/refresh/`,
          { refresh: storedRefreshToken }
        );

        const newAccessToken = refreshResponse.data.access;
        setAccessToken(newAccessToken);
        processQueue(null, newAccessToken);

        if (originalRequest.headers) {
          originalRequest.headers.Authorization = `Bearer ${newAccessToken}`;
        }
        return apiClient(originalRequest);
      } catch (refreshErr) {
        processQueue(refreshErr, null);
        setAccessToken(null);
        sessionStorage.removeItem('refresh_token');
        if (onSessionExpiredCallback) onSessionExpiredCallback();
        return Promise.reject(refreshErr);
      } finally {
        isRefreshing = false;
      }
    }

    return Promise.reject(error);
  }
);
