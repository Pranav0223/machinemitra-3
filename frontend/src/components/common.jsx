import { useState } from 'react'
import { AlertTriangle, BadgeCheck, BookOpen, GraduationCap, Mic, Square, Volume2, X } from 'lucide-react'
import { speak } from '../hooks/useSpeech'
import { useApp, useT } from '../appContext'

/** Pick a language from a {te,hi,en} object. */
export const tr = (field, lang) => (field == null ? '' : typeof field === 'string' ? field
  : field[lang] || field.en || Object.values(field).find((v) => typeof v === 'string') || '')

export function fmtTime(iso, lang) {
  if (!iso) return ''
  const d = new Date(iso)
  const loc = lang === 'te' ? 'te-IN' : lang === 'hi' ? 'hi-IN' : 'en-IN'
  const today = new Date().toDateString() === d.toDateString()
  return today ? d.toLocaleTimeString(loc, { hour: '2-digit', minute: '2-digit' })
    : d.toLocaleString(loc, { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' })
}

export function fmtDate(iso, lang) {
  if (!iso) return ''
  const loc = lang === 'te' ? 'te-IN' : lang === 'hi' ? 'hi-IN' : 'en-IN'
  return new Date(iso).toLocaleDateString(loc, { day: 'numeric', month: 'short', year: 'numeric' })
}

// Colour carries meaning: amber = safety gate / waiting, red = danger or escalation only.
const STATUS_STYLE = {
  REPORTED: 'bg-slate-100 text-slate-700',
  UNDER_REVIEW: 'bg-sky-100 text-sky-800',
  PENDING_VERIFICATION: 'bg-amber-100 text-amber-900',
  ESCALATED: 'bg-red-100 text-red-800',
  ACKNOWLEDGED: 'bg-indigo-100 text-indigo-800',
  IN_PROGRESS: 'bg-indigo-100 text-indigo-800',
  RESOLVED: 'bg-teal-100 text-teal-800',
  HANDED_OVER: 'bg-slate-200 text-slate-700',
  APPROVED: 'bg-teal-100 text-teal-800',
  PROPOSED: 'bg-amber-100 text-amber-900',
  REJECTED: 'bg-slate-200 text-slate-600',
}

export function StatusBadge({ status }) {
  const t = useT()
  return (
    <span className={`inline-block whitespace-nowrap rounded-full px-2.5 py-0.5 text-xs font-semibold ${STATUS_STYLE[status] || 'bg-slate-100'}`}>
      {t(`st_${status}`)}
    </span>
  )
}

export function SafetyBadge() {
  const t = useT()
  return (
    <span className="inline-flex items-center gap-1 whitespace-nowrap rounded-full bg-red-600 px-2.5 py-0.5 text-xs font-bold text-white">
      <AlertTriangle size={12} /> {t('safetyCritical')}
    </span>
  )
}

export function LangPill({ code }) {
  const t = useT()
  if (!code) return null
  return <span className="rounded-full bg-slate-800 px-2 py-0.5 text-[11px] font-semibold uppercase tracking-wide text-white">{t(`lang_${code}`)}</span>
}

export function ApprovedBadge({ card }) {
  const t = useT()
  const { lang } = useApp()
  if (!card?.approved_by) return null
  return (
    <span className="inline-flex items-center gap-1 rounded-full bg-teal-700 px-2.5 py-1 text-xs font-semibold text-white">
      <BadgeCheck size={14} /> {t('approvedBy', { who: card.approved_by, date: fmtDate(card.approved_at, lang) })}
    </span>
  )
}

export function LearnedBadge({ card }) {
  const t = useT()
  const { openRecord } = useApp()
  if (card?.origin !== 'ENGINEER_FIX') return null
  return (
    <button type="button" onClick={() => openRecord(card.origin_incident_id)}
      className="inline-flex items-center gap-1 rounded-full bg-amber-100 px-2.5 py-1 text-xs font-semibold text-amber-900 hover:underline">
      <GraduationCap size={14} /> {t('learnedFrom', { inc: card.origin_incident_id })}
    </button>
  )
}

/** "CNC-01 Operator & Maintenance Manual · Rev C · p.4", opening the PDF at that page. */
export function SourceLink({ card }) {
  const t = useT()
  const { documents } = useApp()
  const docId = card?.document_id ?? documents?.find((d) => d.name === card?.source_doc && d.revision === card?.source_revision)?.id
  if (!card?.source_revision) return card?.origin === 'ENGINEER_FIX'
    ? <span className="text-sm text-slate-500">{t('sourceFix', { inc: card.origin_incident_id })}</span> : null
  const label = `${card.source_doc} · Rev ${card.source_revision} · ${t('pageShort')} ${card.source_page}`
  return docId ? (
    <a className="inline-flex items-center gap-1 text-sm font-medium text-teal-800 underline decoration-teal-300 underline-offset-2"
      href={`/api/documents/${docId}/file#page=${card.source_page}`} target="_blank" rel="noreferrer">
      <BookOpen size={14} /> {label}
    </a>
  ) : <span className="inline-flex items-center gap-1 text-sm text-slate-600"><BookOpen size={14} />{label}</span>
}

export function MicButton({ listening, onStart, onStop, label, size = 'lg', disabled }) {
  const dims = size === 'xl' ? 'h-36 w-36' : size === 'lg' ? 'h-24 w-24' : 'h-16 w-16'
  const icon = size === 'xl' ? 60 : size === 'lg' ? 40 : 26
  return (
    <div className="flex flex-col items-center gap-2">
      <button type="button" disabled={disabled} onClick={listening ? onStop : onStart} aria-label={label}
        className={`${dims} relative flex items-center justify-center rounded-full text-white shadow-lg transition disabled:opacity-40
          ${listening ? 'bg-teal-600' : 'bg-teal-700 hover:bg-teal-800'}`}>
        {listening && <span className="absolute inset-0 animate-ping rounded-full bg-teal-500/40" />}
        {listening ? <Square size={icon * 0.7} className="relative" /> : <Mic size={icon} />}
      </button>
      {label && <span className="text-center text-sm font-semibold text-slate-600">{label}</span>}
    </div>
  )
}

export function SpeakButton({ text, lang, className = '' }) {
  const t = useT()
  const { providers } = useApp()
  const [note, setNote] = useState(null)
  return (
    <span className="inline-flex items-center gap-2">
      <button type="button" className={`btn-ghost ${className}`} onClick={async () => {
        const how = await speak(text, lang, providers?.text_to_speech === 'sarvam')
        setNote(how === 'none' ? t('noVoice') : null)
      }}>
        <Volume2 size={16} /> {t('readAloud')}
      </button>
      {note && <span className="text-xs text-amber-800">{note}</span>}
    </span>
  )
}

export function ErrorNote({ error }) {
  if (!error) return null
  return <div className="rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-800">{error}</div>
}

export function Modal({ onClose, children, wide }) {
  return (
    <div className="fixed inset-0 z-40 flex items-start justify-center overflow-y-auto bg-slate-900/50 p-4" onClick={onClose}>
      <div className={`relative mt-8 w-full ${wide ? 'max-w-3xl' : 'max-w-xl'} rounded-2xl bg-white shadow-xl`} onClick={(e) => e.stopPropagation()}>
        <button className="absolute right-3 top-3 rounded-full p-1 text-slate-500 hover:bg-slate-100" onClick={onClose} aria-label="close"><X size={20} /></button>
        {children}
      </div>
    </div>
  )
}

export function SectionTitle({ children, right }) {
  return (
    <div className="mb-3 flex items-center justify-between gap-2">
      <h3 className="text-xs font-bold uppercase tracking-wider text-slate-500">{children}</h3>{right}
    </div>
  )
}

export function IncLink({ id }) {
  const { openRecord } = useApp()
  return <button type="button" className="font-semibold text-teal-800 underline decoration-teal-300 underline-offset-2" onClick={() => openRecord(id)}>{id}</button>
}
