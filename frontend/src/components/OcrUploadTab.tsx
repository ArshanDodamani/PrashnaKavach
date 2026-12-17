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
  User,
} from '../types'
import { DEFAULT_COURSE_OPTIONS, SubjectScopeSelector } from './SubjectScopeSelector'

interface OcrUploadTabProps {
  currentUser?: User | null
  onQuestionsConfirmed: () => void
}

interface EditableDraftRow extends OcrDraftQuestion {
  selected: boolean
  poTagsInput: string
  unsupportedMarkNote: string | null
  confirmStatus?: 'saved' | 'failed'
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
  return {
    ...item,
    marks: hasUnsupportedMark ? null : item.marks,
    unsupportedMarkNote: hasUnsupportedMark
      ? `OCR detected ${item.marks} marks; backend requires {2, 6, 8, 10, 12, 16, 20}.`
      : null,
    selected: true,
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
      <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-[#F1F5F9] border border-[#E2E8F0] text-[#64748B]">
        Conf: N/A
      </span>
    )
  }
  const pct = `${Math.round(conf * 100)}%`
  if (conf >= 0.85) {
    return (
      <span className="text-[10px] font-mono font-semibold px-2 py-0.5 rounded bg-[#E6F5F3] border border-[#A7DCD6] text-[#168477]">
        Conf: {pct}
      </span>
    )
  }
  if (conf >= 0.7) {
    return (
      <span className="text-[10px] font-mono font-semibold px-2 py-0.5 rounded bg-[#FDF6EC] border border-[#F5D6A5] text-[#D99532]">
        Conf: {pct}
      </span>
    )
  }
  return (
    <span className="text-[10px] font-mono font-semibold px-2 py-0.5 rounded bg-[#FDF2F2] border border-[#F5C2C2] text-[#C44747]">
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

  const [defaultSetterId, setDefaultSetterId] = useState(
    currentUser?.email || 'SETTER_SHARMA'
  )
  const [scope, setScope] = useState<CourseScope>(DEFAULT_COURSE_OPTIONS[0])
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

  const selectedRows = rows.filter(r => r.selected)
  const readyRows = selectedRows.filter(isRowReady)
  const missingCount = selectedRows.length - readyRows.length

  const handleConfirm = async () => {
    if (readyRows.length === 0) return
    setConfirming(true)
    setConfirmError(null)
    setConfirmSummary(null)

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

  const isOnline = health?.status === 'ok'

  return (
    <div className="space-y-6">
      {/* Header & Live OCR Engine Status */}
      <div className="bg-white border border-[#E2E8F0] rounded-xl p-6 shadow-subtle">
        <div className="flex flex-wrap items-center justify-between gap-4 border-b border-[#F1F5F9] pb-4">
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 rounded-lg bg-[#EEF2FF] border border-[#C7D2FE] flex items-center justify-center text-[#465CC8]">
              <ScanText className="w-5 h-5 stroke-[2]" />
            </div>
            <div>
              <h2 className="text-base font-bold text-[#192B45]">
                Faculty OCR Question Scan &amp; Ingest
              </h2>
              <p className="text-xs text-[#64748B]">
                Scan question papers or handwritten sheets, review extracted questions, and seal into the selected subject &amp; scheme.
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2">
            {isOnline ? (
              <span className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-[#E6F5F3] border border-[#A7DCD6] text-[#168477] text-xs font-semibold">
                <span className="w-2 h-2 rounded-full bg-[#168477]" />
                OCR Online (PaddleOCR {health?.paddleocr_version || '3.x'})
              </span>
            ) : (
              <span className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-[#FDF6EC] border border-[#F5D6A5] text-[#D99532] text-xs font-semibold">
                <span className="w-2 h-2 rounded-full bg-[#D99532]" />
                OCR Offline (start sidecar on port 8090)
              </span>
            )}
            <button
              type="button"
              onClick={fetchHealth}
              disabled={checkingHealth}
              className="p-2 rounded-lg border border-[#E2E8F0] hover:bg-[#F8FAFC] text-[#64748B] hover:text-[#192B45] transition"
              title="Recheck OCR sidecar status"
            >
              <RefreshCw className={`w-3.5 h-3.5 ${checkingHealth ? 'animate-spin' : ''}`} />
            </button>
          </div>
        </div>

        {/* Subject / Scheme / Branch Scope */}
        <div className="pt-4">
          <SubjectScopeSelector value={scope} onChange={setScope} />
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
            className={`lg:col-span-8 border-2 border-dashed rounded-xl p-6 text-center cursor-pointer transition ${
              isDragging
                ? 'border-[#465CC8] bg-[#EEF2FF]/60'
                : 'border-[#CBD5E1] hover:border-[#465CC8] bg-[#F8FAFC]'
            }`}
          >
            <input
              ref={fileInputRef}
              type="file"
              accept=".pdf,.png,.jpg,.jpeg,.webp"
              className="hidden"
              onChange={e => validateAndSelectFile(e.target.files?.[0] || null)}
            />
            <FileUp className="w-7 h-7 text-[#465CC8] mx-auto mb-2" />
            {selectedFile ? (
              <div className="space-y-1">
                <p className="text-sm font-semibold text-[#192B45]">{selectedFile.name}</p>
                <p className="text-xs text-[#64748B] font-mono">
                  {(selectedFile.size / (1024 * 1024)).toFixed(2)} MB (click or drop to replace)
                </p>
              </div>
            ) : (
              <div className="space-y-1">
                <p className="text-sm font-medium text-[#192B45]">
                  Drop scanned question paper here, or click to browse
                </p>
                <p className="text-xs text-[#64748B]">
                  Supports PDF, PNG, JPG, JPEG, WebP up to 20 MB (processed 100% locally)
                </p>
              </div>
            )}
          </div>

          <div className="lg:col-span-4 flex flex-col justify-between gap-4 bg-[#F8FAFC] border border-[#E2E8F0] rounded-xl p-4">
            <div className="space-y-1.5">
              <label className="block text-xs font-semibold text-[#192B45]">
                Default Setter ID
              </label>
              <input
                type="text"
                value={defaultSetterId}
                onChange={e => setDefaultSetterId(e.target.value)}
                placeholder="e.g. SETTER_SHARMA"
                className="w-full px-3 py-2 text-xs font-mono bg-white border border-[#CBD5E1] rounded-lg focus:outline-none focus:border-[#465CC8]"
              />
              <p className="text-[11px] text-[#64748B]">
                Applied to extracted rows and editable per question below.
              </p>
            </div>

            <button
              type="button"
              onClick={handleExtract}
              disabled={!selectedFile || extracting}
              className="w-full py-2.5 px-4 rounded-lg bg-[#465CC8] hover:bg-[#3A4EB0] disabled:bg-[#94A3B8] text-white text-xs font-semibold transition flex items-center justify-center gap-2 shadow-subtle"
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
          <div className="mt-4 p-3 rounded-lg bg-[#FDF2F2] border border-[#F5C2C2] text-xs text-[#C44747] flex items-start gap-2">
            <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" />
            <span>{extractError}</span>
          </div>
        )}

        {extractMeta && (
          <div className="mt-4 flex flex-wrap items-center gap-3 text-xs text-[#64748B]">
            <span className="px-2.5 py-1 rounded bg-[#F1F5F9] border border-[#E2E8F0] font-mono">
              Engine: {extractMeta.engine}
            </span>
            <span className="px-2.5 py-1 rounded bg-[#F1F5F9] border border-[#E2E8F0] font-mono">
              Pages: {extractMeta.pages}
            </span>
            <span className="px-2.5 py-1 rounded bg-[#F1F5F9] border border-[#E2E8F0] font-mono">
              Drafts: {rows.length}
            </span>
          </div>
        )}
      </div>

      {/* Confirmation Result Banner */}
      {confirmSummary && (
        <div className="bg-white border border-[#E2E8F0] rounded-xl p-5 shadow-subtle space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2 text-sm font-bold text-[#192B45]">
              <CheckCircle2 className="w-5 h-5 text-[#168477]" />
              <span>
                Import Summary: {confirmSummary.saved_count} saved, {confirmSummary.failed_count} failed
              </span>
            </div>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full text-xs text-left border-collapse">
              <thead>
                <tr className="border-b border-[#E2E8F0] text-[#64748B]">
                  <th className="py-1.5 pr-3">Row</th>
                  <th className="py-1.5 pr-3">Status</th>
                  <th className="py-1.5 pr-3">Question ID</th>
                  <th className="py-1.5 pr-3">Difficulty</th>
                  <th className="py-1.5">Notes / Error</th>
                </tr>
              </thead>
              <tbody>
                {confirmSummary.results.map(res => (
                  <tr key={res.index} className="border-b border-[#F1F5F9]">
                    <td className="py-2 pr-3 font-mono">#{res.index + 1}</td>
                    <td className="py-2 pr-3">
                      {res.status === 'saved' ? (
                        <span className="px-2 py-0.5 rounded bg-[#E6F5F3] text-[#168477] font-semibold">
                          Saved
                        </span>
                      ) : (
                        <span className="px-2 py-0.5 rounded bg-[#FDF2F2] text-[#C44747] font-semibold">
                          Failed
                        </span>
                      )}
                    </td>
                    <td className="py-2 pr-3 font-mono font-semibold text-[#192B45]">
                      {res.question_id || '-'}
                    </td>
                    <td className="py-2 pr-3 font-mono">{res.difficulty_label || '-'}</td>
                    <td className="py-2">
                      {res.is_duplicate_cluster && (
                        <span className="inline-block mr-2 px-2 py-0.5 rounded bg-[#FDF6EC] border border-[#F5D6A5] text-[#D99532] font-semibold">
                          Similar concept detected
                        </span>
                      )}
                      {res.error && <span className="text-[#C44747]">{res.error}</span>}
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
          <div className="flex flex-wrap items-center justify-between gap-3 bg-white border border-[#E2E8F0] rounded-xl px-5 py-3 shadow-subtle">
            <div className="flex items-center gap-3">
              <button
                type="button"
                onClick={toggleSelectAll}
                className="px-3 py-1.5 text-xs font-medium rounded-lg border border-[#CBD5E1] hover:bg-[#F8FAFC] text-[#192B45]"
              >
                {rows.every(r => r.selected) ? 'Deselect All' : 'Select All'}
              </button>
              <button
                type="button"
                onClick={addBlankRow}
                className="px-3 py-1.5 text-xs font-medium rounded-lg border border-[#CBD5E1] hover:bg-[#F8FAFC] text-[#192B45] inline-flex items-center gap-1"
              >
                <Plus className="w-3.5 h-3.5" />
                Add Blank Question
              </button>
            </div>
            <span className="text-xs font-mono text-[#64748B]">
              {selectedRows.length} selected | {readyRows.length} ready | {missingCount} missing required fields
            </span>
          </div>

          {rows.map((row, idx) => {
            const ready = isRowReady(row)
            return (
              <div
                key={row.temp_id}
                className={`bg-white border rounded-xl p-5 shadow-subtle space-y-4 ${
                  row.confirmStatus === 'saved'
                    ? 'border-[#A7DCD6] bg-[#E6F5F3]/20'
                    : !ready && row.selected
                    ? 'border-[#F5D6A5]'
                    : 'border-[#E2E8F0]'
                }`}
              >
                {/* Row Top Bar */}
                <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[#F1F5F9] pb-3">
                  <div className="flex flex-wrap items-center gap-2.5">
                    <input
                      type="checkbox"
                      checked={row.selected}
                      onChange={e => updateRow(row.temp_id, { selected: e.target.checked })}
                      className="w-4 h-4 accent-[#465CC8]"
                    />
                    <span className="text-xs font-mono font-bold text-[#192B45]">
                      Item #{idx + 1} (Page {row.source_page})
                    </span>
                    {confidenceBadge(row.confidence)}
                    {(row.needs_review || !ready) && row.confirmStatus !== 'saved' && (
                      <span className="text-[10px] font-semibold px-2 py-0.5 rounded bg-[#FDF6EC] border border-[#F5D6A5] text-[#D99532] inline-flex items-center gap-1">
                        <AlertTriangle className="w-3 h-3" />
                        Needs Review
                      </span>
                    )}
                    {row.confirmStatus === 'saved' && (
                      <span className="text-[10px] font-mono font-semibold px-2 py-0.5 rounded bg-[#E6F5F3] border border-[#A7DCD6] text-[#168477]">
                        Saved as {row.confirmQuestionId}
                      </span>
                    )}
                  </div>

                  <div className="flex items-center gap-2">
                    {idx > 0 && (
                      <button
                        type="button"
                        onClick={() => mergeWithAbove(idx)}
                        className="px-2.5 py-1 text-[11px] font-medium rounded border border-[#E2E8F0] hover:bg-[#F8FAFC] text-[#64748B] hover:text-[#192B45] inline-flex items-center gap-1"
                        title="Append this text to the previous question"
                      >
                        <ArrowUp className="w-3 h-3" />
                        Merge with above
                      </button>
                    )}
                    <button
                      type="button"
                      onClick={() => deleteRow(row.temp_id)}
                      className="px-2.5 py-1 text-[11px] font-medium rounded border border-[#F5C2C2] hover:bg-[#FDF2F2] text-[#C44747] inline-flex items-center gap-1"
                    >
                      <Trash2 className="w-3 h-3" />
                      Delete
                    </button>
                  </div>
                </div>

                {/* Main Split: Crop Preview + Editable Fields */}
                <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
                  <div className="lg:col-span-4 space-y-2">
                    <div className="text-[11px] font-semibold text-[#64748B]">
                      Original Scan Crop
                    </div>
                    {row.crop_image ? (
                      <div className="relative group border border-[#E2E8F0] rounded-lg overflow-hidden bg-[#F8FAFC]">
                        <img
                          src={row.crop_image}
                          alt={`Question ${idx + 1} crop`}
                          className="w-full max-h-40 object-contain cursor-zoom-in"
                          onClick={() => setLightboxImage(row.crop_image)}
                        />
                        <button
                          type="button"
                          onClick={() => setLightboxImage(row.crop_image)}
                          className="absolute top-2 right-2 p-1.5 rounded bg-white/90 border border-[#E2E8F0] text-[#192B45] shadow-subtle opacity-80 group-hover:opacity-100"
                          title="Expand crop"
                        >
                          <Maximize2 className="w-3.5 h-3.5" />
                        </button>
                      </div>
                    ) : (
                      <div className="h-24 border border-dashed border-[#CBD5E1] rounded-lg flex items-center justify-center text-[11px] text-[#94A3B8]">
                        No crop image
                      </div>
                    )}

                    {(row.warnings.length > 0 || row.unsupportedMarkNote || row.confirmError) && (
                      <ul className="space-y-1 text-[11px] text-[#D99532] bg-[#FDF6EC] border border-[#F5D6A5] rounded-lg p-2.5">
                        {row.unsupportedMarkNote && (
                          <li className="font-semibold text-[#C44747]">
                            {row.unsupportedMarkNote}
                          </li>
                        )}
                        {row.confirmError && (
                          <li className="font-semibold text-[#C44747]">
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
                      <label className="block text-[11px] font-semibold text-[#192B45] mb-1">
                        Question Text *
                      </label>
                      <textarea
                        rows={3}
                        value={row.text}
                        onChange={e => updateRow(row.temp_id, { text: e.target.value })}
                        className="w-full px-3 py-2 text-xs bg-white border border-[#CBD5E1] rounded-lg focus:outline-none focus:border-[#465CC8] resize-y"
                      />
                    </div>

                    <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                      <div>
                        <label className="block text-[11px] font-semibold text-[#192B45] mb-1">
                          Module *
                        </label>
                        <select
                          value={row.module_no ?? ''}
                          onChange={e =>
                            updateRow(row.temp_id, {
                              module_no: e.target.value ? Number(e.target.value) : null,
                            })
                          }
                          className="w-full px-2.5 py-1.5 text-xs bg-white border border-[#CBD5E1] rounded-lg"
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
                        <label className="block text-[11px] font-semibold text-[#192B45] mb-1">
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
                          className="w-full px-2.5 py-1.5 text-xs bg-white border border-[#CBD5E1] rounded-lg"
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
                        <label className="block text-[11px] font-semibold text-[#192B45] mb-1">
                          CO *
                        </label>
                        <select
                          value={row.co ?? ''}
                          onChange={e =>
                            updateRow(row.temp_id, {
                              co: e.target.value || null,
                            })
                          }
                          className="w-full px-2.5 py-1.5 text-xs bg-white border border-[#CBD5E1] rounded-lg"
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
                        <label className="block text-[11px] font-semibold text-[#192B45] mb-1">
                          Bloom *
                        </label>
                        <select
                          value={row.bloom ?? ''}
                          onChange={e =>
                            updateRow(row.temp_id, {
                              bloom: e.target.value || null,
                            })
                          }
                          className="w-full px-2.5 py-1.5 text-xs bg-white border border-[#CBD5E1] rounded-lg"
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
                        <label className="block text-[11px] font-semibold text-[#192B45] mb-1">
                          Setter ID *
                        </label>
                        <input
                          type="text"
                          value={row.setter_id ?? ''}
                          onChange={e =>
                            updateRow(row.temp_id, { setter_id: e.target.value || null })
                          }
                          placeholder="SETTER_SHARMA"
                          className="w-full px-2.5 py-1.5 text-xs font-mono bg-white border border-[#CBD5E1] rounded-lg"
                        />
                      </div>

                      <div>
                        <label className="block text-[11px] font-semibold text-[#192B45] mb-1">
                          PO Tags (optional, comma-separated)
                        </label>
                        <input
                          type="text"
                          value={row.poTagsInput}
                          onChange={e =>
                            updateRow(row.temp_id, { poTagsInput: e.target.value })
                          }
                          placeholder="PO1, PO2"
                          className="w-full px-2.5 py-1.5 text-xs font-mono bg-white border border-[#CBD5E1] rounded-lg"
                        />
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            )
          })}

          {/* Sticky Footer Validation & Confirm Bar */}
          <div className="sticky bottom-3 z-30 bg-white border border-[#CBD5E1] rounded-xl px-5 py-3.5 shadow-subtle flex flex-wrap items-center justify-between gap-4">
            <div className="text-xs text-[#192B45] font-medium">
              <span className="font-mono font-semibold">{selectedRows.length}</span> selected |{' '}
              <span className="font-mono font-semibold text-[#168477]">{readyRows.length}</span> ready |{' '}
              <span className="font-mono font-semibold text-[#D99532]">{missingCount}</span> missing required fields
              {confirmError && (
                <span className="ml-3 text-[#C44747] font-semibold">{confirmError}</span>
              )}
            </div>

            <button
              type="button"
              onClick={handleConfirm}
              disabled={confirming || readyRows.length === 0}
              className="px-5 py-2.5 rounded-lg bg-[#168477] hover:bg-[#126B61] disabled:bg-[#94A3B8] text-white text-xs font-semibold transition flex items-center gap-2 shadow-subtle"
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
          </div>
        </div>
      )}

      {/* Lightbox Modal for Crop Inspection */}
      {lightboxImage && (
        <div
          className="fixed inset-0 z-50 bg-black/70 flex items-center justify-center p-4"
          onClick={() => setLightboxImage(null)}
        >
          <div
            className="bg-white rounded-xl max-w-4xl w-full p-4 space-y-3"
            onClick={e => e.stopPropagation()}
          >
            <div className="flex items-center justify-between border-b border-[#E2E8F0] pb-2">
              <span className="text-xs font-bold text-[#192B45]">Original Scan Crop</span>
              <button
                type="button"
                onClick={() => setLightboxImage(null)}
                className="p-1 rounded hover:bg-[#F1F5F9] text-[#64748B]"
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
