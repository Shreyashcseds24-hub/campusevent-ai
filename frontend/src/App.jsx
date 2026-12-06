import React from 'react'
import { Routes, Route, Navigate } from 'react-router-dom'
import Layout from './components/Layout'
import Dashboard from './pages/Dashboard'
import CreateEvent from './pages/CreateEvent'
import Workspace from './pages/Workspace'
import Proposals from './pages/Proposals'
import Budget from './pages/Budget'
import Approval from './pages/Approval'
import Knowledge from './pages/Knowledge'
import SettingsPage from './pages/Settings'

export default function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route path="/" element={<Dashboard />} />
        <Route path="/create" element={<CreateEvent />} />
        <Route path="/workspace" element={<Workspace />} />
        <Route path="/workspace/:eventId" element={<Workspace />} />
        <Route path="/proposals" element={<Proposals />} />
        <Route path="/proposals/:eventId" element={<Proposals />} />
        <Route path="/budget" element={<Budget />} />
        <Route path="/budget/:eventId" element={<Budget />} />
        <Route path="/approval" element={<Approval />} />
        <Route path="/approval/:eventId" element={<Approval />} />
        <Route path="/knowledge" element={<Knowledge />} />
        <Route path="/settings" element={<SettingsPage />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Route>
    </Routes>
  )
}
