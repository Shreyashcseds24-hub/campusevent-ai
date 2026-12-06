import React, { useEffect, useState } from 'react'
import { useParams, Link } from 'react-router-dom'
import { Play, RefreshCw, AlertTriangle, CheckCircle2, Bot, FileSearch, Scale, Shield } from 'lucide-react'
import { api } from '../lib/api'

function StatusBadge({ status }) {
  const map = {
    approved: 'bg-[#BFE3C6]', compliant: 'bg-[#BFE3C6]', completed: 'bg-[#BFE3C6]', ok: 'bg-[#BFE3C6]',
    rejected: 'bg-[#FFD9DE]', failed: 'bg-[#FFD9DE]', needs_revision: 'bg-[#FFD9A8]', warning: 'bg-[#FFD9A8]',
    pending_approval: 'bg-bauYellow', running: 'bg-[#A9C4FF]', planning: 'bg-[#A9C4FF]',
  }
  return <span className={`inline-block px-2 py-1 border-2 border-bauBlack text-xs font-bold uppercase ${map[status] || 'bg-[#E8E1D6]'}`}>{String(status || 'unknown').replace('_',' ')}</span>
}

function Section({ title, icon: Icon, color = 'bg-cream', children }) {
  return (
    <div className={`bau-card p-5 ${color}`}>
      <div className="flex items-center gap-2 mb-4 border-b-[3px] border-bauBlack pb-3">
        {Icon && <Icon size={20} />}
        <h2 className="font-display text-xl">{title}</h2>
      </div>
      {children}
    </div>
  )
}

export default function Workspace() {
  const { eventId: routeId } = useParams()
  const [events, setEvents] = useState([])
  const [selected, setSelected] = useState(routeId || '')
  const [workflow, setWorkflow] = useState(null)
  const [proposal, setProposal] = useState(null)
  const [loading, setLoading] = useState(false)
  const [planning, setPlanning] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => { api.listEvents().then(setEvents).catch(e => setError(e.message)) }, [])
  useEffect(() => { if (routeId) setSelected(routeId) }, [routeId])

  const load = async (id) => {
    if (!id) return
    setLoading(true); setError('')
    try {
      const [w, p] = await Promise.allSettled([api.getWorkflow(id), api.getProposal(id)])
      setWorkflow(w.status === 'fulfilled' ? w.value : null)
      setProposal(p.status === 'fulfilled' ? p.value : null)
      if (w.status === 'rejected' && p.status === 'rejected') setError('No workflow/proposal found yet. Run AI planning.')
    } catch (e) { setError(e.message) }
    finally { setLoading(false) }
  }

  useEffect(() => { if (selected) load(selected) }, [selected])

  const runPlan = async () => {
    if (!selected) return
    setPlanning(true); setError('')
    try {
      await api.planEvent(selected)
      await load(selected)
      const ev = await api.listEvents(); setEvents(ev)
    } catch (e) { setError(e.message) }
    finally { setPlanning(false) }
  }

  const latest = proposal?.latest
  const wf = workflow?.latest
  const event = proposal?.event || events.find(e => e.id === selected)

  return (
    <div className="space-y-6">
      <div className="flex items-end justify-between gap-4 flex-wrap">
        <div>
          <div className="font-heading text-xs uppercase tracking-[0.25em] mb-2 flex items-center gap-2"><span className="w-6 h-[3px] bg-bauBlue"></span>LangGraph Orchestration</div>
          <h1 className="font-display text-5xl leading-none">AI PLANNING WORKSPACE</h1>
          <p className="mt-3 text-[#333] max-w-2xl">Live multi-agent workflow: Event Planner, Budget Reviewer, and Policy Reviewer (A2A) collaborate with shared state.</p>
        </div>
        <div className="flex gap-3 flex-wrap">
          <select className="bau-input max-w-xs" value={selected} onChange={e => setSelected(e.target.value)}>
            <option value="">Select an event...</option>
            {events.map(e => <option key={e.id} value={e.id}>{e.name} ({e.status})</option>)}
          </select>
          <button onClick={runPlan} disabled={!selected || planning} className="bau-btn bg-bauRed text-white inline-flex items-center gap-2 disabled:opacity-60">
            <Play size={16} /> {planning ? 'Running...' : 'Run AI Planning'}
          </button>
          <button onClick={() => load(selected)} disabled={!selected || loading} className="bau-btn bg-cream inline-flex items-center gap-2"><RefreshCw size={16} /> Refresh</button>
        </div>
      </div>

      {error && <div className="border-[3px] border-bauRed bg-[#FFD9DE] p-4 font-medium">{error}</div>}

      {!selected && <div className="bau-card p-8 bg-[#FBF7EF] text-center font-heading uppercase tracking-wider text-[#555]">Select an event to view the AI planning workspace.</div>}

      {selected && (
        <>
          <div className="grid md:grid-cols-4 gap-4">
            <div className="bau-card p-4 bg-bauYellow"><div className="font-heading text-xs uppercase tracking-wider mb-1">Event</div><div className="font-bold text-lg">{event?.name || selected}</div><div className="text-sm mt-1">Status: <StatusBadge status={event?.status || latest?.status} /></div></div>
            <div className="bau-card p-4 bg-[#FBF7EF]"><div className="font-heading text-xs uppercase tracking-wider mb-1">Workflow Step</div><div className="font-bold text-lg">{wf?.current_step || '—'}</div><div className="text-sm mt-1">Iteration: {wf?.iteration ?? latest?.proposal_data?.iteration ?? 0}</div></div>
            <div className="bau-card p-4 bg-[#FBF7EF]"><div className="font-heading text-xs uppercase tracking-wider mb-1">Budget Review</div><div className="mt-1"><StatusBadge status={latest?.budget_review?.status} /></div><div className="text-sm mt-2">Total: Rs. {Number(latest?.budget_review?.total_estimated_cost || 0).toLocaleString()}</div></div>
            <div className="bau-card p-4 bg-[#FBF7EF]"><div className="font-heading text-xs uppercase tracking-wider mb-1">Policy Review (A2A)</div><div className="mt-1"><StatusBadge status={latest?.policy_review?.status} /></div><div className="text-sm mt-2">Violations: {(latest?.policy_review?.violations || []).length}</div></div>
          </div>

          <div className="grid lg:grid-cols-2 gap-6">
            <Section title="EVENT PLANNER OUTPUT" icon={Bot} color="bg-[#FBF7EF]">
              {latest?.proposal_data ? (
                <div className="space-y-3 text-sm">
                  <div><span className="font-bold">Title:</span> {latest.proposal_data.title}</div>
                  <div><span className="font-bold">Venue:</span> {latest.proposal_data.venue?.name} (capacity {latest.proposal_data.venue?.capacity})</div>
                  <div><span className="font-bold">Participants:</span> {latest.proposal_data.expected_participants}</div>
                  <div><span className="font-bold">Total Estimate:</span> Rs. {Number(latest.proposal_data.total_estimated_cost || 0).toLocaleString()}</div>
                  <div><span className="font-bold">Objectives:</span>
                    <ul className="list-disc ml-5 mt-1">{(latest.proposal_data.objectives || []).map((o,i)=><li key={i}>{o}</li>)}</ul>
                  </div>
                  <div><span className="font-bold">Schedule:</span>
                    <ul className="mt-1 space-y-1">{(latest.proposal_data.schedule || []).map((s,i)=><li key={i} className="border-l-4 border-bauBlue pl-2"><span className="font-semibold">{s.time}:</span> {s.activity}</li>)}</ul>
                  </div>
                </div>
              ) : <div className="text-[#555]">No proposal yet. Run AI planning.</div>}
            </Section>

            <Section title="BUDGET REVIEWER OUTPUT" icon={Scale} color="bg-[#FBF7EF]">
              {latest?.budget_review ? (
                <div className="space-y-3 text-sm">
                  <div className="flex gap-3 items-center"><span className="font-bold">Status:</span> <StatusBadge status={latest.budget_review.status} /></div>
                  <div><span className="font-bold">Total:</span> Rs. {Number(latest.budget_review.total_estimated_cost||0).toLocaleString()} / Limit Rs. {Number(latest.budget_review.budget_limit||0).toLocaleString()}</div>
                  <div><span className="font-bold">Within budget:</span> {latest.budget_review.within_budget ? 'Yes' : `No (over by Rs. ${Number(latest.budget_review.over_by||0).toLocaleString()})`}</div>
                  <div><span className="font-bold">Violations:</span>
                    {(latest.budget_review.violations||[]).length === 0 ? <span className="ml-2 text-green-700">None</span> : (
                      <ul className="mt-1 space-y-1">{latest.budget_review.violations.map((v,i)=><li key={i} className="border-l-4 border-bauRed pl-2">{v.message}</li>)}</ul>
                    )}
                  </div>
                  <div><span className="font-bold">Recommendations:</span>
                    <ul className="mt-1 space-y-1">{(latest.budget_review.recommendations||[]).slice(0,5).map((r,i)=><li key={i} className="border-l-4 border-bauYellow pl-2">{r.action || r}</li>)}</ul>
                  </div>
                </div>
              ) : <div className="text-[#555]">No budget review yet.</div>}
            </Section>

            <Section title="POLICY REVIEWER OUTPUT (A2A)" icon={Shield} color="bg-[#FBF7EF]">
              {latest?.policy_review ? (
                <div className="space-y-3 text-sm">
                  <div className="flex gap-3 items-center"><span className="font-bold">Status:</span> <StatusBadge status={latest.policy_review.status} /></div>
                  <div><span className="font-bold">A2A Service:</span> {latest.policy_review.a2a?.used ? <span className="text-green-700 font-semibold">Used (separate process)</span> : <span className="text-[#A05A00] font-semibold">Fallback used</span>}</div>
                  {latest.policy_review.a2a?.service_url && <div className="text-xs text-[#444]">Service: {latest.policy_review.a2a.service_url} {latest.policy_review.a2a?.task_id ? `| Task: ${latest.policy_review.a2a.task_id}` : ''}</div>}
                  {latest.policy_review.a2a?.error && <div className="text-xs text-[#A05A00]">A2A note: {latest.policy_review.a2a.error}</div>}
                  <div><span className="font-bold">Summary:</span> {latest.policy_review.summary}</div>
                  <div><span className="font-bold">Violations:</span>
                    {(latest.policy_review.violations||[]).length === 0 ? <span className="ml-2 text-green-700">None</span> : (
                      <ul className="mt-1 space-y-2">{latest.policy_review.violations.map((v,i)=>(
                        <li key={i} className="border-l-4 border-bauRed pl-2">
                          <div className="font-semibold">{v.policy || v.type}</div>
                          <div>{v.message}</div>
                          {v.evidence && <div className="text-xs text-[#444] mt-1">Evidence: {v.evidence.source} (p.{v.evidence.page}) — "{(v.evidence.excerpt||'').slice(0,140)}..."</div>}
                        </li>
                      ))}</ul>
                    )}
                  </div>
                </div>
              ) : <div className="text-[#555]">No policy review yet.</div>}
            </Section>

            <Section title="CONFLICTS & REVISION HISTORY" icon={AlertTriangle} color="bg-[#FBF7EF]">
              <div className="space-y-3 text-sm">
                <div><span className="font-bold">Detected conflicts:</span> {(latest?.conflicts||[]).length}</div>
                {(latest?.conflicts||[]).length > 0 ? (
                  <ul className="space-y-1">{latest.conflicts.map((c,i)=><li key={i} className="border-l-4 border-bauRed pl-2"><span className="font-semibold uppercase text-xs">{c.severity}</span> [{c.source}] {c.message}</li>)}</ul>
                ) : <div className="text-green-700 flex items-center gap-2"><CheckCircle2 size={16}/> No unresolved conflicts.</div>}
                <div className="pt-2 border-t-2 border-[#11111122]">
                  <div className="font-bold mb-2">Revision notes:</div>
                  <div>{latest?.revision_notes || 'No revisions recorded.'}</div>
                </div>
                <div className="pt-2 border-t-2 border-[#11111122]">
                  <div className="font-bold mb-2">Workflow log:</div>
                  <div className="max-h-48 overflow-auto space-y-1 font-mono text-xs bg-[#F7F1E5] border-2 border-bauBlack p-2">
                    {(wf?.logs || []).map((l, i) => <div key={i}>[{String(l.time||'').slice(11,19)}] {l.step}: {l.message}</div>)}
                    {(!wf?.logs || wf.logs.length===0) && <div>No logs yet.</div>}
                  </div>
                </div>
              </div>
            </Section>
          </div>

          <Section title="RAG EVIDENCE" icon={FileSearch} color="bg-[#FBF7EF]">
            <div className="grid md:grid-cols-2 gap-3">
              {(latest?.evidence || []).slice(0,8).map((e, i) => (
                <div key={i} className="border-2 border-bauBlack p-3 bg-cream">
                  <div className="flex justify-between gap-2 mb-1">
                    <span className="font-bold text-sm">{e.source || e.filename}</span>
                    <span className="text-xs font-heading uppercase bg-bauYellow px-1 border border-bauBlack">{e.doc_type || e.type || 'evidence'}</span>
                  </div>
                  <div className="text-xs text-[#444] mb-1">Page/Section: {e.page || '—'} {e.section ? `(${e.section})` : ''}</div>
                  <div className="text-sm text-[#222]">"{(e.excerpt || '').slice(0, 220)}{(e.excerpt||'').length>220?'...':''}"</div>
                </div>
              ))}
              {(!latest?.evidence || latest.evidence.length===0) && <div className="text-[#555]">No evidence captured yet.</div>}
            </div>
            <div className="mt-4 flex gap-3">
              <Link to={`/approval/${selected}`} className="bau-btn bg-bauBlue text-white inline-flex items-center gap-2">Go to Faculty Approval</Link>
              <Link to={`/budget/${selected}`} className="bau-btn bg-bauYellow text-bauBlack inline-flex items-center gap-2">View Budget Analysis</Link>
            </div>
          </Section>
        </>
      )}
    </div>
  )
}
