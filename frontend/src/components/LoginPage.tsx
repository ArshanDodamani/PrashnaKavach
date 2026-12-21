import React, { useState } from 'react'
import { User } from '../types'
import { api } from '../api'

interface LoginPageProps {
  onLoginSuccess: (user: User) => void
}

export const LoginPage: React.FC<LoginPageProps> = ({ onLoginSuccess }) => {
  const [activeTab, setActiveTab] = useState<'cards' | 'manual'>('cards')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [loading, setLoading] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)

  const roles = [
    {
      role: 'CONTROLLER',
      title: 'VTU Exam Controller (Central Command)',
      buttonLabel: 'Sign in as VTU Controller',
      department: 'Visvesvaraya Technological University · Central Examination Branch',
      email: 'controller@vtu.ac.in',
      defaultPassword: 'controller123',
      summary: 'Upload scanned PDFs via OCR, assemble Set A & B, view Bias & Metrics, and revoke leaked Set A centrally.'
    },
    {
      role: 'DEAN',
      title: 'Exam Dean / CoE · KLS GIT',
      buttonLabel: 'Sign in as Exam Dean',
      department: 'Key Holder 1 of 3 · Center Code 2GI',
      email: 'dean.git@git.edu',
      defaultPassword: 'dean123',
      summary: 'Authorize cached paper unlock (any 2 of 3 GIT key holders), view full paper & download watermarked PDF.'
    },
    {
      role: 'DEPUTY_DEAN',
      title: 'Deputy Exam Dean · KLS GIT',
      buttonLabel: 'Sign in as Deputy Dean',
      department: 'Key Holder 2 of 3 · Center Code 2GI',
      email: 'deputy.dean@git.edu',
      defaultPassword: 'deputy123',
      summary: 'Second institutional authority for 2-of-3 quorum unlock of Set A or emergency Set B.'
    },
    {
      role: 'SENIOR_FACULTY',
      title: 'Senior Faculty · KLS GIT',
      buttonLabel: 'Sign in as Senior Faculty',
      department: 'Key Holder 3 of 3 · Center Code 2GI',
      email: 'senior.faculty@git.edu',
      defaultPassword: 'faculty123',
      summary: 'Third institutional key holder for 2-of-3 quorum verification and paper decryption.'
    }
  ]

  const handleRoleLogin = async (roleEmail: string, rolePassword: string) => {
    setLoading(roleEmail)
    setError(null)
    try {
      const res = await api.login(roleEmail, rolePassword)
      onLoginSuccess(res.user)
    } catch (err: any) {
      setError(err.message || 'Login failed')
    } finally {
      setLoading(null)
    }
  }

  const handleManualSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!email.trim()) return
    setLoading('manual')
    setError(null)
    try {
      const res = await api.login(email, password)
      onLoginSuccess(res.user)
    } catch (err: any) {
      setError(err.message || 'Login failed')
    } finally {
      setLoading(null)
    }
  }

  return (
    <div className="min-h-screen bg-white text-[#0F172A] flex flex-col justify-between font-sans">
      {/* Top Institutional Bar */}
      <header className="border-b border-zinc-200 bg-[#F8FAFC]">
        <div className="max-w-7xl mx-auto px-6 sm:px-10 py-3.5 flex flex-wrap items-center justify-between gap-2 text-sm text-zinc-600">
          <div className="flex items-center gap-2.5">
            <span className="font-semibold text-[#0F172A]">KLS GIT Examination Portal</span>
            <span className="text-zinc-300">|</span>
            <span className="font-mono text-xs">22CS51 · Software Project Management</span>
          </div>
          <div className="flex items-center gap-1.5 font-mono text-xs text-zinc-600">
            <span className="w-1.5 h-1.5 rounded-full bg-emerald-600" />
            <span>AES-256-GCM / Ed25519</span>
          </div>
        </div>
      </header>

      {/* Main 2-Column Split Layout */}
      <main className="max-w-7xl mx-auto w-full px-6 sm:px-10 py-14 my-auto">
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-12 lg:gap-14 items-start">
          {/* Left Column: Portal Header & Operational Notice */}
          <div className="lg:col-span-5 space-y-6 pt-2">
            <div className="space-y-3">
              <p className="text-sm font-mono uppercase tracking-wider text-zinc-500">
                KLS Gogte Institute of Technology, Belagavi
              </p>
              <h1 className="font-serif text-4xl sm:text-5xl font-normal tracking-tight text-[#0F172A]">
                PrashnaKavach
              </h1>
              <p className="text-base text-zinc-600 leading-relaxed">
                Institutional examination paper authoring, constraint-based assembly, and T-40 just-in-time release system.
              </p>
            </div>

            <div className="border-t border-zinc-200 pt-5 space-y-2 text-sm text-zinc-600">
              <p className="font-semibold text-[#0F172A]">Operational Notice</p>
              <p className="leading-relaxed">
                All question records are sealed with per-item AES-256-GCM keys prior to storage. Access is restricted by role clearance and logged to a SHA-256 hash chain.
              </p>
            </div>

            <div className="border border-zinc-200 rounded-md bg-[#F8FAFC] p-4 text-sm space-y-1.5">
              <div className="flex items-center justify-between">
                <span className="text-zinc-500">Active Course</span>
                <span className="font-mono font-semibold text-[#0F172A]">22CS51 (V Sem)</span>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-zinc-500">Examination Center</span>
                <span className="font-mono font-semibold text-[#0F172A]">2GI · Belagavi</span>
              </div>
            </div>
          </div>

          {/* Right Column: Compact Tabbed Login Panel */}
          <div className="lg:col-span-7 border border-zinc-200 rounded-md bg-white overflow-hidden">
            {/* Tabs */}
            <div className="flex border-b border-zinc-200 bg-[#F8FAFC] text-sm">
              <button
                onClick={() => setActiveTab('cards')}
                className={`flex-1 py-3.5 px-5 font-medium border-b-2 transition ${
                  activeTab === 'cards'
                    ? 'border-[#0F172A] text-[#0F172A] bg-white font-semibold'
                    : 'border-transparent text-zinc-600 hover:text-[#0F172A]'
                }`}
              >
                Role Access
              </button>
              <button
                onClick={() => setActiveTab('manual')}
                className={`flex-1 py-3.5 px-5 font-medium border-b-2 transition ${
                  activeTab === 'manual'
                    ? 'border-[#0F172A] text-[#0F172A] bg-white font-semibold'
                    : 'border-transparent text-zinc-600 hover:text-[#0F172A]'
                }`}
              >
                Institutional Credentials
              </button>
            </div>

            {error && (
              <div className="mx-6 mt-5 p-3.5 bg-[#FEF2F2] border border-red-200 rounded text-sm text-red-700">
                {error}
              </div>
            )}

            {activeTab === 'cards' ? (
              <div className="divide-y divide-zinc-200">
                {roles.map((r) => {
                  const isLoggingIn = loading === r.email
                  return (
                    <div
                      key={r.role}
                      className="p-6 flex flex-col sm:flex-row sm:items-center justify-between gap-5 hover:bg-[#F8FAFC] transition"
                    >
                      <div className="space-y-1.5 min-w-0">
                        <div className="flex items-baseline gap-2.5 flex-wrap">
                          <h2 className="text-base font-semibold text-[#0F172A]">{r.title}</h2>
                          <span className="text-xs font-mono text-zinc-500">{r.email}</span>
                        </div>
                        <p className="text-sm text-zinc-500">{r.department}</p>
                        <p className="text-sm text-zinc-600 pt-0.5">{r.summary}</p>
                      </div>

                      <button
                        onClick={() => handleRoleLogin(r.email, r.defaultPassword)}
                        disabled={loading !== null}
                        className="shrink-0 px-5 py-2.5 rounded bg-[#0F172A] hover:bg-[#1E293B] text-white text-sm font-medium transition disabled:opacity-50 whitespace-nowrap"
                      >
                        {isLoggingIn ? 'Signing in...' : r.buttonLabel}
                      </button>
                    </div>
                  )
                })}
              </div>
            ) : (
              <form onSubmit={handleManualSubmit} className="p-7 space-y-5">
                <div>
                  <label className="text-sm font-medium text-[#0F172A] block mb-1.5">
                    Institutional Email Address
                  </label>
                  <input
                    type="email"
                    required
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder="controller@vtu.ac.in"
                    className="w-full bg-white border border-zinc-200 focus:border-[#1D4ED8] focus:ring-1 focus:ring-[#1D4ED8] rounded px-3.5 py-2.5 text-sm text-[#0F172A] outline-none font-mono"
                  />
                </div>

                <div>
                  <label className="text-sm font-medium text-[#0F172A] block mb-1.5">
                    Password
                  </label>
                  <input
                    type="password"
                    required
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="••••••••••••"
                    className="w-full bg-white border border-zinc-200 focus:border-[#1D4ED8] focus:ring-1 focus:ring-[#1D4ED8] rounded px-3.5 py-2.5 text-sm text-[#0F172A] outline-none font-mono"
                  />
                </div>

                <div className="p-3.5 bg-[#F8FAFC] border border-zinc-200 rounded text-xs text-zinc-600 font-mono space-y-1.5">
                  <div className="flex justify-between">
                    <span>VTU Controller:</span>
                    <span>controller@vtu.ac.in / controller123</span>
                  </div>
                  <div className="flex justify-between">
                    <span>Exam Dean (GIT):</span>
                    <span>dean.git@git.edu / dean123</span>
                  </div>
                  <div className="flex justify-between">
                    <span>Deputy Dean (GIT):</span>
                    <span>deputy.dean@git.edu / deputy123</span>
                  </div>
                  <div className="flex justify-between">
                    <span>Senior Faculty (GIT):</span>
                    <span>senior.faculty@git.edu / faculty123</span>
                  </div>
                  <div className="flex justify-between pt-1 border-t border-zinc-200">
                    <span>Setters (22CS51):</span>
                    <span>setter.sharma / kulkarni / desai@git.edu</span>
                  </div>
                </div>

                <button
                  type="submit"
                  disabled={loading !== null}
                  className="w-full py-2.5 px-4 rounded bg-[#0F172A] hover:bg-[#1E293B] text-white font-medium text-sm transition disabled:opacity-50"
                >
                  {loading === 'manual' ? 'Authenticating...' : 'Sign In'}
                </button>
              </form>
            )}
          </div>
        </div>
      </main>

      <footer className="border-t border-zinc-200 bg-[#F8FAFC] py-4">
        <div className="max-w-7xl mx-auto px-6 sm:px-10 flex flex-col sm:flex-row items-center justify-between gap-2 text-sm text-zinc-500">
          <span>KLS Gogte Institute of Technology, Belagavi</span>
          <span className="font-mono text-xs">5th Semester CSE · Dept. of Computer Science</span>
        </div>
      </footer>
    </div>
  )
}
