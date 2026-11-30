import { ArrowRight, BadgeCheck, BookOpen, ClipboardList, GraduationCap, Hand, HardHat, LayoutDashboard, Languages,
  Lock, Mic, PlayCircle, Undo2, Wrench } from 'lucide-react'
import { useT } from '../appContext'
import { MachineArt, MachineStage } from '../components/Machine'

const LOOP = [
  { icon: Mic, key: 'loop1', who: 'operator' },
  { icon: BadgeCheck, key: 'loop2', who: 'operator' },
  { icon: Lock, key: 'loop3', who: 'operator', gate: true },
  { icon: ArrowRight, key: 'loop4', who: 'operator', red: true },
  { icon: Wrench, key: 'loop5', who: 'engineer' },
  { icon: GraduationCap, key: 'loop6', who: 'supervisor' },
  { icon: ClipboardList, key: 'loop7', who: 'all' },
]

export default function HomePage({ users, openAs, startDemo }) {
  const t = useT()
  const roles = [
    { role: 'operator', icon: Mic, user: users.find((u) => u.role === 'operator' && u.name === 'Lakshmi') },
    { role: 'engineer', icon: HardHat, user: users.find((u) => u.role === 'engineer') },
    { role: 'supervisor', icon: LayoutDashboard, user: users.find((u) => u.role === 'supervisor') },
  ]
  return (
    <div className="space-y-10 pb-10">
      <section className="grid items-center gap-10 pt-4 lg:grid-cols-[1.1fr_1fr]">
        <div>
          <p className="text-sm font-bold uppercase tracking-[0.18em] text-teal-700">{t('homeKicker')}</p>
          <h1 className="mt-2 text-4xl font-extrabold leading-tight tracking-tight text-slate-900 sm:text-5xl">{t('homeTitle')}</h1>
          <p className="mt-4 max-w-xl text-lg text-slate-600">{t('homeLine')}</p>
          <div className="mt-6 flex flex-wrap gap-3">
            <button className="btn-primary min-h-[56px] px-6 text-lg" onClick={startDemo}><PlayCircle />{t('startDemo')}</button>
            <button className="btn-ghost min-h-[56px] px-5" onClick={() => openAs(roles[0].user)}><Mic size={18} />{t('openOperator')}</button>
          </div>
        </div>
        <div className="relative">
          <MachineStage className="aspect-[4/3] shadow-2xl ring-1 ring-black/10">
            <MachineArt machine="CNC-01" alarm="204" highlight="isolator" tone="amber" andon="amber" className="w-full" />
          </MachineStage>
          <div className="absolute -left-3 top-6 mm-rise flex items-center gap-2 rounded-2xl rounded-bl-sm bg-white px-3 py-2 text-sm font-semibold text-slate-800 shadow-xl ring-1 ring-slate-200 sm:-left-6">
            <span className="flex h-7 w-7 items-center justify-center rounded-full bg-teal-700 text-white"><Mic size={14} /></span>
            <span>“…alarm 204 వస్తోంది”</span></div>
          <div className="absolute -right-2 top-1/2 mm-rise flex items-center gap-2 rounded-full bg-teal-700 px-3 py-1.5 text-xs font-bold text-white shadow-xl sm:-right-5" style={{ animationDelay: '.15s' }}>
            <BadgeCheck size={14} />{t('heroChip2')}</div>
          <div className="absolute -bottom-4 left-6 mm-rise flex items-center gap-2 rounded-full bg-amber-400 px-3 py-1.5 text-xs font-bold text-slate-900 shadow-xl" style={{ animationDelay: '.3s' }}>
            <Lock size={14} />{t('heroChip3')}</div>
        </div>
      </section>

      <section className="grid gap-3 md:grid-cols-3">
        {[[Hand, 'why1', 'why1s'], [Languages, 'why2', 'why2s'], [BookOpen, 'why3', 'why3s']].map(([Icon, a, b]) => (
          <div key={a} className="flex items-start gap-3 rounded-2xl bg-white p-4 ring-1 ring-slate-200">
            <span className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-slate-900 text-teal-300"><Icon size={22} /></span>
            <div><div className="font-bold text-slate-900">{t(a)}</div><div className="text-sm text-slate-600">{t(b)}</div></div>
          </div>
        ))}
      </section>

      <section>
        <h2 className="mb-1 text-xl font-bold text-slate-900">{t('howItWorks')}</h2>
        <p className="mb-4 text-sm text-slate-500">{t('howItWorksSub')}</p>
        <div className="relative rounded-3xl bg-slate-900 p-5 sm:p-6">
          <ol className="grid grid-cols-2 gap-3 sm:grid-cols-4 lg:grid-cols-7">
            {LOOP.map((s, i) => (
              <li key={s.key} className="relative">
                <div className={`h-full rounded-2xl p-3 ${s.gate ? 'bg-amber-500 text-white' : s.red ? 'bg-red-700 text-white' : 'bg-slate-800 text-white'}`}>
                  <div className="flex items-center justify-between"><span className="text-xs font-bold opacity-70">{i + 1}</span><s.icon size={18} /></div>
                  <div className="mt-2 text-sm font-bold leading-snug">{t(s.key)}</div>
                  <div className="mt-1 text-xs leading-snug opacity-80">{t(`${s.key}s`)}</div>
                  <div className="mt-2 text-[10px] font-semibold uppercase tracking-wider opacity-60">{t(`who_${s.who}`)}</div>
                </div>
                {i < LOOP.length - 1 && <ArrowRight size={16} className="absolute -right-3 top-1/2 z-10 hidden -translate-y-1/2 text-teal-300 lg:block" />}
              </li>
            ))}
          </ol>
          <div className="mt-4 flex items-center gap-2 rounded-xl border border-dashed border-teal-400/60 px-3 py-2 text-sm text-teal-200">
            <Undo2 size={16} className="shrink-0" />{t('loopBack')}
          </div>
        </div>
      </section>

      <section>
        <h2 className="mb-4 text-xl font-bold text-slate-900">{t('threeRoles')}</h2>
        <div className="grid gap-4 md:grid-cols-3">
          {roles.map(({ role, icon: Icon, user }) => user && (
            <button key={role} onClick={() => openAs(user)} className="card group p-5 text-left transition hover:-translate-y-0.5 hover:shadow-md">
              <div className="flex items-center gap-3">
                <span className="flex h-12 w-12 items-center justify-center rounded-xl bg-teal-700 text-white"><Icon /></span>
                <div><div className="text-lg font-bold">{t(role)}</div><div className="text-sm text-slate-500">{user.name} · {t(`lang_${user.language}`)}</div></div>
              </div>
              <p className="mt-3 text-sm text-slate-600">{t(`role_${role}`)}</p>
              <span className="mt-3 inline-flex items-center gap-1 text-sm font-semibold text-teal-800 group-hover:underline">{t('openAs', { who: user.name })}<ArrowRight size={14} /></span>
            </button>
          ))}
        </div>
      </section>

      <section className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        {['promise1', 'promise2', 'promise3', 'promise4'].map((k) => (
          <div key={k} className="rounded-2xl bg-white p-4 ring-1 ring-slate-200"><div className="font-bold text-slate-900">{t(k)}</div><div className="mt-1 text-sm text-slate-600">{t(`${k}s`)}</div></div>
        ))}
      </section>
    </div>
  )
}
