import React, { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  ArrowUpRight,
  ArrowRight,
  CalendarDays,
  CheckCircle2,
  Clock3,
  Wallet,
  Activity,
  Sparkles,
  Bot,
  Plus,
  TrendingUp,
  CircleDollarSign,
  ShieldCheck,
  Workflow,
  Zap,
  FileText,
  RefreshCw,
} from 'lucide-react'

import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  CartesianGrid,
} from 'recharts'

import { api } from '../lib/api'

const StatCard = ({ label, value, icon: Icon, color, subtitle }) => (
  <div className="group bg-white rounded-2xl border border-slate-200/70 p-5 shadow-sm hover:shadow-lg hover:-translate-y-1 transition-all duration-300">
    <div className="flex items-start justify-between">
      <div>
        <p className="text-sm font-medium text-slate-500">{label}</p>

        <h3 className="text-3xl font-bold text-slate-800 mt-3 tracking-tight">
          {value}
        </h3>

        <p className="text-xs text-slate-400 mt-2">{subtitle}</p>
      </div>

      <div className={`w-12 h-12 rounded-xl ${color} flex items-center justify-center`}>
        <Icon size={22} />
      </div>
    </div>
  </div>
)

export default function Dashboard() {
  const [stats, setStats] = useState(null)
  const [events, setEvents] = useState([])
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    const loadDashboard = async () => {
      try {
        setLoading(true)
        setError('')

        const [s, e] = await Promise.all([
          api.stats(),
          api.listEvents(),
        ])

        setStats(s)
        setEvents(e)
      } catch (err) {
        setError(err.message)
      } finally {
        setLoading(false)
      }
    }

    loadDashboard()
  }, [])

  const chartData = (stats?.recent_events || []).slice(0, 6).map(e => ({
    name: e.name?.length > 12 ? e.name.slice(0, 12) + '...' : e.name,
    budget: e.budget_limit || 0,
  }))

  const agents = [
    {
      name: 'Event Planner Agent',
      role: 'CrewAI',
      icon: CalendarDays,
      color: 'bg-blue-100 text-blue-600',
      status: 'Active',
    },
    {
      name: 'Budget Reviewer Agent',
      role: 'CrewAI',
      icon: CircleDollarSign,
      color: 'bg-violet-100 text-violet-600',
      status: 'Active',
    },
    {
      name: 'Policy Reviewer',
      role: 'A2A Service',
      icon: ShieldCheck,
      color: 'bg-emerald-100 text-emerald-600',
      status: 'Active',
    },
    {
      name: 'LangGraph Orchestrator',
      role: 'Workflow',
      icon: Workflow,
      color: 'bg-orange-100 text-orange-600',
      status: 'Active',
    },
    {
      name: 'n8n Automation',
      role: 'Integration',
      icon: Zap,
      color: 'bg-pink-100 text-pink-600',
      status: 'Active',
    },
  ]

  return (
    <div className="space-y-7">

      {/* HERO SECTION */}
      <section className="relative overflow-hidden rounded-3xl bg-gradient-to-br from-[#4338CA] via-[#4F46E5] to-[#7C3AED] p-6 md:p-10 shadow-xl shadow-indigo-200/50">

        {/* Background Decorations */}
        <div className="absolute -right-20 -top-20 h-72 w-72 rounded-full bg-white/10 blur-2xl" />
        <div className="absolute right-32 bottom-0 h-40 w-40 rounded-full bg-purple-300/20 blur-2xl" />

        <div className="relative z-10 grid md:grid-cols-2 gap-8 items-center">

          {/* Hero Content */}
          <div>
            <div className="inline-flex items-center gap-2 rounded-full bg-white/15 border border-white/20 px-4 py-2 text-xs font-semibold text-white mb-6">
              <Sparkles size={15} />
              AI POWERED CAMPUS EVENT MANAGEMENT
            </div>

            <h1 className="text-4xl md:text-5xl lg:text-6xl font-extrabold text-white leading-tight tracking-tight">
              Plan Events.
              <br />
              <span className="text-indigo-200">Create Impact.</span>
            </h1>

            <p className="mt-5 max-w-lg text-indigo-100 text-base md:text-lg leading-relaxed">
              Your intelligent campus event planning assistant.
              Manage proposals, automate approvals, and control
              budgets — all in one place.
            </p>

            <div className="mt-8 flex flex-wrap gap-3">

              <Link
                to="/create"
                className="inline-flex items-center gap-2 rounded-xl bg-white px-5 py-3 text-sm font-bold text-indigo-700 shadow-lg hover:bg-indigo-50 transition-all"
              >
                <Plus size={18} />
                Create Event
                <ArrowRight size={16} />
              </Link>

              <Link
                to="/proposals"
                className="inline-flex items-center gap-2 rounded-xl bg-white/10 border border-white/20 px-5 py-3 text-sm font-semibold text-white hover:bg-white/20 transition-all"
              >
                <FileText size={18} />
                Explore Proposals
              </Link>

            </div>
          </div>

          {/* Hero Visual */}
          <div className="hidden md:flex justify-center items-center relative min-h-[300px]">

            <div className="absolute w-64 h-64 rounded-full border border-white/20" />
            <div className="absolute w-48 h-48 rounded-full border border-white/20" />

            <div className="relative z-10 w-40 h-40 rounded-3xl bg-white/15 backdrop-blur-xl border border-white/30 shadow-2xl flex flex-col items-center justify-center rotate-[-6deg]">
              <Sparkles size={48} className="text-white mb-3" />
              <span className="text-white font-bold text-lg">
                Event AI
              </span>
              <span className="text-indigo-100 text-xs mt-1">
                Smart Planning
              </span>
            </div>

            <div className="absolute top-5 right-5 rounded-2xl bg-white p-4 shadow-xl rotate-6">
              <CalendarDays size={28} className="text-indigo-600" />
            </div>

            <div className="absolute bottom-5 left-5 rounded-2xl bg-white p-4 shadow-xl rotate-[-8deg]">
              <Wallet size={28} className="text-violet-600" />
            </div>

            <div className="absolute bottom-10 right-10 rounded-2xl bg-emerald-400 p-3 shadow-xl rotate-12">
              <CheckCircle2 size={26} className="text-white" />
            </div>

          </div>

        </div>
      </section>

      {/* ERROR MESSAGE */}
      {error && (
        <div className="rounded-2xl border border-red-200 bg-red-50 p-4 flex items-start gap-3">
          <Activity className="text-red-500 mt-0.5" size={20} />

          <div>
            <p className="font-semibold text-red-700">
              Unable to load dashboard data
            </p>

            <p className="text-sm text-red-600 mt-1">
              {error}. Make sure the backend is running on port 8000.
            </p>
          </div>
        </div>
      )}

      {/* STATISTICS */}
      <section>
        <div className="flex items-center justify-between mb-5">
          <div>
            <h2 className="text-xl font-bold text-slate-800">
              Dashboard Overview
            </h2>

            <p className="text-sm text-slate-500 mt-1">
              Track your campus event performance
            </p>
          </div>

          <div className="flex items-center gap-2 text-xs font-semibold text-emerald-600 bg-emerald-50 px-3 py-2 rounded-full">
            <span className="w-2 h-2 rounded-full bg-emerald-500 animate-pulse" />
            Live Overview
          </div>
        </div>

        <div className="grid sm:grid-cols-2 xl:grid-cols-4 gap-5">

          <StatCard
            label="Total Events"
            value={stats?.total_events ?? '—'}
            icon={CalendarDays}
            color="bg-blue-100 text-blue-600"
            subtitle="Events created on campus"
          />

          <StatCard
            label="Pending Approvals"
            value={stats?.pending_approvals ?? '—'}
            icon={Clock3}
            color="bg-orange-100 text-orange-600"
            subtitle="Awaiting faculty review"
          />

          <StatCard
            label="Approved Proposals"
            value={stats?.approved_proposals ?? '—'}
            icon={CheckCircle2}
            color="bg-emerald-100 text-emerald-600"
            subtitle="Successfully approved"
          />

          <StatCard
            label="Budget Utilization"
            value={
              stats
                ? `${stats.budget?.utilization_percent ?? 0}%`
                : '—'
            }
            icon={Wallet}
            color="bg-violet-100 text-violet-600"
            subtitle="Overall budget utilization"
          />

        </div>
      </section>

      {/* ANALYTICS + AGENTS */}
      <section className="grid lg:grid-cols-5 gap-6">

        {/* CHART */}
        <div className="lg:col-span-3 bg-white rounded-2xl border border-slate-200/70 p-6 shadow-sm">

          <div className="flex items-center justify-between mb-6">
            <div>
              <h2 className="text-lg font-bold text-slate-800">
                Recent Event Budgets
              </h2>

              <p className="text-xs text-slate-400 mt-1">
                Budget allocation across recent events
              </p>
            </div>

            <div className="w-10 h-10 rounded-xl bg-indigo-50 flex items-center justify-center">
              <TrendingUp size={20} className="text-indigo-600" />
            </div>
          </div>

          <div className="h-[280px]">

            {chartData.length > 0 ? (
              <ResponsiveContainer width="100%" height="100%">

                <BarChart
                  data={chartData}
                  margin={{ top: 10, right: 10, left: 0, bottom: 0 }}
                >

                  <CartesianGrid
                    strokeDasharray="3 3"
                    stroke="#E2E8F0"
                    vertical={false}
                  />

                  <XAxis
                    dataKey="name"
                    tick={{ fontSize: 11, fill: '#64748B' }}
                    axisLine={false}
                    tickLine={false}
                  />

                  <YAxis
                    tick={{ fontSize: 11, fill: '#64748B' }}
                    axisLine={false}
                    tickLine={false}
                  />

                  <Tooltip
                    cursor={{ fill: '#EEF2FF' }}
                    contentStyle={{
                      borderRadius: '12px',
                      border: '1px solid #E2E8F0',
                      boxShadow: '0 10px 30px rgba(0,0,0,0.08)',
                    }}
                  />

                  <Bar
                    dataKey="budget"
                    fill="#6366F1"
                    radius={[6, 6, 0, 0]}
                    barSize={38}
                  />

                </BarChart>

              </ResponsiveContainer>
            ) : (
              <div className="h-full flex flex-col items-center justify-center text-center">
                <CalendarDays size={35} className="text-slate-300 mb-3" />

                <p className="text-sm font-medium text-slate-500">
                  No event data available
                </p>

                <Link
                  to="/create"
                  className="text-sm text-indigo-600 font-semibold mt-2 hover:underline"
                >
                  Create your first event
                </Link>
              </div>
            )}

          </div>
        </div>

        {/* AGENT SYSTEM */}
        <div className="lg:col-span-2 bg-white rounded-2xl border border-slate-200/70 p-6 shadow-sm">

          <div className="flex items-center justify-between mb-6">
            <div>
              <h2 className="text-lg font-bold text-slate-800">
                AI Agent System
              </h2>

              <p className="text-xs text-slate-400 mt-1">
                Connected workflow services
              </p>
            </div>

            <div className="w-10 h-10 rounded-xl bg-violet-50 flex items-center justify-center">
              <Bot size={20} className="text-violet-600" />
            </div>
          </div>

          <div className="space-y-3">

            {agents.map((agent) => {
              const Icon = agent.icon

              return (
                <div
                  key={agent.name}
                  className="flex items-center justify-between gap-3 rounded-xl border border-slate-100 bg-slate-50/70 p-3 hover:bg-indigo-50/50 transition-colors"
                >

                  <div className="flex items-center gap-3 min-w-0">

                    <div className={`w-10 h-10 rounded-xl flex items-center justify-center shrink-0 ${agent.color}`}>
                      <Icon size={19} />
                    </div>

                    <div className="min-w-0">
                      <p className="text-sm font-semibold text-slate-700 truncate">
                        {agent.name}
                      </p>

                      <p className="text-xs text-slate-400 mt-0.5">
                        {agent.role}
                      </p>
                    </div>

                  </div>

                  <div className="flex items-center gap-1.5 text-emerald-600 shrink-0">
                    <span className="w-1.5 h-1.5 rounded-full bg-emerald-500" />

                    <span className="text-[10px] font-bold uppercase">
                      {agent.status}
                    </span>
                  </div>

                </div>
              )
            })}

          </div>

        </div>
      </section>

      {/* RECENT EVENTS TABLE */}
      <section className="bg-white rounded-2xl border border-slate-200/70 shadow-sm overflow-hidden">

        <div className="p-6 flex flex-wrap items-center justify-between gap-4 border-b border-slate-100">

          <div>
            <h2 className="text-lg font-bold text-slate-800">
              Recent Event Activity
            </h2>

            <p className="text-xs text-slate-400 mt-1">
              Monitor and manage your campus events
            </p>
          </div>

          <Link
            to="/proposals"
            className="inline-flex items-center gap-2 rounded-xl bg-indigo-50 text-indigo-600 px-4 py-2.5 text-sm font-semibold hover:bg-indigo-100 transition"
          >
            View All
            <ArrowUpRight size={16} />
          </Link>

        </div>

        <div className="overflow-x-auto">

          <table className="w-full text-left">

            <thead>
              <tr className="bg-slate-50/80">

                {[
                  'Event',
                  'Category',
                  'Date',
                  'Budget',
                  'Status',
                  'Action',
                ].map((h) => (
                  <th
                    key={h}
                    className="px-6 py-4 text-xs font-semibold text-slate-500 uppercase tracking-wider whitespace-nowrap"
                  >
                    {h}
                  </th>
                ))}

              </tr>
            </thead>

            <tbody>

              {events.slice(0, 8).map((e) => {

                const status = String(e.status || 'draft')

                const statusStyle =
                  status === 'approved'
                    ? 'bg-emerald-50 text-emerald-700 border-emerald-100'
                    : status === 'rejected'
                    ? 'bg-red-50 text-red-700 border-red-100'
                    : status === 'pending_approval'
                    ? 'bg-amber-50 text-amber-700 border-amber-100'
                    : status === 'needs_revision'
                    ? 'bg-orange-50 text-orange-700 border-orange-100'
                    : 'bg-slate-100 text-slate-600 border-slate-200'

                return (
                  <tr
                    key={e.id}
                    className="border-b border-slate-100 hover:bg-slate-50/70 transition-colors"
                  >

                    <td className="px-6 py-4">
                      <div className="flex items-center gap-3">

                        <div className="w-9 h-9 rounded-lg bg-indigo-50 flex items-center justify-center shrink-0">
                          <CalendarDays size={17} className="text-indigo-600" />
                        </div>

                        <span className="text-sm font-semibold text-slate-700 whitespace-nowrap">
                          {e.name}
                        </span>

                      </div>
                    </td>

                    <td className="px-6 py-4 text-sm text-slate-500 whitespace-nowrap">
                      {e.category}
                    </td>

                    <td className="px-6 py-4 text-sm text-slate-500 whitespace-nowrap">
                      {e.event_date || '—'}
                    </td>

                    <td className="px-6 py-4 text-sm font-semibold text-slate-700 whitespace-nowrap">
                      Rs. {Number(e.budget_limit || 0).toLocaleString('en-IN')}
                    </td>

                    <td className="px-6 py-4 whitespace-nowrap">
                      <span
                        className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-xs font-semibold capitalize ${statusStyle}`}
                      >
                        <span className="w-1.5 h-1.5 rounded-full bg-current" />
                        {status.replace(/_/g, ' ')}
                      </span>
                    </td>

                    <td className="px-6 py-4">
                      <Link
                        to={`/workspace/${e.id}`}
                        className="inline-flex items-center gap-1.5 text-sm font-semibold text-indigo-600 hover:text-indigo-800 transition whitespace-nowrap"
                      >
                        Open
                        <ArrowRight size={15} />
                      </Link>
                    </td>

                  </tr>
                )
              })}

              {events.length === 0 && (
                <tr>
                  <td colSpan={6} className="py-14 text-center">

                    <div className="flex flex-col items-center">
                      <CalendarDays size={40} className="text-slate-300 mb-3" />

                      <p className="text-sm font-semibold text-slate-600">
                        No events created yet
                      </p>

                      <p className="text-xs text-slate-400 mt-1">
                        Start planning your first campus event
                      </p>

                      <Link
                        to="/create"
                        className="mt-4 inline-flex items-center gap-2 bg-indigo-600 text-white rounded-xl px-4 py-2.5 text-sm font-semibold hover:bg-indigo-700 transition"
                      >
                        <Plus size={16} />
                        Create Event
                      </Link>
                    </div>

                  </td>
                </tr>
              )}

            </tbody>

          </table>

        </div>

      </section>

    </div>
  )
}