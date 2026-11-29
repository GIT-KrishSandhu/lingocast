export type TextDirection = 'ltr' | 'rtl';

export interface SupportedLanguage {
  code: string;
  name: string;
  native: string;
  dir: TextDirection;
}

export const SUPPORTED_LANGUAGES: SupportedLanguage[] = [
  { code: 'en', name: 'English', native: 'English', dir: 'ltr' },
  { code: 'hi', name: 'Hindi', native: 'हिन्दी', dir: 'ltr' },
  { code: 'ur', name: 'Urdu', native: 'اردو', dir: 'rtl' },
  { code: 'bn', name: 'Bengali', native: 'বাংলা', dir: 'ltr' },
  { code: 'mr', name: 'Marathi', native: 'मराठी', dir: 'ltr' },
  { code: 'te', name: 'Telugu', native: 'తెలుగు', dir: 'ltr' },
  { code: 'ta', name: 'Tamil', native: 'தமிழ்', dir: 'ltr' },
  { code: 'kn', name: 'Kannada', native: 'ಕನ್ನಡ', dir: 'ltr' },
  { code: 'ml', name: 'Malayalam', native: 'മലയാളം', dir: 'ltr' },
  { code: 'gu', name: 'Gujarati', native: 'ગુજરાતી', dir: 'ltr' },
  { code: 'pa', name: 'Punjabi', native: 'ਪੰਜਾਬੀ', dir: 'ltr' },
  { code: 'or', name: 'Odia', native: 'ଓଡ଼ିଆ', dir: 'ltr' },
  { code: 'as', name: 'Assamese', native: 'অসমীয়া', dir: 'ltr' },
];

const BY_CODE = new Map(SUPPORTED_LANGUAGES.map((l) => [l.code.toLowerCase(), l]));
const BY_NAME = new Map(SUPPORTED_LANGUAGES.map((l) => [l.name.toLowerCase(), l]));
const BY_NATIVE = new Map(SUPPORTED_LANGUAGES.map((l) => [l.native, l]));

export function normalizeLanguageCode(input?: string | null): string {
  if (!input) return 'en';
  const trimmed = input.trim();
  const lower = trimmed.toLowerCase();
  if (BY_CODE.has(lower)) return BY_CODE.get(lower)!.code;
  if (BY_NAME.has(lower)) return BY_NAME.get(lower)!.code;
  if (BY_NATIVE.has(trimmed)) return BY_NATIVE.get(trimmed)!.code;
  if (lower === 'oriya') return 'or';
  return 'en';
}

export function getLanguageMeta(input?: string | null): SupportedLanguage {
  const code = normalizeLanguageCode(input);
  return BY_CODE.get(code) || SUPPORTED_LANGUAGES[0];
}

