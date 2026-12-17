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
    CONTROLLER: 'Controller',
    SETTER: 'Setter',
    DEAN: 'Dean / CoE'
  }[currentUser?.role || 'CONTROLLER']

  const allTabs = [
    { id: 'assembly', label: 'Paper Assembly (CP-SAT)', allowedRoles: ['CONTROLLER'] },
    { id: 'authoring', label: 'Quality Gate & Authoring', allowedRoles: ['SETTER', 'CONTROLLER'] },
    { id: 'ocr_ingest', label: 'Scan / OCR Import', allowedRoles: ['CONTROLLER'], controllerOnly: true },
    { id: 'release', label: 'T-40 Release & Printing', allowedRoles: ['DEAN', 'CONTROLLER'] },
    { id: 'emergency', label: 'Leak Response (Set B)', allowedRoles: ['CONTROLLER'] },
    { id: 'audit', label: 'Audit Trail', allowedRoles: ['CONTROLLER', 'SETTER', 'DEAN'] },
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
      <div className="max-w-7xl mx-auto px-4 sm:px-6 py-3 flex flex-wrap items-center justify-between gap-4">
        {/* Brand */}
        <div className="flex items-center gap-3">
          <div className="w-9 h-9 rounded-lg bg-[#EEF2FF] border border-[#C7D2FE] flex items-center justify-center text-[#465CC8] shadow-subtle">
            <Shield className="w-5 h-5 stroke-[2.2]" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <span className="font-bold text-base text-[#192B45] tracking-tight">PrashnaKavach</span>
              <span className="text-[10px] font-medium px-1.5 py-0.2 rounded bg-[#F4F6FA] border border-[#E2E8F0] text-[#64748B]">
                Phase 2
              </span>
            </div>
            <p className="text-xs text-[#64748B]">Secure JIT Examination Generation · KLS GIT SPM Pilot</p>
          </div>
        </div>

        {/* Center System Status Badges */}
        <div className="flex items-center gap-2.5">
          {/* Timelock Badge */}
          <div className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg border text-xs font-medium ${
            isWindowOpen
              ? 'bg-[#E6F5F3] border-[#A7DCD6] text-[#168477]'
              : 'bg-[#FDF6EC] border-[#F5D6A5] text-[#D99532]'
          }`}>
            <Clock className="w-3.5 h-3.5 stroke-[2]" />
            <span className="font-mono font-semibold">T-{tMinus} min</span>
            <span className="text-[10px] uppercase font-bold tracking-wider px-1 py-0.2 rounded bg-white/80 border border-current">
              {isWindowOpen ? 'Open' : 'Locked'}
            </span>
          </div>

          {/* Active Set Badge */}
          <div className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg border text-xs font-medium ${
            examState?.active_released_set === 'SET B'
              ? 'bg-[#FDF2F2] border-[#F5C2C2] text-[#C44747]'
              : 'bg-[#EEF2FF] border-[#C7D2FE] text-[#465CC8]'
          }`}>
            <FileCheck2 className="w-3.5 h-3.5" />
            <span className="font-mono font-semibold">{examState?.active_released_set || 'SET A'}</span>
            <span className="text-[10px] px-1 py-0.2 rounded bg-white/80 border border-current">Active</span>
          </div>

          {/* Encrypted Bank Button */}
          <button
            onClick={onOpenBankModal}
            className="flex items-center gap-1.5 px-3 py-1.5 text-xs rounded-lg border border-[#E2E8F0] hover:border-[#CBD5E1] bg-white hover:bg-[#F8FAFC] text-[#192B45] font-medium transition shadow-subtle"
          >
            <Database className="w-3.5 h-3.5 text-[#465CC8]" />
            <span>Encrypted Bank</span>
          </button>
        </div>

        {/* Authenticated User Profile */}
        <div className="flex items-center gap-3">
          <div className="flex items-center gap-2 bg-[#F8FAFC] border border-[#E2E8F0] rounded-lg px-3 py-1.5">
            <div className="w-7 h-7 rounded-md bg-white border border-[#E2E8F0] flex items-center justify-center text-[#465CC8]">
              <UserCheck className="w-4 h-4" />
            </div>
            <div className="text-left">
              <div className="flex items-center gap-1.5">
                <span className="text-xs font-semibold text-[#192B45] truncate max-w-[120px]">
                  {currentUser?.name || 'User'}
                </span>
                <span className={`text-[10px] font-mono px-1.5 py-0.2 rounded border font-semibold ${roleBadgeStyle}`}>
                  {roleLabel}
                </span>
              </div>
              <span className="text-[10px] text-[#64748B] font-mono block truncate max-w-[150px]">
                {currentUser?.college_code ? `Center: ${currentUser.college_code}` : (currentUser?.institution || currentUser?.email)}
              </span>
            </div>
          </div>

          {/* Quick Switch Role & Logout */}
          <div className="flex items-center gap-1">
            <button
              onClick={onSwitchRole}
              title="Switch Role"
              className="p-2 rounded-lg bg-white hover:bg-[#F8FAFC] border border-[#E2E8F0] text-[#64748B] hover:text-[#465CC8] transition shadow-subtle"
            >
              <ArrowRightLeft className="w-3.5 h-3.5" />
            </button>
            <button
              onClick={onLogout}
              title="Sign Out"
              className="p-2 rounded-lg bg-white hover:bg-[#FDF2F2] border border-[#E2E8F0] hover:border-[#F5C2C2] text-[#64748B] hover:text-[#C44747] transition shadow-subtle"
            >
              <LogOut className="w-3.5 h-3.5" />
            </button>
          </div>
        </div>
      </div>

      {/* Navigation Modules (Horizontal Tabs) */}
      <div className="max-w-7xl mx-auto px-4 sm:px-6 flex items-center gap-2 overflow-x-auto border-t border-[#F1F5F9]">
        {allTabs
          .filter(tab => !tab.controllerOnly || currentUser?.role === 'CONTROLLER')
          .map(tab => {
          const isAllowed = currentUser ? tab.allowedRoles.includes(currentUser.role) : true
          const isActive = activeTab === tab.id

          return (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={`px-4 py-2.5 text-xs font-medium border-b-2 whitespace-nowrap transition-colors flex items-center gap-1.5 ${
                isActive
                  ? 'border-[#465CC8] text-[#192B45] font-semibold'
                  : 'border-transparent text-[#64748B] hover:text-[#192B45] hover:border-[#CBD5E1]'
              }`}
            >
              <span>{tab.label}</span>
              {!isAllowed && (
                <span className="text-[10px] px-1.5 py-0.2 rounded bg-[#F1F5F9] border border-[#E2E8F0] text-[#94A3B8] font-mono flex items-center gap-0.5">
                  <Lock className="w-2.5 h-2.5" />
                  View Only
                </span>
              )}
            </button>
          )
        })}
      </div>
    </header>
  )
}
