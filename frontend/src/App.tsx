import React, { useState, useEffect } from 'react'
import { Header } from './components/Header'
import { LoginPage } from './components/LoginPage'
import { AssemblyTab } from './components/AssemblyTab'
import { FairnessMetricsPage } from './components/FairnessMetricsPage'
import { AuthoringTab } from './components/AuthoringTab'
import { ReleaseTab } from './components/ReleaseTab'
import { EmergencyTab } from './components/EmergencyTab'
import { AuditTab } from './components/AuditTab'
import { OcrUploadTab } from './components/OcrUploadTab'
import { FacultySubmissionsTab } from './components/FacultySubmissionsTab'
import { BankModal } from './components/BankModal'
import { api } from './api'
import { User, Paper, ExamState } from './types'
import { ShieldAlert, ArrowRight, Shield } from 'lucide-react'

const ROLE_TABS: Record<User['role'], string[]> = {
  SETTER: ['ocr_ingest', 'authoring'],
  CONTROLLER: ['submissions', 'ocr_ingest', 'assembly', 'metrics', 'emergency', 'audit'],
  DEAN: ['release', 'metrics', 'audit'],
  DEPUTY_DEAN: ['release'],
  SENIOR_FACULTY: ['release'],
}

function getDefaultTabForRole(role?: User['role']): string {
  if (role === 'SETTER') return 'ocr_ingest'
  if (role === 'DEAN' || role === 'DEPUTY_DEAN' || role === 'SENIOR_FACULTY') return 'release'
  return 'submissions'
}

export function App() {
  const initialUser = api.getStoredUser()
  const [currentUser, setCurrentUser] = useState<User | null>(initialUser)
  const [papers, setPapers] = useState<Paper[]>([])
  const [examState, setExamState] = useState<ExamState | null>(null)
  const [activeTab, setActiveTab] = useState<string>(getDefaultTabForRole(initialUser?.role))
  const [bankModalOpen, setBankModalOpen] = useState(false)
  const [loading, setLoading] = useState(true)
  const [newPassword, setNewPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')
  const [resetError, setResetError] = useState<string | null>(null)
  const [resetting, setResetting] = useState(false)

  const loadInitialData = async () => {
    if (!api.getStoredToken()) {
      setLoading(false)
      return
    }
    try {
      const [pList, rStatus] = await Promise.all([
        api.getPapers(),
        api.getReleaseStatus()
      ])
      if (!Array.isArray(pList) || !rStatus?.exam_state) {
        api.logout()
        setCurrentUser(null)
        setPapers([])
        setExamState(null)
      } else {
        setPapers(pList)
        setExamState(rStatus.exam_state)
      }
    } catch (err) {
      console.error('Failed to load initial data:', err)
      api.logout()
      setCurrentUser(null)
    } finally {
      setLoading(false)
    }
  }

  const handleStateRefresh = async () => {
    try {
      const [pList, rStatus] = await Promise.all([
        api.getPapers(),
        api.getReleaseStatus()
      ])
      if (Array.isArray(pList)) setPapers(pList)
      if (rStatus?.exam_state) setExamState(rStatus.exam_state)
    } catch (err) {
      console.error(err)
    }
  }

  useEffect(() => {
    loadInitialData()
  }, [])

  useEffect(() => {
    if (!currentUser) return
    const timer = setInterval(() => {
      handleStateRefresh()
    }, 5000)
    return () => clearInterval(timer)
  }, [currentUser])

  // Auto-set initial tab based on role
  const handleLoginSuccess = (user: User) => {
    setCurrentUser(user)
    setActiveTab(getDefaultTabForRole(user.role))
    handleStateRefresh()
  }

  const handleLogout = () => {
    api.logout()
    setCurrentUser(null)
  }

  const handlePapersGenerated = (setA: Paper, setB: Paper) => {
    setPapers(prev => {
      const filtered = prev.filter(
        p => !(p.course_code === setA.course_code && (p.set_type === 'SET A' || p.set_type === 'SET B'))
      )
      return [...filtered, setA, setB]
    })
    api.getReleaseStatus().then(r => {
      if (r?.exam_state) setExamState(r.exam_state)
    })
  }

  if (loading) {
    return (
      <div className="min-h-screen bg-white flex items-center justify-center text-zinc-500 text-xs font-mono">
        <div className="bg-white p-6 rounded-md border border-zinc-200 text-center space-y-2.5">
          <div className="w-6 h-6 border-2 border-[#0F172A] border-t-transparent rounded-full animate-spin mx-auto"></div>
          <p className="font-sans font-medium text-[#0F172A]">Initializing PrashnaKavach...</p>
        </div>
      </div>
    )
  }

  // If no user is logged in, show the Role-Based Gateway
  if (!currentUser) {
    return <LoginPage onLoginSuccess={handleLoginSuccess} />
  }

  // Forced password reset on first login after VTU temp-password invite
  if (currentUser.must_reset_password) {
    const handleForceReset = async (e: React.FormEvent) => {
      e.preventDefault()
      setResetError(null)
      if (newPassword.trim().length < 6) {
        setResetError('Password must be at least 6 characters.')
        return
      }
      if (newPassword !== confirmPassword) {
        setResetError('Passwords do not match.')
        return
      }
      setResetting(true)
      try {
        await api.resetPassword(newPassword.trim())
        const updated = { ...currentUser, must_reset_password: false }
        localStorage.setItem('pk_user', JSON.stringify(updated))
        setCurrentUser(updated)
        setNewPassword('')
        setConfirmPassword('')
      } catch (err: any) {
        setResetError(err?.message || 'Failed to reset password')
      } finally {
        setResetting(false)
      }
    }

    return (
      <div className="min-h-screen bg-[#F8FAFC] flex items-center justify-center p-4 font-sans">
        <div className="bg-white border border-zinc-200 rounded-lg max-w-md w-full p-7 space-y-5 shadow-sm">
          <div className="space-y-1">
            <h1 className="font-serif text-2xl font-normal text-[#0F172A]">Set New Password</h1>
            <p className="text-xs text-zinc-500">
              First-login security check for <strong className="font-mono text-[#0F172A]">{currentUser.email}</strong>. Replace your temporary password to enter the portal.
            </p>
          </div>
          {resetError && (
            <div className="p-3 rounded bg-red-50 border border-red-200 text-xs text-red-700">{resetError}</div>
          )}
          <form onSubmit={handleForceReset} className="space-y-4">
            <div>
              <label className="block text-xs font-semibold text-[#0F172A] mb-1">New Password</label>
              <input
                type="password"
                required
                minLength={6}
                value={newPassword}
                onChange={(e) => setNewPassword(e.target.value)}
                className="w-full px-3 py-2 rounded border border-zinc-300 text-sm font-mono focus:outline-none focus:border-[#0F172A]"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-[#0F172A] mb-1">Confirm New Password</label>
              <input
                type="password"
                required
                minLength={6}
                value={confirmPassword}
                onChange={(e) => setConfirmPassword(e.target.value)}
                className="w-full px-3 py-2 rounded border border-zinc-300 text-sm font-mono focus:outline-none focus:border-[#0F172A]"
              />
            </div>
            <button
              type="submit"
              disabled={resetting}
              className="w-full py-2.5 rounded bg-[#0F172A] hover:bg-[#1E293B] text-white text-xs font-semibold transition disabled:opacity-50"
            >
              {resetting ? 'Updating Password...' : 'Save Password & Enter Dashboard'}
            </button>
            <button
              type="button"
              onClick={handleLogout}
              className="w-full py-1.5 text-xs text-zinc-500 hover:text-[#0F172A]"
            >
              Sign out
            </button>
          </form>
        </div>
      </div>
    )
  }

  const activePaper =
    papers.find(
      p =>
        p.set_type === examState?.active_released_set &&
        (!examState?.course_code || p.course_code === examState.course_code)
    ) ||
    papers.find(p => p.set_type === examState?.active_released_set) ||
    papers[0] ||
    null

  const allowedTabs = ROLE_TABS[currentUser.role] || ['assembly']
  const effectiveTab = allowedTabs.includes(activeTab)
    ? activeTab
    : getDefaultTabForRole(currentUser.role)
  const isAuthorized = allowedTabs.includes(effectiveTab)

  return (
    <div className="min-h-screen bg-white text-[#0F172A] flex flex-col font-sans">
      <Header
        currentUser={currentUser}
        examState={examState}
        onOpenBankModal={() => setBankModalOpen(true)}
        activeTab={effectiveTab}
        setActiveTab={setActiveTab}
        onSwitchRole={handleLogout}
        onLogout={handleLogout}
      />

      <main className="max-w-7xl mx-auto px-4 sm:px-6 py-6 flex-1 w-full print:max-w-none print:mx-0 print:p-0">
        {!isAuthorized ? (
          <div className="bg-white border border-zinc-200 rounded-md p-6 text-center max-w-md mx-auto my-12 space-y-4">
            <div>
              <h2 className="text-sm font-semibold text-[#0F172A]">Role Clearance Restricted</h2>
              <p className="text-xs text-zinc-500 mt-1.5 leading-relaxed">
                This section is not part of the <strong>{currentUser.role}</strong> role.
              </p>
            </div>
            <div className="pt-1 flex justify-center">
              <button
                onClick={() => setActiveTab(getDefaultTabForRole(currentUser.role))}
                className="px-4 py-2 rounded bg-[#0F172A] hover:bg-[#1E293B] text-xs text-white font-medium transition"
              >
                Return to My Portal
              </button>
            </div>
          </div>
        ) : (
          <>
            {effectiveTab === 'submissions' && (
              <FacultySubmissionsTab onApproved={handleStateRefresh} />
            )}
            {effectiveTab === 'assembly' && (
              <AssemblyTab
                papers={papers}
                examState={examState}
                onPapersGenerated={handlePapersGenerated}
                onPapersRefresh={handleStateRefresh}
                onOpenMetrics={() => setActiveTab('metrics')}
              />
            )}
            {effectiveTab === 'metrics' && (
              <FairnessMetricsPage
                papers={papers}
                defaultPaper={activePaper}
                onGoToAssembly={() => setActiveTab('assembly')}
              />
            )}
            {effectiveTab === 'authoring' && (
              <AuthoringTab currentUser={currentUser} onQuestionAdded={handleStateRefresh} />
            )}
            {effectiveTab === 'ocr_ingest' && (
              <OcrUploadTab currentUser={currentUser} onQuestionsConfirmed={handleStateRefresh} />
            )}
            {effectiveTab === 'release' && (
              <ReleaseTab
                currentUser={currentUser}
                examState={examState}
                activePaper={activePaper}
                onStateRefresh={handleStateRefresh}
              />
            )}
            {effectiveTab === 'emergency' && (
              <EmergencyTab
                examState={examState}
                papers={papers}
                onStateRefresh={handleStateRefresh}
              />
            )}
            {effectiveTab === 'audit' && (
              <AuditTab />
            )}
          </>
        )}
      </main>

      <BankModal
        isOpen={bankModalOpen}
        onClose={() => setBankModalOpen(false)}
      />

      <footer className="border-t border-zinc-200 bg-[#F8FAFC] py-4 text-xs text-zinc-500 print:hidden">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 flex flex-col sm:flex-row items-center justify-between gap-2">
          <p className="font-medium text-[#0F172A]">
            PrashnaKavach · KLS Gogte Institute of Technology, Belagavi
          </p>
          <p className="text-[11px] text-zinc-500 font-mono">
            Dept. of CSE · 22CS51 Examination System
          </p>
        </div>
      </footer>
    </div>
  )
}

export default App
