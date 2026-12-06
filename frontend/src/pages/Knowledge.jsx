import React, { useEffect, useState } from 'react'
import { Upload, Search, FileText, Database, Trash2, RefreshCw } from 'lucide-react'
import { api } from '../lib/api'

export default function Knowledge() {
  const [docs, setDocs] = useState([])
  const [file, setFile] = useState(null)
  const [docType, setDocType] = useState('guideline')
  const [query, setQuery] = useState('Can we organize a technical fest for 300 students in the college auditorium? What are the venue capacity rules and budget limits?')
  const [results, setResults] = useState([])
  const [searchMeta, setSearchMeta] = useState(null)
  const [msg, setMsg] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  const load = async () => {
    try { const d = await api.listDocuments(); setDocs(d.documents || []) } catch (e) { setError(e.message) }
  }
  useEffect(() => { load() }, [])

  const upload = async (e) => {
    e.preventDefault()
    if (!file) return
    setLoading(true); setError(''); setMsg('')
    try {
      const r = await api.uploadDocument(file, docType)
      setMsg(r.duplicate ? 'Document already indexed (duplicate content detected).' : 'Document uploaded and indexed successfully.')
      setFile(null)
      await load()
    } catch (err) { setError(err.message) }
    finally { setLoading(false) }
  }

  const search = async (e) => {
    e.preventDefault()
    setLoading(true); setError(''); setMsg('')
    try {
      const r = await api.searchKnowledge({ query, top_k: 5 })
      setResults(r.results || [])
      setSearchMeta(r)
    } catch (err) { setError(err.message) }
    finally { setLoading(false) }
  }

  const remove = async (id) => {
    if (!confirm('Delete this document and its indexed chunks?')) return
    setError(''); setMsg('')
    try { await api.deleteDocument(id); setMsg('Document deleted.'); await load() } catch (e) { setError(e.message) }
  }

  const reindex = async (id) => {
    setError(''); setMsg('')
    try { await api.reindexDocument(id); setMsg('Document re-indexed.'); await load() } catch (e) { setError(e.message) }
  }

  return (
    <div className="space-y-6">
      <div>
        <div className="font-heading text-xs uppercase tracking-[0.25em] mb-2 flex items-center gap-2"><span className="w-6 h-[3px] bg-bauBlue"></span>RAG Knowledge Base</div>
        <h1 className="font-display text-5xl leading-none">KNOWLEDGE BASE</h1>
        <p className="mt-3 text-[#333] max-w-2xl">Upload college guidelines, venue rules, and cost catalogues. Documents are chunked, embedded with a local semantic model (sentence-transformers when available), and stored in ChromaDB for evidence retrieval.</p>
      </div>
      {error && <div className="border-[3px] border-bauRed bg-[#FFD9DE] p-4">{error}</div>}
      {msg && <div className="border-[3px] border-[#2E7D32] bg-[#DFF1E1] p-4">{msg}</div>}

      <div className="grid lg:grid-cols-2 gap-6">
        <div className="bau-card p-5 bg-cream">
          <h2 className="font-display text-2xl mb-4 border-b-[3px] border-bauBlack pb-2 flex items-center gap-2"><Upload size={20}/> UPLOAD DOCUMENT</h2>
          <form onSubmit={upload} className="space-y-4">
            <div>
              <label className="bau-label">Document Type</label>
              <select className="bau-input" value={docType} onChange={e=>setDocType(e.target.value)}>
                <option value="guideline">College Guideline (PDF)</option>
                <option value="venue_rule">Venue Rule (PDF)</option>
                <option value="cost_catalogue">Cost Catalogue (CSV/PDF)</option>
                <option value="general">General</option>
              </select>
            </div>
            <div>
              <label className="bau-label">File (PDF, CSV, TXT, MD)</label>
              <input type="file" className="bau-input bg-white" accept=".pdf,.csv,.txt,.md" onChange={e=>setFile(e.target.files?.[0] || null)} />
            </div>
            <button disabled={loading || !file} className="bau-btn bg-bauRed text-white disabled:opacity-60">{loading ? 'Processing...' : 'Upload & Index'}</button>
          </form>
          <div className="mt-4 text-xs text-[#444] border-t-2 border-[#11111122] pt-3">
            Duplicate content is detected (same file hash + type). Sample documents are auto-seeded from <code>sample_data/</code>.
          </div>
        </div>

        <div className="bau-card p-5 bg-[#FBF7EF]">
          <h2 className="font-display text-2xl mb-4 border-b-[3px] border-bauBlack pb-2 flex items-center gap-2"><Search size={20}/> SEARCH INDEXED KNOWLEDGE</h2>
          <form onSubmit={search} className="space-y-3">
            <div>
              <label className="bau-label">Query</label>
              <input className="bau-input" value={query} onChange={e=>setQuery(e.target.value)} placeholder="Ask about guidelines, venue rules, or costs..." />
            </div>
            <button disabled={loading} className="bau-btn bg-bauBlue text-white disabled:opacity-60">Search Evidence</button>
          </form>
          {searchMeta && (
            <div className={`mt-3 text-sm p-2 border-2 border-bauBlack ${searchMeta.insufficient_evidence ? 'bg-[#FFD9DE]' : 'bg-[#DFF1E1]'}`}>
              {searchMeta.message} ({searchMeta.count} chunks)
            </div>
          )}
          <div className="mt-4 space-y-3 max-h-[320px] overflow-auto">
            {results.map((r, i) => (
              <div key={i} className="border-2 border-bauBlack p-3 bg-cream">
                <div className="flex justify-between gap-2 mb-1">
                  <span className="font-bold text-sm">{r.source}</span>
                  <span className="text-xs font-heading uppercase bg-bauYellow px-1 border border-bauBlack">{r.doc_type}</span>
                </div>
                <div className="text-xs text-[#444]">Page/Section: {r.page || '—'} {r.section ? `(${r.section})` : ''} • Score: {r.score}</div>
                <div className="text-sm mt-1">"{(r.text||'').slice(0,260)}{(r.text||'').length>260?'...':''}"</div>
              </div>
            ))}
            {results.length===0 && <div className="text-sm text-[#555]">No results yet. Run a search.</div>}
          </div>
        </div>
      </div>

      <div className="bau-card p-5 bg-cream overflow-x-auto">
        <h2 className="font-display text-2xl mb-4 border-b-[3px] border-bauBlack pb-2 flex items-center gap-2"><Database size={20}/> INDEXED DOCUMENTS</h2>
        <table className="w-full text-sm">
          <thead><tr className="border-b-[3px] border-bauBlack">
            {['Filename','Type','Status','Chunks','Created','Actions'].map(h=><th key={h} className="py-2 pr-3 text-left font-heading text-xs uppercase tracking-wider">{h}</th>)}
          </tr></thead>
          <tbody>
            {docs.map(d => (
              <tr key={d.id} className="border-b-2 border-[#11111122]">
                <td className="py-2 pr-3 font-medium"><div className="flex items-center gap-2"><FileText size={14}/> {d.filename}</div><div className="text-xs text-bauRed">{d.error || ''}</div></td>
                <td className="py-2 pr-3">{d.doc_type}</td>
                <td className="py-2 pr-3"><span className={`px-2 py-1 border-2 border-bauBlack text-xs font-bold uppercase ${d.status==='indexed'?'bg-[#BFE3C6]':d.status==='failed'?'bg-[#FFD9DE]':'bg-bauYellow'}`}>{d.status}</span></td>
                <td className="py-2 pr-3">{d.chunk_count}</td>
                <td className="py-2 pr-3 text-xs">{d.created_at?.slice(0,19).replace('T',' ')}</td>
                <td className="py-2 pr-3">
                  <div className="flex gap-2">
                    <button onClick={()=>reindex(d.id)} className="px-2 py-1 border-2 border-bauBlack bg-[#A9C4FF] text-xs font-bold uppercase inline-flex items-center gap-1"><RefreshCw size={12}/>Reindex</button>
                    <button onClick={()=>remove(d.id)} className="px-2 py-1 border-2 border-bauBlack bg-[#FFD9DE] text-xs font-bold uppercase inline-flex items-center gap-1"><Trash2 size={12}/>Delete</button>
                  </div>
                </td>
              </tr>
            ))}
            {docs.length===0 && <tr><td colSpan={6} className="py-6 text-center text-[#555]">No documents indexed yet.</td></tr>}
          </tbody>
        </table>
      </div>
    </div>
  )
}
