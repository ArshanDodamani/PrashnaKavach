import React, { useEffect, useRef, useState } from 'react'
import {
  AlertCircle,
  AlertTriangle,
  ArrowUp,
  CheckCircle2,
  FileUp,
  Loader2,
  Maximize2,
  Plus,
  RefreshCw,
  ScanText,
  Trash2,
  X,
} from 'lucide-react'
import { api } from '../api'
import {
  CourseScope,
  OcrConfirmResponse,
  OcrDraftQuestion,
  OcrHealthResponse,
  SubjectDetectionResult,
  User,
} from '../types'
import { DEFAULT_COURSE_OPTIONS, SubjectScopeSelector } from './SubjectScopeSelector'
import {
  IngestionWorkflowModal,
  WorkflowQuestionSnapshot,
} from './IngestionWorkflowModal'

interface OcrUploadTabProps {
  currentUser?: User | null
  onQuestionsConfirmed: () => void
}

interface EditableDraftRow extends OcrDraftQuestion {
  selected: boolean
  poTagsInput: string
  unsupportedMarkNote: string | null
  confirmStatus?: 'saved' | 'failed' | 'quarantined'
  confirmQuestionId?: string | null
  confirmError?: string | null
  confirmDuplicate?: boolean
  confirmDifficulty?: string
}

const ALLOWED_MARKS = [2, 6, 8, 10, 12, 16, 20]
const ALLOWED_MODULES = [1, 2, 3, 4, 5]
const ALLOWED_COS = ['CO1', 'CO2', 'CO3', 'CO4', 'CO5']
const ALLOWED_BLOOMS = ['L1', 'L2', 'L3', 'L4', 'L5', 'L6']
const MAX_FILE_BYTES = 20 * 1024 * 1024
const ACCEPTED_EXTENSIONS = ['.pdf', '.png', '.jpg', '.jpeg', '.webp']

function toEditableRow(item: OcrDraftQuestion): EditableDraftRow {
  const hasUnsupportedMark =
    item.marks !== null && !ALLOWED_MARKS.includes(item.marks)
  const isMismatch = item.syllabus_check?.status === 'MISMATCH'
  return {
    ...item,
    marks: hasUnsupportedMark ? null : item.marks,
    unsupportedMarkNote: hasUnsupportedMark
      ? `OCR detected ${item.marks} marks; backend requires {2, 6, 8, 10, 12, 16, 20}.`
      : null,
    selected: !isMismatch,
    poTagsInput: (item.po_tags || []).join(', '),
  }
}

function isRowReady(row: EditableDraftRow): boolean {
  return Boolean(
    row.text.trim() &&
      row.module_no !== null &&
      ALLOWED_MODULES.includes(row.module_no) &&
      row.marks !== null &&
      ALLOWED_MARKS.includes(row.marks) &&
      row.co &&
      ALLOWED_COS.includes(row.co) &&
      row.bloom &&
      ALLOWED_BLOOMS.includes(row.bloom) &&
      row.setter_id &&
      row.setter_id.trim()
  )
}

function confidenceBadge(conf: number | null) {
  if (conf === null || conf === undefined) {
    return (
      <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-zinc-50 border border-zinc-200 text-zinc-500">
        Conf: N/A
      </span>
    )
  }
  const pct = `${Math.round(conf * 100)}%`
  if (conf >= 0.85) {
    return (
      <span className="text-[10px] font-mono font-semibold px-2 py-0.5 rounded bg-white border border-zinc-200 text-emerald-700">
        Conf: {pct}
      </span>
    )
  }
  if (conf >= 0.7) {
    return (
      <span className="text-[10px] font-mono font-semibold px-2 py-0.5 rounded bg-white border border-zinc-200 text-amber-700">
        Conf: {pct}
      </span>
    )
  }
  return (
    <span className="text-[10px] font-mono font-semibold px-2 py-0.5 rounded bg-white border border-zinc-200 text-red-700">
      Conf: {pct}
    </span>
  )
}

export const OcrUploadTab: React.FC<OcrUploadTabProps> = ({
  currentUser,
  onQuestionsConfirmed,
}) => {
  const fileInputRef = useRef<HTMLInputElement | null>(null)
  const [health, setHealth] = useState<OcrHealthResponse | null>(null)
  const [checkingHealth, setCheckingHealth] = useState(false)

  const isSetter = currentUser?.role === 'SETTER'
  const [submittingToVtu, setSubmittingToVtu] = useState(false)
  const [vtuSubmitBanner, setVtuSubmitBanner] = useState<string | null>(null)
  const [defaultSetterId, setDefaultSetterId] = useState(
    currentUser?.email || 'SETTER_SHARMA'
  )
  const [scope, setScope] = useState<CourseScope>(DEFAULT_COURSE_OPTIONS[0])
  const [showManualScope, setShowManualScope] = useState(false)
  const [detectedSubject, setDetectedSubject] = useState<SubjectDetectionResult | null>(null)
  const [checkingSubject, setCheckingSubject] = useState(false)
  const [selectedFile, setSelectedFile] = useState<File | null>(null)
  const [isDragging, setIsDragging] = useState(false)

  const [extracting, setExtracting] = useState(false)
  const [extractError, setExtractError] = useState<string | null>(null)
  const [extractMeta, setExtractMeta] = useState<{
    engine: string
    pages: number
    fileType: string
  } | null>(null)

  const [rows, setRows] = useState<EditableDraftRow[]>([])
  const [confirming, setConfirming] = useState(false)
  const [confirmError, setConfirmError] = useState<string | null>(null)
  const [confirmSummary, setConfirmSummary] = useState<OcrConfirmResponse | null>(
    null
  )
  const [workflowOpen, setWorkflowOpen] = useState(false)
  const [workflowQuestions, setWorkflowQuestions] = useState<WorkflowQuestionSnapshot[]>([])
  const [lightboxImage, setLightboxImage] = useState<string | null>(null)

  const fetchHealth = async () => {
    setCheckingHealth(true)
    try {
      const res = await api.getOcrHealth()
      setHealth(res)
    } catch (err: any) {
      setHealth({
        status: 'offline',
        detail: err?.message || 'OCR sidecar is not running on port 8090',
      })
    } finally {
      setCheckingHealth(false)
    }
  }

  useEffect(() => {
    fetchHealth()
  }, [])

  const validateAndSelectFile = (file: File | null) => {
    setExtractError(null)
    if (!file) return
    const lower = file.name.toLowerCase()
    const validExt = ACCEPTED_EXTENSIONS.some(ext => lower.endsWith(ext))
    if (!validExt) {
      setExtractError(
        'Unsupported file type. Upload a PDF, PNG, JPG, JPEG, or WebP scan.'
      )
      return
    }
    if (file.size === 0) {
      setExtractError('Selected file is empty.')
      return
    }
    if (file.size > MAX_FILE_BYTES) {
      setExtractError('File exceeds the 20 MB maximum upload limit.')
      return
    }
    setSelectedFile(file)
  }

  const handleExtract = async () => {
    if (!selectedFile) return
    setExtracting(true)
    setExtractError(null)
    setConfirmSummary(null)
    setConfirmError(null)
    try {
      const res = await api.extractOcrQuestions(selectedFile, defaultSetterId)
      setExtractMeta({
        engine: res.engine_used,
        pages: res.page_count,
        fileType: res.file_type,
      })
      if (res.detected_subject) {
        setDetectedSubject(res.detected_subject)
        if (res.detected_subject.detected) {
          setScope(res.detected_subject.detected)
          setShowManualScope(Boolean(res.detected_subject.conflict))
        } else {
          setShowManualScope(true)
        }
      } else {
        setDetectedSubject(null)
      }
      setRows(res.draft_questions.map(toEditableRow))
    } catch (err: any) {
      setExtractError(err?.message || 'OCR extraction failed.')
    } finally {
      setExtracting(false)
    }
  }

  const updateRow = (tempId: string, patch: Partial<EditableDraftRow>) => {
    setRows(prev =>
      prev.map(r => (r.temp_id === tempId ? { ...r, ...patch } : r))
    )
  }

  const deleteRow = (tempId: string) => {
    setRows(prev => prev.filter(r => r.temp_id !== tempId))
  }

  const mergeWithAbove = (index: number) => {
    if (index <= 0) return
    setRows(prev => {
      const above = prev[index - 1]
      const current = prev[index]
      const mergedText = `${above.text.trim()} ${current.text.trim()}`.trim()
      const updated = prev.map((r, i) =>
        i === index - 1 ? { ...r, text: mergedText } : r
      )
      return updated.filter((_, i) => i !== index)
    })
  }

  const addBlankRow = () => {
    const newRow: EditableDraftRow = {
      temp_id: `manual-${Date.now()}`,
      text: '',
      module_no: null,
      marks: null,
      co: null,
      bloom: null,
      setter_id: defaultSetterId.trim() || null,
      po_tags: [],
      in_past_5_years: false,
      past_years_appeared: [],
      source_page: 1,
      bbox: null,
      crop_image: null,
      confidence: null,
      needs_review: true,
      warnings: ['Manually added row; fill all required fields.'],
      selected: true,
      poTagsInput: '',
      unsupportedMarkNote: null,
    }
    setRows(prev => [...prev, newRow])
  }

  const toggleSelectAll = () => {
    const allSelected = rows.length > 0 && rows.every(r => r.selected)
    setRows(prev => prev.map(r => ({ ...r, selected: !allSelected })))
  }

  const handleScopeChange = async (newScope: CourseScope) => {
    setScope(newScope)
    if (rows.length === 0) return
    setCheckingSubject(true)
    try {
      const checkRes = await api.checkOcrSubject(
        newScope.course_code,
        rows.map(r => r.text)
      )
      setRows(prev =>
        prev.map((r, idx) => {
          const check = checkRes.checks[idx]
          if (!check) return r
          return {
            ...r,
            syllabus_check: check,
            selected: check.status === 'MISMATCH' ? false : r.selected,
          }
        })
      )
      if (detectedSubject) {
        setDetectedSubject({
          ...detectedSubject,
          conflict: false,
          conflict_message: null,
        })
      }
    } catch {
      // keep existing checks if endpoint unavailable
    } finally {
      setCheckingSubject(false)
    }
  }

  const selectedRows = rows.filter(r => r.selected)
  const selectedMismatchRows = selectedRows.filter(
    r => r.syllabus_check?.status === 'MISMATCH'
  )
  const readyRows = selectedRows.filter(
    r => isRowReady(r) && r.syllabus_check?.status !== 'MISMATCH'
  )
  const missingCount = selectedRows.length - readyRows.length - selectedMismatchRows.length
  const totalMismatchCount = rows.filter(r => r.syllabus_check?.status === 'MISMATCH').length

  const handleConfirm = async () => {
    if (readyRows.length === 0) return
    setConfirming(true)
    setConfirmError(null)
    setConfirmSummary(null)

    const snapshots: WorkflowQuestionSnapshot[] = readyRows.map(r => ({
      temp_id: r.temp_id,
      raw_text: r.text.trim(),
      module_no: r.module_no,
      marks: r.marks,
      co: r.co,
      bloom: r.bloom,
      setter_id: r.setter_id,
      po_tags: r.poTagsInput
        .split(',')
        .map(s => s.trim())
        .filter(Boolean),
      source_page: r.source_page,
    }))
    setWorkflowQuestions(snapshots)
    setWorkflowOpen(true)

    const payload = readyRows.map(r => ({
      text: r.text.trim(),
      module_no: Number(r.module_no),
      marks: Number(r.marks),
      co: String(r.co),
      bloom: String(r.bloom),
      setter_id: String(r.setter_id).trim(),
      po_tags: r.poTagsInput
        .split(',')
        .map(s => s.trim())
        .filter(Boolean),
      department: scope.department,
      scheme_year: scope.scheme_year,
      semester: scope.semester,
      course_code: scope.course_code,
    }))

    try {
      const res = await api.confirmOcrQuestions(payload)
      setConfirmSummary(res)

      const readyIds = readyRows.map(r => r.temp_id)
      const resultByTempId = new Map<string, typeof res.results[number]>()
      res.results.forEach((item, idx) => {
        const tid = readyIds[idx]
        if (tid) resultByTempId.set(tid, item)
      })

      setRows(prev =>
        prev
          .map(r => {
            const result = resultByTempId.get(r.temp_id)
            if (!result) return r
            return {
              ...r,
              confirmStatus: result.status,
              confirmQuestionId: result.question_id,
              confirmError: result.error,
              confirmDuplicate: result.is_duplicate_cluster,
              confirmDifficulty: result.difficulty_label,
              selected: result.status === 'failed',
            }
          })
          // Remove saved rows after showing summary? Keep failed rows editable, remove saved rows if user prefers, or keep status badge; keeping failed rows selected & saved rows deselected lets Controller see results & retry failed ones cleanly.
      )

      if (res.saved_count > 0) {
        onQuestionsConfirmed()
      }
    } catch (err: any) {
      setConfirmError(err?.message || 'Failed to confirm OCR questions.')
    } finally {
      setConfirming(false)
    }
  }

  const handleSubmitToVtu = async () => {
    if (readyRows.length === 0) return
    setSubmittingToVtu(true)
    setConfirmError(null)
    setVtuSubmitBanner(null)
    try {
      const payload = readyRows.map(r => ({
        text: r.text.trim(),
        module_no: Number(r.module_no),
        marks: Number(r.marks),
        co: String(r.co),
        bloom: String(r.bloom),
        po_tags: r.poTagsInput
          .split(',')
          .map(s => s.trim())
          .filter(Boolean),
      }))
      const res = await api.submitFacultyPaper({
        course_code: scope.course_code,
        department: scope.department,
        scheme_year: scope.scheme_year,
        semester: scope.semester,
        filename: selectedFile?.name || 'scanned_paper.pdf',
        questions: payload,
      })
      setVtuSubmitBanner(
        `Submitted ${res.question_count} question(s) to VTU Exam Controller as ${res.blind_alias} (ID: ${res.submission_id}). Awaiting blind review & approval.`
      )
    } catch (err: any) {
      setConfirmError(err?.message || 'Submission to VTU failed.')
    } finally {
      setSubmittingToVtu(false)
    }
  }

  const isOnline = health?.status === 'ok'

  return (
    <div className="space-y-6">
      {/* Header & Live OCR Engine Status */}
      <div className="bg-white border border-zinc-200 rounded-md p-6">
        <div className="flex flex-wrap items-center justify-between gap-4 border-b border-zinc-200 pb-4">
          <div>
            <h1 className="font-serif text-2xl font-normal tracking-tight text-[#0F172A] flex items-center gap-2">
              <ScanText className="w-4 h-4 text-zinc-500" />
              <span>Faculty OCR Question Scan &amp; Ingest</span>
            </h1>
            <p className="text-xs text-zinc-500 mt-1">
              Scan question papers or handwritten sheets, review extracted questions, and seal into the selected subject &amp; scheme.
            </p>
          </div>

          <div className="flex items-center gap-2">
            {isOnline ? (
              <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded bg-white border border-zinc-200 text-emerald-700 text-xs font-medium">
                <span className="w-1.5 h-1.5 rounded-full bg-emerald-600" />
                OCR Online (PaddleOCR {health?.paddleocr_version || '3.x'})
              </span>
            ) : (
              <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded bg-white border border-zinc-200 text-amber-700 text-xs font-medium">
                <span className="w-1.5 h-1.5 rounded-full bg-amber-600" />
                OCR Offline (start sidecar on port 8090)
              </span>
            )}
            <button
              type="button"
              onClick={fetchHealth}
              disabled={checkingHealth}
              className="p-1.5 rounded border border-zinc-200 hover:bg-zinc-50 text-zinc-500 hover:text-[#0F172A] transition"
              title="Recheck OCR sidecar status"
            >
              <RefreshCw className={`w-3.5 h-3.5 ${checkingHealth ? 'animate-spin' : ''}`} />
            </button>
          </div>
        </div>

        {/* Smart Auto-Detect Subject Banner (replaces 4 always-visible dropdowns) */}
        <div className="pt-4 space-y-3">
          {detectedSubject?.detected ? (
            <div
              className={`rounded-md border px-4 py-3 flex flex-wrap items-center justify-between gap-3 ${
                detectedSubject.conflict
                  ? 'bg-red-50/70 border-red-300'
                  : detectedSubject.confidence_level === 'HIGH'
                  ? 'bg-emerald-50/50 border-emerald-200'
                  : 'bg-amber-50/60 border-amber-200'
              }`}
            >
              <div className="space-y-1 min-w-0">
                <div className="flex flex-wrap items-center gap-2 text-xs">
                  <span className="font-semibold text-[#0F172A]">
                    Detected Subject:
                  </span>
                  <span className="font-mono font-bold text-[#0F172A]">
                    {scope.course_code}
                  </span>
                  <span className="text-[#0F172A] font-medium">
                    {scope.course_title || detectedSubject.detected.course_title}
                  </span>
                  <span className="text-zinc-500 font-mono text-[11px]">
                    ({scope.department} · {scope.scheme_year} Sem {scope.semester})
                  </span>
                  <span
                    className={`px-2 py-0.5 rounded-full font-mono text-[10px] font-bold border ${
                      detectedSubject.conflict
                        ? 'bg-red-100 border-red-300 text-red-800'
                        : detectedSubject.confidence_level === 'HIGH'
                        ? 'bg-emerald-100 border-emerald-300 text-emerald-800'
                        : 'bg-amber-100 border-amber-300 text-amber-800'
                    }`}
                  >
                    {detectedSubject.confidence}% {detectedSubject.conflict ? 'CONFLICT' : detectedSubject.confidence_level}
                  </span>
                  {checkingSubject && (
                    <Loader2 className="w-3.5 h-3.5 animate-spin text-zinc-500" />
                  )}
                </div>

                {detectedSubject.conflict && detectedSubject.conflict_message ? (
                  <p className="text-[11px] font-semibold text-red-700 flex items-center gap-1.5">
                    <AlertTriangle className="w-3.5 h-3.5 shrink-0" />
                    <span>{detectedSubject.conflict_message}</span>
                  </p>
                ) : (
                  <p className="text-[11px] text-zinc-600 font-mono">
                    {detectedSubject.signals.join(' · ')}
                  </p>
                )}
              </div>

              <button
                type="button"
                onClick={() => setShowManualScope(v => !v)}
                className="px-3 py-1 rounded bg-white hover:bg-zinc-50 border border-zinc-300 text-xs font-medium text-[#0F172A] transition shrink-0"
              >
                {showManualScope ? 'Hide Selector' : 'Change Subject'}
              </button>
            </div>
          ) : (
            <div className="rounded-md border border-zinc-200 bg-[#F8FAFC] px-4 py-2.5 flex flex-wrap items-center justify-between gap-2 text-xs">
              <div className="flex items-center gap-2 text-zinc-600">
                <span className="w-2 h-2 rounded-full bg-emerald-600" />
                <span>
                  <strong className="text-[#0F172A]">Smart Auto-Detect Active:</strong> drop any PDF and the system will identify the course code, scheme, semester &amp; check syllabus match automatically.
                </span>
              </div>
              <button
                type="button"
                onClick={() => setShowManualScope(v => !v)}
                className="text-xs font-medium text-[#1D4ED8] hover:underline shrink-0"
              >
                {showManualScope ? 'Hide manual override' : `Manual override (${scope.course_code})`}
              </button>
            </div>
          )}

          {showManualScope && (
            <SubjectScopeSelector value={scope} onChange={handleScopeChange} />
          )}
        </div>

        {/* Upload & Options */}
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-5 pt-5">
          <div
            onDragOver={e => {
              e.preventDefault()
              setIsDragging(true)
            }}
            onDragLeave={() => setIsDragging(false)}
            onDrop={e => {
              e.preventDefault()
              setIsDragging(false)
              validateAndSelectFile(e.dataTransfer.files?.[0] || null)
            }}
            onClick={() => fileInputRef.current?.click()}
            className={`lg:col-span-8 border border-dashed rounded-md p-6 text-center cursor-pointer transition ${
              isDragging
                ? 'border-[#1D4ED8] bg-zinc-50'
                : 'border-zinc-300 hover:border-[#0F172A] bg-zinc-50/50'
            }`}
          >
            <input
              ref={fileInputRef}
              type="file"
              accept=".pdf,.png,.jpg,.jpeg,.webp"
              className="hidden"
              onChange={e => validateAndSelectFile(e.target.files?.[0] || null)}
            />
            <FileUp className="w-6 h-6 text-zinc-500 mx-auto mb-2" />
            {selectedFile ? (
              <div className="space-y-1">
                <p className="text-sm font-semibold text-[#0F172A]">{selectedFile.name}</p>
                <p className="text-xs text-zinc-500 font-mono">
                  {(selectedFile.size / (1024 * 1024)).toFixed(2)} MB (click or drop to replace)
                </p>
              </div>
            ) : (
              <div className="space-y-1">
                <p className="text-sm font-medium text-[#0F172A]">
                  Drop scanned question paper here, or click to browse
                </p>
                <p className="text-xs text-zinc-500">
                  Supports PDF, PNG, JPG, JPEG, WebP up to 20 MB (processed 100% locally)
                </p>
              </div>
            )}
          </div>

          <div className="lg:col-span-4 flex flex-col justify-between gap-4 bg-zinc-50/70 border border-zinc-200 rounded-md p-4">
            <div className="space-y-1.5">
              <label className="block text-xs font-semibold text-[#0F172A]">
                {isSetter ? 'Verified Faculty Author (JWT-Locked)' : 'Default Setter ID'}
              </label>
              <input
                type="text"
                value={isSetter ? (currentUser?.email || defaultSetterId) : defaultSetterId}
                onChange={e => !isSetter && setDefaultSetterId(e.target.value)}
                readOnly={isSetter}
                placeholder="e.g. SETTER_SHARMA"
                className={`w-full px-3 py-2 text-xs font-mono border border-zinc-300 rounded focus:outline-none focus:border-[#1D4ED8] ${isSetter ? 'bg-zinc-100 text-zinc-700 cursor-not-allowed' : 'bg-white'}`}
              />
              <p className="text-[11px] text-zinc-500">
                {isSetter
                  ? 'Assigned to 22CS51 · Bound to your authenticated login for bias calibration.'
                  : 'Applied to extracted rows and editable per question below.'}
              </p>
            </div>

            <button
              type="button"
              onClick={handleExtract}
              disabled={!selectedFile || extracting}
              className="w-full py-2 px-4 rounded bg-[#0F172A] hover:bg-[#1E293B] disabled:bg-zinc-300 text-white text-xs font-medium transition flex items-center justify-center gap-2"
            >
              {extracting ? (
                <>
                  <Loader2 className="w-4 h-4 animate-spin" />
                  <span>Reading paper with PaddleOCR... (~3-5s/page on CPU)</span>
                </>
              ) : (
                <>
                  <ScanText className="w-4 h-4" />
                  <span>Extract Questions for Review</span>
                </>
              )}
            </button>
          </div>
        </div>

        {extractError && (
          <div className="mt-4 p-3 rounded bg-red-50/60 border border-red-200 text-xs text-red-700 flex items-start gap-2">
            <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" />
            <span>{extractError}</span>
          </div>
        )}

        {extractMeta && (
          <div className="mt-4 flex flex-wrap items-center gap-2 text-xs text-zinc-600">
            <span className="px-2 py-0.5 rounded bg-zinc-50 border border-zinc-200 font-mono">
              Engine: {extractMeta.engine}
            </span>
            <span className="px-2 py-0.5 rounded bg-zinc-50 border border-zinc-200 font-mono">
              Pages: {extractMeta.pages}
            </span>
            <span className="px-2 py-0.5 rounded bg-zinc-50 border border-zinc-200 font-mono">
              Drafts: {rows.length}
            </span>
          </div>
        )}
      </div>

      {/* Compact Animated Pipeline Strip (VTU Postal PDF Workflow) */}
      <div className="bg-[#F8FAFC] border border-zinc-200 rounded-md px-4 py-3">
        <div className="flex flex-wrap items-center justify-between gap-2 text-[11px]">
          <div className="flex flex-wrap items-center gap-1.5 font-mono text-[#0F172A]">
            {['PDF Scan', 'OCR Extract', 'Bloom/CO/PO', 'Clean', 'Dedup', 'AES-256', 'Push DB'].map((step, i, arr) => (
              <React.Fragment key={step}>
                <span className="px-2 py-0.5 rounded bg-white border border-zinc-200 font-semibold">
                  {i + 1}. {step}
                </span>
                {i < arr.length - 1 && <span className="text-zinc-400">&rarr;</span>}
              </React.Fragment>
            ))}
          </div>
          {workflowQuestions.length > 0 && (
            <button
              type="button"
              onClick={() => setWorkflowOpen(true)}
              className="text-[11px] font-medium text-[#1D4ED8] hover:underline"
            >
              Replay Workflow Animation
            </button>
          )}
        </div>
      </div>

      {/* Faculty Submission Confirmation Banner */}
      {vtuSubmitBanner && (
        <div className="bg-emerald-50 border border-emerald-200 rounded-md px-5 py-3.5 text-xs text-emerald-900 font-medium flex items-center gap-2">
          <CheckCircle2 className="w-4 h-4 text-emerald-700 shrink-0" />
          <span>{vtuSubmitBanner}</span>
        </div>
      )}

      {/* Confirmation Result Banner */}
      {confirmSummary && (
        <div className="bg-white border border-zinc-200 rounded-md p-5 space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2 text-sm font-semibold text-[#0F172A]">
              <CheckCircle2 className="w-4 h-4 text-emerald-700" />
              <span>
                Import Summary: {confirmSummary.saved_count} saved
                {confirmSummary.quarantined_count ? `, ${confirmSummary.quarantined_count} quarantined (mismatch)` : ''}
                , {confirmSummary.failed_count} failed
              </span>
            </div>
            <button
              type="button"
              onClick={() => setWorkflowOpen(true)}
              className="px-3 py-1 rounded bg-[#0F172A] hover:bg-[#1E293B] text-white text-xs font-medium transition"
            >
              View Pipeline Animation
            </button>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full text-xs text-left border-collapse">
              <thead>
                <tr className="border-b border-zinc-200 text-zinc-500 bg-[#F8FAFC]">
                  <th className="py-2 px-2">Row</th>
                  <th className="py-2 px-2">Status</th>
                  <th className="py-2 px-2">Question ID</th>
                  <th className="py-2 px-2">Difficulty</th>
                  <th className="py-2 px-2">Notes / Error</th>
                </tr>
              </thead>
              <tbody>
                {confirmSummary.results.map(res => (
                  <tr key={res.index} className="border-b border-zinc-100">
                    <td className="py-2 px-2 font-mono">#{res.index + 1}</td>
                    <td className="py-2 px-2">
                      {res.status === 'saved' ? (
                        <span className="px-2 py-0.5 rounded bg-white border border-zinc-200 text-emerald-700 font-semibold">
                          Saved
                        </span>
                      ) : res.status === 'quarantined' ? (
                        <span className="px-2 py-0.5 rounded bg-amber-50 border border-amber-200 text-amber-800 font-semibold">
                          Quarantined
                        </span>
                      ) : (
                        <span className="px-2 py-0.5 rounded bg-white border border-zinc-200 text-red-700 font-semibold">
                          Failed
                        </span>
                      )}
                    </td>
                    <td className="py-2 px-2 font-mono font-semibold text-[#0F172A]">
                      {res.question_id || '-'}
                    </td>
                    <td className="py-2 px-2 font-mono">{res.difficulty_label || '-'}</td>
                    <td className="py-2 px-2">
                      {res.is_duplicate_cluster && (
                        <span className="inline-block mr-2 px-2 py-0.5 rounded bg-white border border-zinc-200 text-amber-700 font-semibold">
                          Similar concept detected
                        </span>
                      )}
                      {res.error && <span className="text-red-700">{res.error}</span>}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Preview & Edit Queue */}
      {rows.length > 0 && (
        <div className="space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3 bg-white border border-zinc-200 rounded-md px-5 py-3">
            <div className="flex items-center gap-3">
              <button
                type="button"
                onClick={toggleSelectAll}
                className="px-3 py-1.5 text-xs font-medium rounded border border-zinc-300 hover:bg-zinc-50 text-[#0F172A]"
              >
                {rows.every(r => r.selected) ? 'Deselect All' : 'Select All'}
              </button>
              <button
                type="button"
                onClick={addBlankRow}
                className="px-3 py-1.5 text-xs font-medium rounded border border-zinc-300 hover:bg-zinc-50 text-[#0F172A] inline-flex items-center gap-1"
              >
                <Plus className="w-3.5 h-3.5" />
                Add Blank Question
              </button>
            </div>
            <span className="text-xs font-mono text-zinc-500">
              {selectedRows.length} selected | {readyRows.length} ready | {missingCount} missing required fields
            </span>
          </div>

          {rows.map((row, idx) => {
            const ready = isRowReady(row)
            return (
              <div
                key={row.temp_id}
                className={`bg-white border rounded-md p-5 space-y-4 ${
                  row.confirmStatus === 'saved'
                    ? 'border-emerald-300 bg-emerald-50/20'
                    : !ready && row.selected
                    ? 'border-amber-300'
                    : 'border-zinc-200'
                }`}
              >
                {/* Row Top Bar */}
                <div className="flex flex-wrap items-center justify-between gap-3 border-b border-zinc-200 pb-3">
                  <div className="flex flex-wrap items-center gap-2.5">
                    <input
                      type="checkbox"
                      checked={row.selected}
                      onChange={e => updateRow(row.temp_id, { selected: e.target.checked })}
                      className="w-4 h-4 accent-[#0F172A]"
                    />
                    <span className="text-xs font-mono font-semibold text-[#0F172A]">
                      Item #{idx + 1} (Page {row.source_page})
                    </span>
                    {confidenceBadge(row.confidence)}
                    {row.syllabus_check?.status === 'MISMATCH' && (
                      <span
                        className="text-[10px] font-mono font-bold px-2 py-0.5 rounded bg-red-50 border border-red-300 text-red-800 inline-flex items-center gap-1"
                        title={row.syllabus_check.reason}
                      >
                        <AlertTriangle className="w-3 h-3" />
                        Mismatch → looks like {row.syllabus_check.best_other_code}
                      </span>
                    )}
                    {row.syllabus_check?.status === 'WARN' && (
                      <span
                        className="text-[10px] font-mono px-2 py-0.5 rounded bg-amber-50 border border-amber-200 text-amber-800"
                        title={row.syllabus_check.reason}
                      >
                        Verify syllabus
                      </span>
                    )}
                    {row.syllabus_check?.status === 'MATCH' && (
                      <span
                        className="text-[10px] font-mono px-2 py-0.5 rounded bg-emerald-50 border border-emerald-200 text-emerald-800"
                        title={row.syllabus_check.reason}
                      >
                        Syllabus OK
                      </span>
                    )}
                    {(row.needs_review || !ready) && row.confirmStatus !== 'saved' && row.syllabus_check?.status !== 'MISMATCH' && (
                      <span className="text-[10px] font-semibold px-2 py-0.5 rounded bg-white border border-zinc-200 text-amber-700 inline-flex items-center gap-1">
                        <AlertTriangle className="w-3 h-3" />
                        Needs Review
                      </span>
                    )}
                    {row.confirmStatus === 'saved' && (
                      <span className="text-[10px] font-mono font-semibold px-2 py-0.5 rounded bg-white border border-zinc-200 text-emerald-700">
                        Saved as {row.confirmQuestionId}
                      </span>
                    )}
                  </div>

                  <div className="flex items-center gap-2">
                    {idx > 0 && (
                      <button
                        type="button"
                        onClick={() => mergeWithAbove(idx)}
                        className="px-2.5 py-1 text-[11px] font-medium rounded border border-zinc-200 hover:bg-zinc-50 text-zinc-600 hover:text-[#0F172A] inline-flex items-center gap-1"
                        title="Append this text to the previous question"
                      >
                        <ArrowUp className="w-3 h-3" />
                        Merge with above
                      </button>
                    )}
                    <button
                      type="button"
                      onClick={() => deleteRow(row.temp_id)}
                      className="px-2.5 py-1 text-[11px] font-medium rounded border border-red-200 hover:bg-red-50 text-red-700 inline-flex items-center gap-1"
                    >
                      <Trash2 className="w-3 h-3" />
                      Delete
                    </button>
                  </div>
                </div>

                {/* Main Split: Crop Preview + Editable Fields */}
                <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
                  <div className="lg:col-span-4 space-y-2">
                    <div className="text-[11px] font-semibold text-zinc-500">
                      Original Scan Crop
                    </div>
                    {row.crop_image ? (
                      <div className="relative group border border-zinc-200 rounded overflow-hidden bg-zinc-50">
                        <img
                          src={row.crop_image}
                          alt={`Question ${idx + 1} crop`}
                          className="w-full max-h-40 object-contain cursor-zoom-in"
                          onClick={() => setLightboxImage(row.crop_image)}
                        />
                        <button
                          type="button"
                          onClick={() => setLightboxImage(row.crop_image)}
                          className="absolute top-2 right-2 p-1.5 rounded bg-white/90 border border-zinc-200 text-[#0F172A] opacity-80 group-hover:opacity-100"
                          title="Expand crop"
                        >
                          <Maximize2 className="w-3.5 h-3.5" />
                        </button>
                      </div>
                    ) : (
                      <div className="h-24 border border-dashed border-zinc-300 rounded flex items-center justify-center text-[11px] text-zinc-400">
                        No crop image
                      </div>
                    )}

                    {(row.warnings.length > 0 || row.unsupportedMarkNote || row.confirmError) && (
                      <ul className="space-y-1 text-[11px] text-amber-700 bg-amber-50/50 border border-amber-200 rounded p-2.5">
                        {row.unsupportedMarkNote && (
                          <li className="font-semibold text-red-700">
                            {row.unsupportedMarkNote}
                          </li>
                        )}
                        {row.confirmError && (
                          <li className="font-semibold text-red-700">
                            Save error: {row.confirmError}
                          </li>
                        )}
                        {row.warnings.map((w, wi) => (
                          <li key={wi}>- {w}</li>
                        ))}
                      </ul>
                    )}
                  </div>

                  <div className="lg:col-span-8 space-y-3">
                    <div>
                      <label className="block text-[11px] font-semibold text-[#0F172A] mb-1">
                        Question Text *
                      </label>
                      <textarea
                        rows={3}
                        value={row.text}
                        onChange={e => updateRow(row.temp_id, { text: e.target.value })}
                        className="w-full px-3 py-2 text-xs bg-white border border-zinc-300 rounded focus:outline-none focus:border-[#1D4ED8] resize-y"
                      />
                    </div>

                    <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                      <div>
                        <label className="block text-[11px] font-semibold text-[#0F172A] mb-1">
                          Module *
                        </label>
                        <select
                          value={row.module_no ?? ''}
                          onChange={e =>
                            updateRow(row.temp_id, {
                              module_no: e.target.value ? Number(e.target.value) : null,
                            })
                          }
                          className="w-full px-2.5 py-1.5 text-xs bg-white border border-zinc-300 rounded focus:outline-none focus:border-[#1D4ED8]"
                        >
                          <option value="">Select...</option>
                          {ALLOWED_MODULES.map(m => (
                            <option key={m} value={m}>
                              Module {m}
                            </option>
                          ))}
                        </select>
                      </div>

                      <div>
                        <label className="block text-[11px] font-semibold text-[#0F172A] mb-1">
                          Marks *
                        </label>
                        <select
                          value={row.marks ?? ''}
                          onChange={e =>
                            updateRow(row.temp_id, {
                              marks: e.target.value ? Number(e.target.value) : null,
                              unsupportedMarkNote: null,
                            })
                          }
                          className="w-full px-2.5 py-1.5 text-xs bg-white border border-zinc-300 rounded focus:outline-none focus:border-[#1D4ED8]"
                        >
                          <option value="">Select...</option>
                          {ALLOWED_MARKS.map(m => (
                            <option key={m} value={m}>
                              {m} Marks
                            </option>
                          ))}
                        </select>
                      </div>

                      <div>
                        <label className="block text-[11px] font-semibold text-[#0F172A] mb-1">
                          CO *
                        </label>
                        <select
                          value={row.co ?? ''}
                          onChange={e =>
                            updateRow(row.temp_id, {
                              co: e.target.value || null,
                            })
                          }
                          className="w-full px-2.5 py-1.5 text-xs bg-white border border-zinc-300 rounded focus:outline-none focus:border-[#1D4ED8]"
                        >
                          <option value="">Select...</option>
                          {ALLOWED_COS.map(c => (
                            <option key={c} value={c}>
                              {c}
                            </option>
                          ))}
                        </select>
                      </div>

                      <div>
                        <label className="block text-[11px] font-semibold text-[#0F172A] mb-1">
                          Bloom *
                        </label>
                        <select
                          value={row.bloom ?? ''}
                          onChange={e =>
                            updateRow(row.temp_id, {
                              bloom: e.target.value || null,
                            })
                          }
                          className="w-full px-2.5 py-1.5 text-xs bg-white border border-zinc-300 rounded focus:outline-none focus:border-[#1D4ED8]"
                        >
                          <option value="">Select...</option>
                          {ALLOWED_BLOOMS.map(b => (
                            <option key={b} value={b}>
                              {b}
                            </option>
                          ))}
                        </select>
                      </div>
                    </div>

                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                      <div>
                        <label className="block text-[11px] font-semibold text-[#0F172A] mb-1">
                          Setter ID *
                        </label>
                        <input
                          type="text"
                          value={row.setter_id ?? ''}
                          onChange={e =>
                            updateRow(row.temp_id, { setter_id: e.target.value || null })
                          }
                          placeholder="SETTER_SHARMA"
                          className="w-full px-2.5 py-1.5 text-xs font-mono bg-white border border-zinc-300 rounded focus:outline-none focus:border-[#1D4ED8]"
                        />
                      </div>

                      <div>
                        <label className="block text-[11px] font-semibold text-[#0F172A] mb-1">
                          PO Tags (optional, comma-separated)
                        </label>
                        <input
                          type="text"
                          value={row.poTagsInput}
                          onChange={e =>
                            updateRow(row.temp_id, { poTagsInput: e.target.value })
                          }
                          placeholder="PO1, PO2"
                          className="w-full px-2.5 py-1.5 text-xs font-mono bg-white border border-zinc-300 rounded focus:outline-none focus:border-[#1D4ED8]"
                        />
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            )
          })}

          {/* Sticky Footer Validation & Confirm Bar */}
          <div className="sticky bottom-3 z-30 bg-white border border-zinc-300 rounded-md px-5 py-3.5 flex flex-wrap items-center justify-between gap-4">
            <div className="text-xs text-[#0F172A] font-medium">
              <span className="font-mono font-semibold">{selectedRows.length}</span> selected |{' '}
              <span className="font-mono font-semibold text-emerald-700">{readyRows.length}</span> ready |{' '}
              <span className="font-mono font-semibold text-amber-700">{missingCount}</span> missing required fields
              {totalMismatchCount > 0 && (
                <span className="ml-2 px-2 py-0.5 rounded bg-red-50 border border-red-200 text-red-700 font-mono text-[11px] font-semibold">
                  {totalMismatchCount} cross-subject mismatch quarantined
                </span>
              )}
              {confirmError && (
                <span className="ml-3 text-red-700 font-semibold">{confirmError}</span>
              )}
            </div>

            {isSetter ? (
              <button
                type="button"
                onClick={handleSubmitToVtu}
                disabled={submittingToVtu || readyRows.length === 0 || Boolean(detectedSubject?.conflict)}
                className="px-4 py-2 rounded bg-[#0F172A] hover:bg-[#1E293B] disabled:bg-zinc-300 text-white text-xs font-medium transition flex items-center gap-2"
              >
                {submittingToVtu ? (
                  <>
                    <Loader2 className="w-4 h-4 animate-spin" />
                    <span>Submitting to VTU...</span>
                  </>
                ) : (
                  <>
                    <CheckCircle2 className="w-4 h-4" />
                    <span>Submit {readyRows.length} Question(s) to VTU for Review</span>
                  </>
                )}
              </button>
            ) : (
              <button
                type="button"
                onClick={handleConfirm}
                disabled={confirming || readyRows.length === 0 || Boolean(detectedSubject?.conflict)}
                title={detectedSubject?.conflict ? 'Resolve header/content subject conflict before pushing to DB' : undefined}
                className="px-4 py-2 rounded bg-[#0F172A] hover:bg-[#1E293B] disabled:bg-zinc-300 text-white text-xs font-medium transition flex items-center gap-2"
              >
                {confirming ? (
                  <>
                    <Loader2 className="w-4 h-4 animate-spin" />
                    <span>Sealing & Saving...</span>
                  </>
                ) : (
                  <>
                    <CheckCircle2 className="w-4 h-4" />
                    <span>Confirm & Ingest {readyRows.length} Ready Question(s)</span>
                  </>
                )}
              </button>
            )}
          </div>
        </div>
      )}

      {/* Live Animated Ingestion & Encryption Workflow Modal */}
      <IngestionWorkflowModal
        isOpen={workflowOpen}
        onClose={() => setWorkflowOpen(false)}
        fileName={selectedFile?.name || 'scanned_paper.pdf'}
        questions={workflowQuestions}
        confirming={confirming}
        confirmError={confirmError}
        confirmSummary={confirmSummary}
      />

      {/* Lightbox Modal for Crop Inspection */}
      {lightboxImage && (
        <div
          className="fixed inset-0 z-50 bg-black/70 flex items-center justify-center p-4"
          onClick={() => setLightboxImage(null)}
        >
          <div
            className="bg-white rounded-md max-w-4xl w-full p-4 space-y-3"
            onClick={e => e.stopPropagation()}
          >
            <div className="flex items-center justify-between border-b border-zinc-200 pb-2">
              <span className="text-xs font-semibold text-[#0F172A]">Original Scan Crop</span>
              <button
                type="button"
                onClick={() => setLightboxImage(null)}
                className="p-1 rounded hover:bg-zinc-100 text-zinc-500"
              >
                <X className="w-4 h-4" />
              </button>
            </div>
            <img
              src={lightboxImage}
              alt="Expanded scan crop"
              className="w-full max-h-[75vh] object-contain mx-auto"
            />
          </div>
        </div>
      )}
    </div>
  )
}
