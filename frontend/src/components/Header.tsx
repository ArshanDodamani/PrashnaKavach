import React from 'react'
import { Shield, Clock, AlertTriangle, Key, UserCheck, Database, LogOut, ArrowRightLeft, Lock, FileCheck2 } from 'lucide-react'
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
  // Role-based badge styling
  const roleBadgeStyle = {
    CONTROLLER: 'bg-[#EEF2FF] border-[#C7D2FE] text-[#465CC8]',
    SETTER: 'bg-[#E6F5F3] border-[#A7DCD6] text-[#168477]',
    DEAN: 'bg-[#F1F5F9] border-[#CBD5E1] text-[#192B45]'
  }[currentUser?.role || 'CONTROLLER']

  const roleLabel = {
    CONTROLLER: 'Exam Controller',
    SETTER: 'Faculty Setter',
    DEAN: 'Exam Dean / CoE'
  }[currentUser?.role || 'CONTROLLER']

  const allTabs = [
    { id: 'authoring', label: 'Author Question', allowedRoles: ['SETTER'] },
    { id: 'ocr_ingest', label: 'OCR Scan & Ingest', allowedRoles: ['SETTER'] },
    { id: 'assembly', label: 'Paper Assembly & Pipeline', allowedRoles: ['CONTROLLER'] },
    { id: 'emergency', label: 'Leak Response (Set B)', allowedRoles: ['CONTROLLER'] },
    { id: 'release', label: 'T-40 Release & Print', allowedRoles: ['DEAN'] },
    { id: 'audit', label: 'Audit Trail', allowedRoles: ['CONTROLLER', 'DEAN'] },
  ]

  const tMinus = examState?.t_minus_minutes_remaining ?? 38
  const isWindowOpen = tMinus <= 40

  return (
    <header className="border-b border-[#E2E8F0] bg-white sticky top-0 z-40 shadow-subtle">
      {/* Emergency Alert Banner */}
      {examState?.leak_alert_active && (
        <div className="bg-[#FDF2F2] border-b border-[#F5C2C2] px-4 py-2 text-xs text-[#C44747] flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2 font-medium">
            <AlertTriangle className="w-4 h-4 shrink-0 text-[#C44747]" />
            <span className="font-bold uppercase tracking-wide">Security Emergency Active:</span>
            <span>Set A Compromised & Revoked. Emergency Set B Activated University-Wide.</span>
          </div>
          <span className="bg-white border border-[#F5C2C2] px-2 py-0.5 rounded text-[10px] font-mono font-semibold">
            INCIDENT CODE: PK-LEAK-SEC
          </span>
        </div>
      )}

      {/* Main Bar */}
      <div className="max-w-7xl mx-auto px-4 sm:px-8 py-3.5 flex flex-wrap items-center justify-between gap-4">
        {/* Brand */}
        <div className="flex items-center gap-3">
          <div className="w-9 h-9 rounded-xl bg-[#EEF2FF] border border-[#C7D2FE] flex items-center justify-center text-[#465CC8]">
            <Shield className="w-5 h-5 stroke-[2.2]" />
          </div>
          <div>
            <span className="font-bold text-base text-[#192B45] tracking-tight block leading-tight">
              PrashnaKavach
            </span>
            <span className="text-[11px] text-[#64748B]">
              KLS GIT Examination Portal
            </span>
          </div>
        </div>

        {/* Right Controls */}
        <div className="flex items-center gap-3 flex-wrap">
          {/* Compact Status Pill */}
          <div className={`hidden sm:flex items-center gap-2 px-3 py-1.5 rounded-lg border text-xs font-medium ${
            isWindowOpen
              ? 'bg-[#E6F5F3] border-[#A7DCD6] text-[#168477]'
              : 'bg-[#FDF6EC] border-[#F5D6A5] text-[#D99532]'
          }`}>
            <Clock className="w-3.5 h-3.5" />
            <span className="font-mono font-semibold">T-{tMinus}m</span>
            <span className="text-[#CBD5E1]">|</span>
            <span className="font-mono font-semibold">{examState?.active_released_set || 'SET A'}</span>
          </div>

          {/* Encrypted Bank Button (Controller only) */}
          {currentUser?.role === 'CONTROLLER' && (
            <button
              onClick={onOpenBankModal}
              className="flex items-center gap-1.5 px-3 py-1.5 text-xs rounded-lg border border-[#E2E8F0] hover:border-[#CBD5E1] bg-white hover:bg-[#F8FAFC] text-[#192B45] font-medium transition"
            >
              <Database className="w-3.5 h-3.5 text-[#465CC8]" />
              <span>Encrypted Bank</span>
            </button>
          )}

          {/* User Profile & Role Switch */}
          <div className="flex items-center gap-2.5 bg-[#F8FAFC] border border-[#E2E8F0] rounded-lg px-3 py-1.5">
            <UserCheck className="w-4 h-4 text-[#465CC8] shrink-0" />
            <span className="text-xs font-semibold text-[#192B45] truncate max-w-[140px]">
              {currentUser?.name || 'User'}
            </span>
            <span className={`text-[10px] font-mono px-2 py-0.5 rounded border font-semibold ${roleBadgeStyle}`}>
              {roleLabel}
            </span>
          </div>

          <button
            onClick={onSwitchRole}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-white hover:bg-[#F8FAFC] border border-[#E2E8F0] text-xs font-medium text-[#192B45] hover:text-[#465CC8] transition"
          >
            <ArrowRightLeft className="w-3.5 h-3.5" />
            <span className="hidden md:inline">Switch Role</span>
          </button>

          <button
            onClick={onLogout}
            title="Sign Out"
            className="p-2 rounded-lg bg-white hover:bg-[#FDF2F2] border border-[#E2E8F0] hover:border-[#F5C2C2] text-[#64748B] hover:text-[#C44747] transition"
          >
            <LogOut className="w-3.5 h-3.5" />
          </button>
        </div>
      </div>

      {/* Navigation Modules (Only Tabs Authorized for Current Role) */}
      <div className="max-w-7xl mx-auto px-4 sm:px-8 flex items-center gap-4 overflow-x-auto border-t border-[#F1F5F9]">
        {allTabs
          .filter(tab => !currentUser || tab.allowedRoles.includes(currentUser.role))
          .map(tab => {
          const isActive = activeTab === tab.id

          return (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={`px-3 py-3.5 text-[13px] font-medium border-b-2 whitespace-nowrap transition-colors ${
                isActive
                  ? 'border-[#465CC8] text-[#192B45] font-semibold'
                  : 'border-transparent text-[#64748B] hover:text-[#192B45] hover:border-[#CBD5E1]'
              }`}
            >
              {tab.label}
            </button>
          )
        })}
      </div>
    </header>
  )
}
