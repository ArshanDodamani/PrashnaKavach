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

export function App() {
  const [currentUser, setCurrentUser] = useState<User | null>(api.getStoredUser())
  const [papers, setPapers] = useState<Paper[]>([])
  const [examState, setExamState] = useState<ExamState | null>(null)
  const [activeTab, setActiveTab] = useState<string>('assembly')
  const [bankModalOpen, setBankModalOpen] = useState(false)
  const [loading, setLoading] = useState(true)

  const loadInitialData = async () => {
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
    if (user.role === 'SETTER') {
      setActiveTab('authoring')
    } else if (user.role === 'DEAN') {
      setActiveTab('release')
    } else {
      setActiveTab('assembly')
    }
    handleStateRefresh()
  }

  const handleLogout = () => {
    api.logout()
    setCurrentUser(null)
  }

  const handlePapersGenerated = (setA: Paper, setB: Paper) => {
    setPapers([setA, setB])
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

  // Check RBAC permissions for current tab
  const tabPermissions: Record<string, string[]> = {
    assembly: ['CONTROLLER'],
    authoring: ['SETTER', 'CONTROLLER'],
    ocr_ingest: ['CONTROLLER'],
    release: ['DEAN', 'CONTROLLER'],
    emergency: ['CONTROLLER'],
    audit: ['CONTROLLER', 'SETTER', 'DEAN']
  }

  const allowedRoles = tabPermissions[activeTab] || ['CONTROLLER']
  const isAuthorized = allowedRoles.includes(currentUser.role)

  return (
    <div className="min-h-screen bg-[#F4F6FA] text-[#192B45] flex flex-col font-sans">
      <Header
        currentUser={currentUser}
        examState={examState}
        onOpenBankModal={() => setBankModalOpen(true)}
        activeTab={activeTab}
        setActiveTab={setActiveTab}
        onSwitchRole={handleLogout}
        onLogout={handleLogout}
      />

      <main className="max-w-7xl mx-auto px-4 sm:px-6 py-6 flex-1 w-full">
        {/* If user navigates to a tab outside their role, show Role Access Notice */}
        {!isAuthorized ? (
          <div className="bg-white border border-[#E2E8F0] rounded-xl p-8 text-center max-w-lg mx-auto my-12 space-y-4 shadow-subtle">
            <div className="w-12 h-12 rounded-xl bg-[#FDF6EC] border border-[#F5D6A5] flex items-center justify-center mx-auto text-[#D99532]">
              <ShieldAlert className="w-6 h-6 stroke-[2]" />
            </div>
            <div>
              <h2 className="text-base font-bold text-[#192B45]">Role Clearance Restricted</h2>
              <p className="text-xs text-[#64748B] mt-1.5 leading-relaxed">
                This operation is reserved for <strong>{allowedRoles.join(' / ')}</strong>. You are currently authenticated as <strong>{currentUser.name}</strong> ({currentUser.role}).
              </p>
            </div>
            <div className="pt-2 flex justify-center gap-3">
              <button
                onClick={() => {
                  if (currentUser.role === 'SETTER') setActiveTab('authoring')
                  else if (currentUser.role === 'DEAN') setActiveTab('release')
                  else setActiveTab('assembly')
                }}
                className="px-4 py-2 rounded-lg bg-[#F4F6FA] hover:bg-[#E2E8F0] text-xs font-medium text-[#192B45] transition"
              >
                Return to My Role Portal
              </button>
              <button
                onClick={handleLogout}
                className="px-4 py-2 rounded-lg bg-[#465CC8] hover:bg-[#3A4EB0] text-xs text-white font-medium transition flex items-center gap-1.5 shadow-subtle"
              >
                <span>Switch to Authorized Role</span>
                <ArrowRight className="w-3.5 h-3.5" />
              </button>
            </div>
          </div>
        ) : (
          <>
            {activeTab === 'assembly' && (
              <AssemblyTab papers={papers} onPapersGenerated={handlePapersGenerated} />
            )}
            {activeTab === 'authoring' && (
              <AuthoringTab currentUser={currentUser} onQuestionAdded={handleStateRefresh} />
            )}
            {activeTab === 'ocr_ingest' && (
              <OcrUploadTab onQuestionsConfirmed={handleStateRefresh} />
            )}
            {activeTab === 'release' && (
              <ReleaseTab
                currentUser={currentUser}
                examState={examState}
                activePaper={activePaper}
                onStateRefresh={handleStateRefresh}
              />
            )}
            {activeTab === 'emergency' && (
              <EmergencyTab
                examState={examState}
                papers={papers}
                onStateRefresh={handleStateRefresh}
              />
            )}
            {activeTab === 'audit' && (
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
