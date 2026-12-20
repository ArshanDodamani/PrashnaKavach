import React, { useState, useEffect } from 'react'
import { Header } from './components/Header'
import { LoginPage } from './components/LoginPage'
import { AssemblyTab } from './components/AssemblyTab'
import { AuthoringTab } from './components/AuthoringTab'
import { ReleaseTab } from './components/ReleaseTab'
import { EmergencyTab } from './components/EmergencyTab'
import { AuditTab } from './components/AuditTab'
import { OcrUploadTab } from './components/OcrUploadTab'
import { BankModal } from './components/BankModal'
import { api } from './api'
import { User, Paper, ExamState } from './types'
import { ShieldAlert, ArrowRight, Shield } from 'lucide-react'

const ROLE_TABS: Record<User['role'], string[]> = {
  SETTER: ['authoring', 'ocr_ingest'],
  CONTROLLER: ['assembly', 'emergency', 'audit'],
  DEAN: ['release', 'audit'],
}

function getDefaultTabForRole(role?: User['role']): string {
  if (role === 'SETTER') return 'authoring'
  if (role === 'DEAN') return 'release'
  return 'assembly'
}

export function App() {
  const initialUser = api.getStoredUser()
  const [currentUser, setCurrentUser] = useState<User | null>(initialUser)
  const [papers, setPapers] = useState<Paper[]>([])
  const [examState, setExamState] = useState<ExamState | null>(null)
  const [activeTab, setActiveTab] = useState<string>(getDefaultTabForRole(initialUser?.role))
  const [bankModalOpen, setBankModalOpen] = useState(false)
  const [loading, setLoading] = useState(true)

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
      setPapers(pList)
      setExamState(rStatus.exam_state)
    } catch (err) {
      console.error('Failed to load initial data:', err)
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
      setPapers(pList)
      setExamState(rStatus.exam_state)
    } catch (err) {
      console.error(err)
    }
  }

  useEffect(() => {
    loadInitialData()
  }, [])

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
      <div className="min-h-screen bg-[#F4F6FA] flex items-center justify-center text-[#64748B] text-xs font-mono">
        <div className="bg-white p-8 rounded-xl border border-[#E2E8F0] shadow-subtle text-center space-y-3">
          <div className="w-8 h-8 border-2 border-[#465CC8] border-t-transparent rounded-full animate-spin mx-auto"></div>
          <p className="font-sans font-medium text-[#192B45]">Initializing PrashnaKavach Core Engines...</p>
          <p className="text-[11px] text-[#64748B]">Verifying AES-256-GCM sealed question bank & CP-SAT solver</p>
        </div>
      </div>
    )
  }

  // If no user is logged in, show the Role-Based Gateway
  if (!currentUser) {
    return <LoginPage onLoginSuccess={handleLoginSuccess} />
  }

  const activePaper = papers.find(p => p.set_type === examState?.active_released_set) || papers[0] || null

  const allowedTabs = ROLE_TABS[currentUser.role] || ['assembly']
  const effectiveTab = allowedTabs.includes(activeTab)
    ? activeTab
    : getDefaultTabForRole(currentUser.role)
  const isAuthorized = allowedTabs.includes(effectiveTab)

  return (
    <div className="min-h-screen bg-[#F4F6FA] text-[#192B45] flex flex-col font-sans">
      <Header
        currentUser={currentUser}
        examState={examState}
        onOpenBankModal={() => setBankModalOpen(true)}
        activeTab={effectiveTab}
        setActiveTab={setActiveTab}
        onSwitchRole={handleLogout}
        onLogout={handleLogout}
      />

      <main className="max-w-7xl mx-auto px-4 sm:px-6 py-8 flex-1 w-full">
        {!isAuthorized ? (
          <div className="bg-white border border-[#E2E8F0] rounded-xl p-8 text-center max-w-lg mx-auto my-12 space-y-4 shadow-subtle">
            <div className="w-12 h-12 rounded-xl bg-[#FDF6EC] border border-[#F5D6A5] flex items-center justify-center mx-auto text-[#D99532]">
              <ShieldAlert className="w-6 h-6 stroke-[2]" />
            </div>
            <div>
              <h2 className="text-base font-bold text-[#192B45]">Role Clearance Restricted</h2>
              <p className="text-xs text-[#64748B] mt-1.5 leading-relaxed">
                This section is not part of the <strong>{currentUser.role}</strong> role.
              </p>
            </div>
            <div className="pt-2 flex justify-center gap-3">
              <button
                onClick={() => setActiveTab(getDefaultTabForRole(currentUser.role))}
                className="px-4 py-2 rounded-lg bg-[#465CC8] hover:bg-[#3A4EB0] text-xs text-white font-medium transition shadow-subtle"
              >
                Return to My Portal
              </button>
            </div>
          </div>
        ) : (
          <>
            {effectiveTab === 'assembly' && (
              <AssemblyTab
                papers={papers}
                onPapersGenerated={handlePapersGenerated}
                onPapersRefresh={handleStateRefresh}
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

      <footer className="border-t border-[#E2E8F0] bg-white py-5 text-center text-xs text-[#64748B]">
        <div className="max-w-7xl mx-auto px-4 flex flex-col sm:flex-row items-center justify-between gap-2">
          <p className="font-medium text-[#192B45]">
            PrashnaKavach · 5th Semester CSE Mini Project · KLS Gogte Institute of Technology
          </p>
          <p className="text-[11px] text-[#64748B]">
            KLS Gogte Institute of Technology · Guide: Prof. Pavan Korlahalli
          </p>
        </div>
      </footer>
    </div>
  )
}

export default App
