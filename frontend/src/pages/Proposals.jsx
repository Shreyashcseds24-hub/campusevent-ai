import React, { useEffect, useState } from 'react'
import { useParams, Link } from 'react-router-dom'
import { Search, Eye } from 'lucide-react'
import { api } from '../lib/api'

function Badge({ status }) {
  const map = { approved:'bg-[#BFE3C6]', rejected:'bg-[#FFD9DE]', pending_approval:'bg-bauYellow', needs_revision:'bg-[#FFD9A8]', draft:'bg-[#E8E1D6]', planning:'bg-[#A9C4FF]' }
  return <span className={`inline-block px-2 py-1 border-2 border-bauBlack text-xs font-bold uppercase ${map[status]||'bg-[#E8E1D6]'}`}>{String(status||'').replace('_',' ')}</span>
}

export default function Proposals() {
  const { eventId } = useParams()
  const [events, setEvents] = useState([])
  const [q, setQ] = useState('')
  const [status, setStatus] = useState('')
  const [selected, setSelected] = useState(eventId || '')
  const [detail, setDetail] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => { api.listEvents().then(setEvents).catch(e=>setError(e.message)) }, [])
  useEffect(() => { if (eventId) setSelected(eventId) }, [eventId])
  useEffect(() => {
    if (!selected) { setDetail(null); return }
    api.getProposal(selected).then(setDetail).catch(()=>setDetail(null))
  }, [selected])

  const filtered = events.filter(e => {
    const matchQ = !q || `${e.name} ${e.category} ${e.description}`.toLowerCase().includes(q.toLowerCase())
    const matchS = !status || e.status === status
    return matchQ && matchS
  })

  const p = detail?.latest

  return (
    <div className="space-y-6">
      <div>
        <div className="font-heading text-xs uppercase tracking-[0.25em] mb-2 flex items-center gap-2"><span className="w-6 h-[3px] bg-bauYellow"></span>Proposal Registry</div>
        <h1 className="font-display text-5xl leading-none">PROPOSALS</h1>
      </div>
      {error && <div className="border-[3px] border-bauRed bg-[#FFD9DE] p-4">{error}</div>}

      <div className="bau-card p-4 bg-cream flex flex-wrap gap-3 items-center">
        <div className="relative flex-1 min-w-[220px]">
          <Search size={16} className="absolute left-3 top-1/2 -translate-y-1/2" />
          <input className="bau-input pl-9" placeholder="Search proposals..." value={q} onChange={e=>setQ(e.target.value)} />
        </div>
        <select className="bau-input max-w-[220px]" value={status} onChange={e=>setStatus(e.target.value)}>
          <option value="">All statuses</option>
          {['draft','planning','pending_approval','needs_revision','approved','rejected'].map(s=><option key={s} value={s}>{s.replace('_',' ')}</option>)}
        </select>
      </div>

      <div className="grid lg:grid-cols-5 gap-6">
        <div className="lg:col-span-2 bau-card p-4 bg-[#FBF7EF] overflow-auto">
          <div className="font-display text-xl mb-3 border-b-[3px] border-bauBlack pb-2">ALL PROPOSALS</div>
          <div className="space-y-3">
            {filtered.map(e => (
              <button key={e.id} onClick={()=>setSelected(e.id)} className={`w-full text-left p-3 border-[3px] border-bauBlack ${selected===e.id?'bg-bauYellow shadow-[4px_4px_0_#111]':'bg-cream hover:bg-[#F7F1E5]'}`}>
                <div className="flex justify-between gap-2 items-start">
                  <div className="font-bold">{e.name}</div>
                  <Badge status={e.status} />
                </div>
                <div className="text-xs mt-1 text-[#444]">{e.category} • Rs. {Number(e.budget_limit||0).toLocaleString()} • {e.event_date || 'No date'}</div>
              </button>
            ))}
            {filtered.length===0 && <div className="text-[#555] py-6 text-center">No proposals found.</div>}
          </div>
        </div>

        <div className="lg:col-span-3 bau-card p-5 bg-cream min-h-[300px]">
          {!p ? (
            <div className="h-full flex items-center justify-center text-[#555] font-heading uppercase tracking-wider">Select a proposal to view details.</div>
          ) : (
            <div className="space-y-4 text-sm">
              <div className="flex justify-between gap-4 flex-wrap border-b-[3px] border-bauBlack pb-3">
                <div>
                  <div className="font-display text-3xl">{p.proposal_data?.title || detail?.event?.name}</div>
                  <div className="text-[#444] mt-1">Version {p.version} • {p.created_at?.slice(0,19).replace('T',' ')}</div>
                </div>
                <div className="flex gap-2 items-center">
                  <Badge status={detail?.event?.status} />
                  <Link to={`/workspace/${detail?.event?.id}`} className="bau-btn bg-bauBlue text-white text-xs py-2 px-3 inline-flex items-center gap-1"><Eye size={14}/> Workspace</Link>
                </div>
              </div>
              <div className="grid md:grid-cols-2 gap-4">
                <div className="border-2 border-bauBlack p-3 bg-[#FBF7EF]"><div className="font-heading text-xs uppercase mb-1">Venue</div><div className="font-bold">{p.proposal_data?.venue?.name}</div><div>Capacity: {p.proposal_data?.venue?.capacity} | Participants: {p.proposal_data?.expected_participants}</div></div>
                <div className="border-2 border-bauBlack p-3 bg-[#FBF7EF]"><div className="font-heading text-xs uppercase mb-1">Budget</div><div className="font-bold">Rs. {Number(p.budget_review?.total_estimated_cost||0).toLocaleString()} / Rs. {Number(p.budget_review?.budget_limit||0).toLocaleString()}</div><div>Status: {p.budget_review?.status}</div></div>
              </div>
              <div><div className="font-heading text-xs uppercase mb-1">Description</div><p>{p.proposal_data?.description}</p></div>
              <div><div className="font-heading text-xs uppercase mb-1">Objectives</div><ul className="list-disc ml-5">{(p.proposal_data?.objectives||[]).map((o,i)=><li key={i}>{o}</li>)}</ul></div>
              <div><div className="font-heading text-xs uppercase mb-1">Schedule</div><div className="space-y-1">{(p.proposal_data?.schedule||[]).map((s,i)=><div key={i} className="border-l-4 border-bauBlue pl-2"><span className="font-semibold">{s.time}:</span> {s.activity}</div>)}</div></div>
              <div className="grid md:grid-cols-2 gap-4">
                <div className="border-2 border-bauBlack p-3"><div className="font-heading text-xs uppercase mb-2">Budget Violations</div>{(p.budget_review?.violations||[]).length===0 ? <div className="text-green-700">None</div> : <ul className="space-y-1">{p.budget_review.violations.map((v,i)=><li key={i} className="border-l-4 border-bauRed pl-2">{v.message}</li>)}</ul>}</div>
                <div className="border-2 border-bauBlack p-3"><div className="font-heading text-xs uppercase mb-2">Policy Violations</div>{(p.policy_review?.violations||[]).length===0 ? <div className="text-green-700">None</div> : <ul className="space-y-1">{p.policy_review.violations.map((v,i)=><li key={i} className="border-l-4 border-bauRed pl-2">{v.message}</li>)}</ul>}</div>
              </div>
              <div><div className="font-heading text-xs uppercase mb-2">Approval History</div>
                {(detail?.approvals||[]).length===0 ? <div className="text-[#555]">No decisions yet.</div> : (
                  <div className="space-y-2">{detail.approvals.map(a=><div key={a.id} className="border-2 border-bauBlack p-2 bg-[#FBF7EF] flex justify-between gap-2"><div><span className="font-bold uppercase text-xs">{a.decision}</span> — {a.actor_name} ({a.actor_role})<div className="text-xs text-[#444]">{a.comments}</div></div><div className="text-xs text-[#444]">{a.created_at?.slice(0,19).replace('T',' ')}</div></div>)}</div>
                )}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
