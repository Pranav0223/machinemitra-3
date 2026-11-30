import { useEffect, useState } from 'react'
import { BookOpen, FileText, Search, Upload } from 'lucide-react'
import { api } from '../services/api'
import { useApp, useT } from '../appContext'
import { ErrorNote, SectionTitle, StatusBadge, tr } from '../components/common'

export default function DocumentsPage() {
  const t = useT()
  const { lang, user, machines, documents, reloadDocs } = useApp()
  const [cards, setCards] = useState([])
  const [form, setForm] = useState({ machine_id: 'CNC-01', name: '', revision: '', file: null })
  const [msg, setMsg] = useState(null)
  const [error, setError] = useState(null)
  const [q, setQ] = useState({ machine_id: 'CNC-01', text: '' })
  const [hits, setHits] = useState(null)

  useEffect(() => { api.get('/cards?status=APPROVED').then(setCards).catch((e) => setError(e.message)) }, [])

  const upload = async () => {
    setError(null); setMsg(null)
    const fd = new FormData()
    Object.entries(form).forEach(([k, v]) => v && fd.append(k, v))
    try { const r = await api.form('/documents/upload', fd); setMsg(t('uploaded', { pages: r.document.pages, chunks: r.document.chunks })); reloadDocs() }
    catch (e) { setError(e.message) }
  }
  const search = async () => {
    try { setHits(await api.get(`/sop/search?machine_id=${q.machine_id}&q=${encodeURIComponent(q.text)}`)) } catch (e) { setError(e.message) }
  }

  return (
    <div className="space-y-4">
      <ErrorNote error={error} />
      <div className="space-y-3">
        {documents.map((d) => {
          const derived = cards.filter((c) => c.source_doc === d.name && c.source_revision === d.revision)
          return (
            <div key={d.id} className={`card p-4 ${d.is_current ? '' : 'opacity-70'}`}>
              <div className="flex flex-wrap items-center gap-3">
                <FileText className={d.is_current ? 'text-teal-700' : 'text-slate-400'} />
                <a className="font-semibold text-slate-900 underline decoration-slate-300 underline-offset-2" href={`/api/documents/${d.id}/file`} target="_blank" rel="noreferrer">{d.name}</a>
                <span className="rounded bg-slate-100 px-2 py-0.5 text-xs font-bold">Rev {d.revision}</span>
                <span className="text-sm text-slate-500">{d.machine_id} · {t('nPages', { n: d.pages })}{d.is_sample ? ` · ${t('sampleDoc')}` : ''}</span>
                <span className="ml-auto">{d.is_current
                  ? <span className="rounded-full bg-teal-100 px-2.5 py-0.5 text-xs font-bold text-teal-800">{t('currentSearched')}</span>
                  : <span className="rounded-full bg-slate-200 px-2.5 py-0.5 text-xs font-bold text-slate-600">{t('supersededNot')}</span>}</span>
              </div>
              {derived.length > 0 && (
                <div className="mt-3 flex flex-wrap gap-2 border-t border-slate-100 pt-3">
                  <span className="text-xs font-semibold uppercase tracking-wide text-slate-400">{t('cardsFromThis')}</span>
                  {derived.map((c) => (
                    <a key={c.id} href={`/api/documents/${d.id}/file#page=${c.source_page}`} target="_blank" rel="noreferrer"
                      className="inline-flex items-center gap-1 rounded-lg bg-teal-50 px-2 py-1 text-xs text-teal-900 hover:underline">
                      <BookOpen size={12} /><b>{c.id}</b> {tr(c.title, lang)} · {t('pageShort')} {c.source_page}</a>
                  ))}
                </div>
              )}
            </div>
          )
        })}
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        <div className="card space-y-2 p-5">
          <SectionTitle>{t('uploadManual')}</SectionTitle>
          <select className="input" value={form.machine_id} onChange={(e) => setForm({ ...form, machine_id: e.target.value })}>{machines.map((m) => <option key={m.id}>{m.id}</option>)}</select>
          <input className="input" placeholder={t('docName')} value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} />
          <input className="input" placeholder={t('revisionPh')} value={form.revision} onChange={(e) => setForm({ ...form, revision: e.target.value })} />
          <input type="file" accept="application/pdf" className="text-sm" onChange={(e) => setForm({ ...form, file: e.target.files[0] })} />
          <button className="btn-primary" disabled={user.role !== 'supervisor' || !form.file || !form.name || !form.revision} onClick={upload}><Upload size={16} />{t('uploadIndex')}</button>
          <p className="text-xs text-slate-500">{t('uploadNote')}</p>
          {msg && <p className="text-sm text-teal-800">{msg}</p>}
        </div>
        <div className="card space-y-2 p-5">
          <SectionTitle>{t('searchManuals')}</SectionTitle>
          <div className="flex gap-2">
            <select className="input !w-auto" value={q.machine_id} onChange={(e) => setQ({ ...q, machine_id: e.target.value })}>{machines.map((m) => <option key={m.id}>{m.id}</option>)}</select>
            <input className="input" placeholder={t('searchPh')} value={q.text} onChange={(e) => setQ({ ...q, text: e.target.value })} onKeyDown={(e) => e.key === 'Enter' && search()} />
            <button className="btn-ghost" onClick={search} aria-label={t('searchManuals')}><Search size={16} /></button>
          </div>
          {hits?.results.map((h, i) => <div key={i} className="rounded-lg bg-slate-50 p-2 text-sm"><b>{t('pageShort')} {h.page} · §{h.section}</b> — {h.text}</div>)}
          {hits && !hits.results.length && <p className="text-sm text-slate-500">{t('noMatches')}</p>}
        </div>
      </div>
    </div>
  )
}
