import React, { useState, useEffect, useCallback } from 'react'
import {
  Lock,
  Unlock,
  Key,
  Download,
  AlertCircle,
  AlertTriangle,
  Printer,
  FileText,
  CheckCircle2,
  Users,
  ShieldCheck,
  RefreshCw,
} from 'lucide-react'
import { ExamState, Paper, QuorumStatus, User } from '../types'
import { api } from '../api'

interface ReleaseTabProps {
  currentUser: User | null
  examState: ExamState | null
  activePaper: Paper | null
  onStateRefresh: () => void
}

const KEY_HOLDERS = [
  { role: 'DEAN', title: 'Exam Dean / CoE', email: 'dean.git@git.edu', share: 'Share 1 of 3' },
  { role: 'DEPUTY_DEAN', title: 'Deputy Exam Dean', email: 'deputy.dean@git.edu', share: 'Share 2 of 3' },
  { role: 'SENIOR_FACULTY', title: 'Senior Faculty', email: 'senior.faculty@git.edu', share: 'Share 3 of 3' },
] as const

export const ReleaseTab: React.FC<ReleaseTabProps> = ({
  currentUser,
  examState,
  activePaper,
  onStateRefresh,
}) => {
  const [totpCode, setTotpCode] = useState('123456')
  const [quorum, setQuorum] = useState<QuorumStatus | null>(null)
  const [unlockedPaper, setUnlockedPaper] = useState<Paper | null>(null)
  const [approving, setApproving] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const activeSet = examState?.active_released_set || 'SET A'
  const isSetARevoked = Boolean(examState?.is_set_a_revoked || examState?.leak_alert_active)
  const releaseWindow = quorum?.t_minus_release_minutes ?? examState?.t_minus_release_minutes ?? 40
  const tMinus = quorum?.t_minus_minutes_remaining ?? examState?.t_minus_minutes_remaining ?? 38
  const isWindowOpen = tMinus <= releaseWindow

  const loadQuorum = useCallback(async () => {
    try {
      const status = await api.getQuorumStatus()
      setQuorum(status)
      if (!status.quorum_met) {
        setUnlockedPaper(null)
      } else if (activePaper && activePaper.set_type === status.active_set) {
        setUnlockedPaper(activePaper)
      }
    } catch {
      // ignore polling hiccups
    }
  }, [activePaper])

  useEffect(() => {
    loadQuorum()
  }, [loadQuorum, activePaper?.paper_id, activeSet, isSetARevoked])

  const currentUserAlreadyApproved = Boolean(
    quorum?.approvals.some((a) => a.role === currentUser?.role)
  )
  const isUnlocked = Boolean(isWindowOpen && quorum?.quorum_met && (unlockedPaper || activePaper))
  const displayPaper = unlockedPaper || (isUnlocked ? activePaper : null)

  const handleApprove = async () => {
    setApproving(true)
    setError(null)
    try {
      const res = await api.approveQuorum(totpCode)
      setQuorum(res)
      if (res.quorum_met && res.paper) {
        setUnlockedPaper(res.paper)
      }
      onStateRefresh()
    } catch (err: any) {
      setError(err?.message || 'Authorization failed')
    } finally {
      setApproving(false)
    }
  }

  const handleDownloadPDF = async () => {
    if (!displayPaper) return
    setError(null)
    try {
      await api.downloadWatermarkedPdf(
        displayPaper.paper_id,
        currentUser?.college_code || '2GI',
        currentUser?.email || 'dean.git@git.edu'
      )
    } catch (err: any) {
      setError(err?.message || 'PDF download failed')
    }
  }

  const approvedCount = quorum?.approved_count ?? 0

  return (
    <div className="space-y-6 print:space-y-0">
      {/* Header */}
      <div className="pb-5 border-b border-zinc-200 flex flex-wrap items-center justify-between gap-4 print:hidden">
        <div>
          <h1 className="font-serif text-2xl font-normal tracking-tight text-[#0F172A] flex items-center gap-2">
            <Users className="w-5 h-5 text-zinc-500" />
            <span>KLS GIT Cached Paper Release (2-of-3 Quorum)</span>
          </h1>
          <p className="text-xs text-zinc-500 mt-1">
            Encrypted paper pre-cached from VTU at <strong>T-24h</strong> (a day before the exam). Release unlocks at <strong>T-{releaseWindow}</strong> once any <strong>2 of 3</strong> college key holders authorize.
          </p>
        </div>

        <div className="flex items-center gap-2.5 text-xs">
          <span
            className={`px-3 py-1 rounded font-mono font-semibold border ${
              isWindowOpen
                ? 'bg-emerald-50 border-emerald-200 text-emerald-800'
                : 'bg-amber-50 border-amber-200 text-amber-800'
            }`}
          >
            T-{tMinus}m · {isWindowOpen ? `OPEN (≤ T-${releaseWindow})` : `LOCKED (T-${releaseWindow} gate)`}
          </span>
          <span
            className={`px-3 py-1 rounded font-mono font-semibold border ${
              isSetARevoked
                ? 'bg-red-50 border-red-200 text-red-800'
                : 'bg-zinc-50 border-zinc-200 text-[#0F172A]'
            }`}
          >
            Active Set: {activeSet}
          </span>
          <button
            type="button"
            onClick={loadQuorum}
            className="p-1.5 rounded border border-zinc-200 bg-white hover:bg-zinc-50 text-zinc-600"
            title="Refresh quorum status"
          >
            <RefreshCw className="w-3.5 h-3.5" />
          </button>
        </div>
      </div>

      {/* VTU Deprecation Notice when Set B is activated */}
      {isSetARevoked && (
        <div className="p-4 rounded-md bg-red-50 border border-red-200 flex flex-wrap items-start justify-between gap-3 print:hidden">
          <div className="flex items-start gap-2.5 text-xs text-red-800">
            <AlertTriangle className="w-4 h-4 text-red-700 shrink-0 mt-0.5" />
            <div className="space-y-0.5">
              <p className="font-semibold uppercase tracking-wide">
                Set A Deprecated by VTU Central Command
              </p>
              <p>
                A security leak was reported. <strong>Set A is now invalid</strong> — please authorize and re-fetch <strong>Emergency Set B</strong> below using any 2 of 3 KLS GIT key holders.
              </p>
            </div>
          </div>
          <span className="font-mono text-[10px] font-bold px-2 py-1 rounded bg-red-700 text-white shrink-0">
            FETCH SET B
          </span>
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 print:block">
        {/* Left: 2-of-3 Quorum Panel */}
        <div className="lg:col-span-4 space-y-4 print:hidden">
          <div className="bg-white border border-zinc-200 rounded-md p-5 space-y-5">
            <div className="flex items-center justify-between border-b border-zinc-200 pb-3">
              <div>
                <h2 className="text-sm font-semibold text-[#0F172A] flex items-center gap-2">
                  <Key className="w-4 h-4 text-zinc-500" />
                  <span>2-of-3 Authorization</span>
                </h2>
                <p className="text-[11px] text-zinc-500 mt-0.5">
                  Center 2GI · KLS Gogte Institute of Technology
                </p>
              </div>
              <span
                className={`font-mono text-sm font-bold px-2.5 py-1 rounded border ${
                  isUnlocked
                    ? 'bg-emerald-50 border-emerald-200 text-emerald-800'
                    : 'bg-zinc-50 border-zinc-200 text-[#0F172A]'
                }`}
              >
                {approvedCount}/2
              </span>
            </div>

            {/* 3 Institutional Key Holders */}
            <div className="space-y-2">
              {KEY_HOLDERS.map((holder) => {
                const approval = quorum?.approvals.find((a) => a.role === holder.role)
                const isMe = currentUser?.role === holder.role
                return (
                  <div
                    key={holder.role}
                    className={`p-3 rounded-md border text-xs flex items-center justify-between gap-2 ${
                      approval
                        ? 'bg-emerald-50/50 border-emerald-200'
                        : isMe
                        ? 'bg-sky-50/50 border-sky-200'
                        : 'bg-zinc-50/50 border-zinc-200'
                    }`}
                  >
                    <div className="min-w-0">
                      <div className="font-semibold text-[#0F172A] flex items-center gap-1.5">
                        <span className="truncate">{holder.title}</span>
                        {isMe && (
                          <span className="text-[9.5px] font-mono px-1.5 py-0.5 rounded bg-[#0F172A] text-white shrink-0">
                            YOU
                          </span>
                        )}
                      </div>
                      <div className="text-[10.5px] font-mono text-zinc-500 truncate">
                        {holder.share} · {holder.email}
                      </div>
                    </div>

                    {approval ? (
                      <span className="inline-flex items-center gap-1 text-[10px] font-mono font-bold text-emerald-700 shrink-0">
                        <CheckCircle2 className="w-3.5 h-3.5" />
                        APPROVED
                      </span>
                    ) : (
                      <span className="text-[10px] font-mono text-zinc-400 shrink-0">
                        WAITING
                      </span>
                    )}
                  </div>
                )
              })}
            </div>

            {/* TOTP Input */}
            <div className="pt-2 border-t border-zinc-200 space-y-1.5">
              <label className="text-xs font-semibold text-[#0F172A] block">
                Your 6-Digit TOTP Code
              </label>
              <input
                type="text"
                maxLength={6}
                value={totpCode}
                onChange={(e) => setTotpCode(e.target.value)}
                disabled={!isWindowOpen || isUnlocked || currentUserAlreadyApproved}
                placeholder="123456"
                className="w-full bg-white border border-zinc-300 focus:border-[#1D4ED8] rounded px-3 py-2 text-center text-base font-mono tracking-widest text-[#0F172A] outline-none disabled:opacity-50"
              />
              <span className="text-[10px] text-zinc-500 font-mono block text-center">
                Demo TOTP: <strong className="text-[#0F172A]">123456</strong>
              </span>
            </div>

            {error && (
              <div className="p-3 bg-red-50 border border-red-200 rounded text-xs text-red-700 flex items-center gap-2">
                <AlertCircle className="w-4 h-4 shrink-0" />
                <span>{error}</span>
              </div>
            )}

            <button
              type="button"
              onClick={handleApprove}
              disabled={!isWindowOpen || approving || isUnlocked || currentUserAlreadyApproved}
              className={`w-full py-2.5 rounded text-xs font-semibold flex items-center justify-center gap-2 transition ${
                isUnlocked
                  ? 'bg-emerald-50 border border-emerald-200 text-emerald-800 cursor-default'
                  : !isWindowOpen
                  ? 'bg-amber-50 border border-amber-200 text-amber-800 cursor-not-allowed'
                  : currentUserAlreadyApproved
                  ? 'bg-sky-50 border border-sky-200 text-sky-800 cursor-default'
                  : 'bg-[#0F172A] hover:bg-[#1E293B] text-white'
              }`}
            >
              {isUnlocked ? (
                <>
                  <Unlock className="w-4 h-4" />
                  <span>2-of-3 Quorum Met · Paper Unlocked</span>
                </>
              ) : !isWindowOpen ? (
                <>
                  <Lock className="w-4 h-4" />
                  <span>Time-Locked Until T-{releaseWindow}m (Now T-{tMinus}m)</span>
                </>
              ) : currentUserAlreadyApproved ? (
                <>
                  <CheckCircle2 className="w-4 h-4" />
                  <span>Approved! Switch Role for 2nd Key</span>
                </>
              ) : approving ? (
                <span>Verifying Key Share...</span>
              ) : (
                <>
                  <Key className="w-4 h-4" />
                  <span>Authorize {activeSet} with My Key Share</span>
                </>
              )}
            </button>

            {!isUnlocked && currentUserAlreadyApproved && (
              <p className="text-[11px] text-zinc-500 text-center leading-relaxed">
                Click <strong>Switch Role</strong> in the top bar and sign in as another KLS GIT key holder to complete the 2-of-3 quorum.
              </p>
            )}
          </div>
        </div>

        {/* Right: Cached Paper Container & Full Decrypted View */}
        <div className="lg:col-span-8 print:col-span-12">
          <div className="bg-white border border-zinc-200 rounded-md overflow-hidden print:border-0 print:rounded-none print:overflow-visible">
            <div className="px-5 py-3.5 border-b border-zinc-200 bg-[#F8FAFC] flex flex-wrap items-center justify-between gap-3 print:hidden">
              <h2 className="text-sm font-semibold text-[#0F172A] flex items-center gap-2">
                <FileText className="w-4 h-4 text-zinc-500" />
                <span>
                  {isUnlocked ? `Unlocked ${displayPaper?.set_type} Question Paper` : `Encrypted Cache (${activeSet})`}
                </span>
              </h2>
              {isUnlocked && displayPaper && (
                <div className="flex items-center gap-2">
                  <button
                    type="button"
                    onClick={handleDownloadPDF}
                    className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded bg-[#0F172A] hover:bg-[#1E293B] text-white text-xs font-medium transition"
                  >
                    <Download className="w-3.5 h-3.5" />
                    <span>Download Watermarked PDF</span>
                  </button>
                  <button
                    type="button"
                    onClick={() => window.print()}
                    className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded bg-white hover:bg-zinc-50 border border-zinc-300 text-[#0F172A] text-xs font-medium transition"
                  >
                    <Printer className="w-3.5 h-3.5" />
                    <span>Print</span>
                  </button>
                </div>
              )}
            </div>

            {!isUnlocked || !displayPaper ? (
              <div className="p-12 text-center space-y-3 bg-[#F8FAFC]/50">
                <Lock className="w-8 h-8 text-zinc-400 mx-auto" />
                <div className="space-y-1">
                  <p className="text-sm font-semibold text-[#0F172A]">
                    {activeSet} Sealed in Institution Cache
                  </p>
                  <p className="text-xs text-zinc-500 max-w-md mx-auto leading-relaxed">
                    Waiting for <strong>{Math.max(0, 2 - approvedCount)} more</strong> institutional key holder approval(s) to reconstruct the AES-256-GCM release key and decrypt the paper.
                  </p>
                </div>
                {activePaper && (
                  <div className="inline-flex items-center gap-2 px-3 py-1 rounded bg-white border border-zinc-200 font-mono text-[11px] text-zinc-600">
                    <span className="w-1.5 h-1.5 rounded-full bg-emerald-600" />
                    <span>{activePaper.paper_id} · Ed25519 Signed</span>
                  </div>
                )}
              </div>
            ) : (
              <div className="p-6 sm:p-8 space-y-6 print:p-0 print:space-y-0">
                {/* Verification Bar */}
                <div className="flex flex-wrap items-center justify-between gap-2 pb-3 border-b border-zinc-200 text-xs print:hidden">
                  <span className="inline-flex items-center gap-1.5 font-mono font-semibold text-emerald-700">
                    <ShieldCheck className="w-4 h-4" />
                    2-of-3 Quorum Verified · Ed25519 Signature Intact
                  </span>
                  <span className="font-mono text-zinc-500">
                    {displayPaper.paper_id} · Center 2GI
                  </span>
                </div>

                {/* FULL Academic Paper View */}
                <div id="printable-qp" className="font-serif space-y-6">
                  <div className="text-center space-y-1 pb-4 border-b-2 border-[#0F172A]">
                    <div className="font-sans text-[11px] font-semibold uppercase tracking-widest text-zinc-500">
                      Autonomous Institution · Belagavi
                    </div>
                    <h3 className="text-xl font-normal text-[#0F172A] uppercase">
                      KLS Gogte Institute of Technology, Belagavi
                    </h3>
                    <p className="text-sm text-[#0F172A]">
                      {displayPaper.course_title} (<span className="font-mono text-xs">{displayPaper.course_code}</span>)
                    </p>
                    <div className="font-sans flex items-center justify-between text-xs font-semibold pt-2 mt-2 border-t border-zinc-200">
                      <span>Time: 3 Hours</span>
                      <span className="font-mono">[{displayPaper.set_type}]</span>
                      <span>Max. Marks: {displayPaper.max_marks}</span>
                    </div>
                  </div>

                  {displayPaper.sections.map((section, sIdx) => (
                    <div key={sIdx} className="space-y-3">
                      <div className="flex items-center justify-between border-b border-zinc-300 pb-1 break-after-avoid">
                        <div>
                          <h4 className="text-sm font-semibold uppercase text-[#0F172A]">{section.title}</h4>
                          <p className="text-xs italic text-zinc-600">{section.instructions}</p>
                        </div>
                        <span className="font-mono text-xs font-semibold text-[#0F172A]">
                          [{section.total_marks}M]
                        </span>
                      </div>

                      <div className="space-y-2.5">
                        {section.questions.map((q, qIdx) => (
                          <div key={qIdx} className="break-inside-avoid">
                            <div className="flex items-start justify-between gap-4 py-1.5 text-sm">
                              <div className="space-y-0.5 flex-1">
                                <span className="font-mono font-bold mr-2">{q.q_no}.</span>
                                <span className="text-[#0F172A]">{q.text}</span>
                                <div className="font-mono text-[10px] text-zinc-500 pl-6">
                                  M{q.module_no} · {q.co} · {q.bloom}
                                </div>
                              </div>
                              <span className="font-mono text-xs font-semibold text-[#0F172A] shrink-0">
                                [{q.marks.toString().padStart(2, '0')}M]
                              </span>
                            </div>
                            {q.or_choice && (
                              <div className="text-center font-mono text-[10px] font-bold tracking-widest text-zinc-400 py-1">
                                — OR —
                              </div>
                            )}
                          </div>
                        ))}
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  )
}
