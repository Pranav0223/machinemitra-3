import { useEffect, useState } from 'react'
import { ClipboardCheck, GraduationCap, Printer, Repeat, ShieldAlert } from 'lucide-react'
import { api } from '../services/api'
import { LANGS } from '../i18n/strings'
import { useApp, useT } from '../appContext'
import { ErrorNote, IncLink, SpeakButton, StatusBadge, fmtTime } from '../components/common'
import { MachineArt, andonFor } from '../components/Machine'

function Item({ it, labels }) {
  return (
    <div className={`rounded-xl border p-4 ${it.safety_critical ? 'border-red-400 bg-red-50' : 'border-slate-200 bg-white'}`}>
      <div className="mb-2 flex flex-wrap items-center gap-2">
        <span className="no-print mm-blueprint flex h-9 w-12 items-center justify-center rounded-md"><MachineArt machine={it.machine_id} andon={andonFor(it.status)} className="h-full w-full" /></span>
        <IncLink id={it.incident_id} /><span className="font-semibold text-slate-700">· {it.machine_id}</span>
        <span className="ml-auto flex gap-2">{it.safety_critical && <span className="inline-flex items-center gap-1 text-xs font-bold text-red-700"><ShieldAlert size={14} />{labels.safety}</span>}<StatusBadge status={it.status} /></span>
      </div>
      <dl className="grid gap-x-3 gap-y-1.5 text-sm sm:grid-cols-[150px_1fr]">
        <dt className="font-semibold text-slate-500">{labels.problem}</dt><dd>{it.problem}</dd>
        <dt className="font-semibold text-slate-500">{labels.actions}</dt><dd><ul className="list-disc pl-4">{it.actions.map((a, i) => <li key={i}>{a}</li>)}</ul></dd>
        <dt className="font-semibold text-slate-500">{labels.pending}</dt><dd className="font-semibold text-slate-900">{it.pending}</dd>
        <dt className="font-semibold text-slate-500">{labels.owner}</dt><dd>{it.owner}</dd>
      </dl>
    </div>
  )
}

function Section({ title, icon: Icon, tone, children, empty, count }) {
  return (
    <section className="space-y-2">
      <h3 className={`flex items-center gap-2 text-sm font-extrabold uppercase tracking-wider ${tone}`}><Icon size={16} />{title}<span className="text-slate-400">({count})</span></h3>
      {count ? children : <p className="text-sm text-slate-400">{empty}</p>}
    </section>
  )
}

export default function HandoverPage() {
  const t = useT()
  const { lang, user } = useApp()
  const [hoLang, setHoLang] = useState(lang)
  const [list, setList] = useState([])
  const [cur, setCur] = useState(null)
  const [error, setError] = useState(null)

  const load = () => api.get('/handovers').then((l) => { setList(l); return l })
  useEffect(() => { load().then((l) => l[0] && setCur(l[0])).catch((e) => setError(e.message)) }, [])
  useEffect(() => setHoLang(lang), [lang])
  const run = async (fn) => { setError(null); try { const h = await fn(); setCur(h); await load() } catch (e) { setError(e.message) } }

  const c = cur?.content
  const sec = c?.sections || { open: c?.items.filter((i) => i.status !== 'RESOLVED').map((i) => i.incident_id) || [], resolved: [], repeats: [], cards: [] }
  const byId = Object.fromEntries((c?.items || []).map((i) => [i.incident_id, i]))
  const L = c?.labels || {}

  return (
    <div className="grid gap-4 lg:grid-cols-[260px_minmax(0,1fr)]">
      <div className="no-print space-y-3">
        <div className="card space-y-2 p-4">
          <div className="label">{t('handoverLang')}</div>
          <select className="input" value={hoLang} onChange={(e) => setHoLang(e.target.value)}>
            {LANGS.map((l) => <option key={l.code} value={l.code}>{l.label}</option>)}
          </select>
          <button className="btn-primary min-h-[48px] w-full" onClick={() => run(() => api.post('/handovers/generate', { language: hoLang }))}>
            <ClipboardCheck size={18} />{t('generate')}</button>
          <p className="text-xs text-slate-500">{t('handoverHelp')}</p>
        </div>
        <div className="card divide-y divide-slate-100 overflow-hidden">
          {list.map((h) => (
            <button key={h.id} onClick={() => setCur(h)} className={`w-full px-4 py-2.5 text-left text-sm ${cur?.id === h.id ? 'bg-teal-50' : 'hover:bg-slate-50'}`}>
              <div className="font-semibold">{h.id}</div>
              <div className="text-xs text-slate-500">{t(`lang_${h.language}`)} · {fmtTime(h.created_at, lang)} · {h.acknowledged_by ? t('ackBy', { who: h.acknowledged_by }) : t('notAcked')}</div>
            </button>
          ))}
        </div>
      </div>

      <div className="space-y-3">
        <ErrorNote error={error} />
        {!cur && <div className="card p-6 text-slate-500">{t('noHandoverYet')}</div>}
        {cur && (
          <div className="card space-y-6 p-6 print:border-0 print:shadow-none">
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div>
                <h2 className="text-2xl font-extrabold text-slate-900">{c.title}</h2>
                <p className="text-sm text-slate-500">{cur.id} · {t('generatedBy', { who: cur.generated_by, time: fmtTime(cur.created_at, lang) })}</p>
              </div>
              <div className="no-print flex gap-2">
                <SpeakButton text={c.speech} lang={cur.language} />
                <button className="btn-ghost" onClick={() => window.print()}><Printer size={16} />{t('print')}</button>
              </div>
            </div>

            <Section title={L.sec_open || t('secOpen')} icon={ShieldAlert} tone="text-red-700" count={sec.open.length} empty={L.none}>
              <div className="space-y-2">{sec.open.map((id) => byId[id] && <Item key={id} it={byId[id]} labels={L} />)}</div>
            </Section>
            <Section title={L.sec_resolved || t('secResolved')} icon={ClipboardCheck} tone="text-teal-800" count={sec.resolved.length} empty={L.none}>
              <div className="space-y-2">{sec.resolved.map((id) => byId[id] && <Item key={id} it={byId[id]} labels={L} />)}</div>
            </Section>
            <Section title={L.sec_repeats || t('kRepeat')} icon={Repeat} tone="text-amber-800" count={sec.repeats.length} empty={L.none}>
              <ul className="space-y-1 text-sm">{sec.repeats.map((r) => (
                <li key={r.machine_id + r.fault} className="rounded-lg bg-amber-50 px-3 py-2">{r.text} · {r.incident_ids.map((id, i) => <span key={id}>{i ? ', ' : ''}<IncLink id={id} /></span>)}</li>))}</ul>
            </Section>
            <Section title={L.sec_cards || t('approvedCards')} icon={GraduationCap} tone="text-teal-800" count={sec.cards.length} empty={L.none}>
              <ul className="space-y-1 text-sm">{sec.cards.map((x) => (
                <li key={x.card_id} className="rounded-lg bg-teal-50 px-3 py-2">{x.text}{x.origin_incident_id && <> · <IncLink id={x.origin_incident_id} /></>}</li>))}</ul>
            </Section>

            <p className="border-t border-slate-100 pt-3 text-sm font-medium text-slate-500">{c.footer || c.source}</p>

            <div className="no-print">
              {cur.acknowledged_by ? (
                <div className="flex items-center gap-2 rounded-xl bg-teal-50 p-3 text-sm font-medium text-teal-900"><ClipboardCheck size={16} />
                  {t('ackedAt', { who: cur.acknowledged_by, time: fmtTime(cur.acknowledged_at, lang) })}</div>
              ) : user.name === cur.generated_by ? (
                <p className="rounded-xl bg-slate-100 p-3 text-sm text-slate-600">{t('waitIncoming')}</p>
              ) : (
                <button className="btn-primary min-h-[52px] w-full text-base" onClick={() => run(() => api.post(`/handovers/${cur.id}/acknowledge`, {}))}>
                  <ClipboardCheck size={18} />{t('acknowledgeAs', { who: user.name })}</button>
              )}
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
