import React, { useEffect, useState } from 'react'
import { useParams } from 'react-router-dom'
import { PieChart, Pie, Cell, Tooltip, ResponsiveContainer, BarChart, Bar, XAxis, YAxis, CartesianGrid, Legend } from 'recharts'
import { api } from '../lib/api'

const COLORS = ['#D7263D', '#F4B400', '#1E4CA1', '#111111', '#8FD3A8', '#F28B82', '#A9C4FF', '#FFB86B']

export default function Budget() {
  const { eventId } = useParams()
  const [events, setEvents] = useState([])
  const [selected, setSelected] = useState(eventId || '')
  const [detail, setDetail] = useState(null)

  useEffect(() => { api.listEvents().then(setEvents) }, [])
  useEffect(() => { if (eventId) setSelected(eventId) }, [eventId])
  useEffect(() => { if (selected) api.getProposal(selected).then(setDetail).catch(()=>setDetail(null)) }, [selected])

  const p = detail?.latest
  const budget = p?.budget_review
  const breakdown = budget?.breakdown || []
  const total = Number(budget?.total_estimated_cost || 0)
  const limit = Number(budget?.budget_limit || 0)
  const remaining = Math.max(0, limit - total)

  const pieData = breakdown.filter(b => b.line_total > 0).map(b => ({ name: b.item_name, value: Number(b.line_total) }))
  const compareData = breakdown.filter(b => b.catalogue_unit_price != null).slice(0, 8).map(b => ({
    name: b.item_name.length > 14 ? b.item_name.slice(0,14)+'…' : b.item_name,
    Catalogue: Number(b.catalogue_unit_price || 0),
    Proposed: Number(b.proposed_unit_price || 0),
  }))

  return (
    <div className="space-y-6">
      <div className="flex items-end justify-between gap-4 flex-wrap">
        <div>
          <div className="font-heading text-xs uppercase tracking-[0.25em] mb-2 flex items-center gap-2"><span className="w-6 h-[3px] bg-bauYellow"></span>Financial Review</div>
          <h1 className="font-display text-5xl leading-none">BUDGET ANALYSIS</h1>
        </div>
        <select className="bau-input max-w-xs" value={selected} onChange={e=>setSelected(e.target.value)}>
          <option value="">Select an event...</option>
          {events.map(e => <option key={e.id} value={e.id}>{e.name}</option>)}
        </select>
      </div>

      {!p && <div className="bau-card p-8 bg-[#FBF7EF] text-center font-heading uppercase tracking-wider text-[#555]">Select an event with a generated proposal to see budget analysis.</div>}

      {p && (
        <>
          <div className="grid sm:grid-cols-2 xl:grid-cols-4 gap-5">
            {[
              { label: 'Estimated Expenditure', value: `Rs. ${total.toLocaleString()}`, color: 'bg-bauRed text-white' },
              { label: 'Available Budget', value: `Rs. ${limit.toLocaleString()}`, color: 'bg-bauBlue text-white' },
              { label: 'Remaining Balance', value: `Rs. ${remaining.toLocaleString()}`, color: 'bg-bauYellow' },
              { label: 'Budget Status', value: (budget?.status || '—').replace('_',' '), color: budget?.within_budget ? 'bg-[#BFE3C6]' : 'bg-[#FFD9DE]' },
            ].map((c) => (
              <div key={c.label} className={`bau-card p-5 ${c.color}`}>
                <div className="font-heading text-xs uppercase tracking-wider mb-2">{c.label}</div>
                <div className="font-display text-3xl leading-tight">{c.value}</div>
              </div>
            ))}
          </div>

          <div className="grid lg:grid-cols-2 gap-6">
            <div className="bau-card p-5 bg-cream">
              <h2 className="font-display text-2xl mb-4 border-b-[3px] border-bauBlack pb-2">CATEGORY BREAKDOWN</h2>
              <div className="h-[300px]">
                {pieData.length > 0 ? (
                  <ResponsiveContainer width="100%" height="100%">
                    <PieChart>
                      <Pie data={pieData} dataKey="value" nameKey="name" outerRadius={110} stroke="#111" strokeWidth={2} label={({name}) => name.length > 12 ? name.slice(0,12)+'…' : name}>
                        {pieData.map((_, i) => <Cell key={i} fill={COLORS[i % COLORS.length]} />)}
                      </Pie>
                      <Tooltip />
                    </PieChart>
                  </ResponsiveContainer>
                ) : <div className="h-full flex items-center justify-center text-[#555]">No breakdown data.</div>}
              </div>
            </div>
            <div className="bau-card p-5 bg-cream">
              <h2 className="font-display text-2xl mb-4 border-b-[3px] border-bauBlack pb-2">CATALOGUE VS PROPOSED</h2>
              <div className="h-[300px]">
                {compareData.length > 0 ? (
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={compareData}>
                      <CartesianGrid stroke="#11111122" />
                      <XAxis dataKey="name" tick={{fontSize:11}} stroke="#111" />
                      <YAxis tick={{fontSize:11}} stroke="#111" />
                      <Tooltip />
                      <Legend />
                      <Bar dataKey="Catalogue" fill="#1E4CA1" stroke="#111" strokeWidth={2} />
                      <Bar dataKey="Proposed" fill="#F4B400" stroke="#111" strokeWidth={2} />
                    </BarChart>
                  </ResponsiveContainer>
                ) : <div className="h-full flex items-center justify-center text-[#555]">No comparison data.</div>}
              </div>
            </div>
          </div>

          <div className="bau-card p-5 bg-cream overflow-x-auto">
            <h2 className="font-display text-2xl mb-4 border-b-[3px] border-bauBlack pb-2">COST CATALOGUE COMPARISON</h2>
            <table className="w-full text-sm">
              <thead><tr className="border-b-[3px] border-bauBlack">
                {['Item','Qty','Unit','Catalogue Price','Proposed Price','Line Total','Source','Note'].map(h=><th key={h} className="py-2 pr-3 text-left font-heading text-xs uppercase tracking-wider">{h}</th>)}
              </tr></thead>
              <tbody>
                {breakdown.map((b, i) => (
                  <tr key={i} className="border-b-2 border-[#11111122]">
                    <td className="py-2 pr-3 font-medium">{b.item_name}</td>
                    <td className="py-2 pr-3">{b.quantity}</td>
                    <td className="py-2 pr-3">{b.unit}</td>
                    <td className="py-2 pr-3">{b.catalogue_unit_price != null ? `Rs. ${b.catalogue_unit_price}` : '—'}</td>
                    <td className="py-2 pr-3">{b.proposed_unit_price != null ? `Rs. ${b.proposed_unit_price}` : '—'}</td>
                    <td className="py-2 pr-3 font-semibold">Rs. {Number(b.line_total||0).toLocaleString()}</td>
                    <td className="py-2 pr-3"><span className="text-xs uppercase font-bold">{String(b.source||'').replace('_',' ')}</span></td>
                    <td className="py-2 pr-3 text-xs text-[#444]">{b.note}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="grid lg:grid-cols-2 gap-6">
            <div className="bau-card p-5 bg-[#FBF7EF]">
              <h2 className="font-display text-2xl mb-3 border-b-[3px] border-bauBlack pb-2">BUDGET CONFLICTS</h2>
              {(budget?.violations||[]).length===0 ? <div className="text-green-700 font-medium">No budget conflicts detected.</div> : (
                <ul className="space-y-2">{budget.violations.map((v,i)=><li key={i} className="border-l-4 border-bauRed pl-3 py-1"><div className="font-bold text-xs uppercase">{v.severity} — {v.type}</div><div>{v.message}</div></li>)}</ul>
              )}
            </div>
            <div className="bau-card p-5 bg-[#FBF7EF]">
              <h2 className="font-display text-2xl mb-3 border-b-[3px] border-bauBlack pb-2">RECOMMENDED CHANGES</h2>
              {(budget?.recommendations||[]).length===0 ? <div className="text-[#555]">No recommendations.</div> : (
                <ul className="space-y-2">{budget.recommendations.map((r,i)=><li key={i} className="border-l-4 border-bauYellow pl-3 py-1"><div className="font-semibold">{r.item}</div><div>{r.action}</div>{r.estimated_savings ? <div className="text-xs text-[#444]">Est. savings: Rs. {Number(r.estimated_savings).toLocaleString()}</div> : null}</li>)}</ul>
              )}
            </div>
          </div>
        </>
      )}
    </div>
  )
}
