import React, { useState, useEffect } from 'react'
import { X, Lock, Unlock, Database, Search, ShieldCheck } from 'lucide-react'
import { Question } from '../types'
import { api } from '../api'

interface BankModalProps {
  isOpen: boolean
  onClose: () => void
}

export const BankModal: React.FC<BankModalProps> = ({ isOpen, onClose }) => {
  const [decrypt, setDecrypt] = useState(false)
  const [questions, setQuestions] = useState<Question[]>([])
  const [loading, setLoading] = useState(false)
  const [search, setSearch] = useState('')
  const [filterModule, setFilterModule] = useState(0)
  const [syllabusVersion, setSyllabusVersion] = useState('2026.1')
  const [revalPending, setRevalPending] = useState(0)
  const [revalStatus, setRevalStatus] = useState<string | null>(null)

  const fetchBank = async (d: boolean) => {
    setLoading(true)
    try {
      const [res, syl] = await Promise.all([api.getQuestions(d), api.getSyllabus()])
      setQuestions(res.questions)
      setSyllabusVersion(syl.syllabus_version || '2026.1')
      setRevalPending(syl.needs_revalidation_count || 0)
    } catch {}
    finally {
      setLoading(false)
    }
  }

  const handleBumpSyllabus = async () => {
    const nextVer = `2026.${parseInt(syllabusVersion.split('.')[1] || '1', 10) + 1}`
    await api.updateSyllabusVersion(nextVer)
    setRevalStatus(`Syllabus updated to v${nextVer}. All questions marked for re-validation.`)
    fetchBank(decrypt)
  }

  const handleRevalidate = async () => {
    const res = await api.revalidateBank()
    setRevalStatus(`Re-validated ${res.total_checked} questions: ${res.passed_count} passed, ${res.flagged_count} flagged.`)
    fetchBank(decrypt)
  }

  useEffect(() => {
    if (isOpen) fetchBank(decrypt)
  }, [isOpen, decrypt])

  if (!isOpen) return null

  const filtered = questions.filter(q => {
    const matchesMod = filterModule === 0 || q.module_no === filterModule
    const matchesSearch = !search ||
      q.text.toLowerCase().includes(search.toLowerCase()) ||
      q.id.toLowerCase().includes(search.toLowerCase()) ||
      q.concept_cluster_id.toLowerCase().includes(search.toLowerCase())
    return matchesMod && matchesSearch
  })

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-900/40 backdrop-blur-sm">
      <div className="bg-white border border-zinc-200 rounded-md w-full max-w-5xl max-h-[85vh] flex flex-col overflow-hidden">
        {/* Modal Header */}
        <div className="p-5 border-b border-zinc-200 flex flex-wrap items-center justify-between gap-4">
          <div>
            <h2 className="font-serif text-2xl font-normal tracking-tight text-[#0F172A] flex items-center gap-2">
              <Database className="w-4 h-4 text-zinc-500" />
              <span>Sealed Question Bank Repository</span>
            </h2>
            <p className="text-xs text-zinc-500 mt-0.5">
              NIST AES-256-GCM envelope encryption with distinct per-question DEKs.
            </p>
          </div>

          <div className="flex items-center gap-3">
            {/* Toggle DB Admin vs Authorized RAM view */}
            <div className="inline-flex bg-[#F8FAFC] p-1 rounded border border-zinc-200 text-xs">
              <button
                onClick={() => setDecrypt(false)}
                className={`flex items-center gap-1.5 px-3 py-1 rounded font-medium transition ${
                  !decrypt
                    ? 'bg-[#0F172A] text-white'
                    : 'text-zinc-600 hover:text-[#0F172A]'
                }`}
              >
                <Lock className="w-3.5 h-3.5" />
                <span>DB Admin View (Ciphertext)</span>
              </button>
              <button
                onClick={() => setDecrypt(true)}
                className={`flex items-center gap-1.5 px-3 py-1 rounded font-medium transition ${
                  decrypt
                    ? 'bg-[#0F172A] text-white'
                    : 'text-zinc-600 hover:text-[#0F172A]'
                }`}
              >
                <Unlock className="w-3.5 h-3.5" />
                <span>Authorized View (Decrypted)</span>
              </button>
            </div>

            <button
              onClick={onClose}
              className="p-1.5 text-zinc-500 hover:text-[#0F172A] hover:bg-zinc-100 rounded transition"
            >
              <X className="w-5 h-5" />
            </button>
          </div>
        </div>

        {/* Security Zero-Plaintext & Syllabus Version Banner */}
        <div className="px-5 py-2.5 bg-[#F8FAFC] border-b border-zinc-200 flex flex-wrap items-center justify-between text-xs font-mono text-zinc-500 gap-2">
          <div className="flex items-center gap-2">
            <span className="w-1.5 h-1.5 rounded-full bg-emerald-600"></span>
            <span>Syllabus v{syllabusVersion} · Pending Re-validation: <strong className="text-[#0F172A]">{revalPending}</strong></span>
          </div>
          <div className="flex items-center gap-2">
            <button
              onClick={handleBumpSyllabus}
              className="px-2.5 py-1 rounded bg-white border border-zinc-300 hover:bg-zinc-50 text-[#0F172A] text-[11px] font-sans font-medium transition"
            >
              Bump Syllabus Version
            </button>
            <button
              onClick={handleRevalidate}
              className="px-2.5 py-1 rounded bg-[#0F172A] hover:bg-[#1E293B] text-white text-[11px] font-sans font-medium transition"
            >
              Re-validate Bank
            </button>
          </div>
        </div>
        {revalStatus && (
          <div className="px-5 py-2 bg-emerald-50/50 border-b border-zinc-200 text-xs text-emerald-700 font-medium">
            {revalStatus}
          </div>
        )}

        {/* Search & Filter Toolbar */}
        <div className="px-5 py-3 bg-white border-b border-zinc-200 flex flex-wrap items-center justify-between gap-4 text-xs">
          <div className="flex items-center gap-2 flex-1 max-w-md bg-white border border-zinc-300 rounded px-3 py-1.5 focus-within:border-[#1D4ED8] transition">
            <Search className="w-4 h-4 text-zinc-400" />
            <input
              type="text"
              placeholder="Search by ID, concept or keyword..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className="w-full bg-transparent text-xs text-[#0F172A] outline-none placeholder-zinc-400"
            />
          </div>

          <div className="flex items-center gap-3">
            <select
              value={filterModule}
              onChange={(e) => setFilterModule(Number(e.target.value))}
              className="bg-white border border-zinc-300 rounded px-3 py-1.5 text-xs text-[#0F172A] outline-none focus:border-[#1D4ED8]"
            >
              <option value={0}>All Syllabus Modules (M1–M5)</option>
              <option value={1}>Module 1: Project &amp; Risk Management</option>
              <option value={2}>Module 2: Planning, Scheduling &amp; COCOMO II</option>
              <option value={3}>Module 3: Security Engineering &amp; Survivability</option>
              <option value={4}>Module 4: Software Testing</option>
              <option value={5}>Module 5: BVA &amp; Equivalence Class Testing</option>
            </select>
            <span className="text-zinc-500 font-mono text-[11px]">
              Showing {filtered.length} of {questions.length} questions
            </span>
          </div>
        </div>

        {/* Questions List */}
        <div className="flex-1 overflow-y-auto p-5 divide-y divide-zinc-200 space-y-4">
          {filtered.map((q) => (
            <div key={q.id} className="pt-4 first:pt-0 space-y-2 text-xs">
              <div className="flex items-center justify-between flex-wrap gap-2">
                <div className="flex items-center gap-2 font-mono text-[11px]">
                  <span className="font-semibold text-[#0F172A] bg-zinc-50 border border-zinc-200 px-2 py-0.5 rounded">
                    {q.id}
                  </span>
                  <span className="bg-zinc-50 text-[#0F172A] px-1.5 py-0.5 rounded font-semibold border border-zinc-200">
                    M{q.module_no}
                  </span>
                  <span className="text-emerald-700 font-semibold">{q.co}</span>
                  <span>·</span>
                  <span className="text-[#0F172A] font-semibold">{q.bloom}</span>
                  <span>·</span>
                  <span className="text-zinc-500">{q.difficulty_label} ({q.calibrated_difficulty})</span>
                  {q.needs_revalidation && (
                    <span className="text-amber-700 bg-zinc-50 border border-zinc-200 px-1.5 py-0.5 rounded font-semibold">
                      Needs Re-validation
                    </span>
                  )}
                </div>
                <div className="flex items-center gap-2 font-mono text-[11px] text-zinc-500">
                  <span>{q.concept_cluster_id}</span>
                  <span className="font-semibold text-[#0F172A]">[{q.marks}M]</span>
                </div>
              </div>

              {/* Text content - either encrypted ciphertext or decrypted plain text */}
              <p className={`text-xs leading-relaxed ${
                !decrypt
                  ? 'font-mono text-zinc-500 bg-zinc-50 p-2.5 rounded border border-zinc-200 break-all select-all'
                  : 'text-[#0F172A]'
              }`}>
                {q.text}
              </p>

              {/* Ciphertext metadata */}
              {q.encrypted_payload && !decrypt && (
                <div className="text-[10px] text-zinc-400 font-mono flex flex-wrap items-center gap-3">
                  <span>Nonce: {q.encrypted_payload.nonce.slice(0, 12)}...</span>
                  <span>Wrapped DEK: {q.encrypted_payload.wrapped_dek.slice(0, 16)}...</span>
                  <span className="text-emerald-700 font-semibold">AES-256-GCM / 128-bit Tag</span>
                </div>
              )}
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}
