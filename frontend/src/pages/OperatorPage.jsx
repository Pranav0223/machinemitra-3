import { useEffect, useRef, useState } from 'react'
import { ArrowUpCircle, Check, CheckCircle2, ClipboardCheck, Ear, Keyboard, Lock, LockOpen, MapPin, Mic, MicOff, Pencil,
  PlayCircle, Repeat, RotateCcw, Send, ShieldCheck, Wrench, X } from 'lucide-react'
import { AlarmDisplay, Andon, DangerSign, GateSign, MachineArt, MachineStage, NoEntryIcon, StepDots } from '../components/Machine'
import { api } from '../services/api'
import { speak, stopSpeaking, useSpeechInput } from '../hooks/useSpeech'
import { useApp, useT } from '../appContext'
import { ApprovedBadge, ErrorNote, LangPill, LearnedBadge, MicButton, SourceLink, StatusBadge, fmtTime, tr } from '../components/common'
import { symptomText } from '../components/IncidentRecord'

// Words that mean "go ahead" when a matched card is on screen (start the steps).
const START_WORDS = ['yes', 'start', 'ok', 'okay', 'go', 'అవును', 'సరే', 'మొదలు', 'స్టార్ట్', 'హా', 'हाँ', 'हां', 'ठीक', 'शुरू', 'चलो']
const isStart = (s) => START_WORDS.some((w) => (/^[a-z]+$/.test(w)
  ? new RegExp(`(^|[^a-z])${w}([^a-z]|$)`).test(s.toLowerCase()) : s.includes(w)))
const LISTEN_MS = 10000

export default function OperatorPage() {
  const t = useT()
  const { lang, user, providers, machines } = useApp()
  const serverStt = providers?.speech_to_text === 'sarvam'
  const serverTts = providers?.text_to_speech === 'sarvam'
  const mic = useSpeechInput(lang, serverStt)

  const [phase, setPhase] = useState('listen')   // listen | matched | nocard | step | danger | escalated | working
  const [machineId, setMachineId] = useState('CNC-01')
  const [transcript, setTranscript] = useState('')
  const [source, setSource] = useState('browser')
  const [facts, setFacts] = useState(null)
  const [run, setRun] = useState(null)
  const [error, setError] = useState(null)
  const [busy, setBusy] = useState(false)
  const [typing, setTyping] = useState(false)
  const [typed, setTyped] = useState('')
  const [handsFree, setHandsFree] = useState(true)
  const [hint, setHint] = useState(null)          // short spoken/system note under the step
  const [timedOut, setTimedOut] = useState(false)
  const [editAlarm, setEditAlarm] = useState(null)
  const token = useRef(0)                          // bumps on every screen change, cancels stale auto-listen
  const lastStep = useRef(null)

  useEffect(() => { if (!mic.supported) setTyping(true) }, [mic.supported])
  useEffect(() => () => { token.current++; stopSpeaking() }, [])

  /** Read `text` aloud; when it finishes, open the mic for 10 s (hands-free). */
  async function talkThenListen(text, onHeard) {
    const my = ++token.current
    setTimedOut(false)
    mic.stop()
    await speak(text, lang, serverTts)
    if (my !== token.current || !handsFree || !mic.supported || !onHeard) return
    mic.start(onHeard, { timeoutMs: LISTEN_MS, onSilence: () => setTimedOut(true) })
  }
  const say = (text) => { token.current++; mic.stop(); speak(text, lang, serverTts) }

  // ---------------------------------------------------------------- report
  async function handleReport(text, src) {
    setError(null); setBusy(true); setHint(null)
    setTranscript(text); setSource(src)
    try {
      const f = await api.post('/understand', { text, language: lang, machine_id: machineId })
      setFacts(f)
      if (f.danger_words.length) return createIncident(f, text, src)
      if (!f.alarm_code && !f.symptoms.length) {
        setHint(f.clarification_questions.join(' '))
        return talkThenListen(f.clarification_questions.join(' '), (more, s2) => handleReport(`${text} ${more}`, s2))
      }
      if (f.matched_card) {
        setPhase('matched')
        const c = f.matched_card
        talkThenListen(t('matchedSpeech', { title: c.title, steps: c.steps, gates: c.gates }), onMatchedVoice(text))
      } else {
        setPhase('nocard')
        say(t('noCardSpeech'))
      }
    } catch (e) { setError(e.message) } finally { setBusy(false) }
  }

  // In the matched screen the operator can say "yes" to start or correct a detail by voice.
  const onMatchedVoice = (base) => (heard, src) => {
    if (isStart(heard) && !/\d/.test(heard)) return document.getElementById('mm-start')?.click()
    handleReport(`${heard} ${base}`, src)
  }

  async function createIncident(f = facts, text = transcript, src = source) {
    setError(null); setBusy(true)
    try {
      const out = await api.post('/incidents', {
        machine_id: f.machine_id, language: lang, transcript: text, transcript_source: src,
        alarm_code: f.alarm_code || null, symptoms: f.symptoms,
      })
      setRun(out); lastStep.current = out.step?.index ?? null
      if (out.danger) { setPhase('danger'); say(out.say) }
      else if (out.step) { setPhase('step'); talkThenListen(`${out.step.text}`, onStepVoice) }
      else { setPhase('escalated'); say(out.say) }
    } catch (e) { setError(e.message) } finally { setBusy(false) }
  }

  // ---------------------------------------------------------------- guided steps
  const onStepVoice = (heard) => answer(heard, 'voice')
  const runRef = useRef(null)
  runRef.current = run

  async function answer(utterance, via) {
    const cur = runRef.current
    if (!cur) return
    setError(null); setBusy(true); setHint(null)
    try {
      const out = await api.post(`/incidents/${cur.incident.id}/answer`, { utterance, via })
      const next = { ...cur, ...out, card: cur.card, heard: utterance }
      setRun(next); runRef.current = next
      if (out.danger) { setPhase('danger'); say(out.say); return }
      if (out.done) {
        setPhase(out.incident.status === 'PENDING_VERIFICATION' ? 'working' : 'escalated'); say(out.say); return
      }
      if (out.gate_blocked) { setHint(out.say); talkThenListen(out.say, onStepVoice); return }
      if (out.repeat) { talkThenListen(out.step.text, onStepVoice); return }
      if (out.step.index === lastStep.current) { setHint(out.say); talkThenListen(out.say, onStepVoice); return }  // unclear
      lastStep.current = out.step.index
      talkThenListen(out.step.text, onStepVoice)
    } catch (e) { setError(e.message) } finally { setBusy(false) }
  }

  async function escalate() {
    setBusy(true)
    try {
      const out = await api.post(`/incidents/${run.incident.id}/escalate`, { note: 'Operator escalated during steps' })
      setRun((r) => ({ ...r, ...out, step: null })); setPhase('escalated'); say(out.say)
    } catch (e) { setError(e.message) } finally { setBusy(false) }
  }

  function reset() {
    token.current++; stopSpeaking(); mic.stop()
    setPhase('listen'); setTranscript(''); setFacts(null); setRun(null); setHint(null); setError(null); setTyped(''); setTimedOut(false)
  }

  const step = run?.step
  const card = run?.card || facts?.matched_card
  const micError = mic.error ? t(mic.error) : null
  const alarm = facts?.alarm_code || run?.incident?.alarm_code
  const mid = run?.incident?.machine_id || facts?.machine_id || machineId
  const plan = card?.plan || (step ? Array.from({ length: step.total }, () => ({ kind: 'check' })) : [])

  return (
    <div className="mx-auto max-w-5xl space-y-4">
      {phase === 'listen' && (
        <div className="grid grid-cols-2 gap-3" role="radiogroup" aria-label={t('selectMachine')}>
          {machines.map((m) => (
            <button key={m.id} onClick={() => setMachineId(m.id)} role="radio" aria-checked={machineId === m.id}
              className={`flex items-center gap-3 rounded-2xl border-2 p-2 pr-4 text-left transition ${machineId === m.id ? 'border-teal-600 bg-white shadow-md ring-4 ring-teal-600/15' : 'border-transparent bg-white/60 opacity-75 hover:opacity-100'}`}>
              <span className="mm-blueprint flex h-16 w-24 shrink-0 items-center justify-center rounded-xl sm:h-20 sm:w-28">
                <MachineArt machine={m.id} andon={machineId === m.id ? 'green' : null} className="h-full w-full p-1" /></span>
              <span className="min-w-0"><span className="block text-lg font-extrabold text-slate-900">{m.id}</span>
                <span className="block truncate text-xs text-slate-500">{m.type} · {m.location}</span></span>
            </button>
          ))}
        </div>
      )}

      <ErrorNote error={error} />

      {/* ------------------------------------------------ LISTENING */}
      {phase === 'listen' && (
        <div className="card mm-rise grid overflow-hidden md:grid-cols-[1fr_1.1fr]">
          <MachineStage className="min-h-[240px] !rounded-none" footer={
            <div className="flex items-center justify-between text-xs font-semibold text-slate-300">
              <span>{mid} · {machines.find((m) => m.id === mid)?.location}</span>
              <span className="flex items-center gap-1.5 text-emerald-300"><span className="h-2 w-2 rounded-full bg-emerald-400" />{t('ready')}</span>
            </div>}>
            <MachineArt machine={mid} andon="green" alarm={alarm} className="w-full max-w-md" />
          </MachineStage>
          <div className="flex min-w-0 flex-col p-6 sm:p-8">
            <div className="flex justify-end"><HandsFree on={handsFree} setOn={setHandsFree} /></div>
            <h2 className="text-center text-2xl font-extrabold text-slate-900 sm:text-3xl">{t('tellMe')}</h2>
            <p className="mt-1 text-center text-sm text-slate-500">{t('tellMeSub')}</p>
            <div className="my-6 flex justify-center">
              {mic.supported ? (
                <MicButton size="xl" listening={mic.listening} disabled={busy}
                  label={mic.listening ? t('listeningTapStop') : t('tapToSpeak')}
                  onStart={() => mic.start((txt, src) => handleReport(txt, src))} onStop={mic.stop} />
              ) : <div className="flex items-center gap-2 rounded-lg bg-amber-50 px-3 py-2 text-sm text-amber-900"><MicOff size={16} />{t('errVoiceUnsupported')}</div>}
            </div>
            <div className={`flex min-h-[64px] flex-col items-center justify-center rounded-2xl p-4 text-center text-lg ${mic.listening || transcript ? 'bg-teal-50 text-slate-900 ring-2 ring-teal-200' : 'bg-slate-50 text-slate-400'}`}>
              {mic.listening ? <><Wave />{mic.interim && <span className="mt-2">{mic.interim}</span>}</> : transcript ? `“${transcript}”` : t('transcriptPlaceholder')}
              {transcript && !mic.listening && <div className="mt-2"><LangPill code={facts?.spoken_language} /></div>}
            </div>
            {hint && <p className="mt-3 rounded-xl bg-sky-50 p-3 text-center font-medium text-sky-900">{hint}</p>}
            {micError && <p className="mt-3 text-center text-sm text-amber-800">{micError} {t('typeFallback')}</p>}
            <div className="mt-4 text-center">
              {!typing ? (
                <button className="inline-flex items-center gap-1 text-sm font-medium text-slate-500 underline underline-offset-2" onClick={() => setTyping(true)}>
                  <Keyboard size={14} />{t('typeInstead')}</button>
              ) : (
                <form className="mx-auto flex max-w-xl gap-2" onSubmit={(e) => { e.preventDefault(); typed.trim() && handleReport(typed.trim(), 'manual') }}>
                  <input className="input" value={typed} onChange={(e) => setTyped(e.target.value)} placeholder={t('typePlaceholder')} aria-label={t('typeInstead')} />
                  <button className="btn-primary" disabled={!typed.trim() || busy}><Send size={16} /></button>
                </form>
              )}
            </div>
          </div>
        </div>
      )}

      {/* ------------------------------------------------ MATCHED */}
      {phase === 'matched' && facts?.matched_card && (
        <div className="card mm-rise overflow-hidden">
          <div className="flex flex-wrap items-center gap-3 bg-teal-800 px-6 py-4 text-white">
            <span className="flex h-11 w-11 items-center justify-center rounded-full bg-white/15"><ShieldCheck size={26} /></span>
            <div className="min-w-0 flex-1">
              <div className="text-xs font-bold uppercase tracking-wider text-teal-200">{t('matched')} · {facts.matched_card.id}</div>
              <div className="text-xl font-bold sm:text-2xl">{facts.matched_card.title}</div>
            </div>
            <ApprovedBadge card={facts.matched_card} /><LearnedBadge card={facts.matched_card} />
          </div>
          <div className="grid md:grid-cols-[1fr_1.1fr]">
            <MachineStage className="min-h-[240px] !rounded-none" footer={
              <div className="flex flex-wrap items-center gap-2"><StepDots plan={plan} current={-1} dark />
                <span className="text-xs font-semibold text-slate-300">{t('stepsGates', { steps: facts.matched_card.steps, gates: facts.matched_card.gates })}</span></div>}>
              <MachineArt machine={mid} andon="green" alarm={alarm} highlight={plan[0]?.part} className="w-full max-w-md" />
            </MachineStage>
            <div className="min-w-0 space-y-4 p-6">
              <Slots facts={facts} transcript={transcript} editAlarm={editAlarm} setEditAlarm={setEditAlarm}
                onAlarm={(code) => handleReport(`alarm ${code} ${transcript}`, source)} />
              <SourceLink card={facts.matched_card} />
              {facts.repeat_count_7d > 0 && <p className="flex items-center gap-2 rounded-xl bg-amber-50 px-3 py-2 text-sm font-semibold text-amber-900"><Repeat size={16} />{t('repeatWarning', { n: facts.repeat_count_7d, machine: facts.machine_id })}</p>}
              <ListenStrip mic={mic} timedOut={timedOut} prompt={t('sayYesToStart')} />
              <div className="grid gap-3 sm:grid-cols-[1fr_auto]">
                <button id="mm-start" className="btn-primary min-h-[60px] text-lg shadow-lg shadow-teal-900/20" disabled={busy} onClick={() => createIncident()}>
                  <PlayCircle />{t('startSteps')}</button>
                <button className="btn-ghost min-h-[60px]" onClick={reset} title={t('sayAgain')}><RotateCcw size={18} /><span className="sm:hidden">{t('sayAgain')}</span></button>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* ------------------------------------------------ NO CARD */}
      {phase === 'nocard' && facts && (
        <div className="card mm-rise grid overflow-hidden border-2 border-red-200 md:grid-cols-[1fr_1.1fr]">
          <MachineStage className="min-h-[240px] !rounded-none">
            <MachineArt machine={mid} andon="red" alarm={alarm} className="w-full max-w-md" />
          </MachineStage>
          <div className="min-w-0 space-y-4 p-6">
            <div className="flex items-center gap-3">
              <span className="flex h-12 w-12 items-center justify-center rounded-full bg-red-100 text-red-700"><Wrench /></span>
              <div><div className="text-xl font-bold text-red-900">{t('noCardTitle')}</div><p className="text-sm text-red-900/80">{t('noCardBody')}</p></div>
            </div>
            <Slots facts={facts} transcript={transcript} editAlarm={editAlarm} setEditAlarm={setEditAlarm}
              onAlarm={(code) => handleReport(`alarm ${code} ${transcript}`, source)} />
            <p className="text-xs text-slate-500">{t('noAiAdvice')}</p>
            <div className="grid gap-3 sm:grid-cols-[1fr_auto]">
              <button className="btn min-h-[60px] bg-red-700 text-lg text-white hover:bg-red-800" disabled={busy} onClick={() => createIncident()}>
                <Send />{t('sendToEngineer')}</button>
              <button className="btn-ghost min-h-[60px]" onClick={reset}><RotateCcw size={18} />{t('sayAgain')}</button>
            </div>
          </div>
        </div>
      )}

      {/* ------------------------------------------------ GUIDED STEP / SAFETY GATE */}
      {phase === 'step' && step && (
        <div key={step.index} className={`card mm-rise overflow-hidden ${step.kind === 'gate' ? 'ring-4 ring-amber-400' : ''}`}>
          {step.kind === 'gate' && <div className="mm-hazard h-2.5" />}
          <div className="flex flex-wrap items-center gap-3 bg-slate-900 px-5 py-3 text-sm text-slate-300">
            <StepDots plan={plan} current={step.index} dark />
            <span className="ml-auto hidden text-xs sm:inline">{card?.id} · {run.incident.id}{step.source_page ? ` · ${t('pageShort')} ${step.source_page}` : ''}</span>
            <HandsFree on={handsFree} setOn={setHandsFree} dark />
          </div>
          <div className="grid md:grid-cols-[1.05fr_1fr]">
            <MachineStage className="min-h-[260px] !rounded-none" footer={<>
              {step.part && <div className={`inline-flex items-center gap-2 rounded-full px-3 py-1.5 text-sm font-bold ${step.kind === 'gate' ? 'bg-amber-400 text-slate-900' : 'bg-teal-400 text-slate-900'}`}>
                <MapPin size={16} />{t('lookHere')}: {t(`part_${step.part}`)}</div>}
              {run.warning && <div className="flex items-center gap-2 text-xs font-semibold text-red-200"><NoEntryIcon size={16} />{run.warning}</div>}
            </>}>
              <MachineArt machine={mid} alarm={alarm} highlight={step.part} tone={step.kind === 'gate' ? 'amber' : 'teal'}
                andon={step.kind === 'gate' ? 'amber' : 'green'} className="w-full max-w-md" />
            </MachineStage>
            <div className="flex min-w-0 flex-col gap-4 p-6 sm:p-7">
              {step.kind === 'gate' ? (
                <div className="flex items-center gap-3">
                  <GateSign part={step.part} size={56} />
                  <div><div className="text-lg font-black uppercase tracking-wide text-amber-700">{t('safetyGate')}</div>
                    <div className="text-xs font-semibold text-amber-800/80">{t('gateRule', { rule: step.rule || 'SR' })}</div></div>
                </div>
              ) : <div className="text-xs font-bold uppercase tracking-wider text-slate-400">{t('stepOf', { n: step.index + 1, total: step.total })}</div>}
              <p className="text-2xl font-semibold leading-snug text-slate-900">{step.text}</p>
              {step.translation_pending && <p className="text-xs font-medium text-slate-500">{t('trPending')}</p>}
              {step.kind === 'gate' && (
                <div className="rounded-2xl border-2 border-dashed border-amber-400 bg-amber-50 p-4 text-center">
                  <div className="text-xs font-bold uppercase tracking-wider text-amber-800">{t('sayExactly')}</div>
                  <div className="mt-1 text-3xl font-black text-amber-900">“{step.say}”</div>
                  <div className="mt-1 text-xs text-amber-900/70">{t('gateNotYes')}</div>
                </div>
              )}
              {hint && <p className={`rounded-xl p-3 font-medium ${run.gate_blocked ? 'bg-amber-100 text-amber-950' : 'bg-sky-50 text-sky-900'}`}>
                {run.heard && <span className="mr-1 text-slate-500">“{run.heard}” →</span>}{hint}</p>}
              <ListenStrip mic={mic} timedOut={timedOut} prompt={step.kind === 'gate' ? t('sayPhrase', { phrase: step.say }) : t('sayAnswers')} />
              <div className="mt-auto flex items-end gap-3">
                <MicButton size="md" listening={mic.listening} disabled={busy} label={t('answerByVoice')}
                  onStart={() => { stopSpeaking(); mic.start(onStepVoice, { timeoutMs: LISTEN_MS, onSilence: () => setTimedOut(true) }) }} onStop={mic.stop} />
                {step.kind === 'gate' ? (
                  <button className="btn min-h-[76px] flex-1 flex-col !gap-1 rounded-2xl bg-amber-500 text-base text-white shadow-lg shadow-amber-900/20 hover:bg-amber-600" disabled={busy} onClick={() => answer(step.say, 'button')}>
                    <LockOpen size={28} />{t('tapConfirm', { phrase: step.say })}</button>
                ) : (<>
                  <BigAnswer tone="yes" disabled={busy} onClick={() => answer('yes', 'button')} label={t('btnDone')} />
                  <BigAnswer tone="no" disabled={busy} onClick={() => answer('no', 'button')} label={t('btnDidntWork')} />
                </>)}
              </div>
              <div className="flex flex-wrap justify-between gap-2 border-t border-slate-100 pt-3">
                <button className="inline-flex items-center gap-1.5 text-sm font-semibold text-slate-600 hover:text-slate-900" disabled={busy} onClick={() => talkThenListen(step.text, onStepVoice)}><RotateCcw size={16} />{t('btnRepeat')}</button>
                <button className="inline-flex items-center gap-1.5 text-sm font-semibold text-red-700 hover:text-red-900" disabled={busy} onClick={escalate}><ArrowUpCircle size={16} />{t('escalateNow')}</button>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* ------------------------------------------------ DANGER */}
      {phase === 'danger' && run && (
        <div className="mm-rise overflow-hidden rounded-3xl bg-red-700 text-white shadow-2xl">
          <div className="mm-hazard h-3 opacity-90" />
          <div className="grid items-center gap-6 p-8 sm:grid-cols-[auto_1fr] sm:p-10">
            <div className="mx-auto flex flex-col items-center gap-3">
              <span className="flex h-40 w-40 items-center justify-center rounded-full bg-white shadow-xl"><DangerSign size={112} /></span>
              <Andon state="red" />
            </div>
            <div>
              <div className="text-5xl font-black uppercase tracking-tight sm:text-6xl">{t('dangerTitle')}</div>
              <div className="mt-1 text-2xl font-semibold text-red-100">{t('dangerSub')}</div>
              <div className="mt-5 inline-flex flex-wrap items-center gap-2 rounded-2xl bg-red-900/50 px-4 py-3 text-lg">
                <Ear size={20} />{t('dangerHeard')} <b className="rounded-lg bg-white px-2.5 py-0.5 text-red-800">{(run.danger || []).join(', ')}</b>
              </div>
              <p className="mt-4 text-lg leading-relaxed text-red-50">{run.say}</p>
              <p className="mt-2 text-xs text-red-200">{t('dangerSkipped', { id: run.incident?.id || '' })}</p>
            </div>
          </div>
          <div className="px-8 pb-8 sm:px-10"><button className="btn min-h-[56px] w-full bg-white text-lg text-red-800 hover:bg-red-50" onClick={reset}><Mic />{t('newReport')}</button></div>
        </div>
      )}

      {/* ------------------------------------------------ ESCALATED / WORKING */}
      {(phase === 'escalated' || phase === 'working') && run && (
        <SentRecord id={run.incident.id} working={phase === 'working'} say={run.say} onNew={reset} />
      )}

      {phase === 'listen' && <MyIncidents user={user} />}
    </div>
  )
}

function Wave() {
  return <span className="mm-wave flex h-8 items-center gap-1 text-teal-600" aria-hidden>
    {[0, 1, 2, 3, 4, 5, 6].map((i) => <span key={i} className="h-8" style={{ animationDelay: `${i * 0.12}s` }} />)}</span>
}

function BigAnswer({ tone, onClick, disabled, label }) {
  const yes = tone === 'yes'
  return (
    <button type="button" disabled={disabled} onClick={onClick}
      className={`flex min-h-[76px] flex-1 flex-col items-center justify-center gap-1 rounded-2xl px-2 text-sm font-bold shadow-lg transition active:scale-[.97] disabled:opacity-40
        ${yes ? 'bg-teal-600 text-white shadow-teal-900/20 hover:bg-teal-700' : 'border-2 border-red-200 bg-white text-red-700 shadow-red-900/5 hover:bg-red-50'}`}>
      {yes ? <Check size={30} strokeWidth={3} /> : <X size={30} strokeWidth={3} />}<span className="leading-tight">{label}</span>
    </button>
  )
}

function HandsFree({ on, setOn, dark }) {
  const t = useT()
  return (
    <button type="button" onClick={() => setOn(!on)} title={t('handsFreeHelp')}
      className={`inline-flex items-center gap-1 rounded-full px-2.5 py-1 text-xs font-semibold ${on ? (dark ? 'bg-white/15 text-white' : 'bg-teal-100 text-teal-900') : (dark ? 'bg-black/20 text-white/60' : 'bg-slate-100 text-slate-500')}`}>
      <Ear size={13} />{on ? t('handsFreeOn') : t('handsFreeOff')}
    </button>
  )
}

function ListenStrip({ mic, timedOut, prompt }) {
  const t = useT()
  if (mic.listening) return (
    <div className="flex items-center gap-3 rounded-xl bg-teal-50 px-4 py-2.5 text-teal-900">
      <span className="mm-wave flex h-5 items-center gap-0.5 text-teal-600">{[0, 1, 2, 3].map((i) => <span key={i} className="h-5 !w-1" style={{ animationDelay: `${i * 0.15}s` }} />)}</span>
      <span className="font-semibold">{t('listeningNow')}</span><span className="truncate text-teal-800">{mic.interim || prompt}</span>
    </div>
  )
  if (timedOut || mic.error) return <div className="rounded-xl bg-slate-100 px-4 py-2.5 text-center text-sm text-slate-600">{mic.error ? t(mic.error) : t('notHeard')} {t('tapMicOrButtons')}</div>
  return null
}

/** What the system understood; the operator corrects by voice ("say again") or by editing the alarm. */
function Slots({ facts, transcript, editAlarm, setEditAlarm, onAlarm }) {
  const t = useT()
  return (
    <div className="space-y-3">
      <div className="flex items-start gap-2">
        <span className="mt-1 flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-slate-900 text-white"><Mic size={14} /></span>
        <p className="rounded-2xl rounded-tl-sm bg-slate-100 px-3 py-2 text-slate-800">“{transcript}” <LangPill code={facts.spoken_language} /></p>
      </div>
      <div className="flex flex-wrap items-center gap-2">
        <span className="rounded-xl bg-slate-900 px-3 py-2 text-sm font-bold text-white">{facts.machine_id}</span>
        {editAlarm === null ? (
          <button className="group inline-flex items-center gap-1" onClick={() => setEditAlarm(facts.alarm_code || '')} title={t('alarm')}>
            {facts.alarm_code ? <AlarmDisplay code={facts.alarm_code} size="sm" />
              : <span className="rounded-xl border-2 border-dashed border-slate-300 px-3 py-1.5 text-sm text-slate-400">{t('alarm')}: {t('noneHeard')}</span>}
            <Pencil size={14} className="text-slate-400 group-hover:text-slate-700" /></button>
        ) : (
          <form className="flex gap-1" onSubmit={(e) => { e.preventDefault(); const v = editAlarm; setEditAlarm(null); v && onAlarm(v) }}>
            <input autoFocus inputMode="numeric" className="input !w-28 !py-1 text-lg font-bold" aria-label={t('alarm')} value={editAlarm} onChange={(e) => setEditAlarm(e.target.value.replace(/\D/g, '').slice(0, 5))} />
            <button className="btn-primary !px-2"><CheckCircle2 size={16} /></button>
            <button type="button" className="btn-ghost !px-2" onClick={() => setEditAlarm(null)}><X size={16} /></button>
          </form>
        )}
        {facts.symptoms.map((s) => <span key={s} className="rounded-xl bg-amber-100 px-3 py-2 text-sm font-semibold text-amber-900">{t(`sym_${s}`)}</span>)}
      </div>
      <p className="text-xs text-slate-400">{t('correctByVoice')}</p>
    </div>
  )
}

/** After escalation: exactly what the engineer received, with live acknowledgement status. */
function SentRecord({ id, working, say, onNew }) {
  const t = useT()
  const { lang } = useApp()
  const [inc, setInc] = useState(null)
  useEffect(() => {
    let live = true
    const load = () => api.get(`/incidents/${id}`).then((x) => live && setInc(x)).catch(() => {})
    load(); const h = setInterval(load, 4000)
    return () => { live = false; clearInterval(h) }
  }, [id])
  if (!inc) return <div className="card p-6 text-slate-500">…</div>
  const card = inc.fault_card
  const stepOf = (sid) => card?.steps?.find((s) => s.id === sid)
  const stepText = (sid, fb) => tr(stepOf(sid)?.text, lang) || fb
  const ack = [...inc.history].reverse().find((h) => h.to_status === 'ACKNOWLEDGED')
  const resolved = ['RESOLVED', 'HANDED_OVER'].includes(inc.status)
  const fixing = resolved || inc.status === 'IN_PROGRESS'
  const reason = [...inc.history].reverse().find((h) => ['danger', 'no_card', 'check_failed', 'fault_persists', 'manual_escalation', 'machine_working'].includes(h.code))
  const reasonText = reason ? t(`why_${reason.code}`, { step: stepText(reason.meta?.step, ''), words: (reason.meta?.words || []).join(', ') }) : ''
  const failedPart = reason && reason.code !== 'machine_working' ? stepOf(reason.meta?.step)?.part : null
  const stages = [['stage_sent', Send, true], ['stage_ack', ClipboardCheck, !!ack || resolved], ['stage_fixing', Wrench, fixing], ['stage_resolved', CheckCircle2, resolved]]
  const cur = stages.findIndex((s) => !s[2])
  return (
    <div className="card mm-rise overflow-hidden">
      <div className={`flex flex-wrap items-center gap-4 px-6 py-5 text-white ${working ? 'bg-teal-800' : 'bg-red-700'}`}>
        <Andon state={working ? 'green' : 'red'} />
        <div className="min-w-0 flex-1"><div className="text-2xl font-bold">{working ? t('workingTitle') : t('sentTitle')}</div>
          <div className="text-white/85">{inc.id} · {inc.machine_id}</div></div>
        <StatusBadge status={inc.status} />
        <p className="w-full text-base text-white/90">{say}</p>
      </div>
      {/* live progress: sent → acknowledged → fixing → resolved */}
      <div className="border-b border-slate-100 px-6 py-5">
        <ol className="flex items-center">
          {stages.map(([key, Icon, done], i) => (
            <li key={key} className="flex flex-1 items-center last:flex-none">
              <div className="flex flex-col items-center gap-1.5">
                <span className={`flex h-11 w-11 items-center justify-center rounded-full ${done ? 'bg-teal-600 text-white' : i === cur ? 'bg-amber-100 text-amber-700 ring-4 ring-amber-200 animate-pulse' : 'bg-slate-100 text-slate-400'}`}><Icon size={20} /></span>
                <span className={`text-xs font-bold ${done ? 'text-teal-800' : i === cur ? 'text-amber-800' : 'text-slate-400'}`}>{t(key)}</span>
              </div>
              {i < stages.length - 1 && <span className={`mx-2 mb-5 h-1 flex-1 rounded ${stages[i + 1][2] ? 'bg-teal-500' : 'bg-slate-200'}`} />}
            </li>
          ))}
        </ol>
        <div className="mt-3 text-center text-sm font-semibold text-slate-600">
          {resolved ? t('engResolved', { who: inc.resolved_by }) : ack ? t('engAcked', { who: ack.actor, time: fmtTime(ack.at, lang) }) : t('engWaiting')}
          <span className="ml-2 text-xs font-normal text-slate-400">· {t('liveUpdates')}</span></div>
      </div>
      <div className="grid md:grid-cols-[1fr_1.1fr]">
        <MachineStage className="min-h-[220px] !rounded-none" footer={failedPart && (
          <div className="inline-flex items-center gap-2 rounded-full bg-red-400 px-3 py-1.5 text-sm font-bold text-slate-900"><MapPin size={16} />{t('failedAt')}: {t(`part_${failedPart}`)}</div>)}>
          <MachineArt machine={inc.machine_id} alarm={inc.alarm_code} highlight={failedPart} tone="red" andon={working ? 'green' : 'red'} className="w-full max-w-md" />
        </MachineStage>
        <div className="min-w-0 space-y-4 p-6">
          <div className="label">{t('whatWasSent')}</div>
          <div className="flex items-start gap-2">
            <span className="mt-1 flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-slate-900 text-white"><Mic size={14} /></span>
            <p className="rounded-2xl rounded-tl-sm bg-slate-100 px-3 py-2 text-slate-800">“{inc.transcript}” <LangPill code={inc.spoken_language || inc.language} /></p>
          </div>
          <div className="rounded-xl bg-red-50 px-3 py-2 text-sm font-semibold text-red-900">{reasonText}</div>
          {inc.checks.length > 0 ? (
            <ol className="space-y-1.5 text-sm">{inc.checks.map((c, i) => {
              const ok = c.answer === 'yes', gate = c.kind === 'gate', bad = ['no', 'safety_stop'].includes(c.answer)
              return (
                <li key={c.id} className="flex items-center gap-2">
                  <span className={`flex h-6 w-6 shrink-0 items-center justify-center rounded-full ${ok ? 'bg-teal-600 text-white' : gate ? 'bg-amber-400 text-slate-900' : bad ? 'bg-red-600 text-white' : 'bg-slate-300'}`}>
                    {ok ? <Check size={14} strokeWidth={3} /> : gate ? (c.answer === 'confirmed' ? <LockOpen size={12} /> : <Lock size={12} />) : <X size={14} strokeWidth={3} />}</span>
                  <span className={`min-w-0 flex-1 truncate ${bad ? 'font-semibold text-red-800' : 'text-slate-700'}`} title={stepText(c.step_id, c.step_text)}>{stepText(c.step_id, c.step_text)}</span>
                  <span className="text-xs tabular-nums text-slate-400">{fmtTime(c.at, lang)}</span>
                </li>)
            })}</ol>) : <p className="text-sm text-slate-500">{t('noStepsTried')}</p>}
          <button className="btn-primary min-h-[56px] w-full text-lg" onClick={onNew}><Mic />{t('newReport')}</button>
        </div>
      </div>
    </div>
  )
}

function MyIncidents({ user }) {
  const t = useT()
  const { openRecord, lang } = useApp()
  const [list, setList] = useState([])
  useEffect(() => { api.get('/incidents').then((l) => setList(l.filter((i) => i.reporter === user.name).slice(0, 5))).catch(() => {}) }, [user.name])
  if (!list.length) return null
  return (
    <div className="card p-4">
      <div className="label mb-2">{t('myIncidents', { who: user.name })}</div>
      <ul className="divide-y divide-slate-100">
        {list.map((i) => (
          <li key={i.id}><button className="flex w-full items-center gap-3 py-2.5 text-left text-sm hover:bg-slate-50" onClick={() => openRecord(i.id)}>
            <b className="text-teal-800">{i.id}</b><span className="text-slate-600">{i.machine_id}{i.alarm_code ? ` · ${t('alarm')} ${i.alarm_code}` : ` · ${symptomText(t, i.symptoms)}`}</span>
            <span className="ml-auto text-xs text-slate-400">{fmtTime(i.created_at, lang)}</span><StatusBadge status={i.status} />
          </button></li>
        ))}
      </ul>
    </div>
  )
}
