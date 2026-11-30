import { useEffect, useState } from 'react'
import { AlertOctagon, ArrowUpCircle, ClipboardList, GraduationCap, Repeat, Timer } from 'lucide-react'
import { api } from '../services/api'
import { useApp, useT } from '../appContext'
import { ErrorNote, IncLink, SectionTitle, StatusBadge, fmtTime } from '../components/common'
import { symptomText } from '../components/IncidentRecord'
import { MachineArt } from '../components/Machine'

function Tile({ icon: Icon, label, value, sub, tone = 'slate', onClick }) {
  const tones = { red: 'text-red-700', amber: 'text-amber-700', teal: 'text-teal-800', slate: 'text-slate-900' }
  const C = onClick ? 'button' : 'div'
  return (
    <C onClick={onClick} className={`card p-4 text-left ${onClick ? 'hover:ring-2 hover:ring-teal-600/30' : ''}`}>
      <div className="flex items-center gap-1.5 text-xs font-bold uppercase tracking-wide text-slate-500"><Icon size={14} />{label}</div>
      <div className={`mt-1 text-3xl font-extrabold tabular-nums ${tones[tone]}`}>{value}</div>
      {sub && <div className="text-xs text-slate-500">{sub}</div>}
    </C>
  )
}

export default function SupervisorPage({ goto }) {
  const t = useT()
  const { lang, machines } = useApp()
  const [sum, setSum] = useState(null)
  const [incs, setIncs] = useState([])
  const [error, setError] = useState(null)
  useEffect(() => {
    const load = () => Promise.all([api.get('/dashboard/summary').then(setSum), api.get('/incidents').then(setIncs)]).catch((e) => setError(e.message))
    load(); const h = setInterval(load, 6000); return () => clearInterval(h)
  }, [])
  if (!sum) return <ErrorNote error={error} />
  const maxM = Math.max(1, ...Object.values(sum.by_machine))
  const minutes = sum.median_ack_minutes == null ? '—' : `${Math.round(sum.median_ack_minutes)} ${t('minShort')}`

  return (
    <div className="space-y-4">
      <ErrorNote error={error} />
      {sum.safety_critical_open > 0 && (
        <div className="flex items-center gap-2 rounded-xl bg-red-700 p-3 font-semibold text-white"><AlertOctagon />{t('safetyOpen', { n: sum.safety_critical_open })}</div>
      )}
      <PlantFloor machines={machines} incs={incs} />
      <div className="grid grid-cols-2 gap-3 md:grid-cols-3 xl:grid-cols-6">
        <Tile icon={ArrowUpCircle} label={t('kEscalated')} value={sum.escalated} tone={sum.escalated ? 'red' : 'slate'} sub={t('kEscalatedSub')} />
        <Tile icon={Timer} label={t('kAck')} value={minutes} sub={t('kAckSub', { n: sum.ack_samples })} />
        <Tile icon={Repeat} label={t('kRepeat')} value={sum.repeated_faults.length} tone={sum.repeated_faults.length ? 'amber' : 'slate'} sub={t('kRepeatSub')} />
        <Tile icon={GraduationCap} label={t('kAwaiting')} value={sum.proposed_cards} tone={sum.proposed_cards ? 'amber' : 'slate'} sub={t('kAwaitingSub')} onClick={() => goto('cards')} />
        <Tile icon={GraduationCap} label={t('kLearned')} value={sum.learned_cards} tone="teal" sub={t('kLearnedSub', { n: sum.approved_cards })} onClick={() => goto('cards')} />
        <Tile icon={ClipboardList} label={t('kCoverage')} value={sum.handover_coverage == null ? '—' : `${sum.handover_coverage}%`} sub={t('kCoverageSub', { n: sum.closed })} onClick={() => goto('handover')} />
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        <div className="card p-5">
          <SectionTitle>{t('repeatFaults')}</SectionTitle>
          {sum.repeated_faults.length ? sum.repeated_faults.map((r) => (
            <div key={r.machine_id + r.fault} className="mb-2 rounded-lg bg-amber-50 p-3 text-sm">
              <div className="font-semibold text-amber-950">{r.machine_id} · {/^\d+$/.test(r.fault) ? `${t('alarm')} ${r.fault}` : symptomText(t, r.fault.split('+'))} · {t('nTimes', { n: r.count })}</div>
              <div className="mt-1 flex flex-wrap gap-2">{r.incident_ids.map((id) => <IncLink key={id} id={id} />)}</div>
            </div>
          )) : <div className="text-sm text-slate-500">{t('none')}</div>}
          <SectionTitle>{t('byMachine')}</SectionTitle>
          {Object.entries(sum.by_machine).map(([m, n]) => (
            <div key={m} className="mb-2"><div className="flex justify-between text-sm"><span>{m}</span><span className="tabular-nums">{n}</span></div>
              <div className="h-2 rounded-full bg-slate-100"><div className="h-2 rounded-full bg-teal-600" style={{ width: `${(n / maxM) * 100}%` }} /></div></div>
          ))}
        </div>
        <div className="card p-5">
          <SectionTitle>{t('allIncidents')}</SectionTitle>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead><tr className="text-left text-xs uppercase text-slate-400"><th className="py-1.5">ID</th><th>{t('machine')}</th><th>{t('fault')}</th><th>{t('status')}</th><th>{t('time')}</th></tr></thead>
              <tbody className="divide-y divide-slate-100">
                {incs.map((i) => (
                  <tr key={i.id}><td className="py-2"><IncLink id={i.id} /></td><td>{i.machine_id}</td>
                    <td className="max-w-[160px] truncate">{i.alarm_code ? `${t('alarm')} ${i.alarm_code}` : symptomText(t, i.symptoms)}</td>
                    <td><StatusBadge status={i.status} /></td><td className="whitespace-nowrap text-slate-500">{fmtTime(i.created_at, lang)}</td></tr>
                ))}
              </tbody>
            </table>
          </div>
          <p className="mt-3 text-xs text-slate-400">{t('metricsNote')}</p>
        </div>
      </div>
    </div>
  )
}

/** Each machine with its stack light: red = waiting for an engineer, amber = being handled, green = no open fault. */
function PlantFloor({ machines, incs }) {
  const t = useT()
  const { openRecord } = useApp()
  const OPEN_RED = ['ESCALATED', 'REPORTED'], OPEN_AMBER = ['ACKNOWLEDGED', 'IN_PROGRESS', 'PENDING_VERIFICATION', 'UNDER_REVIEW']
  return (
    <div className="grid gap-3 md:grid-cols-2">
      {machines.map((m) => {
        const open = incs.filter((i) => i.machine_id === m.id && [...OPEN_RED, ...OPEN_AMBER].includes(i.status))
        const state = open.some((i) => OPEN_RED.includes(i.status)) ? 'red' : open.length ? 'amber' : 'green'
        const top = open[0]
        return (
          <div key={m.id} className="mm-blueprint flex items-center gap-4 overflow-hidden rounded-2xl p-3 text-white">
            <MachineArt machine={m.id} andon={state} alarm={top?.alarm_code} className="h-28 w-36 shrink-0" />
            <div className="min-w-0 flex-1">
              <div className="text-lg font-extrabold">{m.id}</div>
              <div className="truncate text-xs text-slate-400">{m.type} · {m.location}</div>
              <div className={`mt-2 inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-xs font-bold ${state === 'red' ? 'bg-red-500/20 text-red-300' : state === 'amber' ? 'bg-amber-500/20 text-amber-300' : 'bg-emerald-500/20 text-emerald-300'}`}>
                <span className={`h-2 w-2 rounded-full ${state === 'red' ? 'bg-red-400' : state === 'amber' ? 'bg-amber-400' : 'bg-emerald-400'}`} />
                {open.length ? t('openCount', { n: open.length }) : t('noOpenFault')}</div>
              {top && <button className="ml-2 text-xs font-semibold text-teal-300 underline" onClick={() => openRecord(top.id)}>{top.id}</button>}
            </div>
          </div>
        )
      })}
    </div>
  )
}
