import { createI18n } from 'vue-i18n'
import en from '@/i18n/locales/en.js'
import zhCN from '@/i18n/locales/zh-CN.js'
import zhTW from '@/i18n/locales/zh-TW.js'

export const localeOptions = [
  { value: 'zh-CN', label: '简体中文' },
  { value: 'zh-TW', label: '繁體中文' },
  { value: 'en', label: 'English' },
]

const messages = { 'zh-CN': zhCN, 'zh-TW': zhTW, en }
const fallbackLocale = 'en'
export const localeStorageKey = 'milelock.locale'

export function resolveLocale(savedLocale, browserLanguages) {
  if (Object.hasOwn(messages, savedLocale)) return savedLocale

  for (const tag of browserLanguages) {
    const [language, ...subtags] = tag.toLowerCase().split('-')
    if (language === 'en') return 'en'
    if (language !== 'zh') continue
    if (subtags.includes('hant')) return 'zh-TW'
    if (subtags.includes('hans')) return 'zh-CN'
    return ['tw', 'hk', 'mo'].includes(subtags[0]) ? 'zh-TW' : 'zh-CN'
  }

  return fallbackLocale
}

export function createAppI18n(locale) {
  return createI18n({ legacy: false, locale, fallbackLocale, messages })
}
