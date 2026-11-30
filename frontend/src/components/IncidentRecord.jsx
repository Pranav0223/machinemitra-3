import { useEffect, useState } from 'react'
import { AlertOctagon, ArrowUpCircle, BadgeCheck, CheckCircle2, ClipboardCheck, FileWarning, GraduationCap, Hand,
  Keyboard, Lock, LockOpen, Mic, Repeat, ShieldAlert, Wrench, XCircle } from 'lucide-react'
import { api } from '../services/api'
import { useApp, useT } from '../appContext'
import { ErrorNote, LangPill, SafetyBadge, StatusBadge, fmtTime, tr } from './common'
import { AlarmDisplay, MachineArt, andonFor } from './Machine'

export const symptomText = (t, ids = []) => ids.map((s) => t(`sym_${s}`)).join(', ')

/** Strip the "[voice] " / "[button] " prefix the server stores on each answer. */
function splitUtterance(u) {
  const m = /^\[(voice|button|typed)\]\s*(.*)$/.exec(u || '')
  return m ? { via: m[1], text: m[2] } : { via: null, text: u }
}

const DOT = {
  red: 'bg-red-600 text-white', amber: 'bg-amber-500 text-white', teal: 'bg-teal-700 text-white',
  slate: 'bg-slate-400 text-white', indigo: 'bg-indigo-600 text-white',
}

/**
 * The full record of one incident as a vertical timeline, built from the audit
 * rows (status changes with a reason code) and the operator's step answers.
 */
export function Timeline({ incident }) {
  const t = useT()
  const { lang } = useApp()
  const card = incident.fault_card
  const stepText = (id, fallback) => tr(card?.steps?.find((s) => s.id === id)?.text, lang) || fallback

  const events = [
    ...(incident.history || []).map((h) => ({ at: h.at, kind: 'status', h, id: h.id })),
    ...(incident.checks || []).map((c) => ({ at: c.at, kind: 'check', c, id: c.id })),
  ].sort((a, b) => (a.at !== b.at ? (a.at < b.at ? -1 : 1)
    : a.kind !== b.kind ? (a.kind === 'check' ? -1 : 1) : a.id - b.id))

  const render = (e) => {
    if (e.kind === 'check') {
      const c = e.c
      const u = splitUtterance(c.utterance)
      const gate = c.kind === 'gate'
      const map = {
        yes: [CheckCircle2, 'teal', t('ansYes')], no: [XCircle, 'red', t('ansNo')],
        confirmed: [LockOpen, 'amber', t('ansGateOk')], refused: [Lock, 'amber', t('ansGateRefused')],
        safety_stop: [AlertOctagon, 'red', t('ansDanger')],
      }
      const [Icon, tone, label] = map[c.answer] || [CheckCircle2, 'slate', c.answer]
      const n = (card?.steps?.findIndex((s) => s.id === c.step_id) ?? -1) + 1
      const ViaIcon = u.via === 'button' ? Hand : u.via === 'typed' ? Keyboard : Mic
      return {
        Icon, tone, title: <span className="flex flex-wrap items-center gap-x-2 gap-y-1">
          {n > 0 && <span className="rounded bg-slate-100 px-1.5 py-0.5 text-[11px] font-bold text-slate-500">{t('stepN', { n })}</span>}
          <span className="font-semibold">{gate ? `${t('gate')}: ` : ''}{label}</span>
          {u.text && <span className="inline-flex max-w-[16rem] items-center gap-1 truncate rounded-full bg-slate-100 px-2 py-0.5 text-xs text-slate-600"><ViaIcon size={11} className="shrink-0" />“{u.text}”</span>}
        </span>,
        body: <Clamp text={stepText(c.step_id, c.step_text)} />,
      }
    }
    const h = e.h
    const m = h.meta || {}
    const who = h.actor
    switch (h.code) {
      case 'reported_voice':
      case 'reported_typed':
        return {
          Icon: h.code === 'reported_voice' ? Mic : Keyboard, tone: 'slate',
          title: <span className="font-semibold">{t(h.code === 'reported_voice' ? 'evReportedVoice' : 'evReportedTyped', { who })}</span>,
          body: <div className="mt-1 rounded-lg bg-slate-50 p-2 text-slate-800">“{incident.transcript}” <LangPill code={incident.spoken_language || incident.language} /></div>,
        }
      case 'card_matched':
        return {
          Icon: BadgeCheck, tone: 'teal',
          title: <span className="font-semibold">{t('evCardMatched', { card: m.card })}</span>,
          body: <div className="text-slate-600">{card?.id === m.card ? tr(card.title, lang) : ''}
            {m.origin === 'ENGINEER_FIX' && <span className="ml-1 text-amber-800">· {t('learnedFrom', { inc: m.origin_incident })}</span>}</div>,
        }
      case 'danger':
        return { Icon: AlertOctagon, tone: 'red', title: <span className="font-semibold text-red-800">{t('evDanger', { words: (m.words || []).join(', ') })}</span> }
      case 'no_card':
        return { Icon: FileWarning, tone: 'red', title: <span className="font-semibold">{t('evNoCard')}</span> }
      case 'check_failed':
        return { Icon: ArrowUpCircle, tone: 'red', title: <span className="font-semibold">{t('evCheckFailed')}</span>, body: <div className="text-slate-600">{stepText(m.step, '')}</div> }
      case 'fault_persists':
        return { Icon: ArrowUpCircle, tone: 'red', title: <span className="font-semibold">{t('evFaultPersists')}</span> }
      case 'manual_escalation':
        return { Icon: ArrowUpCircle, tone: 'red', title: <span className="font-semibold">{t('evManualEscalation', { who })}</span> }
      case 'machine_working':
        return { Icon: CheckCircle2, tone: 'amber', title: <span className="font-semibold">{t('evMachineWorking')}</span> }
      case 'acknowledged':
        return { Icon: ClipboardCheck, tone: 'indigo', title: <span className="font-semibold">{t('evAcknowledged', { who })}</span> }
      case 'in_progress':
        return { Icon: Wrench, tone: 'indigo', title: <span className="font-semibold">{t('evInProgress', { who })}</span> }
      case 'resolved':
        return {
          Icon: Wrench, tone: 'teal', title: <span className="font-semibold">{t('evResolved', { who })}</span>,
          body: <dl className="mt-1 grid gap-x-3 gap-y-1 rounded-lg bg-teal-50 p-2 text-slate-800 sm:grid-cols-[auto_1fr]">
            {incident.diagnosis && <><dt className="font-semibold text-teal-900">{t('rootCause')}</dt><dd>{incident.diagnosis}</dd></>}
            {incident.corrective_action && <><dt className="font-semibold text-teal-900">{t('fixDone')}</dt><dd>{incident.corrective_action}</dd></>}
            {incident.follow_up && <><dt className="font-semibold text-teal-900">{t('followUp')}</dt><dd>{incident.follow_up}</dd></>}
          </dl>,
        }
      case 'card_proposed':
        return { Icon: GraduationCap, tone: 'amber', title: <span className="font-semibold">{t('evCardProposed', { who, card: m.card })}</span> }
      case 'card_approved':
        return { Icon: GraduationCap, tone: 'teal', title: <span className="font-semibold">{t('evCardApproved', { who, card: m.card })}</span>,
          body: m.note ? <div className="text-slate-600">“{m.note}”</div> : null }
      case 'card_rejected':
        return { Icon: XCircle, tone: 'slate', title: <span className="font-semibold">{t('evCardRejected', { who, card: m.card })}</span>,
          body: m.note ? <div className="text-slate-600">“{m.note}”</div> : null }
      case 'handed_over':
        return { Icon: Repeat, tone: 'slate', title: <span className="font-semibold">{t('evHandedOver', { who })}</span> }
      default:
        return { Icon: ShieldAlert, tone: 'slate', title: <StatusBadge status={h.to_status} />, body: h.note ? <div className="text-slate-500">{h.note}</div> : null }
    }
  }

  return (
    <ol className="relative space-y-4 pl-9">
      <span className="absolute bottom-2 left-[13px] top-2 w-0.5 bg-slate-200" />
      {events.map((e) => {
        const r = render(e)
        return (
          <li key={`${e.kind}${e.id}`} className="relative text-sm">
            <span className={`absolute -left-9 top-0 flex h-7 w-7 items-center justify-center rounded-full ring-4 ring-white ${DOT[r.tone]}`}><r.Icon size={15} /></span>
            <div className="flex flex-wrap items-baseline justify-between gap-x-3">
              <div>{r.title}</div><div className="text-xs tabular-nums text-slate-400">{fmtTime(e.at, lang)}</div>
            </div>
            {r.body && <div className="mt-0.5">{r.body}</div>}
          </li>
        )
      })}
    </ol>
  )
}

/** One line of step text; click to read it all. */
function Clamp({ text }) {
  const [open, setOpen] = useState(false)
  if (!text) return null
  return <button type="button" onClick={() => setOpen(!open)} title={text}
    className={`block w-full text-left text-slate-500 hover:text-slate-800 ${open ? '' : 'truncate'}`}>{text}</button>
}

/** Which part of the machine the failing step pointed at, if the card says. */
export function failedPart(inc) {
  const r = [...(inc.history || [])].reverse().find((h) => ['check_failed', 'fault_persists', 'manual_escalation'].includes(h.code))
  return r ? inc.fault_card?.steps?.find((s) => s.id === r.meta?.step)?.part || null : null
}

export function IncidentHeader({ inc }) {
  const t = useT()
  const { lang } = useApp()
  const part = failedPart(inc)
  return (
    <div className="flex flex-col gap-4 sm:flex-row">
    <div className="min-w-0 flex-1 space-y-2">
      <div className="flex flex-wrap items-center gap-2">
        <h2 className="text-xl font-bold text-slate-900">{inc.id}</h2>
        <span className="text-slate-500">· {inc.machine_id} · {inc.machine?.location}</span>
        <span className="ml-auto flex gap-2">{inc.severity === 'safety_critical' && <SafetyBadge />}<StatusBadge status={inc.status} /></span>
      </div>
      <div className="flex flex-wrap items-center gap-x-5 gap-y-1 text-sm text-slate-600">
        {inc.alarm_code && <AlarmDisplay code={inc.alarm_code} size="sm" />}
        {inc.symptoms?.length > 0 && <span>{symptomText(t, inc.symptoms)}</span>}
        <span>{t('reportedBy', { who: inc.reporter })} · {t('shift')} {inc.shift} · {fmtTime(inc.created_at, lang)}</span>
      </div>
      {inc.fault_card && <div className="text-sm text-slate-600">{t('cardUsed')}: <b>{inc.fault_card.id}</b> {tr(inc.fault_card.title, lang)}</div>}
      {inc.repeat_count_7d > 0 && <div className="rounded-lg bg-amber-50 px-3 py-1.5 text-sm font-medium text-amber-900">{t('repeatWarning', { n: inc.repeat_count_7d, machine: inc.machine_id })}</div>}
    </div>
    <div className="mm-blueprint relative w-full shrink-0 overflow-hidden rounded-xl sm:w-56">
      <MachineArt machine={inc.machine_id} alarm={inc.alarm_code} highlight={part} tone="red" andon={andonFor(inc.status)} className="w-full p-2" />
      {part && <div className="absolute inset-x-2 bottom-2 truncate rounded-full bg-red-400 px-2 py-0.5 text-center text-[11px] font-bold text-slate-900">{t('failedAt')}: {t(`part_${part}`)}</div>}
    </div>
    </div>
  )
}

/** Read-only record in a modal; used from handover lines, dashboard and operator history. */
export function IncidentRecordModalBody({ id }) {
  const t = useT()
  const [inc, setInc] = useState(null)
  const [error, setError] = useState(null)
  useEffect(() => { api.get(`/incidents/${id}`).then(setInc).catch((e) => setError(e.message)) }, [id])
  if (error) return <div className="p-6"><ErrorNote error={error} /></div>
  if (!inc) return <div className="p-6 text-slate-500">…</div>
  return (
    <div className="space-y-5 p-6">
      <IncidentHeader inc={inc} />
      <div><div className="mb-3 text-xs font-bold uppercase tracking-wider text-slate-500">{t('fullRecord')}</div><Timeline incident={inc} /></div>
    </div>
  )
}
