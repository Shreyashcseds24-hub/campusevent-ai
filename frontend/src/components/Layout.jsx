import React, { useState } from 'react'
import { NavLink, Outlet, useLocation } from 'react-router-dom'
import {
  LayoutDashboard,
  CalendarPlus,
  Bot,
  FileText,
  Wallet,
  ShieldCheck,
  BookOpen,
  Settings,
  Menu,
  X,
  Sparkles,
  ChevronRight,
  Bell,
  Search,
  CircleHelp,
} from 'lucide-react'

const nav = [
  { to: '/', label: 'Dashboard', icon: LayoutDashboard },
  { to: '/create', label: 'Create Event', icon: CalendarPlus },
  { to: '/workspace', label: 'AI Workspace', icon: Bot },
  { to: '/proposals', label: 'Proposals', icon: FileText },
  { to: '/budget', label: 'Budget', icon: Wallet },
  { to: '/approval', label: 'Faculty Approval', icon: ShieldCheck },
  { to: '/knowledge', label: 'Knowledge Base', icon: BookOpen },
  { to: '/settings', label: 'Settings', icon: Settings },
]

export default function Layout() {
  const location = useLocation()
  const [mobileMenu, setMobileMenu] = useState(false)

  const currentPage =
    nav.find(
      n =>
        n.to ===
        (location.pathname === '/'
          ? '/'
          : `/${location.pathname.split('/')[1]}`)
    )?.label || 'Campus Event AI'

  return (
    <div className="min-h-screen bg-slate-50 text-slate-800 flex">

      {/* Mobile Overlay */}
      {mobileMenu && (
        <div
          className="fixed inset-0 bg-slate-950/50 z-40 lg:hidden"
          onClick={() => setMobileMenu(false)}
        />
      )}

      {/* Sidebar */}
      <aside
        className={`fixed top-0 left-0 z-50 h-screen w-[270px]
        bg-[#111827] text-white flex flex-col
        transition-transform duration-300
        ${mobileMenu ? 'translate-x-0' : '-translate-x-full'}
        lg:translate-x-0 lg:sticky lg:z-30`}
      >

        {/* Logo */}
        <div className="px-6 py-6 border-b border-white/10">
          <div className="flex items-center justify-between">

            <div className="flex items-center gap-3">
              <div className="w-11 h-11 rounded-xl bg-gradient-to-br from-blue-500 to-violet-600 flex items-center justify-center shadow-lg shadow-blue-500/20">
                <Sparkles size={23} className="text-white" />
              </div>

              <div>
                <h1 className="text-lg font-bold tracking-tight">
                  Campus<span className="text-blue-400">Event AI</span>
                </h1>
                <p className="text-[10px] text-slate-400 uppercase tracking-[2px] mt-1">
                  Smart Event Management
                </p>
              </div>
            </div>

            <button
              onClick={() => setMobileMenu(false)}
              className="lg:hidden text-slate-400 hover:text-white"
            >
              <X size={22} />
            </button>

          </div>
        </div>

        {/* Navigation */}
        <div className="px-4 pt-6 pb-2">
          <p className="text-[11px] font-semibold text-slate-500 uppercase tracking-[2px] px-3">
            Main Menu
          </p>
        </div>

        <nav className="px-3 flex-1 overflow-y-auto space-y-1">
          {nav.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              end={to === '/'}
              onClick={() => setMobileMenu(false)}
              className={({ isActive }) =>
                `group flex items-center justify-between px-3 py-3 rounded-xl
                transition-all duration-200 ${
                  isActive
                    ? 'bg-gradient-to-r from-blue-600 to-indigo-600 text-white shadow-lg shadow-blue-600/20'
                    : 'text-slate-400 hover:text-white hover:bg-white/5'
                }`
              }
            >
              {({ isActive }) => (
                <>
                  <div className="flex items-center gap-3">
                    <Icon
                      size={19}
                      className={
                        isActive
                          ? 'text-white'
                          : 'text-slate-400 group-hover:text-blue-400'
                      }
                    />

                    <span className="text-sm font-medium">{label}</span>
                  </div>

                  {isActive && (
                    <ChevronRight size={16} className="text-blue-200" />
                  )}
                </>
              )}
            </NavLink>
          ))}
        </nav>

        {/* AI Assistant Card */}
        <div className="p-4">
          <div className="rounded-2xl bg-gradient-to-br from-blue-600/20 to-violet-600/20 border border-blue-500/20 p-4">

            <div className="flex items-center gap-2 mb-3">
              <Sparkles size={18} className="text-blue-400" />
              <span className="text-sm font-semibold text-white">
                AI Assistant
              </span>
            </div>

            <p className="text-xs text-slate-400 leading-relaxed mb-4">
              Plan smarter events with your AI-powered campus assistant.
            </p>

            <NavLink
              to="/workspace"
              onClick={() => setMobileMenu(false)}
              className="flex items-center justify-center gap-2 w-full rounded-lg bg-blue-600 hover:bg-blue-500 py-2.5 text-xs font-semibold text-white transition"
            >
              <Bot size={15} />
              Open Workspace
            </NavLink>

          </div>
        </div>

        {/* Profile */}
        <div className="border-t border-white/10 p-4">
          <div className="flex items-center gap-3">

            <div className="w-10 h-10 rounded-full bg-gradient-to-br from-violet-500 to-blue-500 flex items-center justify-center font-bold text-white">
              A
            </div>

            <div className="flex-1 min-w-0">
              <p className="text-sm font-semibold text-white">
                Admin
              </p>
              <p className="text-xs text-slate-400 truncate">
                Event Management Team
              </p>
            </div>

            <Settings size={17} className="text-slate-500" />

          </div>
        </div>

      </aside>

      {/* Main Content */}
      <div className="flex-1 min-w-0 flex flex-col">

        {/* Header */}
        <header className="h-[72px] bg-white border-b border-slate-200 flex items-center justify-between px-4 md:px-8 sticky top-0 z-20">

          {/* Left Section */}
          <div className="flex items-center gap-4">

            <button
              onClick={() => setMobileMenu(true)}
              className="lg:hidden p-2 rounded-lg hover:bg-slate-100 text-slate-600"
            >
              <Menu size={22} />
            </button>

            <div>
              <h2 className="text-lg font-bold text-slate-800">
                {currentPage}
              </h2>

              <p className="hidden sm:block text-xs text-slate-400 mt-0.5">
                Welcome to your campus event management workspace
              </p>
            </div>

          </div>

          {/* Right Section */}
          <div className="flex items-center gap-2 md:gap-4">

            {/* Search */}
            <button className="p-2.5 rounded-xl border border-slate-200 text-slate-500 hover:bg-slate-50 transition">
              <Search size={18} />
            </button>

            {/* Help */}
            <button className="hidden sm:flex p-2.5 rounded-xl border border-slate-200 text-slate-500 hover:bg-slate-50 transition">
              <CircleHelp size={18} />
            </button>

            {/* Notifications */}
            <button className="relative p-2.5 rounded-xl border border-slate-200 text-slate-500 hover:bg-slate-50 transition">
              <Bell size={18} />
              <span className="absolute top-2 right-2 w-2 h-2 rounded-full bg-red-500 border border-white" />
            </button>

            {/* AI Status */}
            <div className="hidden md:flex items-center gap-2 px-3 py-2 rounded-xl bg-emerald-50 border border-emerald-100">
              <span className="w-2 h-2 rounded-full bg-emerald-500 animate-pulse" />
              <span className="text-xs font-semibold text-emerald-700">
                AI System Active
              </span>
            </div>

          </div>

        </header>

        {/* Page Content */}
        <main className="flex-1 p-4 md:p-6 lg:p-8 min-w-0">
          <Outlet />
        </main>

      </div>

    </div>
  )
}