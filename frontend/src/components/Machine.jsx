import { useId } from 'react'
import { Ban, Eye, Flag, Hand, Lock, Plug, Check } from 'lucide-react'

/*
 * Line drawings of the two demo machines. Each approved card step carries a
 * `part` id (authored with the card); the operator screen highlights that part
 * so the operator sees where to look before reading anything.
 */

// Highlight boxes in the 420x320 drawing space.
export const PARTS = {
  'CNC-01': {
    control_panel: { x: 226, y: 86, w: 78, h: 140 },
    isolator: { x: 310, y: 110, w: 46, h: 50 },
    door: { x: 64, y: 82, w: 162, h: 152 },
    spindle: { x: 106, y: 96, w: 68, h: 80 },
    coolant: { x: 8, y: 170, w: 52, h: 116 },
    chip_conveyor: { x: 304, y: 196, w: 112, h: 92 },
  },
  'COMP-02': {
    control_panel: { x: 254, y: 122, w: 78, h: 88 },
    isolator: { x: 348, y: 192, w: 56, h: 64 },
    drain_valve: { x: 40, y: 252, w: 56, h: 38 },
    hoses: { x: 150, y: 32, w: 264, h: 32 },
    gauge: { x: 94, y: 2, w: 52, h: 52 },
    grille: { x: 138, y: 126, w: 112, h: 112 },
    exhaust_fan: { x: 342, y: 114, w: 72, h: 72 },
  },
}

const TONE = { teal: '#2DD4BF', amber: '#FBBF24', red: '#F87171' }
const LAMP = {
  red: ['#EF4444', '#4A1F22'], amber: ['#F59E0B', '#4A3A1A'], green: ['#22C55E', '#1C3A2A'],
}

/** Stack light (andon). `state` is 'green' | 'amber' | 'red' | null; lit lamp glows. */
function Tower({ x, y, state, glowId }) {
  return (
    <g>
      <rect x={x + 7} y={y + 44} width="4" height="16" fill="#64748B" />
      <rect x={x} y={y} width="18" height="5" rx="2" fill="#334155" />
      {['red', 'amber', 'green'].map((c, i) => (
        <rect key={c} x={x} y={y + 5 + i * 13} width="18" height="12" rx="2"
          fill={state === c ? LAMP[c][0] : LAMP[c][1]} filter={state === c ? `url(#${glowId})` : undefined}
          className={state === c ? 'mm-lamp' : undefined} />
      ))}
    </g>
  )
}

function Screen({ x, y, w, h, alarm }) {
  return (
    <g>
      <rect x={x} y={y} width={w} height={h} rx="3" fill="#071015" />
      <text x={x + w / 2} y={y + h / 2 + 1} textAnchor="middle" dominantBaseline="middle"
        fontFamily="ui-monospace, SFMono-Regular, Menlo, monospace" fontWeight="800" fontSize={alarm ? Math.min(13, w / 4.6) : 9}
        fill={alarm ? '#FF6B5E' : '#4ADE80'} className={alarm ? 'mm-blink' : undefined}>
        {alarm ? `ALM ${alarm}` : 'READY'}
      </text>
    </g>
  )
}

function CNC({ alarm, andon, glowId, spin }) {
  return (
    <g stroke="#0B1620" strokeWidth="1.5" strokeLinejoin="round">
      {/* coolant tank with sight glass */}
      <rect x="14" y="176" width="40" height="104" rx="4" fill="#B8C4CC" />
      <rect x="25" y="192" width="12" height="70" rx="4" fill="#071015" />
      <rect x="26.5" y="226" width="9" height="34" rx="3" fill="#22D3EE" stroke="none" className="mm-liquid" />
      <line x1="40" y1="200" x2="48" y2="200" stroke="#0B1620" /><line x1="40" y1="246" x2="48" y2="246" stroke="#0B1620" />
      {/* plinth and enclosure */}
      <rect x="50" y="250" width="260" height="36" rx="4" fill="#94A3AE" />
      <rect x="50" y="70" width="260" height="186" rx="10" fill="#E2E8EC" />
      <rect x="60" y="56" width="240" height="18" rx="6" fill="#C9D2D9" />
      <rect x="50" y="234" width="260" height="6" fill="#14B8A6" stroke="none" />
      {/* door + window with spindle inside */}
      <rect x="70" y="88" width="150" height="140" rx="6" fill="#C5CFD6" />
      <rect x="84" y="100" width="112" height="96" rx="4" fill="#132531" />
      <g stroke="none">
        <rect x="124" y="100" width="32" height="40" fill="#4B5D69" />
        <rect x="132" y="140" width="16" height="14" fill="#7D8F9B" />
        <g className={spin ? 'mm-spin-slow' : undefined} style={{ transformOrigin: '140px 162px' }}>
          <polygon points="136,154 144,154 142,172 138,172" fill="#CBD5DC" />
        </g>
        <rect x="92" y="182" width="96" height="8" fill="#4B5D69" />
        <rect x="118" y="172" width="44" height="10" fill="#8FA3AF" />
        <circle cx="104" cy="179" r="2" fill="#A3B3BD" /><circle cx="170" cy="180" r="1.6" fill="#A3B3BD" /><circle cx="110" cy="176" r="1.4" fill="#A3B3BD" />
        <polygon points="88,104 120,104 96,192 88,192" fill="#FFFFFF" opacity="0.06" />
      </g>
      <rect x="206" y="128" width="7" height="54" rx="3" fill="#64748B" />
      {/* control pendant */}
      <rect x="232" y="92" width="66" height="128" rx="6" fill="#22323E" />
      <Screen x={240} y={100} w={50} h={32} alarm={alarm} />
      <rect x="241" y="142" width="22" height="12" rx="2" fill="#F59E0B" />
      <rect x="267" y="142" width="22" height="12" rx="2" fill="#3B82F6" />
      <rect x="241" y="160" width="22" height="12" rx="2" fill="#22C55E" />
      <rect x="267" y="160" width="22" height="12" rx="2" fill="#94A3B8" />
      <circle cx="265" cy="200" r="13" fill="#FACC15" /><circle cx="265" cy="200" r="9" fill="#DC2626" />
      {/* electrical cabinet with main isolator */}
      <rect x="310" y="96" width="46" height="132" rx="4" fill="#C9D2D9" />
      <rect x="319" y="119" width="28" height="28" rx="3" fill="#FACC15" />
      <rect x="330" y="121" width="6" height="24" rx="2" fill="#DC2626" />
      <polygon points="333,166 343,184 323,184" fill="#FACC15" />
      <path d="M334 170 l-3 7 h4 l-3 6" fill="none" stroke="#0B1620" strokeWidth="1.3" />
      {/* chip conveyor and bin */}
      <polygon points="310,264 392,208 406,222 322,280" fill="#8FA3AF" />
      <line x1="322" y1="266" x2="396" y2="216" stroke="#64748B" strokeDasharray="4 4" />
      <rect x="362" y="238" width="50" height="46" rx="3" fill="#64748B" />
      <Tower x={282} y={0} state={andon} glowId={glowId} />
    </g>
  )
}

function Compressor({ alarm, andon, glowId, spin }) {
  return (
    <g stroke="#0B1620" strokeWidth="1.5" strokeLinejoin="round">
      {/* air line from the receiver tank, with joints */}
      <path d="M64 70 V48 H412" fill="none" stroke="#94A3B8" strokeWidth="8" strokeLinecap="round" />
      <path d="M170 110 V48" fill="none" stroke="#94A3B8" strokeWidth="6" />
      {[170, 262, 360].map((x) => <rect key={x} x={x - 7} y="41" width="14" height="14" rx="2" fill="#64748B" />)}
      {/* pressure gauge */}
      <rect x="117" y="40" width="6" height="8" fill="#64748B" />
      <circle cx="120" cy="24" r="19" fill="#F8FAFC" strokeWidth="3" />
      <path d="M106 32 A16 16 0 1 1 134 32" fill="none" stroke="#CBD5E1" strokeWidth="3" />
      <path d="M126 14 A16 16 0 0 1 134 32" fill="none" stroke="#22C55E" strokeWidth="3" />
      <line x1="120" y1="24" x2="108" y2="28" stroke="#DC2626" strokeWidth="2" strokeLinecap="round" />
      <circle cx="120" cy="24" r="2.5" fill="#0B1620" />
      {/* receiver tank */}
      <rect x="40" y="254" width="8" height="28" fill="#64748B" /><rect x="80" y="254" width="8" height="28" fill="#64748B" />
      <rect x="28" y="70" width="72" height="190" rx="36" fill="#E2E8EC" />
      <line x1="28" y1="120" x2="100" y2="120" /><line x1="28" y1="210" x2="100" y2="210" />
      <rect x="46" y="140" width="36" height="22" rx="2" fill="#F8FAFC" />
      {/* drain valve */}
      <rect x="60" y="258" width="8" height="12" fill="#64748B" />
      <rect x="52" y="268" width="24" height="13" rx="3" fill="#475569" />
      <rect x="74" y="271" width="15" height="6" rx="2" fill="#DC2626" />
      {/* compressor enclosure */}
      <rect x="125" y="264" width="220" height="18" rx="3" fill="#94A3AE" />
      <rect x="130" y="110" width="210" height="160" rx="10" fill="#E2E8EC" />
      <rect x="130" y="248" width="210" height="6" fill="#14B8A6" stroke="none" />
      {/* cooler grille */}
      <rect x="146" y="134" width="96" height="96" rx="4" fill="#A3B1BB" />
      {Array.from({ length: 9 }).map((_, i) => <line key={i} x1="152" x2="236" y1={143 + i * 10} y2={143 + i * 10} stroke="#475569" strokeWidth="2.5" />)}
      {/* control panel */}
      <rect x="262" y="130" width="62" height="72" rx="5" fill="#22323E" />
      <Screen x={269} y={137} w={48} h={24} alarm={alarm} />
      <circle cx="281" cy="183" r="10" fill="#DC2626" /><text x="281" y="184" textAnchor="middle" dominantBaseline="middle" fontSize="5" fontWeight="800" fill="#fff" stroke="none">STOP</text>
      <circle cx="305" cy="183" r="7" fill="#22C55E" />
      {/* room exhaust fan on the wall */}
      <rect x="350" y="122" width="56" height="56" rx="6" fill="#B8C4CC" />
      <circle cx="378" cy="150" r="22" fill="#1E2D38" />
      <g className={spin ? 'mm-spin' : 'mm-spin-slow'} style={{ transformOrigin: '378px 150px' }} stroke="none">
        {[0, 120, 240].map((a) => <ellipse key={a} cx="378" cy="139" rx="6" ry="11" fill="#94A3B8" transform={`rotate(${a} 378 150)`} />)}
      </g>
      <circle cx="378" cy="150" r="3.5" fill="#E2E8EC" />
      {/* wall isolator */}
      <rect x="356" y="200" width="40" height="50" rx="3" fill="#C9D2D9" />
      <rect x="364" y="208" width="24" height="24" rx="3" fill="#FACC15" />
      <rect x="373" y="210" width="6" height="20" rx="2" fill="#DC2626" />
      <Tower x={296} y={54} state={andon} glowId={glowId} />
    </g>
  )
}

/**
 * The machine drawing. `highlight` is a part id; everything else is dimmed and the
 * part gets a pulsing outline in `tone` (teal = check, amber = safety gate, red = failed).
 */
export function MachineArt({ machine, highlight, tone = 'teal', andon = null, alarm, className = '', title }) {
  const uid = useId().replace(/:/g, '')
  const box = highlight && PARTS[machine]?.[highlight]
  const color = TONE[tone]
  const Body = machine === 'COMP-02' ? Compressor : CNC
  return (
    <svg viewBox="0 0 420 320" className={className} role="img" aria-label={title || machine}>
      <defs>
        <filter id={`g${uid}`} x="-80%" y="-80%" width="260%" height="260%">
          <feGaussianBlur stdDeviation="3" result="b" /><feMerge><feMergeNode in="b" /><feMergeNode in="SourceGraphic" /></feMerge>
        </filter>
        {box && (
          <mask id={`m${uid}`}>
            <rect width="420" height="320" fill="white" />
            <rect x={box.x} y={box.y} width={box.w} height={box.h} rx="12" fill="black" />
          </mask>
        )}
      </defs>
      <ellipse cx="210" cy="298" rx="200" ry="12" fill="#000" opacity="0.25" />
      <Body alarm={alarm} andon={andon} glowId={`g${uid}`} spin={highlight === 'exhaust_fan' || highlight === 'spindle'} />
      {box && (
        <>
          <rect width="420" height="320" fill="#0B141B" opacity="0.5" mask={`url(#m${uid})`} />
          <rect x={box.x} y={box.y} width={box.w} height={box.h} rx="12" fill={color} fillOpacity="0.12"
            stroke={color} strokeWidth="3.5" className="mm-pulse" />
          <circle cx={box.x + box.w} cy={box.y} r="9" fill={color} className="mm-ping" />
          <circle cx={box.x + box.w} cy={box.y} r="6" fill={color} stroke="#0B141B" strokeWidth="2" />
        </>
      )}
    </svg>
  )
}

/** Dark "blueprint" stage for the machine drawing, with optional caption chips. */
export function MachineStage({ children, footer, className = '' }) {
  return (
    <div className={`mm-blueprint relative flex flex-col overflow-hidden rounded-2xl bg-[#0E1A23] ${className}`}>
      <div className="flex flex-1 items-center justify-center p-3 sm:p-5">{children}</div>
      {footer && <div className="relative space-y-2 px-4 pb-4">{footer}</div>}
    </div>
  )
}

/** Stack-light colour for an incident status: red waits for someone, amber is being handled, green is fixed. */
export function andonFor(status) {
  if (['ESCALATED', 'REPORTED'].includes(status)) return 'red'
  if (['ACKNOWLEDGED', 'IN_PROGRESS', 'PENDING_VERIFICATION', 'UNDER_REVIEW'].includes(status)) return 'amber'
  if (status === 'RESOLVED') return 'green'
  return null
}

/** Small free-standing stack light used as a status indicator. */
export function Andon({ state, size = 'md' }) {
  const h = size === 'sm' ? 'h-2.5 w-4' : 'h-3.5 w-6'
  return (
    <span className="inline-flex flex-col items-center" aria-label={state || 'off'}>
      <span className="h-1 w-5 rounded-t bg-slate-600" />
      {['red', 'amber', 'green'].map((c) => (
        <span key={c} className={`${h} border-x border-b border-slate-900/40 ${state === c ? `mm-andon-${c}` : 'opacity-90'}`}
          style={{ background: state === c ? LAMP[c][0] : LAMP[c][1] }} />
      ))}
      <span className="h-2 w-1 bg-slate-500" />
    </span>
  )
}

const SEG = { 0: 'abcdef', 1: 'bc', 2: 'abdeg', 3: 'abcdg', 4: 'bcfg', 5: 'acdfg', 6: 'acdefg', 7: 'abc', 8: 'abcdefg', 9: 'abcdfg' }
function Digit({ d }) {
  const on = SEG[d] || ''
  const s = (k) => (on.includes(k) ? '#FF5A4F' : '#2A1414')
  return (
    <svg viewBox="0 0 20 34" className="h-full w-auto">
      <polygon points="4,2 16,2 14,5 6,5" fill={s('a')} />
      <polygon points="17,3 17,16 14,14 14,6" fill={s('b')} />
      <polygon points="17,18 17,31 14,28 14,20" fill={s('c')} />
      <polygon points="4,32 16,32 14,29 6,29" fill={s('d')} />
      <polygon points="3,18 3,31 6,28 6,20" fill={s('e')} />
      <polygon points="3,3 3,16 6,14 6,6" fill={s('f')} />
      <polygon points="4,17 6,15.5 14,15.5 16,17 14,18.5 6,18.5" fill={s('g')} />
    </svg>
  )
}

/** The alarm number as the machine controller shows it (seven-segment). */
export function AlarmDisplay({ code, size = 'md' }) {
  const h = size === 'lg' ? 'h-12' : size === 'sm' ? 'h-6' : 'h-9'
  if (!code) return null
  return (
    <span className="inline-flex items-center gap-2 rounded-xl bg-[#0A0F13] px-3 py-2 shadow-inner ring-1 ring-black/40">
      <span className="text-[10px] font-black uppercase leading-none tracking-widest text-[#FF5A4F]">ALM</span>
      <span className={`flex ${h} gap-0.5 mm-digits`}>{String(code).split('').map((d, i) => <Digit key={i} d={d} />)}</span>
    </span>
  )
}

/** ISO-style signs: blue "mandatory" disc for isolation, red octagon for stop. */
export function GateSign({ part, size = 64 }) {
  const isolate = part === 'isolator'
  return isolate ? (
    <span className="relative inline-flex items-center justify-center rounded-full bg-[#1D5FAD] text-white shadow-lg ring-4 ring-white"
      style={{ width: size, height: size }}><Plug size={size * 0.5} strokeWidth={2.4} /></span>
  ) : (
    <span className="relative inline-flex items-center justify-center bg-[#C8102E] text-white shadow-lg"
      style={{ width: size, height: size, clipPath: 'polygon(30% 0,70% 0,100% 30%,100% 70%,70% 100%,30% 100%,0 70%,0 30%)' }}>
      <Hand size={size * 0.5} strokeWidth={2.4} /></span>
  )
}

export function DangerSign({ size = 120 }) {
  return (
    <svg viewBox="0 0 100 100" width={size} height={size} aria-hidden>
      <polygon points="50,6 96,90 4,90" fill="#FACC15" stroke="#111" strokeWidth="6" strokeLinejoin="round" />
      <rect x="45" y="34" width="10" height="30" rx="4" fill="#111" /><circle cx="50" cy="76" r="5.5" fill="#111" />
    </svg>
  )
}

export function NoEntryIcon({ size = 18 }) {
  return <Ban size={size} className="shrink-0 text-red-400" strokeWidth={2.5} />
}

const KIND_ICON = { check: Eye, gate: Lock, final: Flag }

/** Progress through a card: one dot per step, icon by kind, current one enlarged. */
export function StepDots({ plan, current, dark }) {
  return (
    <ol className="flex flex-wrap items-center gap-1.5">
      {plan.map((s, i) => {
        const Icon = i < current ? Check : KIND_ICON[s.kind] || Eye
        const done = i < current, now = i === current
        const cls = done ? 'bg-teal-500 text-white'
          : now ? (s.kind === 'gate' ? 'bg-amber-400 text-slate-900 ring-4 ring-amber-400/30' : 'bg-white text-slate-900 ring-4 ring-teal-400/40')
          : s.kind === 'gate' ? (dark ? 'bg-amber-500/20 text-amber-300' : 'bg-amber-100 text-amber-700')
          : dark ? 'bg-white/10 text-slate-400' : 'bg-slate-100 text-slate-400'
        return (
          <li key={i} className="flex items-center gap-1.5">
            <span className={`flex items-center justify-center rounded-full transition-all ${now ? 'h-9 w-9' : 'h-7 w-7'} ${cls}`}>
              <Icon size={now ? 18 : 14} strokeWidth={2.5} /></span>
            {i < plan.length - 1 && <span className={`h-0.5 w-3 rounded ${done ? 'bg-teal-500' : dark ? 'bg-white/15' : 'bg-slate-200'}`} />}
          </li>
        )
      })}
    </ol>
  )
}
