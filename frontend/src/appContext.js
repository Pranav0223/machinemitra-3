import { createContext, useContext } from 'react'
import { t } from './i18n/strings'

// Shared app state: current demo user, UI language, providers, machines,
// documents, and openRecord(id) to show any incident's full record.
export const AppCtx = createContext(null)

export function useApp() {
  return useContext(AppCtx)
}

/** Translator bound to the current UI language. */
export function useT() {
  const { lang } = useApp()
  return (key, vars) => t(key, lang, vars)
}
