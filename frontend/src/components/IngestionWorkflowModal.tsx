import React, { useEffect, useState } from 'react'
import {
  CheckCircle2,
  Database,
  FileText,
  Fingerprint,
  Hash,
  Loader2,
  Lock,
  ScanText,
  Sparkles,
  Tag,
  X,
  Play,
  Pause,
  RotateCcw,
} from 'lucide-react'
import { OcrConfirmResponse } from '../types'

export interface WorkflowQuestionSnapshot {
  temp_id: string
  raw_text: string
  module_no: number | null
  marks: number | null
  co: string | null
  bloom: string | null
  setter_id: string | null
  po_tags: string[]
  source_page: number
}

interface IngestionWorkflowModalProps {
  isOpen: boolean
  onClose: () => void
  fileName: string
  questions: WorkflowQuestionSnapshot[]
  confirming: boolean
  confirmError: string | null
  confirmSummary: OcrConfirmResponse | null
}

const STAGES = [
  {
    id: 'pdf',
    title: 'Scanned PDF Received',
    subtitle: 'Soft copy of hard-copy faculty submission',
    icon: FileText,
  },
  {
    id: 'ocr',
    title: 'OCR Extraction',
    subtitle: 'Text, marks & module parsed from scan',
    icon: ScanText,
  },
  {
    id: 'tag',
    title: 'Bloom, CO & PO Tagging',
    subtitle: 'Cognitive level & outcome tags mapped',
    icon: Tag,
  },
  {
    id: 'clean',
    title: 'Cleaned & Normalized',
    subtitle: 'Whitespace, formatting & quality gate',
    icon: Sparkles,
  },
  {
    id: 'dedup',
    title: 'Similarity & Dedup Check',
    subtitle: 'Concept cluster assigned to prevent repeats',
    icon: Fingerprint,
  },
  {
    id: 'encrypt',
    title: 'AES-256-GCM Encrypted',
    subtitle: 'Sealed with unique DEK wrapped by KEK',
    icon: Lock,
  },
  {
    id: 'push',
    title: 'Pushed to DB & Audited',
    subtitle: 'Stored encrypted & hash-chained to audit log',
    icon: Database,
  },
] as const

export const IngestionWorkflowModal: React.FC<IngestionWorkflowModalProps> = ({
  isOpen,
  onClose,
  fileName,
  questions,
  confirming,
  confirmError,
  confirmSummary,
}) => {
  const [activeStage, setActiveStage] = useState(0)
  const [playing, setPlaying] = useState(true)
  const [selectedIdx, setSelectedIdx] = useState(0)

  // Reset animation whenever modal opens
  useEffect(() => {
    if (isOpen) {
      setActiveStage(0)
      setPlaying(true)
      setSelectedIdx(0)
    }
  }, [isOpen])

  // Auto-advance through stages smoothly
  useEffect(() => {
    if (!isOpen || !playing) return
    if (activeStage >= STAGES.length - 1) return

    // Wait briefly at stage 5 (Encrypt) if backend call is still in progress
    if (activeStage === 5 && confirming) return

    const timer = setTimeout(() => {
      setActiveStage((s) => Math.min(STAGES.length - 1, s + 1))
    }, 680)
    return () => clearTimeout(timer)
  }, [isOpen, playing, activeStage, confirming])

  if (!isOpen) return null

  const currentQ = questions[selectedIdx] || questions[0]
  const currentRes = confirmSummary?.results?.[selectedIdx] || null
  const isDone = activeStage === STAGES.length - 1 && !confirming

  return (
    <div
      className="fixed inset-0 z-50 bg-[#0F172A]/60 backdrop-blur-sm flex items-center justify-center p-4"
      onClick={onClose}
    >
      <div
        className="bg-white border border-zinc-200 rounded-xl shadow-2xl max-w-5xl w-full max-h-[90vh] flex flex-col overflow-hidden pk-fade-up"
        onClick={(e) => e.stopPropagation()}
      >
        {/* Header */}
        <div className="px-6 py-4 border-b border-zinc-200 bg-[#F8FAFC] flex flex-wrap items-center justify-between gap-3">
          <div>
            <div className="flex items-center gap-2">
              <h2 className="font-serif text-xl font-normal text-[#0F172A]">
                Question Ingestion &amp; Encryption Workflow
              </h2>
              {confirming ? (
                <span className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full bg-sky-50 border border-sky-200 text-sky-800 text-[11px] font-medium">
                  <Loader2 className="w-3 h-3 animate-spin" />
                  Processing...
                </span>
              ) : confirmError ? (
                <span className="px-2.5 py-0.5 rounded-full bg-red-50 border border-red-200 text-red-800 text-[11px] font-medium">
                  Error
                </span>
              ) : isDone ? (
                <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full bg-emerald-50 border border-emerald-200 text-emerald-800 text-[11px] font-semibold">
                  <CheckCircle2 className="w-3 h-3" />
                  {confirmSummary?.saved_count ?? 0} Sealed &amp; Pushed
                </span>
              ) : null}
            </div>
            <p className="text-xs text-zinc-500 mt-0.5 font-mono">
              Source: {fileName || 'Scanned Faculty PDF'} · {questions.length} question(s)
            </p>
          </div>

          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={() => {
                setActiveStage(0)
                setPlaying(true)
              }}
              className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded border border-zinc-200 bg-white hover:bg-zinc-50 text-xs font-medium text-[#0F172A]"
              title="Replay animation"
            >
              <RotateCcw className="w-3.5 h-3.5" />
              Replay
            </button>
            <button
              type="button"
              onClick={() => setPlaying((p) => !p)}
              className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded border border-zinc-200 bg-white hover:bg-zinc-50 text-xs font-medium text-[#0F172A]"
            >
              {playing ? <Pause className="w-3.5 h-3.5" /> : <Play className="w-3.5 h-3.5" />}
              {playing ? 'Pause' : 'Play'}
            </button>
            <button
              type="button"
              onClick={onClose}
              className="p-1.5 rounded hover:bg-zinc-200/70 text-zinc-500 hover:text-[#0F172A]"
            >
              <X className="w-4 h-4" />
            </button>
          </div>
        </div>

        {/* Body */}
        <div className="p-6 overflow-y-auto space-y-6">
          {/* Animated Horizontal Stage Stepper */}
          <div className="relative">
            <div className="hidden md:block absolute top-5 left-6 right-6 h-0.5 bg-zinc-200" />
            <div
              className="hidden md:block absolute top-5 left-6 h-0.5 bg-emerald-600 transition-all duration-500"
              style={{
                width: `calc(${(activeStage / (STAGES.length - 1)) * 100}% - 48px)`,
              }}
            />

            <div className="grid grid-cols-2 sm:grid-cols-4 md:grid-cols-7 gap-3 relative z-10">
              {STAGES.map((stage, idx) => {
                const Icon = stage.icon
                const completed = idx < activeStage || (idx === activeStage && isDone)
                const current = idx === activeStage && !isDone
                return (
                  <button
                    key={stage.id}
                    type="button"
                    onClick={() => {
                      setPlaying(false)
                      setActiveStage(idx)
                    }}
                    className="flex flex-col items-center text-center group focus:outline-none"
                  >
                    <div
                      className={`w-10 h-10 rounded-full border-2 flex items-center justify-center transition-all duration-300 ${
                        completed
                          ? 'bg-emerald-600 border-emerald-600 text-white shadow-sm'
                          : current
                          ? 'bg-[#0F172A] border-[#0F172A] text-white scale-110 shadow-md'
                          : 'bg-white border-zinc-300 text-zinc-400 group-hover:border-zinc-400'
                      }`}
                    >
                      {completed ? (
                        <CheckCircle2 className="w-4 h-4" />
                      ) : current && confirming && idx >= 4 ? (
                        <Loader2 className="w-4 h-4 animate-spin" />
                      ) : (
                        <Icon className="w-4 h-4" />
                      )}
                    </div>
                    <span
                      className={`mt-2 text-[10.5px] font-semibold leading-tight ${
                        completed || current ? 'text-[#0F172A]' : 'text-zinc-400'
                      }`}
                    >
                      {idx + 1}. {stage.title}
                    </span>
                  </button>
                )
              })}
            </div>
          </div>

          {/* Question Selector Strip */}
          {questions.length > 1 && (
            <div className="flex items-center gap-2 overflow-x-auto pb-1">
              <span className="text-[11px] font-medium text-zinc-500 shrink-0">Inspect Question:</span>
              {questions.map((q, idx) => {
                const res = confirmSummary?.results?.[idx]
                const isSelected = idx === selectedIdx
                return (
                  <button
                    key={q.temp_id}
                    type="button"
                    onClick={() => setSelectedIdx(idx)}
                    className={`px-2.5 py-1 rounded-full text-[11px] font-mono border shrink-0 transition ${
                      isSelected
                        ? 'bg-[#0F172A] border-[#0F172A] text-white font-semibold'
                        : 'bg-white border-zinc-200 text-zinc-600 hover:border-zinc-400'
                    }`}
                  >
                    Q{idx + 1}
                    {res?.question_id ? ` · ${res.question_id}` : ''}
                  </button>
                )
              })}
            </div>
          )}

          {confirmError && (
            <div className="p-3 rounded-md bg-red-50 border border-red-200 text-xs text-red-700 font-medium">
              Push failed: {confirmError}
            </div>
          )}

          {/* Live Question Transformation Card */}
          {currentQ && (
            <div className="border border-zinc-200 rounded-lg bg-zinc-50/50 p-5 space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-2 pb-3 border-b border-zinc-200">
                <div className="flex items-center gap-2">
                  <span className="px-2 py-0.5 rounded bg-[#0F172A] text-white font-mono text-[11px] font-semibold">
                    {STAGES[activeStage].title}
                  </span>
                  <span className="text-xs text-zinc-500">{STAGES[activeStage].subtitle}</span>
                </div>
                {currentRes?.question_id && (
                  <span className="font-mono text-xs font-semibold text-emerald-700">
                    DB ID: {currentRes.question_id}
                  </span>
                )}
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {/* LEFT: Incoming Raw / Cleaned Question */}
                <div className="bg-white border border-zinc-200 rounded-md p-4 space-y-2.5 pk-fade-up">
                  <div className="text-[10.5px] font-semibold uppercase tracking-wider text-zinc-500">
                    {activeStage >= 3 ? 'Cleaned & Normalized Question' : 'Raw OCR Extracted Question'}
                  </div>
                  <p className="text-xs text-[#0F172A] leading-relaxed font-serif">
                    {activeStage >= 3 && currentRes?.cleaned_text
                      ? currentRes.cleaned_text
                      : currentQ.raw_text}
                  </p>
                  <div className="flex flex-wrap gap-1.5 pt-1 text-[10px] font-mono">
                    <span className="px-1.5 py-0.5 rounded bg-zinc-100 text-zinc-700">
                      Page {currentQ.source_page}
                    </span>
                    <span className="px-1.5 py-0.5 rounded bg-zinc-100 text-zinc-700">
                      Module {currentQ.module_no ?? '-'}
                    </span>
                    <span className="px-1.5 py-0.5 rounded bg-zinc-100 text-zinc-700">
                      {currentQ.marks ?? '-'} Marks
                    </span>
                    <span className="px-1.5 py-0.5 rounded bg-zinc-100 text-zinc-700">
                      Author: {currentQ.setter_id || '-'}
                    </span>
                  </div>
                </div>

                {/* RIGHT: Stage-specific Transformation Output */}
                <div className="bg-white border border-zinc-200 rounded-md p-4 space-y-2.5 pk-fade-up">
                  <div className="text-[10.5px] font-semibold uppercase tracking-wider text-zinc-500">
                    {activeStage < 2 && 'Processing Status'}
                    {activeStage === 2 && 'Added Metadata Tags'}
                    {activeStage === 3 && 'Cleaning & Calibration'}
                    {activeStage === 4 && 'Similarity & Cluster Result'}
                    {activeStage === 5 && 'Encrypted Payload (DB Admin View)'}
                    {activeStage === 6 && 'Stored Record & Audit Trail'}
                  </div>

                  {activeStage < 2 && (
                    <div className="text-xs text-zinc-600 space-y-1.5">
                      <p>
                        Ingested from scanned faculty paper <strong className="font-mono">{fileName || 'upload.pdf'}</strong>.
                      </p>
                      <p className="text-emerald-700 font-mono text-[11px]">
                        ✓ Question text &amp; marks extracted via local OCR.
                      </p>
                    </div>
                  )}

                  {activeStage === 2 && (
                    <div className="flex flex-wrap gap-2">
                      <span className="px-2.5 py-1 rounded bg-sky-50 border border-sky-200 text-sky-900 font-mono text-xs font-semibold">
                        Bloom: {currentQ.bloom || '-'}
                      </span>
                      <span className="px-2.5 py-1 rounded bg-emerald-50 border border-emerald-200 text-emerald-900 font-mono text-xs font-semibold">
                        CO: {currentQ.co || '-'}
                      </span>
                      {currentQ.po_tags.length > 0 ? (
                        currentQ.po_tags.map((po) => (
                          <span key={po} className="px-2.5 py-1 rounded bg-zinc-100 border border-zinc-200 text-[#0F172A] font-mono text-xs font-semibold">
                            {po}
                          </span>
                        ))
                      ) : (
                        <span className="px-2.5 py-1 rounded bg-zinc-50 border border-zinc-200 text-zinc-500 font-mono text-xs">
                          No PO tags
                        </span>
                      )}
                    </div>
                  )}

                  {activeStage === 3 && (
                    <div className="space-y-2 text-xs font-mono">
                      <div className="text-emerald-700">✓ Whitespace &amp; formatting normalized</div>
                      <div className="text-emerald-700">✓ Syllabus &amp; marks schema verified</div>
                      <div className="flex flex-wrap gap-2 pt-1">
                        {currentRes?.raw_difficulty !== undefined && (
                          <span className="px-2 py-0.5 rounded bg-zinc-100 border border-zinc-200 text-zinc-700">
                            Raw Diff: {currentRes.raw_difficulty.toFixed(2)}
                          </span>
                        )}
                        {currentRes?.calibrated_difficulty !== undefined && (
                          <span className="px-2 py-0.5 rounded bg-emerald-50 border border-emerald-200 text-emerald-800 font-semibold">
                            Calibrated: {currentRes.calibrated_difficulty.toFixed(2)} ({currentRes.difficulty_label})
                          </span>
                        )}
                      </div>
                    </div>
                  )}

                  {activeStage === 4 && (
                    <div className="space-y-2 text-xs">
                      <div className="flex items-center gap-2 font-mono">
                        <Fingerprint className="w-4 h-4 text-zinc-500" />
                        <span>
                          Cluster ID:{' '}
                          <strong className="text-[#0F172A]">
                            {currentRes?.concept_cluster_id || 'Assigning...'}
                          </strong>
                        </span>
                      </div>
                      {currentRes ? (
                        currentRes.is_duplicate_cluster ? (
                          <div className="px-2.5 py-1.5 rounded bg-amber-50 border border-amber-200 text-amber-800 text-[11px] font-medium">
                            Similar concept found — grouped in same cluster so CP-SAT never puts both in one paper.
                          </div>
                        ) : (
                          <div className="px-2.5 py-1.5 rounded bg-emerald-50 border border-emerald-200 text-emerald-800 text-[11px] font-medium">
                            ✓ Unique concept cluster — safe for fresh paper selection.
                          </div>
                        )
                      ) : (
                        <div className="text-zinc-500 font-mono text-[11px]">Computing cosine similarity...</div>
                      )}
                    </div>
                  )}

                  {activeStage === 5 && (
                    <div className="space-y-1.5 text-[11px] font-mono bg-[#0F172A] text-emerald-300 rounded p-3 overflow-hidden">
                      <div className="text-zinc-400 text-[10px] mb-1">
                        // Zero-plaintext envelope encryption (AES-256-GCM)
                      </div>
                      <div className="truncate">
                        ciphertext: "{currentRes?.encrypted_preview?.ciphertext_preview || 'waiting_for_seal…'}"
                      </div>
                      <div className="truncate">
                        nonce: "{currentRes?.encrypted_preview?.nonce_preview || '…'}"
                      </div>
                      <div className="truncate">
                        wrapped_dek: "{currentRes?.encrypted_preview?.wrapped_dek_preview || '…'}"
                      </div>
                    </div>
                  )}

                  {activeStage === 6 && (
                    <div className="space-y-2 text-xs">
                      <div className="flex items-center gap-2 text-emerald-700 font-semibold">
                        <CheckCircle2 className="w-4 h-4" />
                        <span>
                          {currentRes?.status === 'saved'
                            ? `Saved to DB as ${currentRes.question_id}`
                            : currentRes?.status === 'failed'
                            ? `Failed: ${currentRes.error}`
                            : 'Finalizing DB commit...'}
                        </span>
                      </div>
                      <div className="flex items-center gap-2 text-[11px] font-mono text-zinc-600">
                        <Hash className="w-3.5 h-3.5 text-zinc-400" />
                        <span>Audit Event: QUESTION_INGESTED (SHA-256 chained)</span>
                      </div>
                      {currentRes?.encrypted_preview && (
                        <div className="text-[10px] font-mono text-zinc-500 truncate">
                          Stored ciphertext: {currentRes.encrypted_preview.ciphertext_preview}
                        </div>
                      )}
                    </div>
                  )}
                </div>
              </div>
            </div>
          )}

          {/* Compact Batch Status Table */}
          {confirmSummary && (
            <div className="border border-zinc-200 rounded-md overflow-hidden">
              <div className="bg-[#F8FAFC] px-4 py-2 border-b border-zinc-200 text-xs font-semibold text-[#0F172A]">
                Batch Commit Summary ({confirmSummary.saved_count} Saved · {confirmSummary.failed_count} Failed)
              </div>
              <div className="divide-y divide-zinc-100 max-h-40 overflow-y-auto">
                {confirmSummary.results.map((r) => (
                  <button
                    key={r.index}
                    type="button"
                    onClick={() => setSelectedIdx(r.index)}
                    className={`w-full px-4 py-2 text-left text-[11px] flex flex-wrap items-center justify-between gap-2 hover:bg-zinc-50 transition ${
                      selectedIdx === r.index ? 'bg-zinc-50' : ''
                    }`}
                  >
                    <div className="flex items-center gap-2 font-mono">
                      <span className="font-semibold text-[#0F172A]">Q{r.index + 1}</span>
                      <span className={r.status === 'saved' ? 'text-emerald-700 font-semibold' : 'text-red-700 font-semibold'}>
                        {r.status === 'saved' ? r.question_id : 'FAILED'}
                      </span>
                      {r.concept_cluster_id && (
                        <span className="text-zinc-500">{r.concept_cluster_id}</span>
                      )}
                    </div>
                    <div className="flex items-center gap-2 font-mono text-[10px]">
                      {r.difficulty_label && (
                        <span className="px-1.5 py-0.5 rounded bg-zinc-100 text-zinc-700">{r.difficulty_label}</span>
                      )}
                      {r.is_duplicate_cluster && (
                        <span className="px-1.5 py-0.5 rounded bg-amber-50 border border-amber-200 text-amber-800">
                          Similar Cluster
                        </span>
                      )}
                      {r.encrypted_preview && (
                        <span className="px-1.5 py-0.5 rounded bg-[#0F172A] text-emerald-300">
                          AES-256
                        </span>
                      )}
                    </div>
                  </button>
                ))}
              </div>
            </div>
          )}
        </div>

        {/* Footer */}
        <div className="px-6 py-3 border-t border-zinc-200 bg-[#F8FAFC] flex items-center justify-between">
          <span className="text-[11px] text-zinc-500">
            Click any stage icon above to pause and explain it step-by-step.
          </span>
          <button
            type="button"
            onClick={onClose}
            className="px-4 py-1.5 rounded bg-[#0F172A] hover:bg-[#1E293B] text-white text-xs font-medium transition"
          >
            Done
          </button>
        </div>
      </div>
    </div>
  )
}
