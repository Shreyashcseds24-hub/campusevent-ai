import React, { useEffect, useState } from 'react'
import { useParams } from 'react-router-dom'
import { Check, X, MessageSquare, ShieldCheck } from 'lucide-react'
import { api } from '../lib/api'

function Badge({ status }) {
  const map = { approved:'bg-[#BFE3C6]', rejected:'bg-[#FFD9DE]', pending_approval:'bg-bauYellow', needs_revision:'bg-[#FFD9A8]' }
  return <span className={`inline-block px-2 py-1 border-2 border-bauBlack text-xs font-bold uppercase ${map[status]||'bg-[#E8E1D6]'}`}>{String(status||'').replace('_',' ')}</span>
}

export default function Approval() {
  const { eventId } = useParams()
  const [events, setEvents] = useState([])
  const [selected, setSelected] = useState(eventId || '')
  const [detail, setDetail] = useState(null)
  const [actor, setActor] = useState('Faculty Advisor')
  const [comments, setComments] = useState('')
  const [msg, setMsg] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  const load = async () => {
    const ev = await api.listEvents()
    setEvents(ev)
    if (selected) {
      try { setDetail(await api.getProposal(selected)) } catch { setDetail(null) }
    }
  }
  useEffect(() => { load().catch(e=>setError(e.message)) }, [])
  useEffect(() => { if (eventId) setSelected(eventId) }, [eventId])
  useEffect(() => { if (selected) api.getProposal(selected).then(setDetail).catch(()=>setDetail(null)) }, [selected])

  const act = async (kind) => {
    if (!selected) return
    setBusy(true); setError(''); setMsg('')
    try {
      if (kind === 'approve') await api.approve(selected, { actor_name: actor, actor_role: 'Faculty', comments })
      if (kind === 'reject') await api.reject(selected, { actor_name: actor, actor_role: 'Faculty', comments })
      if (kind === 'revise') await api.requestRevision(selected, { actor_name: actor, comments })
      setMsg(`Decision recorded: ${kind}.`)
      setComments('')
      await load()
    } catch (e) { setError(e.message) }
    finally { setBusy(false) }
  }

  const pending = events.filter(e => e.status === 'pending_approval' || e.status === 'needs_revision')
  const p = detail?.latest

  return (
    <div className="space-y-6">
      <div>
        <div className="font-heading text-xs uppercase tracking-[0.25em] mb-2 flex items-center gap-2"><span className="w-6 h-[3px] bg-bauRed"></span>Human-in-the-loop</div>
        <h1 className="font-display text-5xl leading-none">FACULTY APPROVAL</h1>
        <p className="mt-3 text-[#333] max-w-2xl">Review the AI-generated proposal, budget analysis, and policy evidence. Only explicit faculty approval marks a proposal as approved.</p>
      </div>

      {error && <div className="border-[3px] border-bauRed bg-[#FFD9DE] p-4">{error}</div>}
      {msg && <div className="border-[3px] border-[#2E7D32] bg-[#DFF1E1] p-4 font-medium">{msg}</div>}

      <div className="grid lg:grid-cols-3 gap-6">
        <div className="bau-card p-4 bg-[#FBF7EF]">
          <h2 className="font-display text-xl mb-3 border-b-[3px] border-bauBlack pb-2">PENDING QUEUE</h2>
          <div className="space-y-3">
            {pending.map(e => (
              <button key={e.id} onClick={()=>setSelected(e.id)} className={`w-full text-left p-3 border-[3px] border-bauBlack ${selected===e.id?'bg-bauYellow shadow-[4px_4px_0_#111]':'bg-cream'}`}>
                <div className="flex justify-between gap-2"><span className="font-bold">{e.name}</span><Badge status={e.status} /></div>
                <div className="text-xs text-[#444] mt-1">{e.category} • Rs. {Number(e.budget_limit||0).toLocaleString()}</div>
              </button>
            ))}
            {pending.length===0 && <div className="text-[#555]">No pending approvals. Events awaiting review will appear here.</div>}
          </div>
          <div className="mt-4 pt-3 border-t-2 border-[#11111122]">
            <div className="font-heading text-xs uppercase mb-2">All events</div>
            <select className="bau-input" value={selected} onChange={e=>setSelected(e.target.value)}>
              <option value="">Select event...</option>
              {events.map(e => <option key={e.id} value={e.id}>{e.name} ({e.status})</option>)}
            </select>
          </div>
        </div>

        <div className="lg:col-span-2 space-y-6">
          {!p ? (
            <div className="bau-card p-8 bg-cream text-center text-[#555] font-heading uppercase tracking-wider">Select an event to review its proposal.</div>
          ) : (
            <>
              <div className="bau-card p-5 bg-cream">
                <div className="flex justify-between gap-4 flex-wrap border-b-[3px] border-bauBlack pb-3 mb-4">
                  <div>
                    <h2 className="font-display text-3xl">{p.proposal_data?.title}</h2>
                    <div className="text-sm text-[#444] mt-1">Event: {detail?.event?.name} • Status: <Badge status={detail?.event?.status} /></div>
                  </div>
                  <div className="text-sm">
                    <div><span className="font-bold">Participants:</span> {p.proposal_data?.expected_participants}</div>
                    <div><span className="font-bold">Venue:</span> {p.proposal_data?.venue?.name}</div>
                    <div><span className="font-bold">Budget:</span> Rs. {Number(p.budget_review?.total_estimated_cost||0).toLocaleString()} / Rs. {Number(p.budget_review?.budget_limit||0).toLocaleString()}</div>
                  </div>
                </div>

                <div className="grid md:grid-cols-2 gap-4 mb-4">
                  <div className="border-2 border-bauBlack p-3 bg-[#FBF7EF]">
                    <div className="font-heading text-xs uppercase mb-2">Budget Review</div>
                    <div className="mb-1">Status: <span className="font-bold">{p.budget_review?.status}</span></div>
                    <div className="mb-1">Within budget: {p.budget_review?.within_budget ? 'Yes' : `No (over by Rs. ${Number(p.budget_review?.over_by||0).toLocaleString()})`}</div>
                    <div className="text-xs text-[#444]">{(p.budget_review?.violations||[]).length} violation(s)</div>
                  </div>
                  <div className="border-2 border-bauBlack p-3 bg-[#FBF7EF]">
                    <div className="font-heading text-xs uppercase mb-2">Policy Review (A2A)</div>
                    <div className="mb-1">Status: <span className="font-bold">{p.policy_review?.status}</span></div>
                    <div className="mb-1">A2A used: {p.policy_review?.a2a?.used ? 'Yes (separate service)' : 'Fallback/local'}</div>
                    <div className="text-xs text-[#444]">{(p.policy_review?.violations||[]).length} violation(s)</div>
                  </div>
                </div>

                <div className="mb-4">
                  <div className="font-heading text-xs uppercase mb-2">Policy & Budget Issues</div>
                  <div className="space-y-2">
                    {[...(p.budget_review?.violations||[]).map(v=>({type:'Budget', msg:v.message})), ...(p.policy_review?.violations||[]).map(v=>({type:'Policy', msg:v.message}))].map((v,i)=>(
                      <div key={i} className="border-l-4 border-bauRed pl-3 text-sm"><span className="font-bold">{v.type}:</span> {v.msg}</div>
                    ))}
                    {((p.budget_review?.violations||[]).length + (p.policy_review?.violations||[]).length) === 0 && <div className="text-green-700 text-sm">No violations detected.</div>}
                  </div>
                </div>

                <div className="mb-4">
                  <div className="font-heading text-xs uppercase mb-2">Supporting Evidence (RAG)</div>
                  <div className="space-y-2 max-h-56 overflow-auto">
                    {(p.evidence||[]).slice(0,6).map((e,i)=>(
                      <div key={i} className="border-2 border-bauBlack p-2 bg-[#FBF7EF] text-sm">
                        <div className="font-semibold">{e.source} <span className="text-xs font-normal text-[#444]">(p.{e.page || '—'} {e.section || ''})</span></div>
                        <div className="text-xs text-[#333] mt-1">"{(e.excerpt||'').slice(0,220)}{(e.excerpt||'').length>220?'...':''}"</div>
                      </div>
                    ))}
                    {(!p.evidence || p.evidence.length===0) && <div className="text-sm text-[#555]">No evidence attached.</div>}
                  </div>
                </div>

                <div className="border-t-[3px] border-bauBlack pt-4">
                  <div className="grid md:grid-cols-2 gap-4 mb-4">
                    <div>
                      <label className="bau-label">Faculty Name</label>
                      <input className="bau-input" value={actor} onChange={e=>setActor(e.target.value)} />
                    </div>
                    <div>
                      <label className="bau-label">Comments / Reason (required for reject or revision)</label>
                      <textarea className="bau-input min-h-[90px]" value={comments} onChange={e=>setComments(e.target.value)} placeholder="Enter decision comments..." />
                    </div>
                  </div>
                  <div className="flex flex-wrap gap-3">
                    <button disabled={busy} onClick={()=>act('approve')} className="bau-btn bg-[#2E7D32] text-white inline-flex items-center gap-2 disabled:opacity-60"><Check size={16}/> Approve</button>
                    <button disabled={busy} onClick={()=>act('reject')} className="bau-btn bg-bauRed text-white inline-flex items-center gap-2 disabled:opacity-60"><X size={16}/> Reject</button>
                    <button disabled={busy} onClick={()=>act('revise')} className="bau-btn bg-bauYellow text-bauBlack inline-flex items-center gap-2 disabled:opacity-60"><MessageSquare size={16}/> Request Changes</button>
                  </div>
                  <p className="text-xs text-[#555] mt-3">Approval is explicit: proposals remain pending until a faculty member approves them here.</p>
                </div>
              </div>

              <div className="bau-card p-5 bg-[#FBF7EF]">
                <h3 className="font-display text-xl mb-3 border-b-[3px] border-bauBlack pb-2">APPROVAL HISTORY</h3>
                {(detail?.approvals||[]).length===0 ? <div className="text-[#555]">No decisions recorded yet.</div> : (
                  <div className="space-y-2">{detail.approvals.map(a => (
                    <div key={a.id} className="border-2 border-bauBlack p-3 bg-cream flex justify-between gap-3">
                      <div>
                        <div className="font-bold uppercase text-sm">{a.decision.replace('_',' ')}</div>
                        <div className="text-sm">{a.actor_name} ({a.actor_role})</div>
                        {a.comments && <div className="text-sm text-[#444] mt-1">"{a.comments}"</div>}
                      </div>
                      <div className="text-xs text-[#444] whitespace-nowrap">{a.created_at?.slice(0,19).replace('T',' ')}</div>
                    </div>
                  ))}</div>
                )}
              </div>
            </>
          )}
        </div>
      </div>
    </div>
  )
}
