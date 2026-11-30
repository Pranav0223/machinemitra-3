import { useEffect, useState } from 'react'
import { BadgeCheck, GraduationCap, Languages, Lock, MapPin, Minus, Plus, XCircle } from 'lucide-react'
import { MachineArt, StepDots } from '../components/Machine'
import { api } from '../services/api'
import { useApp, useT } from '../appContext'
import { ApprovedBadge, ErrorNote, IncLink, LearnedBadge, SectionTitle, SourceLink, StatusBadge, fmtTime, tr } from '../components/common'

const norm = (s) => (s || '').toLowerCase().replace(/\s+/g, ' ').trim()

function StepList({ steps, lang, marks = {}, faded }) {
  const t = useT()
  return (
    <ol className="space-y-1.5">
      {steps.map((s, i) => {
        const mark = marks[s.id]
        return (
          <li key={s.id + i} className={`flex gap-2 rounded-lg px-2 py-1.5 text-sm ${mark === 'new' ? 'bg-teal-50 ring-1 ring-teal-300' : mark === 'gone' ? 'bg-slate-100 text-slate-400 line-through' : ''} ${faded ? 'text-slate-500' : ''}`}>
            <span className="w-5 shrink-0 text-right font-semibold tabular-nums text-slate-400">{i + 1}</span>
            {mark === 'new' ? <Plus size={15} className="mt-0.5 shrink-0 text-teal-700" /> : mark === 'gone' ? <Minus size={15} className="mt-0.5 shrink-0" /> : <span className="w-[15px] shrink-0" />}
            <span className="flex-1">
              {s.kind === 'gate' && <span className="mr-1 inline-flex items-center gap-0.5 rounded bg-amber-100 px-1.5 text-xs font-bold text-amber-900"><Lock size={11} />{t('gate')} {s.rule || ''}</span>}
              {tr(s.text, lang)}
              {s.kind === 'gate' && s.say && <span className="ml-1 text-xs text-amber-800">({t('saysPhrase', { phrase: tr(s.say, lang) })})</span>}
              {s.part && <span className="ml-1 inline-flex items-center gap-0.5 whitespace-nowrap rounded-full bg-slate-800 px-1.5 text-[11px] font-semibold text-teal-200"><MapPin size={10} />{t(`part_${s.part}`)}</span>}
            </span>
          </li>
        )
      })}
    </ol>
  )
}

/** One draft card: where it came from, proposed steps and gates, and what changes vs the current card. */
function DraftCard({ card, onDone }) {
  const t = useT()
  const { lang, user } = useApp()
  const [note, setNote] = useState('')
  const [trs, setTrs] = useState({})
  const [showTr, setShowTr] = useState(false)
  const [error, setError] = useState(null)
  const rel = card.related_card
  const relTexts = new Set((rel?.steps || []).map((s) => norm(s.text.en)))
  const newTexts = new Set(card.steps.map((s) => norm(s.text.en)))
  const marks = Object.fromEntries(card.steps.map((s) => [s.id, rel && !relTexts.has(norm(s.text.en)) ? 'new' : 'same']))
  const relMarks = Object.fromEntries((rel?.steps || []).map((s) => [s.id, newTexts.has(norm(s.text.en)) ? 'same' : 'gone']))
  const pending = card.steps.filter((s) => s.text._pending?.length)
  const gates = card.steps.filter((s) => s.kind === 'gate')

  const review = async (approve) => {
    setError(null)
    try { await api.post(`/cards/${card.id}/review`, { approve, note: note || null, translations: trs }); onDone() } catch (e) { setError(e.message) }
  }
  return (
    <div className="card overflow-hidden border-2 border-amber-300">
      <div className="flex flex-wrap items-center gap-2 bg-amber-50 px-5 py-3">
        <GraduationCap className="text-amber-700" />
        <span className="text-lg font-bold">{card.id}</span><StatusBadge status={card.status} />
        <span className="text-slate-700">{tr(card.title, lang)}</span>
      </div>
      <div className="space-y-4 p-5">
        <dl className="grid gap-x-4 gap-y-1 text-sm sm:grid-cols-[160px_1fr]">
          <dt className="text-slate-500">{t('sourceIncident')}</dt><dd><IncLink id={card.origin_incident_id} /></dd>
          <dt className="text-slate-500">{t('proposedBy')}</dt><dd className="font-medium">{card.proposed_by} · {fmtTime(card.created_at, lang)}</dd>
          <dt className="text-slate-500">{t('machine')}</dt><dd>{card.machine_id}{card.alarm_code ? ` · ${t('alarm')} ${card.alarm_code}` : ''}</dd>
          <dt className="text-slate-500">{t('likelyCause')}</dt><dd>{tr(card.likely_cause, lang)}</dd>
          <dt className="text-slate-500">{t('proposedGates')}</dt><dd>{gates.length ? gates.map((g) => `${g.rule || ''} “${tr(g.say, lang)}”`).join(', ') : t('none')}</dd>
        </dl>
        <div className={`grid gap-4 ${rel ? 'md:grid-cols-2' : ''}`}>
          <div>
            <SectionTitle>{t('proposedSteps')}</SectionTitle>
            <StepList steps={card.steps} lang={lang} marks={rel ? marks : {}} />
          </div>
          {rel && (
            <div>
              <SectionTitle>{t('vsCurrent', { card: rel.id })}</SectionTitle>
              <StepList steps={rel.steps} lang={lang} marks={relMarks} faded />
              <p className="mt-2 text-xs text-slate-500">{t('diffLegend')}</p>
            </div>
          )}
        </div>
        {pending.length > 0 && (
          <div className="rounded-xl bg-slate-50 p-3">
            <button className="flex items-center gap-2 text-sm font-semibold text-slate-700" onClick={() => setShowTr(!showTr)}>
              <Languages size={16} />{t('translationsPending', { n: pending.length })}</button>
            {showTr && <div className="mt-2 space-y-2">
              {pending.map((s) => (
                <div key={s.id} className="text-sm"><div className="text-slate-600">{tr(s.text, 'en')}</div>
                  <div className="mt-1 grid gap-1 sm:grid-cols-2">
                    {s.text._pending.map((l) => (
                      <input key={l} className="input !py-1" placeholder={t(`lang_${l}`)} value={trs[s.id]?.[l] || ''}
                        onChange={(e) => setTrs((p) => ({ ...p, [s.id]: { ...(p[s.id] || {}), [l]: e.target.value } }))} />
                    ))}
                  </div></div>))}
              <p className="text-xs text-slate-500">{t('translationNote')}</p>
            </div>}
          </div>
        )}
        <ErrorNote error={error} />
        {user.role === 'supervisor' && (
          <div className="space-y-2">
            <input className="input" placeholder={t('reviewNotePh')} value={note} onChange={(e) => setNote(e.target.value)} />
            <div className="grid gap-2 sm:grid-cols-[1fr_auto]">
              <button className="btn-primary min-h-[48px]" onClick={() => review(true)}><BadgeCheck size={18} />{t('approveCard')}</button>
              <button className="btn-ghost min-h-[48px]" disabled={!note.trim()} title={t('rejectNeedsNote')} onClick={() => review(false)}><XCircle size={18} />{t('reject')}</button>
            </div>
          </div>
        )}
      </div>
    </div>
  )
}

export default function CardsPage() {
  const t = useT()
  const { lang } = useApp()
  const [cards, setCards] = useState([])
  const [error, setError] = useState(null)
  const load = () => api.get('/cards').then(setCards).catch((e) => setError(e.message))
  useEffect(() => { load() }, [])
  const drafts = cards.filter((c) => c.status === 'PROPOSED')
  const approved = cards.filter((c) => c.status === 'APPROVED').sort((a, b) => (b.origin === 'ENGINEER_FIX') - (a.origin === 'ENGINEER_FIX'))
  return (
    <div className="space-y-6">
      <ErrorNote error={error} />
      <section>
        <h2 className="mb-1 text-xl font-bold">{t('awaitingApproval')} <span className="text-amber-700">({drafts.length})</span></h2>
        <p className="mb-3 text-sm text-slate-500">{t('awaitingHelp')}</p>
        <div className="space-y-4">
          {drafts.map((c) => <DraftCard key={c.id} card={c} onDone={load} />)}
          {!drafts.length && <div className="card p-5 text-slate-500">{t('noDrafts')}</div>}
        </div>
      </section>
      <section>
        <h2 className="mb-1 text-xl font-bold">{t('approvedCards')} <span className="text-teal-700">({approved.length})</span></h2>
        <p className="mb-3 text-sm text-slate-500">{t('approvedHelp')}</p>
        <div className="grid gap-3 md:grid-cols-2">
          {approved.map((c) => (
            <div key={c.id} className={`card flex gap-4 p-4 ${c.origin === 'ENGINEER_FIX' ? 'ring-2 ring-amber-300' : ''}`}>
              <span className="mm-blueprint flex h-24 w-28 shrink-0 items-center justify-center rounded-xl">
                <MachineArt machine={c.machine_id} alarm={c.alarm_code} className="h-full w-full p-1" /></span>
              <div className="min-w-0 flex-1 space-y-2">
              <div className="flex items-center gap-2"><b>{c.id}</b><span className="text-sm text-slate-500">{c.machine_id}</span></div>
              <div className="font-semibold">{tr(c.title, lang)}</div>
              <div className="flex flex-wrap gap-2"><ApprovedBadge card={c} /><LearnedBadge card={c} /></div>
              <StepDots plan={c.steps} current={-1} />
              <SourceLink card={c} />
              </div>
            </div>
          ))}
        </div>
      </section>
    </div>
  )
}
