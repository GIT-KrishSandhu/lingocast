import React, { createContext, useContext, useState, useEffect, useCallback, useMemo } from 'react';
import { SUPPORTED_LANGUAGES, SupportedLanguage, normalizeLanguageCode, getLanguageMeta } from './languages';
import { enDictionary, TranslationKey, TranslationDictionary } from './dictionaries/en';
import { urDictionary } from './dictionaries/ur';
import { hiDictionary } from './dictionaries/hi';
import { bnDictionary } from './dictionaries/bn';
import { asDictionary } from './dictionaries/as';
import { mrDictionary } from './dictionaries/mr';
import { teDictionary } from './dictionaries/te';
import { taDictionary } from './dictionaries/ta';
import { knDictionary } from './dictionaries/kn';
import { mlDictionary } from './dictionaries/ml';
import { guDictionary } from './dictionaries/gu';
import { paDictionary } from './dictionaries/pa';
import { orDictionary } from './dictionaries/or';
import { useAppDispatch, useAppSelector } from '@/app/hooks';
import { authApi } from '@/api/auth';
import { updateUser } from '@/features/auth/authSlice';

const LOCAL_DICTIONARIES: Record<string, TranslationDictionary> = {
  en: enDictionary,
  ur: urDictionary,
  hi: hiDictionary,
  bn: bnDictionary,
  as: asDictionary,
  mr: mrDictionary,
  te: teDictionary,
  ta: taDictionary,
  kn: knDictionary,
  ml: mlDictionary,
  gu: guDictionary,
  pa: paDictionary,
  or: orDictionary,
};

export function hasCompleteDictionary(langCode: string): boolean {
  return langCode in LOCAL_DICTIONARIES;
}

export function getMissingTranslationKeys(langCode: string): string[] {
  const dict = LOCAL_DICTIONARIES[langCode];
  if (!dict) return Object.keys(enDictionary);
  return (Object.keys(enDictionary) as TranslationKey[]).filter((k) => !dict[k]);
}

interface I18nContextValue {
  language: string;
  languageMeta: SupportedLanguage;
  direction: 'ltr' | 'rtl';
  isRtl: boolean;
  isDictionaryAvailable: boolean;
  isSavingLanguage: boolean;
  languageError: string | null;
  clearLanguageError: () => void;
  t: (key: TranslationKey, fallbackOverride?: string) => string;
  changeLanguage: (langCode: string) => Promise<boolean>;
}

const I18nContext = createContext<I18nContextValue | undefined>(undefined);

const GUEST_LANG_STORAGE_KEY = 'lingocast_guest_lang';

export const I18nProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const dispatch = useAppDispatch();
  const { isAuthenticated, user } = useAppSelector((state) => state.auth);

  const [language, setLanguage] = useState<string>(() => {
    const guestLang = sessionStorage.getItem(GUEST_LANG_STORAGE_KEY);
    return guestLang ? normalizeLanguageCode(guestLang) : 'en';
  });
  const [isSavingLanguage, setIsSavingLanguage] = useState(false);
  const [languageError, setLanguageError] = useState<string | null>(null);

  // Sync active language from authenticated user's persisted profile;
  // clear/isolate between users so one account's language never leaks into another.
  useEffect(() => {
    if (isAuthenticated && user) {
      const userLang = normalizeLanguageCode(user.preferred_language || 'en');
      setLanguage(userLang);
    } else if (!isAuthenticated) {
      const guestLang = sessionStorage.getItem(GUEST_LANG_STORAGE_KEY);
      setLanguage(guestLang ? normalizeLanguageCode(guestLang) : 'en');
    }
  }, [isAuthenticated, user?.id, user?.preferred_language]);

  const languageMeta = useMemo(() => getLanguageMeta(language), [language]);
  const direction = languageMeta.dir;
  const isRtl = direction === 'rtl';
  const isDictionaryAvailable = hasCompleteDictionary(language);

  // Apply RTL/LTR and lang attribute to root document element
  useEffect(() => {
    document.documentElement.dir = direction;
    document.documentElement.lang = languageMeta.code;
  }, [direction, languageMeta.code]);

  const t = useCallback(
    (key: TranslationKey, fallbackOverride?: string): string => {
      const dict = LOCAL_DICTIONARIES[language];
      if (dict && dict[key]) {
        return dict[key];
      }
      if (import.meta.env.DEV && language !== 'en' && dict && !dict[key]) {
        // Make missing translation keys detectable during development
        // eslint-disable-next-line no-console
        console.warn(`[i18n] Missing translation key "${key}" for language "${language}".`);
      }
      return fallbackOverride || enDictionary[key] || key;
    },
    [language]
  );

  const changeLanguage = useCallback(
    async (rawCode: string): Promise<boolean> => {
      const nextCode = normalizeLanguageCode(rawCode);
      const prevCode = language;
      setLanguageError(null);
      setLanguage(nextCode);

      if (!isAuthenticated) {
        sessionStorage.setItem(GUEST_LANG_STORAGE_KEY, nextCode);
        return true;
      }

      setIsSavingLanguage(true);
      try {
        const res = await authApi.updateProfile({ preferred_language: nextCode });
        dispatch(updateUser(res.user));
        return true;
      } catch (err: unknown) {
        // Revert visual language if backend persistence failed rather than falsely claiming it saved
        setLanguage(prevCode);
        const msg =
          (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail ||
          LOCAL_DICTIONARIES[prevCode]?.['common.langSaveError'] ||
          enDictionary['common.langSaveError'];
        setLanguageError(msg);
        return false;
      } finally {
        setIsSavingLanguage(false);
      }
    },
    [language, isAuthenticated, dispatch]
  );

  const clearLanguageError = useCallback(() => setLanguageError(null), []);

  const value: I18nContextValue = {
    language,
    languageMeta,
    direction,
    isRtl,
    isDictionaryAvailable,
    isSavingLanguage,
    languageError,
    clearLanguageError,
    t,
    changeLanguage,
  };

  return <I18nContext.Provider value={value}>{children}</I18nContext.Provider>;
};

export function useI18n(): I18nContextValue {
  const ctx = useContext(I18nContext);
  if (!ctx) {
    // Graceful fallback for isolated unit tests rendering subcomponents without I18nProvider
    return {
      language: 'en',
      languageMeta: SUPPORTED_LANGUAGES[0],
      direction: 'ltr',
      isRtl: false,
      isDictionaryAvailable: true,
      isSavingLanguage: false,
      languageError: null,
      clearLanguageError: () => {},
      t: (key: TranslationKey, fallbackOverride?: string) => fallbackOverride || enDictionary[key] || key,
      changeLanguage: async () => true,
    };
  }
  return ctx;
}

