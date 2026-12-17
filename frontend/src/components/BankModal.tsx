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
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-[#0F1A2A]/40 backdrop-blur-sm">
      <div className="bg-white border border-[#E2E8F0] rounded-2xl w-full max-w-5xl max-h-[85vh] flex flex-col overflow-hidden shadow-dropdown">
        {/* Modal Header */}
        <div className="p-5 sm:p-6 border-b border-[#E2E8F0] flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-[#EEF2FF] border border-[#C7D2FE] flex items-center justify-center text-[#465CC8]">
              <Database className="w-5 h-5 stroke-[2.2]" />
            </div>
            <div>
              <h2 className="text-base font-bold text-[#192B45]">
                Sealed Question Bank Repository
              </h2>
              <p className="text-xs text-[#64748B]">
                NIST AES-256-GCM envelope encryption with distinct per-question DEKs.
              </p>
            </div>
          </div>

          <div className="flex items-center gap-3">
            {/* Toggle DB Admin vs Authorized RAM view */}
            <div className="inline-flex bg-[#F4F6FA] p-1 rounded-lg border border-[#E2E8F0] text-xs">
              <button
                onClick={() => setDecrypt(false)}
                className={`flex items-center gap-1.5 px-3 py-1.5 rounded-md font-medium transition ${
                  !decrypt
                    ? 'bg-white text-[#192B45] shadow-sm font-semibold'
                    : 'text-[#64748B] hover:text-[#192B45]'
                }`}
              >
                <Lock className="w-3.5 h-3.5 text-[#D99532]" />
                <span>DB Admin View (Ciphertext)</span>
              </button>
              <button
                onClick={() => setDecrypt(true)}
                className={`flex items-center gap-1.5 px-3 py-1.5 rounded-md font-medium transition ${
                  decrypt
                    ? 'bg-white text-[#168477] shadow-sm font-semibold'
                    : 'text-[#64748B] hover:text-[#192B45]'
                }`}
              >
                <Unlock className="w-3.5 h-3.5 text-[#168477]" />
                <span>Authorized View (Decrypted)</span>
              </button>
            </div>

            <button
              onClick={onClose}
              className="p-1.5 text-[#64748B] hover:text-[#192B45] hover:bg-[#F4F6FA] rounded-lg transition"
            >
              <X className="w-5 h-5" />
            </button>
          </div>
        </div>

        {/* Security Zero-Plaintext & Syllabus Version Banner */}
        <div className="px-6 py-2.5 bg-[#F8FAFC] border-b border-[#E2E8F0] flex flex-wrap items-center justify-between text-xs font-mono text-[#64748B] gap-2">
          <div className="flex items-center gap-2">
            <span className="w-2 h-2 rounded-full bg-[#168477]"></span>
            <span>Syllabus v{syllabusVersion} · Pending Re-validation: <strong className="text-[#192B45]">{revalPending}</strong></span>
          </div>
          <div className="flex items-center gap-2">
            <button
              onClick={handleBumpSyllabus}
              className="px-2.5 py-1 rounded bg-white border border-[#E2E8F0] hover:border-[#465CC8] text-[#192B45] text-[11px] font-sans font-medium transition"
            >
              Bump Syllabus Version
            </button>
            <button
              onClick={handleRevalidate}
              className="px-2.5 py-1 rounded bg-[#465CC8] hover:bg-[#3A4EB0] text-white text-[11px] font-sans font-medium transition"
            >
              Re-validate Bank
            </button>
          </div>
        </div>
        {revalStatus && (
          <div className="px-6 py-2 bg-[#E6F5F3] border-b border-[#A7DCD6] text-xs text-[#168477] font-medium">
            {revalStatus}
          </div>
        )}

        {/* Search & Filter Toolbar */}
        <div className="px-6 py-3 bg-white border-b border-[#E2E8F0] flex flex-wrap items-center justify-between gap-4 text-xs">
          <div className="flex items-center gap-2 flex-1 max-w-md bg-[#F4F6FA] border border-[#E2E8F0] rounded-lg px-3 py-1.5 focus-within:border-[#465CC8] focus-within:bg-white transition">
            <Search className="w-4 h-4 text-[#94A3B8]" />
            <input
              type="text"
              placeholder="Search by ID, concept or keyword..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className="w-full bg-transparent text-xs text-[#192B45] outline-none placeholder-[#94A3B8]"
            />
          </div>

          <div className="flex items-center gap-3">
            <select
              value={filterModule}
              onChange={(e) => setFilterModule(Number(e.target.value))}
              className="bg-[#F4F6FA] border border-[#E2E8F0] rounded-lg px-3 py-1.5 text-xs text-[#192B45] outline-none focus:border-[#465CC8]"
            >
              <option value={0}>All Syllabus Modules (M1–M5)</option>
              <option value={1}>Module 1: Project &amp; Risk Management</option>
              <option value={2}>Module 2: Planning, Scheduling &amp; COCOMO II</option>
              <option value={3}>Module 3: Security Engineering &amp; Survivability</option>
              <option value={4}>Module 4: Software Testing</option>
              <option value={5}>Module 5: BVA &amp; Equivalence Class Testing</option>
            </select>
            <span className="text-[#64748B] font-mono text-[11px]">
              Showing {filtered.length} of {questions.length} questions
            </span>
          </div>
        </div>

        {/* Questions List */}
        <div className="flex-1 overflow-y-auto p-6 divide-y divide-[#F1F5F9] space-y-4">
          {filtered.map((q) => (
            <div key={q.id} className="pt-4 first:pt-0 space-y-2 text-xs">
              <div className="flex items-center justify-between flex-wrap gap-2">
                <div className="flex items-center gap-2 font-mono text-[11px]">
                  <span className="font-bold text-[#465CC8] bg-[#EEF2FF] border border-[#C7D2FE] px-2 py-0.5 rounded">
                    {q.id}
                  </span>
                  <span className="bg-[#F4F6FA] text-[#192B45] px-1.5 py-0.5 rounded font-semibold border border-[#E2E8F0]">
                    M{q.module_no}
                  </span>
                  <span className="text-[#168477] font-semibold">{q.co}</span>
                  <span>·</span>
                  <span className="text-[#465CC8] font-semibold">{q.bloom}</span>
                  <span>·</span>
                  <span className="text-[#64748B]">{q.difficulty_label} ({q.calibrated_difficulty})</span>
                  {q.needs_revalidation && (
                    <span className="text-[#D99532] bg-[#FDF6EC] border border-[#F5D6A5] px-1.5 py-0.5 rounded font-semibold">
                      Needs Re-validation
                    </span>
                  )}
                </div>
                <div className="flex items-center gap-2 font-mono text-[11px] text-[#64748B]">
                  <span>{q.concept_cluster_id}</span>
                  <span className="font-semibold text-[#192B45]">[{q.marks}M]</span>
                </div>
              </div>

              {/* Text content - either encrypted ciphertext or decrypted plain text */}
              <p className={`text-xs leading-relaxed ${
                !decrypt
                  ? 'font-mono text-[#64748B] bg-[#F8FAFC] p-2.5 rounded border border-[#E2E8F0] break-all select-all'
                  : 'text-[#192B45]'
              }`}>
                {q.text}
              </p>

              {/* Ciphertext metadata */}
              {q.encrypted_payload && !decrypt && (
                <div className="text-[10px] text-[#94A3B8] font-mono flex flex-wrap items-center gap-3">
                  <span>Nonce: {q.encrypted_payload.nonce.slice(0, 12)}...</span>
                  <span>Wrapped DEK: {q.encrypted_payload.wrapped_dek.slice(0, 16)}...</span>
                  <span className="text-[#168477] font-semibold">AES-256-GCM / 128-bit Tag</span>
                </div>
              )}
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}
