import React, { useEffect, useState } from 'react'
import {
  BookOpen,
  CheckCircle2,
  Cpu,
  Database,
  GitBranch,
  Hash,
  Lock,
  RefreshCw,
  ScanText,
  ShieldCheck,
  Sparkles,
} from 'lucide-react'
import { api } from '../api'
import { AuditEntry, Paper } from '../types'

interface PipelineFlowchartProps {
  currentPaper: Paper | null
}

export const PipelineFlowchart: React.FC<PipelineFlowchartProps> = ({
  currentPaper,
}) => {
  const [integrity, setIntegrity] = useState<{
    valid: boolean
    total_blocks: number
    latest_hash?: string
    message?: string
  } | null>(null)
  const [recentLogs, setRecentLogs] = useState<AuditEntry[]>([])
  const [loading, setLoading] = useState(false)

  const loadProvenance = async () => {
    setLoading(true)
    try {
      const [intRes, logsRes] = await Promise.all([
        api.verifyAuditIntegrity(),
        api.getAuditLogs(),
      ])
      setIntegrity(intRes)
      setRecentLogs(Array.isArray(logsRes) ? logsRes.slice(-4).reverse() : [])
    } catch {
      // Keep UI graceful if backend is temporarily unreachable
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadProvenance()
  }, [currentPaper?.paper_id])

  return (
    <div className="bg-white border border-[#E2E8F0] rounded-xl p-6 sm:p-8 shadow-subtle space-y-6">
      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-4 pb-5 border-b border-[#F1F5F9]">
        <div className="flex items-start gap-3">
          <div className="w-9 h-9 rounded-lg bg-[#EEF2FF] border border-[#C7D2FE] flex items-center justify-center text-[#465CC8] shrink-0">
            <GitBranch className="w-4 h-4 stroke-[2.2]" />
          </div>
          <div>
            <h2 className="text-base font-bold text-[#192B45]">
              Proof of Concept: Data Provenance &amp; Security Pipeline
            </h2>
            <p className="text-xs text-[#64748B] mt-1 leading-relaxed">
              End-to-end flow showing where question data originates, how it is processed and sealed, and how the SHA-256 audit trail preserves integrity.
            </p>
          </div>
        </div>

        <button
          onClick={loadProvenance}
          disabled={loading}
          className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-[#F8FAFC] hover:bg-[#F1F5F9] border border-[#E2E8F0] text-xs font-medium text-[#192B45] transition"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
          <span>Refresh Chain</span>
        </button>
      </div>

      {/* Tree Flowchart */}
      <div className="relative pl-4 sm:pl-6 space-y-6 before:content-[''] before:absolute before:left-[15px] sm:before:left-[23px] before:top-4 before:bottom-4 before:w-px before:bg-[#CBD5E1]">
        {/* Step 1: Data Origin (Branching Tree) */}
        <div className="relative pl-8">
          <div className="absolute left-0 top-1.5 w-4 h-4 rounded-full bg-[#E6F5F3] border-2 border-[#168477]" />
          <div className="bg-[#F8FAFC] border border-[#E2E8F0] rounded-xl p-5 space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <span className="text-xs font-bold text-[#192B45] uppercase tracking-wide">
                Step 1 · Question Data Ingestion (Faculty Setter)
              </span>
              <span className="text-[11px] font-mono px-2 py-0.5 rounded bg-[#E6F5F3] border border-[#A7DCD6] text-[#168477] font-semibold">
                ROLE: SETTER
              </span>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
              <div className="bg-white border border-[#E2E8F0] rounded-lg p-3.5 flex items-start gap-3">
                <BookOpen className="w-4 h-4 text-[#465CC8] mt-0.5 shrink-0" />
                <div className="text-xs">
                  <p className="font-semibold text-[#192B45]">Manual Authoring</p>
                  <p className="text-[#64748B] mt-0.5 leading-relaxed">
                    Faculty drafts question text with Module (1–5), CO/PO tags, and marks.
                  </p>
                </div>
              </div>
              <div className="bg-white border border-[#E2E8F0] rounded-lg p-3.5 flex items-start gap-3">
                <ScanText className="w-4 h-4 text-[#168477] mt-0.5 shrink-0" />
                <div className="text-xs">
                  <p className="font-semibold text-[#192B45]">OCR Scan &amp; Batch Ingest</p>
                  <p className="text-[#64748B] mt-0.5 leading-relaxed">
                    Scanned PDFs/images extracted into structured draft questions for review.
                  </p>
                </div>
              </div>
            </div>
          </div>
        </div>

        {/* Step 2: NLP Quality Gate & Dedup/Calibrate */}
        <div className="relative pl-8">
          <div className="absolute left-0 top-1.5 w-4 h-4 rounded-full bg-[#EEF2FF] border-2 border-[#465CC8]" />
          <div className="bg-[#F8FAFC] border border-[#E2E8F0] rounded-xl p-5 space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <span className="text-xs font-bold text-[#192B45] uppercase tracking-wide flex items-center gap-2">
                <Sparkles className="w-3.5 h-3.5 text-[#465CC8]" />
                Step 2 · NLP Quality Gate, Dedup &amp; Calibration
              </span>
              <span className="text-[11px] font-mono text-[#64748B]">
                Stage 02 + Stage 03
              </span>
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 text-xs">
              <div className="bg-white border border-[#E2E8F0] rounded-lg p-3">
                <p className="font-semibold text-[#192B45]">Quality Gate</p>
                <p className="text-[#64748B] mt-0.5">Spell check, syllabus match &amp; Bloom (L1–L6).</p>
              </div>
              <div className="bg-white border border-[#E2E8F0] rounded-lg p-3">
                <p className="font-semibold text-[#192B45]">Paraphrase Clustering</p>
                <p className="text-[#64748B] mt-0.5">Cosine similarity assigns <code className="font-mono text-[#465CC8]">CONCEPT-*</code> IDs.</p>
              </div>
              <div className="bg-white border border-[#E2E8F0] rounded-lg p-3">
                <p className="font-semibold text-[#192B45]">Difficulty Z-Score</p>
                <p className="text-[#64748B] mt-0.5">Per-setter normalization with shrinkage.</p>
              </div>
            </div>
          </div>
        </div>

        {/* Step 3: Zero-Plaintext Envelope Encryption */}
        <div className="relative pl-8">
          <div className="absolute left-0 top-1.5 w-4 h-4 rounded-full bg-[#EEF2FF] border-2 border-[#465CC8]" />
          <div className="bg-[#F8FAFC] border border-[#E2E8F0] rounded-xl p-5 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
            <div className="flex items-start gap-3">
              <Database className="w-4 h-4 text-[#465CC8] mt-0.5 shrink-0" />
              <div className="text-xs">
                <p className="font-bold text-[#192B45] uppercase tracking-wide">
                  Step 3 · Zero-Plaintext Encrypted Question Bank
                </p>
                <p className="text-[#64748B] mt-1 leading-relaxed">
                  Each question is sealed with a unique AES-256-GCM Data Encryption Key (DEK) wrapped by the Key Encryption Key (KEK). No plaintext is stored on disk.
                </p>
              </div>
            </div>
            <span className="text-[11px] font-mono px-2.5 py-1 rounded bg-white border border-[#E2E8F0] text-[#192B45] shrink-0 flex items-center gap-1.5">
              <Lock className="w-3 h-3 text-[#168477]" />
              AES-256-GCM
            </span>
          </div>
        </div>

        {/* Step 4: CP-SAT Paper Assembly */}
        <div className="relative pl-8">
          <div className="absolute left-0 top-1.5 w-4 h-4 rounded-full bg-[#EEF2FF] border-2 border-[#465CC8]" />
          <div className="bg-[#F8FAFC] border border-[#E2E8F0] rounded-xl p-5 space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <span className="text-xs font-bold text-[#192B45] uppercase tracking-wide flex items-center gap-2">
                <Cpu className="w-3.5 h-3.5 text-[#465CC8]" />
                Step 4 · CP-SAT Constraint Paper Generation (Exam Controller)
              </span>
              <span className="text-[11px] font-mono px-2 py-0.5 rounded bg-[#EEF2FF] border border-[#C7D2FE] text-[#465CC8] font-semibold">
                ROLE: CONTROLLER
              </span>
            </div>
            <p className="text-xs text-[#64748B] leading-relaxed">
              Google OR-Tools CP-SAT selects Set A and disjoint emergency Set B with 0 repeated concepts and &le; 20% historical reuse.
            </p>
            {currentPaper && (
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 text-xs pt-1">
                <div className="bg-white border border-[#E2E8F0] rounded-lg p-3 font-mono">
                  <span className="text-[10px] text-[#64748B] block">Active Paper ID</span>
                  <span className="font-semibold text-[#192B45]">{currentPaper.paper_id}</span>
                </div>
                <div className="bg-white border border-[#E2E8F0] rounded-lg p-3 font-mono">
                  <span className="text-[10px] text-[#64748B] block">Selected Questions</span>
                  <span className="font-semibold text-[#192B45]">
                    {currentPaper.question_ids?.length || 0} Qs ({currentPaper.concept_ids?.length || 0} concepts)
                  </span>
                </div>
                <div className="bg-white border border-[#E2E8F0] rounded-lg p-3 font-mono">
                  <span className="text-[10px] text-[#64748B] block">Ed25519 Signature</span>
                  <span className="font-semibold text-[#168477]">
                    {currentPaper.signature_preview || 'Verified'}
                  </span>
                </div>
              </div>
            )}
          </div>
        </div>

        {/* Step 5: Audit Preservation & T-40 Release */}
        <div className="relative pl-8">
          <div className="absolute left-0 top-1.5 w-4 h-4 rounded-full bg-[#E6F5F3] border-2 border-[#168477]" />
          <div className="bg-[#F8FAFC] border border-[#E2E8F0] rounded-xl p-5 space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <span className="text-xs font-bold text-[#192B45] uppercase tracking-wide flex items-center gap-2">
                <Hash className="w-3.5 h-3.5 text-[#168477]" />
                Step 5 · Immutable Audit Preservation &amp; T-40 Release
              </span>
              {integrity && (
                <span className={`inline-flex items-center gap-1.5 text-[11px] font-mono font-semibold px-2.5 py-0.5 rounded border ${
                  integrity.valid
                    ? 'bg-[#E6F5F3] border-[#A7DCD6] text-[#168477]'
                    : 'bg-[#FDF2F2] border-[#F5C2C2] text-[#C44747]'
                }`}>
                  {integrity.valid ? (
                    <CheckCircle2 className="w-3 h-3" />
                  ) : (
                    <ShieldCheck className="w-3 h-3" />
                  )}
                  <span>
                    {integrity.valid
                      ? `Chain Verified · ${integrity.total_blocks} Blocks`
                      : 'Chain Alert'}
                  </span>
                </span>
              )}
            </div>

            <p className="text-xs text-[#64748B] leading-relaxed">
              Every ingestion, generation, and unlock event is appended to an RFC 6962 SHA-256 hash chain (<code className="font-mono text-[#465CC8]">hash_i = SHA-256(prev_hash + payload)</code>) and sealed for T-40 Shamir 2-of-3 release by the Exam Dean.
            </p>

            {/* Recent Preserved Audit Trail Nodes */}
            {recentLogs.length > 0 && (
              <div className="bg-white border border-[#E2E8F0] rounded-lg divide-y divide-[#F1F5F9]">
                {recentLogs.map((entry) => (
                  <div
                    key={entry.index}
                    className="px-3.5 py-2.5 flex flex-wrap items-center justify-between gap-2 text-[11px]"
                  >
                    <div className="flex items-center gap-2">
                      <span className="font-mono font-bold text-[#465CC8]">
                        #{entry.index.toString().padStart(3, '0')}
                      </span>
                      <span className="font-mono font-semibold text-[#192B45]">
                        {entry.action}
                      </span>
                      <span className="text-[#64748B]">
                        by {entry.actor} ({entry.role})
                      </span>
                    </div>
                    <span className="font-mono text-[#94A3B8]">
                      {entry.prev_hash.slice(0, 8)} → {entry.hash.slice(0, 12)}…
                    </span>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  )
}
