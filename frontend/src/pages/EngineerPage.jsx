import { useEffect, useState } from 'react'
import { CheckCircle2, ClipboardCheck, GraduationCap, Lock, Mic, Square, Wrench } from 'lucide-react'
import { api } from '../services/api'
import { useSpeechInput } from '../hooks/useSpeech'
import { useApp, useT } from '../appContext'
import { ErrorNote, SafetyBadge, SectionTitle, StatusBadge, fmtTime } from '../components/common'
import { IncidentHeader, Timeline, symptomText } from '../components/IncidentRecord'
import { MachineArt, PARTS, andonFor } from '../components/Machine'

const WAITING = ['ESCALATED', 'PENDING_VERIFICATION']
const WORKING = ['ACKNOWLEDGED', 'IN_PROGRESS']

function DictateField({ label, value, onChange, rows = 2, placeholder }) {
  const t = useT()
  const { lang, providers } = useApp()
  const mic = useSpeechInput(lang, providers?.speech_to_text === 'sarvam')
  return (
    <div>
      <div className="mb-1 flex items-center justify-between">
        <span className="label">{label}</span>
        {mic.supported && (
          <button type="button" className={`btn !px-2 !py-1 text-xs ${mic.listening ? 'bg-teal-600 text-white' : 'btn-ghost'}`}
            onClick={() => (mic.listening ? mic.stop() : mic.start((txt) => onChange(value ? `${value} ${txt}` : txt)))}>
            {mic.listening ? <Square size={12} /> : <Mic size={12} />} {t('dictate')}
          </button>
        )}
      </div>
      <textarea className="input" rows={rows} value={value} placeholder={placeholder} onChange={(e) => onChange(e.target.value)} />
      {mic.listening && mic.interim && <p className="text-xs text-slate-500">{mic.interim}</p>}
    </div>
  )
}

export default function EngineerPage() {
  const t = useT()
  const { lang, user } = useApp()
  const [list, setList] = useState([])
  const [sel, setSel] = useState(null)
  const [inc, setInc] = useState(null)
  const [error, setError] = useState(null)

  const load = () => api.get('/incidents').then((l) => {
    setList(l)
    setSel((cur) => cur || (l.find((i) => WAITING.includes(i.status)) || l.find((i) => WORKING.includes(i.status)) || l[0])?.id || null)
  }).catch((e) => setError(e.message))
  useEffect(() => { load(); const h = setInterval(load, 5000); return () => clearInterval(h) }, [])
  const loadInc = () => sel && api.get(`/incidents/${sel}`).then(setInc).catch((e) => setError(e.message))
  useEffect(() => { setInc(null); loadInc() }, [sel])

  const groups = [
    ['qWaiting', list.filter((i) => WAITING.includes(i.status))],
    ['qWorking', list.filter((i) => WORKING.includes(i.status))],
    ['qOperator', list.filter((i) => ['UNDER_REVIEW', 'REPORTED'].includes(i.status))],
    ['qClosed', list.filter((i) => ['RESOLVED', 'HANDED_OVER'].includes(i.status))],
  ]

  return (
    <div className="grid gap-4 lg:grid-cols-[minmax(0,5fr)_minmax(0,8fr)]">
      <div className="card overflow-hidden">
        <div className="border-b border-slate-200 px-4 py-3 font-bold text-slate-900">{t('incidentQueue')}</div>
        <div className="max-h-[75vh] overflow-auto">
          {groups.map(([key, items]) => items.length > 0 && (
            <div key={key}>
              <div className={`px-4 pb-1 pt-3 text-[11px] font-bold uppercase tracking-wider ${key === 'qWaiting' ? 'text-red-700' : 'text-slate-400'}`}>{t(key)} · {items.length}</div>
              <ul>
                {items.map((i) => (
                  <li key={i.id}>
                    <button onClick={() => setSel(i.id)} className={`w-full border-l-4 px-4 py-3 text-left hover:bg-slate-50 ${sel === i.id ? 'border-teal-700 bg-teal-50' : 'border-transparent'}`}>
                      <div className="flex items-center gap-3">
                        <span className="mm-blueprint flex h-12 w-16 shrink-0 items-center justify-center rounded-lg">
                          <MachineArt machine={i.machine_id} andon={andonFor(i.status)} className="h-full w-full p-0.5" /></span>
                        <div className="min-w-0 flex-1">
                          <div className="flex items-center justify-between gap-2">
                            <span className="font-semibold">{i.id} · {i.machine_id}</span>
                            <span className="flex gap-1">{i.severity === 'safety_critical' && <SafetyBadge />}<StatusBadge status={i.status} /></span>
                          </div>
                          <div className="mt-0.5 truncate text-xs text-slate-500">{i.alarm_code ? `${t('alarm')} ${i.alarm_code} · ` : ''}{symptomText(t, i.symptoms)} · {i.reporter} · {fmtTime(i.created_at, lang)}</div>
                        </div>
                      </div>
                    </button>
                  </li>
                ))}
              </ul>
            </div>
          ))}
        </div>
      </div>

      <div className="space-y-4">
        <ErrorNote error={error} />
        {inc && (
          <>
            <div className="card p-5"><IncidentHeader inc={inc} /></div>
            <Actions inc={inc} user={user} onChange={() => { loadInc(); load() }} setError={setError} />
            <div className="card p-5">
              <SectionTitle>{t('fullRecord')}</SectionTitle>
              <Timeline incident={inc} />
            </div>
          </>
        )}
      </div>
    </div>
  )
}

function Actions({ inc, onChange, setError }) {
  const t = useT()
  const [form, setForm] = useState({ diagnosis: '', corrective_action: '', follow_up: '' })
  const [propose, setPropose] = useState(false)
  const [card, setCard] = useState({ title: '', cause: '', steps: '', include_power_gate: true })
  const [parts, setParts] = useState([])
  const [result, setResult] = useState(null)
  const [busy, setBusy] = useState(false)
  useEffect(() => { setForm({ diagnosis: '', corrective_action: '', follow_up: '' }); setPropose(false); setResult(null) }, [inc.id])

  const run = async (fn) => {
    setError(null); setBusy(true)
    try { const r = await fn(); onChange(); return r } catch (e) { setError(e.message) } finally { setBusy(false) }
  }
  const resolve = () => run(async () => {
    const body = { ...form, follow_up: form.follow_up || null }
    if (propose) body.propose_card = {
      language: 'en', title: card.title || `${inc.alarm_code ? `Alarm ${inc.alarm_code} - ` : ''}${form.diagnosis}`.slice(0, 200),
      cause: card.cause || form.diagnosis, include_power_gate: card.include_power_gate,
      steps: card.steps.split('\n').map((s) => s.trim()).filter(Boolean),
      parts: card.steps.split('\n').map((s) => s.trim()).filter(Boolean).map((_, i) => parts[i] || null),
    }
    const r = await api.post(`/incidents/${inc.id}/resolution`, body)
    setResult(r); return r
  })

  const canResolve = ['ACKNOWLEDGED', 'IN_PROGRESS', 'PENDING_VERIFICATION'].includes(inc.status)
  if (result) return (
    <div className="card flex items-start gap-3 border-teal-300 bg-teal-50 p-5 text-teal-900">
      <CheckCircle2 className="mt-0.5 shrink-0" />
      <div><div className="font-bold">{t('resolvedDone', { id: inc.id })}</div>
        {result.proposed_card && <div className="mt-1 flex items-center gap-1"><GraduationCap size={16} />{t('draftSent', { card: result.proposed_card.id })}</div>}</div>
    </div>
  )
  if (!WAITING.includes(inc.status) && !WORKING.includes(inc.status)) return null
  return (
    <div className="card space-y-4 p-5">
      <div className="flex flex-wrap gap-2">
        {WAITING.includes(inc.status) && (
          <button className="btn-primary min-h-[48px]" disabled={busy} onClick={() => run(() => api.post(`/incidents/${inc.id}/engineer-acknowledgement`, {}))}>
            <ClipboardCheck size={18} />{t('acknowledge')}</button>)}
        {inc.status === 'ACKNOWLEDGED' && (
          <button className="btn-ghost min-h-[48px]" disabled={busy} onClick={() => run(() => api.patch(`/incidents/${inc.id}/status`, { status: 'IN_PROGRESS', note: 'Engineer on site' }))}>
            <Wrench size={18} />{t('startWork')}</button>)}
        {inc.status === 'ESCALATED' && <span className="self-center text-sm text-slate-500">{t('ackFirst')}</span>}
      </div>
      {canResolve && (
        <div className="space-y-3 border-t border-slate-100 pt-4">
          <div className="flex items-center gap-2 text-lg font-bold"><Wrench size={18} />{t('resolveTitle')}</div>
          <DictateField label={t('rootCause')} value={form.diagnosis} onChange={(v) => setForm({ ...form, diagnosis: v })} placeholder={t('rootCausePh')} />
          <DictateField label={t('fixDone')} value={form.corrective_action} onChange={(v) => setForm({ ...form, corrective_action: v })} placeholder={t('fixDonePh')} />
          <DictateField label={t('followUpOpt')} value={form.follow_up} onChange={(v) => setForm({ ...form, follow_up: v })} rows={1} />
          <label className="flex cursor-pointer items-start gap-3 rounded-xl border-2 border-amber-300 bg-amber-50 p-3">
            <input type="checkbox" className="mt-1 h-5 w-5 accent-amber-600" checked={propose} onChange={(e) => setPropose(e.target.checked)} />
            <span><span className="flex items-center gap-1 font-bold text-amber-950"><GraduationCap size={16} />{t('proposeCard')}</span>
              <span className="text-sm text-amber-900">{t('proposeCardHelp')}</span></span>
          </label>
          {propose && (
            <div className="space-y-3 rounded-xl bg-slate-50 p-4">
              <div><span className="label">{t('cardTitle')}</span>
                <input className="input" placeholder={`${inc.alarm_code ? `Alarm ${inc.alarm_code} - ` : ''}${form.diagnosis || '…'}`} value={card.title} onChange={(e) => setCard({ ...card, title: e.target.value })} /></div>
              <DictateField label={t('operatorSteps')} value={card.steps} onChange={(v) => setCard({ ...card, steps: v })} rows={3} placeholder={t('operatorStepsPh')} />
              <PartPicker machine={inc.machine_id} lines={card.steps.split('\n').map((s) => s.trim()).filter(Boolean)} parts={parts} setParts={setParts} />
              <label className="flex items-center gap-2 text-sm font-medium text-amber-900">
                <input type="checkbox" className="h-4 w-4 accent-amber-600" checked={card.include_power_gate} onChange={(e) => setCard({ ...card, include_power_gate: e.target.checked })} />
                <Lock size={14} />{t('startWithGate')}</label>
              <p className="text-xs text-slate-500">{t('safetyFilterNote')}</p>
            </div>
          )}
          <button className="btn-primary min-h-[52px] w-full text-base" disabled={busy || !form.diagnosis.trim() || !form.corrective_action.trim() || (propose && !card.steps.trim())} onClick={resolve}>
            <CheckCircle2 size={18} />{propose ? t('resolveAndPropose') : t('resolveBtn')}</button>
        </div>
      )}
    </div>
  )
}

/** For each proposed step, the engineer may say where on the machine it points (highlighted for operators). */
function PartPicker({ machine, lines, parts, setParts }) {
  const t = useT()
  const [focus, setFocus] = useState(null)
  const options = Object.keys(PARTS[machine] || {})
  if (!lines.length || !options.length) return null
  return (
    <div className="grid gap-3 rounded-xl bg-white p-3 ring-1 ring-slate-200 sm:grid-cols-[1fr_150px]">
      <div className="space-y-2">
        <div className="label">{t('whereOnMachine')}</div>
        {lines.map((line, i) => (
          <div key={i} className="flex items-center gap-2 text-sm">
            <span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-slate-200 text-xs font-bold">{i + 1}</span>
            <span className="min-w-0 flex-1 truncate text-slate-600" title={line}>{line}</span>
            <select className="input !w-44 !py-1 text-sm" value={parts[i] || ''} aria-label={`${t('whereOnMachine')} ${i + 1}`}
              onFocus={() => setFocus(i)} onChange={(e) => { const n = [...parts]; n[i] = e.target.value || null; setParts(n); setFocus(i) }}>
              <option value="">{t('partNotSet')}</option>
              {options.map((p) => <option key={p} value={p}>{t(`part_${p}`)}</option>)}
            </select>
          </div>
        ))}
        <p className="text-xs text-slate-500">{t('partHelp')}</p>
      </div>
      <div className="mm-blueprint flex items-center justify-center rounded-lg">
        <MachineArt machine={machine} highlight={parts[focus ?? 0] || parts.find(Boolean)} className="w-full p-1" /></div>
    </div>
  )
}
