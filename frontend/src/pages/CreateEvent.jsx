import React, { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Send, Sparkles } from 'lucide-react'
import { api } from '../lib/api'

const initial = {
  name: '',
  category: 'Technical',
  description: '',
  event_date: '',
  start_time: '',
  end_time: '',
  expected_participants: 100,
  preferred_venue: 'Main Auditorium',
  budget_limit: 50000,
  additional_requirements: '',
  requester_name: '',
  requester_email: '',
}

export default function CreateEvent() {
  const [form, setForm] = useState(initial)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [created, setCreated] = useState(null)
  const navigate = useNavigate()

  const set = (k, v) => setForm(f => ({ ...f, [k]: v }))

  const onSubmit = async (e) => {
    e.preventDefault()
    setLoading(true); setError('')
    try {
      const payload = { ...form, expected_participants: Number(form.expected_participants), budget_limit: Number(form.budget_limit) }
      const event = await api.createEvent(payload)
      setCreated(event)
      // auto-run planning
      await api.planEvent(event.id)
      navigate(`/workspace/${event.id}`)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex items-end justify-between gap-4 flex-wrap">
        <div>
          <div className="font-heading text-xs uppercase tracking-[0.25em] mb-2 flex items-center gap-2"><span className="w-6 h-[3px] bg-bauRed"></span>New Request</div>
          <h1 className="font-display text-5xl leading-none">CREATE EVENT</h1>
          <p className="mt-3 text-[#333] max-w-2xl">Submit an event request. The AI planning workflow will retrieve guidelines, estimate costs, review policy via A2A, and prepare a proposal for faculty approval.</p>
        </div>
        <div className="hidden md:block relative w-28 h-28">
          <div className="absolute inset-0 rounded-full bg-bauRed border-[3px] border-bauBlack"></div>
          <div className="absolute bottom-0 right-0 w-14 h-14 bg-bauYellow border-[3px] border-bauBlack"></div>
        </div>
      </div>

      {error && <div className="border-[3px] border-bauRed bg-[#FFD9DE] p-4 font-medium">{error}</div>}

      <form onSubmit={onSubmit} className="grid lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 bau-card p-6 bg-cream space-y-5">
          <div className="grid md:grid-cols-2 gap-4">
            <div>
              <label className="bau-label">Event Name *</label>
              <input className="bau-input" value={form.name} onChange={e => set('name', e.target.value)} required placeholder="e.g. TechFest 2026" />
            </div>
            <div>
              <label className="bau-label">Event Category</label>
              <select className="bau-input" value={form.category} onChange={e => set('category', e.target.value)}>
                {['Technical','Cultural','Sports','Seminar','Workshop','General'].map(c => <option key={c} value={c}>{c}</option>)}
              </select>
            </div>
          </div>

          <div>
            <label className="bau-label">Event Description</label>
            <textarea className="bau-input min-h-[110px]" value={form.description} onChange={e => set('description', e.target.value)} placeholder="Describe the event goals and activities..." />
          </div>

          <div className="grid md:grid-cols-3 gap-4">
            <div>
              <label className="bau-label">Proposed Date</label>
              <input type="date" className="bau-input" value={form.event_date} onChange={e => set('event_date', e.target.value)} />
            </div>
            <div>
              <label className="bau-label">Start Time</label>
              <input type="time" className="bau-input" value={form.start_time} onChange={e => set('start_time', e.target.value)} />
            </div>
            <div>
              <label className="bau-label">End Time</label>
              <input type="time" className="bau-input" value={form.end_time} onChange={e => set('end_time', e.target.value)} />
            </div>
          </div>

          <div className="grid md:grid-cols-3 gap-4">
            <div>
              <label className="bau-label">Expected Participants *</label>
              <input type="number" min="1" className="bau-input" value={form.expected_participants} onChange={e => set('expected_participants', e.target.value)} required />
            </div>
            <div>
              <label className="bau-label">Preferred Venue</label>
              <select className="bau-input" value={form.preferred_venue} onChange={e => set('preferred_venue', e.target.value)}>
                {['Main Auditorium','Open Ground','Seminar Hall A','Seminar Hall B','Computer Lab'].map(v => <option key={v} value={v}>{v}</option>)}
              </select>
            </div>
            <div>
              <label className="bau-label">Available Budget (Rs.) *</label>
              <input type="number" min="1" className="bau-input" value={form.budget_limit} onChange={e => set('budget_limit', e.target.value)} required />
            </div>
          </div>

          <div>
            <label className="bau-label">Additional Requirements</label>
            <textarea className="bau-input min-h-[100px]" value={form.additional_requirements} onChange={e => set('additional_requirements', e.target.value)} placeholder="e.g. sound system, refreshments, certificates, event materials" />
          </div>

          <div className="grid md:grid-cols-2 gap-4">
            <div>
              <label className="bau-label">Requester Name</label>
              <input className="bau-input" value={form.requester_name} onChange={e => set('requester_name', e.target.value)} placeholder="Student / organizer name" />
            </div>
            <div>
              <label className="bau-label">Requester Email</label>
              <input type="email" className="bau-input" value={form.requester_email} onChange={e => set('requester_email', e.target.value)} placeholder="name@college.edu" />
            </div>
          </div>

          <div className="flex flex-wrap gap-4 pt-2">
            <button type="submit" disabled={loading} className="bau-btn bg-bauRed text-white inline-flex items-center gap-2 disabled:opacity-60">
              <Send size={18} /> {loading ? 'Planning...' : 'Submit & Run AI Planning'}
            </button>
            <button type="button" onClick={() => setForm(initial)} className="bau-btn bg-cream text-bauBlack">Reset</button>
          </div>
        </div>

        <div className="space-y-6">
          <div className="bau-card p-5 bg-bauYellow">
            <div className="flex items-center gap-2 mb-3"><Sparkles size={18} /><h3 className="font-display text-xl">WHAT HAPPENS NEXT</h3></div>
            <ol className="space-y-3 text-sm">
              {['Request is registered (and sent to n8n webhook).','RAG retrieves guidelines, venue rules, and catalogue prices.','Event Planner Agent drafts the proposal.','Budget Reviewer Agent checks costs.','Policy Reviewer Agent (A2A service) checks compliance.','LangGraph resolves conflicts and prepares final proposal.','Faculty approves, rejects, or requests changes.'].map((t, i) => (
                <li key={i} className="flex gap-3"><span className="font-display text-base">{i+1}.</span><span>{t}</span></li>
              ))}
            </ol>
          </div>
          <div className="bau-card p-5 bg-[#FBF7EF]">
            <h3 className="font-display text-xl mb-3">SAMPLE SCENARIO</h3>
            <p className="text-sm leading-relaxed mb-3">"Organize a technical fest for 300 students with a budget of ₹50,000. We need an auditorium, sound system, refreshments, certificates, and event materials."</p>
            <button type="button" className="bau-btn bg-bauBlue text-white text-sm" onClick={() => setForm({
              ...initial,
              name: 'TechFest 2026',
              category: 'Technical',
              description: 'Organize a technical fest with workshops, demos, and student showcases.',
              event_date: '2026-04-15',
              start_time: '09:00',
              end_time: '17:00',
              expected_participants: 300,
              preferred_venue: 'Main Auditorium',
              budget_limit: 50000,
              additional_requirements: 'Need auditorium, sound system, refreshments, certificates, and event materials.',
              requester_name: 'Student Council',
              requester_email: 'council@college.edu',
            })}>Load Sample</button>
          </div>
        </div>
      </form>
    </div>
  )
}
