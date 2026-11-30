import { useEffect, useMemo, useState } from 'react'
import { ChevronLeft, ChevronRight, ClipboardList, Cpu, FileText, GraduationCap, HardHat, Home, LayoutDashboard, Mic,
  Info, PlayCircle, RotateCcw, Settings2, Users, X } from 'lucide-react'
import { api, setActor } from './services/api'
import { LANGS, t as translate } from './i18n/strings'
import { AppCtx } from './appContext'
import { Modal } from './components/common'
import { IncidentRecordModalBody } from './components/IncidentRecord'
import HomePage from './pages/HomePage'
import OperatorPage from './pages/OperatorPage'
import EngineerPage from './pages/EngineerPage'
import SupervisorPage from './pages/SupervisorPage'
import CardsPage from './pages/CardsPage'
import HandoverPage from './pages/HandoverPage'
import DocumentsPage from './pages/DocumentsPage'

// Each role only sees the screens it can use. The server enforces the same rules.
const ROLE_TABS = {
  operator: [{ id: 'operator', icon: Mic, label: 'tabReport' }, { id: 'handover', icon: ClipboardList, label: 'tabHandover' }],
  engineer: [{ id: 'engineer', icon: HardHat, label: 'tabQueue' }, { id: 'handover', icon: ClipboardList, label: 'tabHandover' }],
  supervisor: [
    { id: 'dashboard', icon: LayoutDashboard, label: 'tabDashboard' }, { id: 'cards', icon: GraduationCap, label: 'tabCards' },
    { id: 'manuals', icon: FileText, label: 'tabManuals' }, { id: 'handover', icon: ClipboardList, label: 'tabHandover' },
  ],
}
const PAGES = { operator: OperatorPage, engineer: EngineerPage, dashboard: SupervisorPage, cards: CardsPage, manuals: DocumentsPage, handover: HandoverPage }

// The 3-minute demo walkthrough. It only switches user and screen; every result comes from the real backend.
const WALK = [
  { user: 'Lakshmi', tab: 'operator' }, { user: 'Lakshmi', tab: 'operator' }, { user: 'Lakshmi', tab: 'operator' },
  { user: 'Lakshmi', tab: 'operator' }, { user: 'Ravi Kumar', tab: 'engineer' }, { user: 'Anita Sharma', tab: 'cards' },
  { user: 'Lakshmi', tab: 'operator' }, { user: 'Lakshmi', tab: 'handover' },
]

export default function App() {
  const [health, setHealth] = useState(null)
  const [users, setUsers] = useState([])
  const [user, setUser] = useState({ name: 'Lakshmi', role: 'operator', language: 'te' })
  const [lang, setLang] = useState('te')
  const [view, setView] = useState('home')
  const [machines, setMachines] = useState([])
  const [documents, setDocuments] = useState([])
  const [error, setError] = useState(null)
  const [record, setRecord] = useState(null)
  const [walk, setWalk] = useState(null)          // index into WALK, or null
  const [nonce, setNonce] = useState(0)           // remount pages after a demo reset
  const t = (k, v) => translate(k, lang, v)

  const reloadDocs = () => api.get('/documents').then(setDocuments)
  useEffect(() => {
    Promise.all([api.get('/health').then(setHealth), api.get('/users').then((r) => setUsers(r.users)),
      api.get('/machines').then(setMachines), reloadDocs()]).catch(() => setError('backend'))
  }, [])
  useEffect(() => { document.documentElement.lang = lang }, [lang])

  const openAs = (u, tab) => {
    if (!u) return
    setUser(u); setActor(u); setLang(u.language)
    setView(tab || ROLE_TABS[u.role][0].id)
  }
  const goWalk = (i) => {
    setWalk(i)
    if (i == null) return
    const s = WALK[i]
    const u = users.find((x) => x.name === s.user)
    if (u && (u.name !== user.name || view !== s.tab)) openAs(u, s.tab)
  }

  const ctx = useMemo(() => ({ lang, user, providers: health?.providers, machines, documents, reloadDocs, openRecord: setRecord }),
    [lang, user, health, machines, documents])
  const tabs = ROLE_TABS[user.role]
  const Page = PAGES[view]

  return (
    <AppCtx.Provider value={ctx}>
      <div className="min-h-screen">
        <div className="no-print bg-amber-100 py-1 text-center text-xs font-semibold text-amber-950">{t('demoBanner', { plant: health?.plant || '…' })}</div>
        <header className="no-print bg-[#14202B] text-white">
          <div className="mx-auto flex max-w-7xl flex-wrap items-center gap-x-4 gap-y-2 px-4 py-2.5">
            <button className="flex items-center gap-2.5" onClick={() => setView('home')} aria-label={t('howItWorks')}>
              <img src="/logo.svg" alt="" className="h-9 w-9" />
              <div className="text-left"><div className="text-lg font-bold leading-tight">MachineMitra</div>
                <div className="hidden text-[11px] text-teal-300 sm:block">{t('tagline')}</div></div>
            </button>
            {view !== 'home' && (
              <nav className="flex gap-1 overflow-x-auto">
                {tabs.map(({ id, icon: Icon, label }) => (
                  <button key={id} onClick={() => setView(id)}
                    className={`flex shrink-0 items-center gap-1.5 rounded-lg px-3 py-2 text-sm font-semibold ${view === id ? 'bg-teal-700 text-white' : 'text-slate-300 hover:bg-white/10 hover:text-white'}`}>
                    <Icon size={16} />{t(label)}
                  </button>
                ))}
              </nav>
            )}
            <div className="ml-auto flex flex-wrap items-center gap-2">
              {view !== 'home' && <button className="hidden items-center gap-1 rounded-lg px-2 py-1.5 text-sm text-slate-300 hover:bg-white/10 md:flex" onClick={() => setView('home')}><Home size={15} />{t('howItWorks')}</button>}
              <button onClick={() => goWalk(walk == null ? 0 : null)}
                className={`flex items-center gap-1 rounded-lg px-2.5 py-1.5 text-sm font-semibold ${walk != null ? 'bg-amber-500 text-white' : 'bg-white/10 hover:bg-white/20'}`}>
                <PlayCircle size={15} />{t('walkthrough')}</button>
              <label className="flex items-center gap-1 rounded-lg bg-white/10 pl-2 text-xs text-slate-300">
                <Users size={14} /><span className="hidden sm:inline">{t('demoSwitch')}</span>
                <select className="rounded-lg bg-transparent px-1 py-1.5 text-sm font-semibold text-white" value={user.name}
                  onChange={(e) => openAs(users.find((u) => u.name === e.target.value))} aria-label={t('demoSwitch')}>
                  {users.map((u) => <option key={u.name} value={u.name} className="text-slate-900">{u.name} · {t(u.role)}</option>)}
                </select>
              </label>
              <select className="rounded-lg bg-white/10 px-2 py-1.5 text-sm font-semibold" value={lang} onChange={(e) => setLang(e.target.value)} aria-label={t('language')}>
                {LANGS.map((l) => <option key={l.code} value={l.code} className="text-slate-900">{l.label}</option>)}
              </select>
              <SystemMenu t={t} health={health} onReset={() => { setRecord(null); setNonce((n) => n + 1); reloadDocs() }} />
            </div>
          </div>
        </header>

        <main className="mx-auto max-w-7xl px-4 py-6">
          {error && <div className="mb-4 rounded-lg bg-red-50 p-3 text-sm text-red-800">{t('backendDown')}</div>}
          {view === 'home'
            ? <HomePage users={users} openAs={openAs} startDemo={() => goWalk(0)} />
            : <Page key={`${view}-${user.name}-${nonce}`} goto={setView} />}
        </main>

        {record && <Modal wide onClose={() => setRecord(null)}><IncidentRecordModalBody id={record} /></Modal>}
        {walk != null && <Walkthrough t={t} i={walk} go={goWalk} />}
      </div>
    </AppCtx.Provider>
  )
}

function SystemMenu({ t, health, onReset }) {
  const [open, setOpen] = useState(false)
  const [confirm, setConfirm] = useState(false)
  const [done, setDone] = useState(false)
  const p = health?.providers
  const reset = async () => { await api.post('/demo/reset'); setConfirm(false); setDone(true); onReset(); setTimeout(() => setDone(false), 2500) }
  return (
    <div className="relative">
      <button className="flex items-center gap-1 rounded-lg bg-white/10 px-2.5 py-1.5 text-sm hover:bg-white/20" onClick={() => setOpen(!open)} aria-expanded={open}>
        <Settings2 size={15} />{t('system')}</button>
      {open && (
        <div className="fixed inset-x-4 top-28 z-30 rounded-2xl sm:absolute sm:inset-x-auto sm:right-0 sm:top-auto sm:mt-2 sm:w-80 bg-white p-4 text-sm text-slate-800 shadow-xl ring-1 ring-slate-200">
          <div className="mb-2 flex items-center gap-2 font-bold"><Cpu size={16} />{t('systemTitle')}</div>
          <dl className="space-y-2">
            <div><dt className="text-xs font-semibold uppercase text-slate-400">{t('sysSpeech')}</dt><dd>{p?.speech_to_text === 'sarvam' ? t('sysSpeechSarvam') : t('sysSpeechBrowser')}</dd></div>
            <div><dt className="text-xs font-semibold uppercase text-slate-400">{t('sysGuidance')}</dt><dd>{t('sysGuidanceVal')}</dd></div>
            <div><dt className="text-xs font-semibold uppercase text-slate-400">{t('sysSearch')}</dt><dd>{t('sysSearchVal')}</dd></div>
            <div><dt className="text-xs font-semibold uppercase text-slate-400">{t('sysLlm')}</dt><dd>{p?.llm === 'enabled' ? t('sysLlmOn') : t('sysLlmOff')}</dd></div>
            <div><dt className="text-xs font-semibold uppercase text-slate-400">{t('sysPlant')}</dt><dd>{health?.plant} · {t('shift')} {health?.shift}</dd></div>
          </dl>
          <div className="mt-4 border-t border-slate-100 pt-3">
            {!confirm ? (
              <button className="btn-ghost w-full" onClick={() => setConfirm(true)}><RotateCcw size={15} />{t('resetDemo')}</button>
            ) : (
              <div className="space-y-2"><p className="text-xs text-slate-600">{t('resetConfirm')}</p>
                <div className="flex gap-2"><button className="btn-primary flex-1" onClick={reset}>{t('resetYes')}</button>
                  <button className="btn-ghost" onClick={() => setConfirm(false)}>{t('cancel')}</button></div></div>
            )}
            {done && <p className="mt-2 text-xs font-semibold text-teal-700">{t('resetDone')}</p>}
          </div>
        </div>
      )}
    </div>
  )
}

function Walkthrough({ t, i, go }) {
  const [min, setMin] = useState(false)
  const [tip, setTip] = useState(false)
  if (min) return (
    <button className="no-print fixed bottom-4 left-4 z-30 flex items-center gap-2 rounded-full bg-amber-500 px-4 py-2 text-sm font-bold text-white shadow-lg" onClick={() => setMin(false)}>
      <PlayCircle size={16} />{i + 1}/{WALK.length} {t(`w${i + 1}`)}</button>
  )
  return (
    <div className="no-print fixed bottom-4 left-4 z-30 w-[min(300px,calc(100vw-2rem))] overflow-hidden rounded-2xl bg-slate-900 text-white shadow-2xl">
      <div className="flex items-center gap-2 bg-amber-500 px-4 py-2 text-xs font-bold uppercase tracking-wider">
        <PlayCircle size={14} />{t('walkthrough')} · {i + 1}/{WALK.length}
        <button className="ml-auto opacity-80 hover:opacity-100" onClick={() => setMin(true)} aria-label="minimise">—</button>
        <button className="opacity-80 hover:opacity-100" onClick={() => go(null)} aria-label="close"><X size={14} /></button>
      </div>
      <div className="flex h-1 bg-slate-700">{WALK.map((_, k) => <div key={k} className={`flex-1 border-r border-slate-900 ${k <= i ? 'bg-amber-400' : ''}`} />)}</div>
      <div className="space-y-2 p-4">
        <div className="flex items-start gap-2">
          <div className="flex-1 text-base font-bold">{t(`w${i + 1}`)}</div>
          <button className={`flex h-6 w-6 shrink-0 items-center justify-center rounded-full text-xs font-black ${tip ? 'bg-amber-400 text-slate-900' : 'bg-white/10 text-slate-300 hover:bg-white/20'}`}
            onClick={() => setTip(!tip)} aria-expanded={tip} title={t('tipShow')}><Info size={14} /></button>
        </div>
        {tip && <div className="text-sm leading-relaxed text-slate-300">{t(`w${i + 1}h`)}</div>}
        <div className="flex gap-2 pt-1">
          <button className="btn !bg-white/10 text-white hover:!bg-white/20" disabled={i === 0} onClick={() => go(i - 1)}><ChevronLeft size={16} /></button>
          {i < WALK.length - 1
            ? <button className="btn flex-1 bg-amber-500 text-white hover:bg-amber-600" onClick={() => go(i + 1)}>{t('next')}: {t(`w${i + 2}`)}<ChevronRight size={16} /></button>
            : <button className="btn flex-1 bg-teal-600 text-white" onClick={() => go(null)}>{t('finish')}</button>}
        </div>
      </div>
    </div>
  )
}
