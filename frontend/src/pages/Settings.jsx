import React, { useEffect, useState } from 'react'
import { RefreshCw, Server, Bot, Workflow, Link2, Database, Webhook } from 'lucide-react'
import { api } from '../lib/api'

function StatusRow({ name, ok, detail }) {
  return (
    <div className="flex items-start justify-between gap-4 border-[2px] border-bauBlack p-3 bg-cream">
      <div>
        <div className="font-heading text-sm uppercase tracking-wide">{name}</div>
        {detail && <div className="text-xs text-[#444] mt-1 whitespace-pre-wrap break-words">{detail}</div>}
      </div>
      <span className={`px-2 py-1 border-2 border-bauBlack text-xs font-bold uppercase ${ok ? 'bg-[#BFE3C6]' : 'bg-[#FFD9DE]'}`}>{ok ? 'OK' : 'ISSUE'}</span>
    </div>
  )
}

export default function SettingsPage() {
  const [status, setStatus] = useState(null)
  const [logs, setLogs] = useState([])
  const [error, setError] = useState('')

  const load = async () => {
    setError('')
    try {
      const [s, l] = await Promise.all([api.integrations(), api.n8nLogs().catch(()=>({logs:[]}))])
      setStatus(s); setLogs(l.logs || [])
    } catch (e) { setError(e.message) }
  }
  useEffect(() => { load() }, [])

  return (
    <div className="space-y-6">
      <div className="flex items-end justify-between gap-4 flex-wrap">
        <div>
          <div className="font-heading text-xs uppercase tracking-[0.25em] mb-2 flex items-center gap-2"><span className="w-6 h-[3px] bg-bauBlack"></span>System</div>
          <h1 className="font-display text-5xl leading-none">SETTINGS & INTEGRATIONS</h1>
          <p className="mt-3 text-[#333] max-w-2xl">Live status for the multi-agent system, RAG, database, A2A policy service, and n8n automation.</p>
        </div>
        <button onClick={load} className="bau-btn bg-bauYellow text-bauBlack inline-flex items-center gap-2"><RefreshCw size={16}/> Refresh</button>
      </div>
      {error && <div className="border-[3px] border-bauRed bg-[#FFD9DE] p-4">{error}</div>}

      <div className="grid lg:grid-cols-2 gap-6">
        <div className="bau-card p-5 bg-[#FBF7EF] space-y-3">
          <h2 className="font-display text-2xl mb-2 border-b-[3px] border-bauBlack pb-2 flex items-center gap-2"><Server size={20}/> CORE SERVICES</h2>
          <StatusRow name="Backend API" ok={status?.backend?.status === 'ok'} detail={`Service: ${status?.backend?.status || 'unknown'} | ${status?.backend?.time || ''}`} />
          <StatusRow name="Database" ok={!!status?.database?.ok} detail={status?.database?.url || ''} />
          <StatusRow name="RAG / ChromaDB" ok={!!status?.rag?.available} detail={`Collection: ${status?.rag?.collection || '—'} | Chunks: ${status?.rag?.document_chunks ?? '—'} | Embedding: ${status?.rag?.embedding || '—'}`} />
          <StatusRow name="CrewAI" ok={!!status?.crewai?.installed} detail={status?.crewai?.installed ? 'CrewAI package installed. Agents: Event Planner, Budget Reviewer, Policy Reviewer.' : (status?.crewai?.error || 'Not installed')} />
          <StatusRow name="LangGraph" ok={!!status?.langgraph?.installed} detail={status?.langgraph?.installed ? 'LangGraph workflow orchestrator active (validate → RAG → planner → budget → policy A2A → conflict → revision loop → finalize).' : (status?.langgraph?.error || 'Not installed')} />
        </div>

        <div className="bau-card p-5 bg-[#FBF7EF] space-y-3">
          <h2 className="font-display text-2xl mb-2 border-b-[3px] border-bauBlack pb-2 flex items-center gap-2"><Link2 size={20}/> INTEGRATIONS</h2>
          <StatusRow name="A2A Policy Reviewer (Separate Service)" ok={!!status?.a2a_policy_service?.available} detail={`URL: ${status?.a2a_policy_service?.url || '—'}${status?.a2a_policy_service?.error ? ` | Error: ${status.a2a_policy_service.error}` : ''}${status?.a2a_policy_service?.agent_card ? ` | Agent: ${status.a2a_policy_service.agent_card.name}` : ''}`} />
          <StatusRow name="n8n Webhook" ok={!!status?.n8n?.enabled} detail={`Enabled: ${status?.n8n?.enabled} | Webhook: ${status?.n8n?.webhook_url || '—'} | ${status?.n8n?.note || ''}`} />
          <StatusRow name="LLM Provider" ok={!!status?.llm?.configured} detail={`Provider: ${status?.llm?.provider || '—'} | Model: ${status?.llm?.model || '—'} | Mode: ${status?.llm?.mode || '—'}${!status?.llm?.configured ? ' | Set OPENAI_API_KEY in .env for LLM-powered CrewAI runs. Deterministic RAG+rules engine remains functional.' : ''}`} />
          <div className="border-[2px] border-bauBlack p-3 bg-cream">
            <div className="font-heading text-sm uppercase tracking-wide mb-2">A2A Agent Card Endpoint</div>
            <div className="text-xs text-[#444] break-all">GET {status?.a2a_policy_service?.url || 'http://127.0.0.1:8001'}/.well-known/agent.json</div>
            <div className="text-xs text-[#444] break-all mt-1">POST {status?.a2a_policy_service?.url || 'http://127.0.0.1:8001'}/a2a/tasks/send</div>
          </div>
        </div>
      </div>

      <div className="bau-card p-5 bg-cream overflow-x-auto">
        <h2 className="font-display text-2xl mb-4 border-b-[3px] border-bauBlack pb-2 flex items-center gap-2"><Webhook size={20}/> N8N INTEGRATION LOGS</h2>
        <table className="w-full text-sm">
          <thead><tr className="border-b-[3px] border-bauBlack">
            {['Time','Action','Status','Event ID','Error'].map(h=><th key={h} className="py-2 pr-3 text-left font-heading text-xs uppercase tracking-wider">{h}</th>)}
          </tr></thead>
          <tbody>
            {logs.map(l => (
              <tr key={l.id} className="border-b-2 border-[#11111122]">
                <td className="py-2 pr-3 text-xs">{l.created_at?.slice(0,19).replace('T',' ')}</td>
                <td className="py-2 pr-3">{l.action}</td>
                <td className="py-2 pr-3"><span className={`px-2 py-1 border-2 border-bauBlack text-xs font-bold uppercase ${l.status==='success'?'bg-[#BFE3C6]':l.status==='skipped'?'bg-bauYellow':'bg-[#FFD9DE]'}`}>{l.status}</span></td>
                <td className="py-2 pr-3 text-xs">{l.event_id || '—'}</td>
                <td className="py-2 pr-3 text-xs text-bauRed">{l.error || ''}</td>
              </tr>
            ))}
            {logs.length===0 && <tr><td colSpan={5} className="py-6 text-center text-[#555]">No n8n logs yet. Logs appear when events are registered or decisions are made.</td></tr>}
          </tbody>
        </table>
      </div>

      <div className="bau-card p-5 bg-[#FBF7EF]">
        <h2 className="font-display text-2xl mb-3 border-b-[3px] border-bauBlack pb-2">ENVIRONMENT CONFIG</h2>
        <div className="grid md:grid-cols-2 gap-3 text-sm">
          {[
            ['LLM_PROVIDER', 'openai | azure | ollama | mock'],
            ['OPENAI_API_KEY', 'Your LLM API key (do not commit)'],
            ['LLM_MODEL', 'e.g. gpt-4o-mini'],
            ['POLICY_A2A_URL', 'http://127.0.0.1:8001'],
            ['N8N_WEBHOOK_URL', 'http://localhost:5678/webhook/campus-event-request'],
            ['N8N_STATUS_WEBHOOK_URL', 'http://localhost:5678/webhook/campus-event-status'],
            ['MAX_REVISION_ITERATIONS', '2'],
          ].map(([k,v]) => (
            <div key={k} className="border-2 border-bauBlack p-3 bg-cream"><div className="font-mono font-bold text-xs">{k}</div><div className="text-xs text-[#444] mt-1">{v}</div></div>
          ))}
        </div>
      </div>
    </div>
  )
}
