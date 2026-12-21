import React, { useState, useEffect } from 'react'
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

  useEffect(() => {
    setIsUnlocked(false)
    setUnlockedPaper(null)
  }, [activePaper?.paper_id, examState?.active_released_set, examState?.is_set_a_revoked])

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
      <div className="pb-5 border-b border-zinc-200 flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="font-serif text-2xl font-normal tracking-tight text-[#0F172A] flex items-center gap-2">
            <Clock className="w-4 h-4 text-zinc-500" />
            <span>Examination Timelock Simulation</span>
          </h1>
          <p className="text-xs text-zinc-500 mt-1">
            Cryptographic timelock prevents decryption until <span className="font-mono">T-40</span> minutes before exam commencement.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-1.5 bg-[#F8FAFC] p-1 rounded border border-zinc-200">
          <span className="text-[11px] font-medium text-zinc-500 px-2">Simulation Preset:</span>
          {[
            { min: 60, label: 'T-60 (Locked)' },
            { min: 40, label: 'T-40 (Unlock Window)' },
            { min: 30, label: 'T-30 (Center Active)' },
            { min: 15, label: 'T-15 (Printing)' }
          ].map(opt => (
            <button
              key={opt.min}
              onClick={() => handleAdjustTMinus(opt.min)}
              className={`px-2.5 py-1 rounded text-xs font-mono font-medium transition ${
                tMinus === opt.min
                  ? 'bg-[#0F172A] text-white'
                  : 'text-zinc-600 hover:text-[#0F172A]'
              }`}
            >
              {opt.label}
            </button>
          ))}
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Dean Multi-Factor Verification & Shamir Assembly Column */}
        <div className="lg:col-span-5">
          <div className="bg-white border border-zinc-200 rounded-md p-5 space-y-5">
            <div className="border-b border-zinc-200 pb-3">
              <h2 className="text-sm font-semibold text-[#0F172A] flex items-center gap-2">
                <Key className="w-4 h-4 text-zinc-500" />
                <span>Dean Multi-Factor Authentication</span>
              </h2>
              <p className="text-xs text-zinc-500 mt-0.5">
                {currentUser?.college_name || 'KLS Gogte Institute of Technology'} (Center Code: <span className="font-mono">{currentUser?.college_code || '2GI'}</span>)
              </p>
            </div>

            {/* Timelock Status Line */}
            <div className="flex items-start gap-2.5 pb-4 border-b border-zinc-200">
              {isTimeLocked ? (
                <Lock className="w-4 h-4 text-amber-700 shrink-0 mt-0.5" />
              ) : (
                <Unlock className="w-4 h-4 text-emerald-700 shrink-0 mt-0.5" />
              )}
              <div className="text-xs">
                <p className={`font-semibold tracking-wide uppercase inline-flex items-center gap-1.5 ${
                  isTimeLocked ? 'text-amber-700' : 'text-emerald-700'
                }`}>
                  <span className={`w-1.5 h-1.5 rounded-full ${isTimeLocked ? 'bg-amber-600' : 'bg-emerald-600'}`} />
                  {isTimeLocked ? 'Timelock Active' : 'Decryption Window Authorized'}
                </p>
                <p className="text-[11px] text-zinc-600 mt-1 leading-relaxed">
                  {isTimeLocked
                    ? `Paper is cryptographically locked for ${tMinus - 40} more minutes until the T-40 window opens.`
                    : `T-${tMinus} min: Timelock threshold met. Dean authentication and Shamir 2-of-3 key recovery are authorized.`}
                </p>
              </div>
            </div>

            {/* Shamir 2-of-3 Secret Key Shares */}
            <div className="text-xs space-y-2 pb-4 border-b border-zinc-200">
              <span className="font-semibold text-[#0F172A] block">
                Shamir's 2-of-3 Secret Key Shares
              </span>
              <div className="divide-y divide-zinc-200 border border-zinc-200 rounded">
                {[
                  { name: 'System Time-Lock Vault', role: 'Share 1 (T-40 release)', ready: !isTimeLocked },
                  { name: 'KLS GIT Exam Controller Authority', role: 'Share 2 (Cloud Custody)', ready: true },
                  { name: 'College Exam Dean / CoE', role: 'Share 3 (Local Smart Card)', ready: true }
                ].map((item, idx) => (
                  <div key={idx} className="flex items-center justify-between px-3 py-2 bg-white text-[11px]">
                    <div>
                      <span className="font-semibold text-[#0F172A] block">{item.name}</span>
                      <span className="text-[10px] text-zinc-500">{item.role}</span>
                    </div>
                    <span className={`inline-flex items-center gap-1.5 font-mono text-[10px] font-semibold ${
                      item.ready ? 'text-emerald-700' : 'text-zinc-500'
                    }`}>
                      <span className={`w-1.5 h-1.5 rounded-full ${item.ready ? 'bg-emerald-600' : 'bg-zinc-400'}`} />
                      {item.ready ? 'AVAILABLE' : 'TIMELOCKED'}
                    </span>
                  </div>
                ))}
              </div>
            </div>

            {/* TOTP 6-Digit MFA */}
            <div>
              <label className="text-xs font-semibold text-[#0F172A] block mb-1.5">
                RFC 6238 TOTP Authenticator Code
              </label>
              <input
                type="text"
                maxLength={6}
                value={totpCode}
                onChange={(e) => setTotpCode(e.target.value)}
                disabled={isTimeLocked}
                placeholder="123456"
                className="w-full bg-white border border-zinc-300 focus:border-[#1D4ED8] rounded px-3 py-2 text-center text-lg font-mono tracking-widest text-[#0F172A] outline-none transition disabled:opacity-40"
              />
              <span className="text-[10px] text-zinc-500 font-mono block mt-1 text-center">
                Demo Dean TOTP: <strong className="text-[#0F172A]">123456</strong>
              </span>
            </div>

            {error && (
              <div className="p-3 bg-[#FEF2F2] border border-red-200 rounded text-xs text-red-700 flex items-center gap-2">
                <AlertCircle className="w-4 h-4 text-red-700 shrink-0" />
                <span>{error}</span>
              </div>
            )}

            {/* Unlock Button */}
            <button
              onClick={handleUnlock}
              disabled={isTimeLocked || unlocking || isUnlocked}
              className={`w-full flex items-center justify-center gap-2 py-2.5 rounded font-medium text-xs transition ${
                isUnlocked
                  ? 'bg-[#F8FAFC] text-emerald-700 border border-zinc-200 cursor-default'
                  : isTimeLocked
                  ? 'bg-zinc-100 text-zinc-400 border border-zinc-200 cursor-not-allowed'
                  : 'bg-[#0F172A] hover:bg-[#1E293B] text-white'
              }`}
            >
              {isUnlocked ? (
                <>
                  <span className="w-1.5 h-1.5 rounded-full bg-emerald-600" />
                  <span>Decrypted &amp; Verified (Ed25519)</span>
                </>
              ) : unlocking ? (
                <span>Reconstructing Shamir Secret...</span>
              ) : (
                <>
                  <Key className="w-4 h-4" />
                  <span>Combine Shares &amp; Decrypt Paper</span>
                </>
              )}
            </button>
          </div>
        </div>

        {/* Paper Unlocked View & Forensic Watermarked PDF */}
        <div className="lg:col-span-7">
          <div className="bg-white border border-zinc-200 rounded-md p-5 space-y-4">
            <div className="flex items-center justify-between border-b border-zinc-200 pb-3">
              <h2 className="text-sm font-semibold text-[#0F172A] flex items-center gap-2">
                <FileText className="w-4 h-4 text-zinc-500" />
                <span>Examination Paper Security Container</span>
              </h2>
              {isUnlocked && (
                <button
                  onClick={handleDownloadPDF}
                  className="flex items-center gap-1.5 px-3 py-1.5 rounded bg-[#0F172A] hover:bg-[#1E293B] text-white text-xs font-medium transition"
                >
                  <Download className="w-3.5 h-3.5" />
                  <span>Download Forensic Watermarked PDF</span>
                </button>
              )}
            </div>

            {!isUnlocked ? (
              <div className="border border-dashed border-zinc-300 rounded-md p-10 text-center text-zinc-500 text-xs space-y-3 bg-[#F8FAFC]">
                <Lock className="w-6 h-6 text-zinc-400 mx-auto stroke-[1.8]" />
                <div>
                  <p className="font-semibold text-[#0F172A] text-sm">Paper Sealed under Envelope Encryption</p>
                  <p className="text-[11px] text-zinc-500 max-w-sm mx-auto mt-1 leading-relaxed">
                    Zero plaintext exists on disk. Authenticate via Dean credentials and TOTP to reconstruct the AES-256-GCM release key.
                  </p>
                </div>
                <div className="inline-flex items-center gap-2 px-2.5 py-1 rounded bg-white border border-zinc-200 text-[10px] font-mono text-zinc-600">
                  <span className="w-1.5 h-1.5 rounded-full bg-emerald-600"></span>
                  <span>Payload: 2048-bit Ed25519 Signed Bundle</span>
                </div>
              </div>
            ) : (
              <div className="space-y-4 text-xs">
                {/* Security Verification Line */}
                <div className="pb-3 border-b border-zinc-200 flex items-center justify-between text-emerald-700">
                  <p className="font-semibold flex items-center gap-1.5 font-mono text-xs">
                    <span className="w-1.5 h-1.5 rounded-full bg-emerald-600" />
                    Ed25519 Digital Signature Verified &amp; Intact
                  </p>
                  <span className="font-mono text-[11px] font-semibold text-[#0F172A]">
                    Center: {currentUser?.college_code || '2GI'}
                  </span>
                </div>

                {/* Typeset Paper Excerpt */}
                <div className="p-2 space-y-3 font-serif">
                  <div className="text-center border-b border-zinc-200 pb-3 space-y-1">
                    <h4 className="font-serif text-lg font-normal tracking-tight text-[#0F172A] uppercase">
                      KLS Gogte Institute of Technology, Belagavi
                    </h4>
                    <p className="text-sm text-zinc-600">
                      5th Semester B.E. Degree Examination · Software Project Management (<span className="font-mono text-xs">22CS51</span>)
                    </p>
                    <p className="text-xs font-mono text-[#0F172A] font-semibold">
                      [{unlockedPaper?.set_type || activePaper?.set_type}] · 100 Marks · 3 Hours
                    </p>
                  </div>

                  <div className="space-y-3 pt-2">
                    {unlockedPaper?.sections[0]?.questions.slice(0, 5).map((q, i) => (
                      <div key={i} className="flex items-start justify-between gap-3 text-sm border-b border-zinc-200 pb-2 last:border-b-0">
                        <div className="space-y-0.5">
                          <span className="font-semibold text-[#0F172A] font-mono text-xs mr-1.5">{q.q_no}.</span>
                          <span className="text-[#0F172A]">{q.text}</span>
                        </div>
                        <span className="font-mono text-xs text-zinc-500 font-semibold shrink-0">[{q.marks}M]</span>
                      </div>
                    ))}
                  </div>

                  <p className="text-[11px] text-zinc-500 font-mono text-center pt-2 border-t border-zinc-200">
                    + 15 more questions sealed in container across Part A &amp; Part B
                  </p>
                </div>

                {/* Print & PDF Action Row */}
                <div className="flex items-center justify-between pt-3 border-t border-zinc-200">
                  <span className="text-[11px] text-zinc-500 font-mono">
                    Watermark: College 2GI · Dean {currentUser?.email || 'dean.git@git.edu'}
                  </span>
                  <div className="flex items-center gap-2">
                    <button
                      onClick={handleDownloadPDF}
                      className="flex items-center gap-1.5 px-3.5 py-1.5 rounded bg-[#0F172A] hover:bg-[#1E293B] text-white text-xs font-medium transition"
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
