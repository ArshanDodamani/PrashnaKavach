import React, { useState } from 'react'
import { Clock, Lock, Unlock, Key, Download, ShieldCheck, AlertCircle, Printer, FileText, CheckCircle2 } from 'lucide-react'
import { ExamState, Paper, User } from '../types'
import { api } from '../api'

interface ReleaseTabProps {
  currentUser: User | null
  examState: ExamState | null
  activePaper: Paper | null
  onStateRefresh: () => void
}

export const ReleaseTab: React.FC<ReleaseTabProps> = ({ currentUser, examState, activePaper, onStateRefresh }) => {
  const [totpCode, setTotpCode] = useState('123456')
  const [isUnlocked, setIsUnlocked] = useState(false)
  const [unlockedPaper, setUnlockedPaper] = useState<Paper | null>(null)
  const [unlocking, setUnlocking] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const tMinus = examState?.t_minus_minutes_remaining ?? 38
  const isTimeLocked = tMinus > 40

  const handleAdjustTMinus = async (minutes: number) => {
    await api.setTMinus(minutes)
    setIsUnlocked(false)
    setUnlockedPaper(null)
    onStateRefresh()
  }

  const handleUnlock = async () => {
    setUnlocking(true)
    setError(null)
    try {
      const shares = activePaper?.key_shares?.slice(0, 2) || []
      const res = await api.unlockPaper(currentUser?.email || 'dean.git@git.edu', totpCode, shares)
      setIsUnlocked(true)
      setUnlockedPaper(res.paper)
    } catch (err: any) {
      setError(err.message)
    } finally {
      setUnlocking(false)
    }
  }

  const handleDownloadPDF = async () => {
    if (!activePaper) return
    setError(null)
    try {
      await api.downloadWatermarkedPdf(
        activePaper.paper_id,
        currentUser?.college_code || '2GI',
        currentUser?.email || 'dean.git@git.edu'
      )
    } catch (err: any) {
      setError(err?.message || 'PDF download failed')
    }
  }

  return (
    <div className="space-y-6">
      {/* Timeline Simulation Control Bar */}
      <div className="bg-white border border-[#E2E8F0] rounded-xl p-5 shadow-subtle flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-sm font-bold text-[#192B45] flex items-center gap-2">
            <Clock className="w-4 h-4 text-[#465CC8]" />
            Examination Timelock Simulation
          </h2>
          <p className="text-xs text-[#64748B] mt-0.5">
            Cryptographic timelock prevents decryption until exactly T-40 minutes before exam commencement.
          </p>
        </div>

        <div className="flex items-center gap-2 bg-[#F4F6FA] p-1 rounded-lg border border-[#E2E8F0]">
          <span className="text-[11px] font-semibold text-[#64748B] px-2">Simulation Preset:</span>
          {[
            { min: 60, label: 'T-60 (Locked)' },
            { min: 40, label: 'T-40 (Unlock Window)' },
            { min: 30, label: 'T-30 (Center Active)' },
            { min: 15, label: 'T-15 (Printing)' }
          ].map(opt => (
            <button
              key={opt.min}
              onClick={() => handleAdjustTMinus(opt.min)}
              className={`px-3 py-1.5 rounded-md text-xs font-medium transition ${
                tMinus === opt.min
                  ? 'bg-[#465CC8] text-white shadow-sm'
                  : 'text-[#64748B] hover:text-[#192B45]'
              }`}
            >
              {opt.label}
            </button>
          ))}
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Dean Multi-Factor Verification & Shamir Assembly Column */}
        <div className="lg:col-span-5 space-y-5">
          <div className="bg-white border border-[#E2E8F0] rounded-xl p-6 shadow-subtle space-y-4">
            <div className="border-b border-[#F1F5F9] pb-3">
              <h3 className="text-sm font-bold text-[#192B45] flex items-center gap-2">
                <Key className="w-4 h-4 text-[#465CC8]" />
                Dean Multi-Factor Authentication
              </h3>
              <p className="text-xs text-[#64748B] mt-0.5">
                {currentUser?.college_name || 'KLS Gogte Institute of Technology'} (Center Code: {currentUser?.college_code || '2GI'})
              </p>
            </div>

            {/* Timelock Status Alert Box */}
            <div className={`p-4 rounded-lg border flex items-start gap-3 ${
              isTimeLocked
                ? 'bg-[#FDF6EC] border-[#F5D6A5] text-[#D99532]'
                : 'bg-[#E6F5F3] border-[#A7DCD6] text-[#168477]'
            }`}>
              {isTimeLocked ? (
                <Lock className="w-5 h-5 text-[#D99532] shrink-0 mt-0.5" />
              ) : (
                <Unlock className="w-5 h-5 text-[#168477] shrink-0 mt-0.5" />
              )}
              <div className="text-xs">
                <p className="font-bold tracking-wide uppercase">
                  {isTimeLocked ? 'Timelock Active' : 'Decryption Window Authorized'}
                </p>
                <p className="text-[11px] text-[#64748B] mt-1 leading-relaxed">
                  {isTimeLocked
                    ? `Paper is cryptographically locked for ${tMinus - 40} more minutes until the T-40 window opens.`
                    : `T-${tMinus} min: Timelock threshold met. Dean authentication and Shamir 2-of-3 key recovery are authorized.`}
                </p>
              </div>
            </div>

            {/* Shamir 2-of-3 Secret Key Shares */}
            <div className="p-4 bg-[#F8FAFC] border border-[#E2E8F0] rounded-lg text-xs space-y-2">
              <span className="font-semibold text-[#192B45] block">
                Shamir's 2-of-3 Secret Key Shares:
              </span>
              {[
                { name: 'System Time-Lock Vault', role: 'Share 1 (T-40 release)', ready: !isTimeLocked },
                { name: 'KLS GIT Exam Controller Authority', role: 'Share 2 (Cloud Custody)', ready: true },
                { name: 'College Exam Dean / CoE', role: 'Share 3 (Local Smart Card)', ready: true }
              ].map((item, idx) => (
                <div key={idx} className="flex items-center justify-between p-2 rounded bg-white border border-[#E2E8F0] font-mono text-[11px]">
                  <div>
                    <span className="font-semibold text-[#192B45] block">{item.name}</span>
                    <span className="text-[10px] text-[#64748B]">{item.role}</span>
                  </div>
                  <span className={`text-[10px] px-2 py-0.5 rounded font-bold ${
                    item.ready
                      ? 'bg-[#E6F5F3] text-[#168477] border border-[#A7DCD6]'
                      : 'bg-[#F1F5F9] text-[#94A3B8] border border-[#E2E8F0]'
                  }`}>
                    {item.ready ? 'AVAILABLE' : 'TIMELOCKED'}
                  </span>
                </div>
              ))}
            </div>

            {/* TOTP 6-Digit MFA */}
            <div>
              <label className="text-xs font-semibold text-[#192B45] block mb-1.5">
                RFC 6238 TOTP Authenticator Code
              </label>
              <input
                type="text"
                maxLength={6}
                value={totpCode}
                onChange={(e) => setTotpCode(e.target.value)}
                disabled={isTimeLocked}
                placeholder="123456"
                className="w-full bg-[#F4F6FA] border border-[#E2E8F0] focus:border-[#465CC8] focus:bg-white rounded-lg px-3 py-2 text-center text-lg font-mono tracking-widest text-[#192B45] outline-none transition disabled:opacity-40"
              />
              <span className="text-[10px] text-[#64748B] font-mono block mt-1 text-center">
                Demo Dean TOTP: <strong className="text-[#465CC8]">123456</strong>
              </span>
            </div>

            {error && (
              <div className="p-3 bg-[#FDF2F2] border border-[#F5C2C2] rounded-lg text-xs text-[#C44747] flex items-center gap-2">
                <AlertCircle className="w-4 h-4 text-[#C44747] shrink-0" />
                <span>{error}</span>
              </div>
            )}

            {/* Unlock Button */}
            <button
              onClick={handleUnlock}
              disabled={isTimeLocked || unlocking || isUnlocked}
              className={`w-full flex items-center justify-center gap-2 py-2.5 rounded-lg font-semibold text-xs transition shadow-subtle ${
                isUnlocked
                  ? 'bg-[#168477] text-white cursor-default'
                  : isTimeLocked
                  ? 'bg-[#F1F5F9] text-[#94A3B8] border border-[#E2E8F0] cursor-not-allowed'
                  : 'bg-[#465CC8] hover:bg-[#3A4EB0] active:bg-[#304299] text-white'
              }`}
            >
              {isUnlocked ? (
                <>
                  <CheckCircle2 className="w-4 h-4" />
                  <span>Decrypted & Verified (Ed25519)</span>
                </>
              ) : unlocking ? (
                <span>Reconstructing Shamir Secret...</span>
              ) : (
                <>
                  <Key className="w-4 h-4" />
                  <span>Combine Shares & Decrypt Paper</span>
                </>
              )}
            </button>
          </div>
        </div>

        {/* Paper Unlocked View & Forensic Watermarked PDF */}
        <div className="lg:col-span-7">
          <div className="bg-white border border-[#E2E8F0] rounded-xl p-6 shadow-subtle space-y-4">
            <div className="flex items-center justify-between border-b border-[#F1F5F9] pb-3">
              <h3 className="text-sm font-bold text-[#192B45] flex items-center gap-2">
                <FileText className="w-4 h-4 text-[#465CC8]" />
                <span>Examination Paper Security Container</span>
              </h3>
              {isUnlocked && (
                <button
                  onClick={handleDownloadPDF}
                  className="flex items-center gap-1.5 px-3.5 py-1.5 rounded-lg bg-[#465CC8] hover:bg-[#3A4EB0] text-white text-xs font-semibold transition shadow-subtle"
                >
                  <Download className="w-3.5 h-3.5" />
                  <span>Download Forensic Watermarked PDF</span>
                </button>
              )}
            </div>

            {!isUnlocked ? (
              <div className="border border-dashed border-[#CBD5E1] rounded-xl p-12 text-center text-[#64748B] text-xs space-y-3 bg-[#F8FAFC]">
                <div className="w-12 h-12 rounded-full bg-[#F1F5F9] border border-[#E2E8F0] flex items-center justify-center mx-auto text-[#94A3B8]">
                  <Lock className="w-6 h-6 stroke-[1.8]" />
                </div>
                <div>
                  <p className="font-bold text-[#192B45] text-sm">Paper Sealed under Envelope Encryption</p>
                  <p className="text-[11px] text-[#64748B] max-w-sm mx-auto mt-1 leading-relaxed">
                    Zero plaintext exists on disk. Authenticate via Dean credentials and TOTP to reconstruct the AES-256-GCM release key.
                  </p>
                </div>
                <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-white border border-[#E2E8F0] text-[10px] font-mono text-[#64748B]">
                  <span className="w-2 h-2 rounded-full bg-[#168477]"></span>
                  <span>Payload: 2048-bit Ed25519 Signed Bundle</span>
                </div>
              </div>
            ) : (
              <div className="space-y-4 text-xs">
                {/* Security Verification Pill */}
                <div className="bg-[#E6F5F3] border border-[#A7DCD6] p-3 rounded-lg flex items-center justify-between text-[#168477]">
                  <p className="font-bold flex items-center gap-1.5 font-mono text-xs">
                    <ShieldCheck className="w-4 h-4" />
                    Ed25519 Digital Signature Verified & Intact
                  </p>
                  <span className="font-mono text-[11px] font-semibold">
                    Center: {currentUser?.college_code || '2GI'}
                  </span>
                </div>

                {/* Typeset Paper Excerpt */}
                <div className="bg-[#F8FAFC] border border-[#E2E8F0] p-5 rounded-lg space-y-3">
                  <div className="text-center border-b border-[#E2E8F0] pb-3 space-y-1">
                    <h4 className="font-bold text-sm text-[#192B45] uppercase">
                      KLS Gogte Institute of Technology, Belagavi
                    </h4>
                    <p className="text-xs text-[#64748B]">
                      5th Semester B.E. Degree Examination · Software Project Management (22CS51)
                    </p>
                    <p className="text-xs font-mono text-[#465CC8] font-bold">
                      [{unlockedPaper?.set_type || activePaper?.set_type}] · 100 Marks · 3 Hours
                    </p>
                  </div>

                  <div className="space-y-3 pt-2">
                    {unlockedPaper?.sections[0]?.questions.slice(0, 5).map((q, i) => (
                      <div key={i} className="flex items-start justify-between gap-3 text-xs border-b border-[#F1F5F9] pb-2 last:border-b-0">
                        <div className="space-y-0.5">
                          <span className="font-bold text-[#192B45] font-mono mr-1.5">{q.q_no}.</span>
                          <span className="text-[#192B45]">{q.text}</span>
                        </div>
                        <span className="font-mono text-[#64748B] font-semibold shrink-0">[{q.marks}M]</span>
                      </div>
                    ))}
                  </div>

                  <p className="text-[11px] text-[#64748B] font-mono text-center pt-2 border-t border-[#E2E8F0]">
                    + 15 more questions sealed in container across Part A & Part B
                  </p>
                </div>

                {/* Print & PDF Action Row */}
                <div className="flex items-center justify-between pt-2">
                  <span className="text-[11px] text-[#64748B] font-mono">
                    Watermark: College 2GI · Dean {currentUser?.email || 'dean.git@git.edu'}
                  </span>
                  <div className="flex items-center gap-2">
                    <button
                      onClick={handleDownloadPDF}
                      className="flex items-center gap-1.5 px-4 py-2 rounded-lg bg-[#465CC8] hover:bg-[#3A4EB0] text-white text-xs font-semibold transition shadow-subtle"
                    >
                      <Printer className="w-3.5 h-3.5" />
                      <span>Print Watermarked Paper</span>
                    </button>
                  </div>
                </div>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  )
}
