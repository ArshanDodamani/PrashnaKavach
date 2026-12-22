import React from 'react'
import { Lock } from 'lucide-react'
import { User, ExamState } from '../types'

interface HeaderProps {
  currentUser: User | null
  examState: ExamState | null
  onOpenBankModal: () => void
  activeTab: string
  setActiveTab: (tab: string) => void
  onSwitchRole: () => void
  onLogout: () => void
}

export const Header: React.FC<HeaderProps> = ({
  currentUser,
  examState,
  onOpenBankModal,
  activeTab,
  setActiveTab,
  onSwitchRole,
  onLogout
}) => {
  const roleLabel = {
    CONTROLLER: 'VTU Exam Controller',
    SETTER: 'Faculty Setter',
    DEAN: 'Exam Dean / CoE',
    DEPUTY_DEAN: 'Deputy Exam Dean',
    SENIOR_FACULTY: 'Senior Faculty'
  }[currentUser?.role || 'CONTROLLER']

  const allTabs = [
    { id: 'submissions', label: 'Faculty & Submissions', allowedRoles: ['CONTROLLER'] },
    { id: 'ocr_ingest', label: 'OCR Scan & Submit', allowedRoles: ['SETTER', 'CONTROLLER'] },
    { id: 'authoring', label: 'Author Question', allowedRoles: ['SETTER'] },
    { id: 'assembly', label: 'Paper Assembly', allowedRoles: ['CONTROLLER'] },
    { id: 'metrics', label: 'Bias & Metrics', allowedRoles: ['CONTROLLER', 'DEAN'] },
    { id: 'emergency', label: 'Leak Response (Set B)', allowedRoles: ['CONTROLLER'] },
    { id: 'release', label: 'Paper Release (2-of-3)', allowedRoles: ['DEAN', 'DEPUTY_DEAN', 'SENIOR_FACULTY'] },
    { id: 'audit', label: 'Audit Trail', allowedRoles: ['CONTROLLER', 'DEAN'] },
  ]

  const visibleTabs = currentUser
    ? allTabs.filter(t => t.allowedRoles.includes(currentUser.role))
    : allTabs

  const tMinus = examState?.t_minus_minutes_remaining ?? 38
  const releaseWindow = examState?.t_minus_release_minutes ?? 40
  const isWindowOpen = tMinus <= releaseWindow
  const activeSet = examState?.active_released_set || 'SET A'

  return (
    <header className="border-b border-zinc-200 bg-white sticky top-0 z-40 print:hidden">
      {/* Emergency Alert Banner */}
      {examState?.leak_alert_active && (
        <div className="bg-[#FEF2F2] border-b border-red-200 px-4 sm:px-6 py-2 text-xs text-red-800 flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <span className="w-1.5 h-1.5 rounded-full bg-red-600 shrink-0" />
            <span className="font-semibold uppercase tracking-wide">Security Notice — Set A Deprecated:</span>
            <span>VTU Central Command has revoked Set A and activated Emergency Set B. All institutions must re-fetch Set B (2-of-3 authorization required).</span>
          </div>
          <span className="font-mono text-[11px] font-semibold text-red-900">
            PK-LEAK-SEC
          </span>
        </div>
      )}

      {/* Main Bar */}
      <div className="max-w-7xl mx-auto px-4 sm:px-6 py-3 flex flex-wrap items-center justify-between gap-4">
        {/* Brand */}
        <div className="flex items-baseline gap-2.5">
          <span className="font-serif font-normal text-xl leading-none text-[#0F172A] tracking-tight">
            PrashnaKavach
          </span>
          <span className="h-3.5 w-px bg-zinc-200 self-center hidden sm:inline-block" />
          <span className="text-xs text-zinc-500 hidden sm:inline">
            KLS GIT Examination Portal
          </span>
        </div>

        {/* Status & Controls */}
        <div className="flex flex-wrap items-center gap-3 text-xs">
          {/* Distinct Monospace Timelock Indicator */}
          <span
            className={`font-mono text-[11px] font-semibold px-2 py-0.5 rounded border ${
              isWindowOpen
                ? 'bg-[#F8FAFC] border-zinc-200 text-[#0F172A]'
                : 'bg-[#F8FAFC] border-zinc-200 text-zinc-600'
            }`}
          >
            T-{tMinus}m · {isWindowOpen ? 'OPEN' : 'LOCKED'}
          </span>

          {/* Active Set Status with 6px dot */}
          <span className="inline-flex items-center gap-1.5 text-xs text-zinc-700 font-medium">
            <span
              className={`w-1.5 h-1.5 rounded-full ${
                activeSet === 'SET B' ? 'bg-red-600' : 'bg-emerald-600'
              }`}
            />
            <span className="font-mono text-[11px] font-semibold">{activeSet}</span>
          </span>

          <span className="h-4 w-px bg-zinc-200" />

          <button
            onClick={onOpenBankModal}
            className="text-xs text-zinc-700 hover:text-[#1D4ED8] font-medium transition"
          >
            Encrypted Bank
          </button>

          <span className="h-4 w-px bg-zinc-200" />

          <div className="flex items-center gap-1.5 text-zinc-700">
            <span className="font-medium text-[#0F172A] truncate max-w-[140px]">
              {currentUser?.name || 'User'}
            </span>
            <span className="text-zinc-400">·</span>
            <span className="text-zinc-500">{roleLabel}</span>
            {currentUser?.college_code && (
              <span className="font-mono text-[11px] text-zinc-500">
                ({currentUser.college_code})
              </span>
            )}
          </div>

          <span className="h-4 w-px bg-zinc-200" />

          <button
            onClick={onSwitchRole}
            className="text-xs text-zinc-600 hover:text-[#0F172A] font-medium transition"
          >
            Switch Role
          </button>

          <span className="h-4 w-px bg-zinc-200" />

          <button
            onClick={onLogout}
            className="text-xs text-zinc-600 hover:text-red-700 font-medium transition"
          >
            Sign Out
          </button>
        </div>
      </div>

      {/* Horizontal Navigation Tabs */}
      <div className="max-w-7xl mx-auto px-4 sm:px-6 flex items-center gap-1 overflow-x-auto border-t border-zinc-200 bg-[#F8FAFC]">
        {visibleTabs.map(tab => {
          const isAllowed = currentUser ? tab.allowedRoles.includes(currentUser.role) : true
          const isActive = activeTab === tab.id

          return (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={`px-3.5 py-2.5 text-xs border-b-2 whitespace-nowrap transition-colors flex items-center gap-1.5 ${
                isActive
                  ? 'border-[#0F172A] text-[#0F172A] font-semibold bg-white'
                  : 'border-transparent text-zinc-600 hover:text-[#0F172A]'
              }`}
            >
              <span>{tab.label}</span>
              {!isAllowed && <Lock className="w-3 h-3 text-zinc-400" />}
            </button>
          )
        })}
      </div>
    </header>
  )
}
