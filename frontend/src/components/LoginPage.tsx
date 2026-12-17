import React, { useState } from 'react'
import { Shield, Key, BookOpen, Clock, Lock, ArrowRight, UserCheck, AlertCircle, Building2, CheckCircle2 } from 'lucide-react'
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
      title: 'Exam Controller',
      subtitle: 'University Examination Branch',
      institution: 'KLS Gogte Institute of Technology, Belagavi',
      email: 'controller@vtu.ac.in',
      defaultPassword: 'controller123',
      icon: Key,
      badge: 'Level 1 Clearance',
      description: 'Authorized to execute CP-SAT dual paper assembly, supervise syllabus compliance, and trigger emergency leak revocation.',
      permissions: [
        'Google OR-Tools CP-SAT Paper Generation',
        'Dual Set A & Disjoint Set B Verification',
        'Emergency Leak Incident Revocation',
        'Hash-Chained Audit Trail Oversight'
      ]
    },
    {
      role: 'SETTER',
      title: 'Faculty / Paper Setter',
      subtitle: 'Department of Computer Science',
      institution: 'KLS Gogte Institute of Technology, Belagavi',
      email: 'setter.sharma@git.edu',
      defaultPassword: 'setter123',
      icon: BookOpen,
      badge: 'Academic Setter',
      description: 'Authorized to author questions, execute the NLP Quality Gate, and verify Bloom taxonomy and Course Outcome mappings.',
      permissions: [
        'Manual Question Authoring & Quality Gate',
        'OCR Scan & Batch Question Ingestion',
        'Bloom’s Taxonomy (L1–L6) & CO/PO Mapping',
        'Cosine Paraphrase & Duplicate Detection'
      ]
    },
    {
      role: 'DEAN',
      title: 'Exam Dean / CoE',
      subtitle: 'Examination Center Superintendent',
      institution: 'Autonomous Examination Center (Code: 2GI)',
      email: 'dean.git@git.edu',
      defaultPassword: 'dean123',
      icon: Clock,
      badge: 'Center Code: 2GI',
      description: 'Authorized to unlock and print the sealed examination paper at T-40 using Shamir key reconstruction and TOTP MFA.',
      permissions: [
        'T-40 Timelocked Just-In-Time Decryption',
        'Shamir 2-of-3 Secret Key Reconstruction',
        'Ed25519 University Signature Verification',
        'Forensic Watermarked PDF Generation'
      ]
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
    <div className="min-h-screen bg-[#F4F6FA] text-[#192B45] flex flex-col justify-between p-4 sm:p-6 md:p-10 font-sans">
      {/* Top institution bar */}
      <div className="w-full max-w-6xl mx-auto flex items-center justify-between text-xs text-[#64748B] pb-4 border-b border-[#E2E8F0]">
        <div className="flex items-center gap-2">
          <span className="font-semibold text-[#192B45]">KLS GIT Examination Portal</span>
          <span>·</span>
          <span>Pilot: SPM (22CS51)</span>
        </div>
        <div className="flex items-center gap-2 font-mono text-[11px]">
          <span className="inline-block w-2 h-2 rounded-full bg-[#168477]"></span>
          <span>Security Protocol: AES-256-GCM / Ed25519</span>
        </div>
      </div>

      <div className="w-full max-w-6xl mx-auto my-auto py-8 space-y-8">
        {/* Brand Header */}
        <div className="text-center space-y-3 max-w-2xl mx-auto">
          <div className="inline-flex items-center justify-center w-12 h-12 rounded-xl bg-[#EEF2FF] border border-[#C7D2FE] text-[#465CC8] mb-1">
            <Shield className="w-6 h-6 stroke-[2.2]" />
          </div>
          <div>
            <h1 className="text-2xl sm:text-3xl font-bold tracking-tight text-[#192B45]">
              PrashnaKavach
            </h1>
            <p className="text-sm font-medium text-[#465CC8] mt-0.5">
              Secure Just-In-Time Question Paper Generation System
            </p>
            <p className="text-xs text-[#64748B] mt-1.5 leading-relaxed">
              Autonomous constraint optimization, NLP quality gates, envelope encryption, and verifiable Shamir threshold release for university examinations.
            </p>
          </div>
        </div>

        {/* Clear 3-Step Role & Data Flow Summary */}
        <div className="bg-white border border-[#E2E8F0] rounded-xl p-4 sm:p-5 shadow-subtle">
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-xs">
            <div className="flex items-start gap-3">
              <span className="w-6 h-6 rounded-full bg-[#E6F5F3] border border-[#A7DCD6] text-[#168477] font-mono font-bold flex items-center justify-center shrink-0">
                1
              </span>
              <div>
                <p className="font-semibold text-[#192B45]">Faculty Setter → Question Bank</p>
                <p className="text-[#64748B] mt-0.5 leading-relaxed">
                  Authors or OCR-scans questions, passes NLP Quality Gate &amp; Dedup, and seals into AES-256-GCM bank.
                </p>
              </div>
            </div>
            <div className="flex items-start gap-3">
              <span className="w-6 h-6 rounded-full bg-[#EEF2FF] border border-[#C7D2FE] text-[#465CC8] font-mono font-bold flex items-center justify-center shrink-0">
                2
              </span>
              <div>
                <p className="font-semibold text-[#192B45]">Exam Controller → Paper Assembly</p>
                <p className="text-[#64748B] mt-0.5 leading-relaxed">
                  Runs CP-SAT solver to generate Set A &amp; Set B, oversees the PoC data pipeline, and audits SHA-256 logs.
                </p>
              </div>
            </div>
            <div className="flex items-start gap-3">
              <span className="w-6 h-6 rounded-full bg-[#F1F5F9] border border-[#CBD5E1] text-[#192B45] font-mono font-bold flex items-center justify-center shrink-0">
                3
              </span>
              <div>
                <p className="font-semibold text-[#192B45]">Exam Dean → T-40 Release</p>
                <p className="text-[#64748B] mt-0.5 leading-relaxed">
                  Unlocks sealed paper at T-40 via Shamir 2-of-3 + TOTP MFA and prints center-watermarked PDFs.
                </p>
              </div>
            </div>
          </div>
        </div>

        {/* Segmented Control for Authentication Mode */}
        <div className="flex justify-center">
          <div className="inline-flex bg-white p-1 rounded-lg border border-[#E2E8F0] shadow-subtle text-xs">
            <button
              onClick={() => setActiveTab('cards')}
              className={`px-4 py-2 rounded-md font-medium transition ${
                activeTab === 'cards'
                  ? 'bg-[#465CC8] text-white shadow-sm'
                  : 'text-[#64748B] hover:text-[#192B45]'
              }`}
            >
              Role-Based Direct Access
            </button>
            <button
              onClick={() => setActiveTab('manual')}
              className={`px-4 py-2 rounded-md font-medium transition ${
                activeTab === 'manual'
                  ? 'bg-[#465CC8] text-white shadow-sm'
                  : 'text-[#64748B] hover:text-[#192B45]'
              }`}
            >
              Institutional Credentials
            </button>
          </div>
        </div>

        {error && (
          <div className="max-w-md mx-auto p-3.5 bg-[#FDF2F2] border border-[#F5C2C2] rounded-lg text-xs text-[#C44747] flex items-center gap-2.5">
            <AlertCircle className="w-4 h-4 shrink-0 text-[#C44747]" />
            <span>{error}</span>
          </div>
        )}

        {/* Tab 1: Three Role-Based Cards */}
        {activeTab === 'cards' ? (
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            {roles.map((r) => {
              const Icon = r.icon
              const isLoggingIn = loading === r.email

              return (
                <div
                  key={r.role}
                  className="bg-white border border-[#E2E8F0] rounded-xl p-6 flex flex-col justify-between hover:border-[#C7D2FE] hover:shadow-dropdown transition duration-150 space-y-5"
                >
                  <div className="space-y-4">
                    {/* Header */}
                    <div className="flex items-start justify-between">
                      <div className="w-10 h-10 rounded-lg bg-[#EEF2FF] border border-[#C7D2FE] flex items-center justify-center text-[#465CC8]">
                        <Icon className="w-5 h-5 stroke-[2]" />
                      </div>
                      <span className="text-[11px] font-medium px-2 py-0.5 rounded-full bg-[#F4F6FA] text-[#64748B] border border-[#E2E8F0]">
                        {r.badge}
                      </span>
                    </div>

                    <div>
                      <h2 className="font-bold text-base text-[#192B45]">{r.title}</h2>
                      <p className="text-xs text-[#465CC8] font-medium mt-0.5">{r.subtitle}</p>
                      <p className="text-[11px] text-[#64748B] flex items-center gap-1.5 mt-1.5">
                        <Building2 className="w-3.5 h-3.5 text-[#94A3B8] shrink-0" />
                        <span className="truncate">{r.institution}</span>
                      </p>
                    </div>

                    <p className="text-xs text-[#64748B] leading-relaxed">
                      {r.description}
                    </p>

                    {/* Permissions checklist */}
                    <div className="space-y-2 pt-3 border-t border-[#F1F5F9]">
                      <span className="text-[10px] text-[#94A3B8] uppercase tracking-wider font-semibold block">
                        Authorized Capabilities
                      </span>
                      {r.permissions.map((perm, idx) => (
                        <div key={idx} className="flex items-start gap-2 text-xs text-[#192B45]">
                          <CheckCircle2 className="w-3.5 h-3.5 text-[#168477] mt-0.5 shrink-0" />
                          <span className="leading-tight">{perm}</span>
                        </div>
                      ))}
                    </div>
                  </div>

                  {/* Action Button */}
                  <div className="pt-4 border-t border-[#F1F5F9] space-y-2.5">
                    <button
                      onClick={() => handleRoleLogin(r.email, r.defaultPassword)}
                      disabled={loading !== null}
                      className="w-full flex items-center justify-center gap-2 py-2.5 px-4 rounded-lg bg-[#465CC8] hover:bg-[#3A4EB0] active:bg-[#304299] text-white font-semibold text-xs transition shadow-subtle disabled:opacity-50"
                    >
                      <span>{isLoggingIn ? 'Authenticating...' : `Enter ${r.title.split('/')[0].trim()} Portal`}</span>
                      {!isLoggingIn && <ArrowRight className="w-3.5 h-3.5" />}
                    </button>
                    <span className="block text-center text-[11px] text-[#94A3B8] font-mono truncate">
                      {r.email}
                    </span>
                  </div>
                </div>
              )
            })}
          </div>
        ) : (
          /* Tab 2: Manual Credentials Form */
          <div className="max-w-md mx-auto bg-white border border-[#E2E8F0] rounded-xl p-6 sm:p-8 space-y-5 shadow-subtle">
            <div className="border-b border-[#F1F5F9] pb-3">
              <h2 className="text-base font-bold text-[#192B45] flex items-center gap-2">
                <Lock className="w-4 h-4 text-[#465CC8]" />
                Institutional Authentication
              </h2>
              <p className="text-xs text-[#64748B] mt-1">
                Enter your university email address and security password.
              </p>
            </div>

            <form onSubmit={handleManualSubmit} className="space-y-4">
              <div>
                <label className="text-xs font-semibold text-[#192B45] block mb-1">
                  Institutional Email Address
                </label>
                <input
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="e.g. controller@vtu.ac.in"
                  className="w-full bg-[#F4F6FA] border border-[#E2E8F0] focus:border-[#465CC8] focus:bg-white rounded-lg px-3 py-2 text-xs text-[#192B45] outline-none transition font-mono"
                />
              </div>

              <div>
                <label className="text-xs font-semibold text-[#192B45] block mb-1">
                  Password
                </label>
                <input
                  type="password"
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="••••••••••••"
                  className="w-full bg-[#F4F6FA] border border-[#E2E8F0] focus:border-[#465CC8] focus:bg-white rounded-lg px-3 py-2 text-xs text-[#192B45] outline-none transition font-mono"
                />
              </div>

              <div className="p-3 bg-[#F8FAFC] border border-[#E2E8F0] rounded-lg text-xs text-[#64748B] space-y-1">
                <span className="font-semibold text-[#192B45] block">Default Demonstration Passwords:</span>
                <div className="flex items-center justify-between font-mono text-[11px] pt-1">
                  <span>Controller:</span>
                  <span className="text-[#465CC8] font-semibold">controller123</span>
                </div>
                <div className="flex items-center justify-between font-mono text-[11px]">
                  <span>Faculty Setter:</span>
                  <span className="text-[#465CC8] font-semibold">setter123</span>
                </div>
                <div className="flex items-center justify-between font-mono text-[11px]">
                  <span>Exam Dean:</span>
                  <span className="text-[#465CC8] font-semibold">dean123</span>
                </div>
              </div>

              <button
                type="submit"
                disabled={loading !== null}
                className="w-full flex items-center justify-center gap-2 py-2.5 rounded-lg bg-[#465CC8] hover:bg-[#3A4EB0] text-white font-medium text-xs transition shadow-subtle disabled:opacity-50"
              >
                <UserCheck className="w-4 h-4" />
                <span>{loading === 'manual' ? 'Verifying with Backend...' : 'Authenticate & Open Portal'}</span>
              </button>
            </form>
          </div>
        )}
      </div>

      {/* Institutional Footer */}
      <div className="w-full max-w-6xl mx-auto pt-6 border-t border-[#E2E8F0] flex flex-col sm:flex-row items-center justify-between text-xs text-[#64748B] gap-2">
        <div>
          <span className="font-semibold text-[#192B45]">KLS Gogte Institute of Technology, Belagavi</span>
          <span className="mx-2">·</span>
          <span>Department of Computer Science & Engineering</span>
        </div>
        <div className="text-[11px]">
          <span>Mini Project 2026–27 · KLS GIT, Belagavi</span>
        </div>
      </div>
    </div>
  )
}
