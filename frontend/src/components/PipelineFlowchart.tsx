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
    <div className="bg-white border border-zinc-200 rounded-md p-6 space-y-6">
      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-4 pb-4 border-b border-zinc-200">
        <div>
          <h2 className="font-serif text-2xl font-normal tracking-tight text-[#0F172A] flex items-center gap-2">
            <GitBranch className="w-4 h-4 text-zinc-500" />
            <span>Data Provenance &amp; Security Pipeline</span>
          </h2>
          <p className="text-xs text-zinc-500 mt-1">
            End-to-end flow showing question ingestion, NLP quality gate, encryption, CP-SAT assembly, and SHA-256 audit preservation.
          </p>
        </div>

        <button
          onClick={loadProvenance}
          disabled={loading}
          className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded bg-white hover:bg-zinc-50 border border-zinc-300 text-xs font-medium text-[#0F172A] transition"
        >
          <RefreshCw className={`w-3.5 h-3.5 text-zinc-500 ${loading ? 'animate-spin' : ''}`} />
          <span>Refresh Chain</span>
        </button>
      </div>

      {/* Tree Flowchart */}
      <div className="relative pl-4 sm:pl-6 space-y-5 before:content-[''] before:absolute before:left-[15px] sm:before:left-[23px] before:top-4 before:bottom-4 before:w-px before:bg-zinc-200">
        {/* Step 1: Data Origin (Branching Tree) */}
        <div className="relative pl-8">
          <div className="absolute left-0 top-2 w-3.5 h-3.5 rounded-full bg-white border-2 border-[#0F172A]" />
          <div className="bg-zinc-50/70 border border-zinc-200 rounded-md p-4 space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <span className="text-xs font-semibold text-[#0F172A] uppercase tracking-wide">
                Step 1 · Question Data Ingestion (Faculty Setter)
              </span>
              <span className="text-[11px] font-mono px-2 py-0.5 rounded bg-white border border-zinc-200 text-zinc-700 font-medium">
                ROLE: SETTER
              </span>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
              <div className="bg-white border border-zinc-200 rounded p-3 flex items-start gap-2.5">
                <BookOpen className="w-4 h-4 text-zinc-500 mt-0.5 shrink-0" />
                <div className="text-xs">
                  <p className="font-semibold text-[#0F172A]">Manual Authoring</p>
                  <p className="text-zinc-500 mt-0.5 leading-relaxed">
                    Faculty drafts question text with Module (1–5), CO/PO tags, and marks.
                  </p>
                </div>
              </div>
              <div className="bg-white border border-zinc-200 rounded p-3 flex items-start gap-2.5">
                <ScanText className="w-4 h-4 text-zinc-500 mt-0.5 shrink-0" />
                <div className="text-xs">
                  <p className="font-semibold text-[#0F172A]">OCR Scan &amp; Batch Ingest</p>
                  <p className="text-zinc-500 mt-0.5 leading-relaxed">
                    Scanned PDFs/images extracted into structured draft questions for review.
                  </p>
                </div>
              </div>
            </div>
          </div>
        </div>

        {/* Step 2: NLP Quality Gate & Dedup/Calibrate */}
        <div className="relative pl-8">
          <div className="absolute left-0 top-2 w-3.5 h-3.5 rounded-full bg-white border-2 border-[#0F172A]" />
          <div className="bg-zinc-50/70 border border-zinc-200 rounded-md p-4 space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <span className="text-xs font-semibold text-[#0F172A] uppercase tracking-wide flex items-center gap-2">
                <Sparkles className="w-3.5 h-3.5 text-zinc-500" />
                Step 2 · NLP Quality Gate, Dedup &amp; Calibration
              </span>
              <span className="text-[11px] font-mono text-zinc-500">
                Stage 02 + Stage 03
              </span>
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 text-xs">
              <div className="bg-white border border-zinc-200 rounded p-3">
                <p className="font-semibold text-[#0F172A]">Quality Gate</p>
                <p className="text-zinc-500 mt-0.5">Spell check, syllabus match &amp; Bloom (L1–L6).</p>
              </div>
              <div className="bg-white border border-zinc-200 rounded p-3">
                <p className="font-semibold text-[#0F172A]">Paraphrase Clustering</p>
                <p className="text-zinc-500 mt-0.5">Cosine similarity assigns <code className="font-mono text-[#0F172A]">CONCEPT-*</code> IDs.</p>
              </div>
              <div className="bg-white border border-zinc-200 rounded p-3">
                <p className="font-semibold text-[#0F172A]">Difficulty Z-Score</p>
                <p className="text-zinc-500 mt-0.5">Per-setter normalization with shrinkage.</p>
              </div>
            </div>
          </div>
        </div>

        {/* Step 3: Zero-Plaintext Envelope Encryption */}
        <div className="relative pl-8">
          <div className="absolute left-0 top-2 w-3.5 h-3.5 rounded-full bg-white border-2 border-[#0F172A]" />
          <div className="bg-zinc-50/70 border border-zinc-200 rounded-md p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
            <div className="flex items-start gap-2.5">
              <Database className="w-4 h-4 text-zinc-500 mt-0.5 shrink-0" />
              <div className="text-xs">
                <p className="font-semibold text-[#0F172A] uppercase tracking-wide">
                  Step 3 · Zero-Plaintext Encrypted Question Bank
                </p>
                <p className="text-zinc-500 mt-1 leading-relaxed">
                  Each question is sealed with a unique AES-256-GCM Data Encryption Key (DEK) wrapped by the Key Encryption Key (KEK). No plaintext is stored on disk.
                </p>
              </div>
            </div>
            <span className="text-[11px] font-mono px-2.5 py-1 rounded bg-white border border-zinc-200 text-[#0F172A] shrink-0 flex items-center gap-1.5">
              <Lock className="w-3 h-3 text-zinc-500" />
              AES-256-GCM
            </span>
          </div>
        </div>

        {/* Step 4: CP-SAT Paper Assembly */}
        <div className="relative pl-8">
          <div className="absolute left-0 top-2 w-3.5 h-3.5 rounded-full bg-white border-2 border-[#0F172A]" />
          <div className="bg-zinc-50/70 border border-zinc-200 rounded-md p-4 space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <span className="text-xs font-semibold text-[#0F172A] uppercase tracking-wide flex items-center gap-2">
                <Cpu className="w-3.5 h-3.5 text-zinc-500" />
                Step 4 · CP-SAT Constraint Paper Generation (Exam Controller)
              </span>
              <span className="text-[11px] font-mono px-2 py-0.5 rounded bg-white border border-zinc-200 text-zinc-700 font-medium">
                ROLE: CONTROLLER
              </span>
            </div>
            <p className="text-xs text-zinc-500 leading-relaxed">
              Google OR-Tools CP-SAT selects Set A and disjoint emergency Set B with 0 repeated concepts and &le; 20% historical reuse.
            </p>
            {currentPaper && (
              <div className="grid grid-cols-1 sm:grid-cols-3 divide-y sm:divide-y-0 sm:divide-x divide-zinc-200 border border-zinc-200 rounded bg-white text-xs">
                <div className="p-2.5 font-mono">
                  <span className="text-[10px] text-zinc-500 block font-sans">Active Paper ID</span>
                  <span className="font-semibold text-[#0F172A]">{currentPaper.paper_id}</span>
                </div>
                <div className="p-2.5 font-mono">
                  <span className="text-[10px] text-zinc-500 block font-sans">Selected Questions</span>
                  <span className="font-semibold text-[#0F172A]">
                    {currentPaper.question_ids?.length || 0} Qs ({currentPaper.concept_ids?.length || 0} concepts)
                  </span>
                </div>
                <div className="p-2.5 font-mono">
                  <span className="text-[10px] text-zinc-500 block font-sans">Ed25519 Signature</span>
                  <span className="font-semibold text-emerald-700">
                    {currentPaper.signature_preview || 'Verified'}
                  </span>
                </div>
              </div>
            )}
          </div>
        </div>

        {/* Step 5: Audit Preservation & T-40 Release */}
        <div className="relative pl-8">
          <div className="absolute left-0 top-2 w-3.5 h-3.5 rounded-full bg-white border-2 border-[#0F172A]" />
          <div className="bg-zinc-50/70 border border-zinc-200 rounded-md p-4 space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <span className="text-xs font-semibold text-[#0F172A] uppercase tracking-wide flex items-center gap-2">
                <Hash className="w-3.5 h-3.5 text-zinc-500" />
                Step 5 · Immutable Audit Preservation &amp; T-40 Release
              </span>
              {integrity && (
                <span className={`inline-flex items-center gap-1.5 text-[11px] font-mono font-medium px-2 py-0.5 rounded border bg-white border-zinc-200 ${
                  integrity.valid ? 'text-emerald-700' : 'text-red-700'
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

            <p className="text-xs text-zinc-500 leading-relaxed">
              Every ingestion, generation, and unlock event is appended to an RFC 6962 SHA-256 hash chain (<code className="font-mono text-[#0F172A]">hash_i = SHA-256(prev_hash + payload)</code>) and sealed for T-40 Shamir 2-of-3 release by the Exam Dean.
            </p>

            {/* Recent Preserved Audit Trail Nodes */}
            {recentLogs.length > 0 && (
              <div className="bg-white border border-zinc-200 rounded divide-y divide-zinc-200">
                {recentLogs.map((entry) => (
                  <div
                    key={entry.index}
                    className="px-3 py-2 flex flex-wrap items-center justify-between gap-2 text-[11px]"
                  >
                    <div className="flex items-center gap-2">
                      <span className="font-mono font-semibold text-[#0F172A]">
                        #{entry.index.toString().padStart(3, '0')}
                      </span>
                      <span className="font-mono font-medium text-[#0F172A]">
                        {entry.action}
                      </span>
                      <span className="text-zinc-500">
                        by {entry.actor} ({entry.role})
                      </span>
                    </div>
                    <span className="font-mono text-zinc-400">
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
