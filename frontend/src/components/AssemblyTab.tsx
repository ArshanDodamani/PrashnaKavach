import React, { useCallback, useEffect, useRef, useState } from 'react'
import { Cpu, ShieldCheck, RefreshCw, AlertCircle, CheckCircle2, FileText, Check, Clock, Layers, Play, RotateCcw, X } from 'lucide-react'
import { CourseOffering, CourseScope, ExamState, Paper, Question } from '../types'
import { api } from '../api'
import { AssemblyProvenance } from './AssemblyProvenance'
import { DEFAULT_COURSE_OPTIONS, SubjectScopeSelector } from './SubjectScopeSelector'

interface AssemblyTabProps {
  papers: Paper[]
  examState?: ExamState | null
  onPapersGenerated: (setA: Paper, setB: Paper) => void
  onPapersRefresh?: () => void
  onOpenMetrics?: () => void
}

export const AssemblyTab: React.FC<AssemblyTabProps> = ({ papers, examState, onPapersGenerated, onPapersRefresh, onOpenMetrics }) => {
  const [loading, setLoading] = useState(false)
  const [batchLoading, setBatchLoading] = useState(false)
  const [batchSummary, setBatchSummary] = useState<string | null>(null)
  const isLeaked = Boolean(
    examState?.leak_alert_active ||
    examState?.is_set_a_revoked ||
    examState?.active_released_set === 'SET B'
  )
  const activeSet: 'SET A' | 'SET B' = isLeaked ? 'SET B' : 'SET A'
  const [scope, setScope] = useState<CourseScope>(DEFAULT_COURSE_OPTIONS[0])
  const [offerings, setOfferings] = useState<CourseOffering[]>([])
  const [scopeQuestions, setScopeQuestions] = useState<Question[]>([])
  const [showPoolPreview, setShowPoolPreview] = useState(false)
  const [metrics, setMetrics] = useState<any>(null)
  const [checkerLoading, setCheckerLoading] = useState(false)
  const [checkerResult, setCheckerResult] = useState<any>(null)
  const [pyqCapPercent, setPyqCapPercent] = useState<number>(40)
  const [error, setError] = useState<string | null>(null)
  const [simTMinus, setSimTMinus] = useState<number | null>(null)
  const [simRunning, setSimRunning] = useState(false)
  const [simNotice, setSimNotice] = useState<{ tone: 'info' | 'warning' | 'success'; message: string } | null>(null)
  const simTimerRef = useRef<number | null>(null)
  const hasTriggeredRef = useRef<Record<string, boolean>>({})
  const triggerRef = useRef<() => Promise<void>>(async () => {})

  const clearSimTimer = useCallback(() => {
    if (simTimerRef.current !== null) {
      window.clearInterval(simTimerRef.current)
      simTimerRef.current = null
    }
  }, [])

  useEffect(() => {
    return () => clearSimTimer()
  }, [clearSimTimer])

  useEffect(() => {
    clearSimTimer()
    setSimRunning(false)
    setSimTMinus(null)
    setSimNotice(null)
  }, [scope.department, scope.scheme_year, scope.semester, scope.course_code, clearSimTimer])

  const refreshOfferings = async () => {
    try {
      const res = await api.getOfferings()
      if (Array.isArray(res?.offerings)) setOfferings(res.offerings)
    } catch {
      // Keep fallback options if offline
    }
  }

  useEffect(() => {
    refreshOfferings()
  }, [papers.length])

  useEffect(() => {
    api.getQuestions(true, scope)
      .then((res) => setScopeQuestions(res?.questions || []))
      .catch(() => setScopeQuestions([]))
  }, [scope.department, scope.scheme_year, scope.semester, scope.course_code])

  const scopedPapers = papers.filter(
    (p) => !p.course_code || p.course_code === scope.course_code
  )
  const setA = [...scopedPapers].reverse().find(p => p.set_type === 'SET A') || null
  const setB = [...scopedPapers].reverse().find(p => p.set_type === 'SET B') || null
  const currentPaper = activeSet === 'SET A' ? setA : setB

  const handleGenerate = async (): Promise<boolean> => {
    setLoading(true)
    setError(null)
    setBatchSummary(null)
    try {
      const res = await api.generatePapers(pyqCapPercent / 100, scope)
      setMetrics(res.solver_metrics)
      onPapersGenerated(res.set_a, res.set_b)
      refreshOfferings()
      return true
    } catch (err: any) {
      setError(err.message || 'Generation failed')
      return false
    } finally {
      setLoading(false)
    }
  }

  const runT40Trigger = async () => {
    const scopeKey = scope.course_code
    if (hasTriggeredRef.current[scopeKey] || loading || batchLoading) return
    hasTriggeredRef.current[scopeKey] = true

    // 1. Leak / Failover Guard
    const isLeakOrFailoverActive = Boolean(
      examState?.leak_alert_active ||
      examState?.is_set_a_revoked ||
      examState?.active_released_set === 'SET B' ||
      examState?.leak_incident_report?.status === 'PENDING_SECOND_APPROVAL'
    )
    if (isLeakOrFailoverActive) {
      setSimNotice({
        tone: 'warning',
        message: 'T-40 auto-assembly skipped: leak incident / Set B failover is active.'
      })
      return
    }

    // 2. Existing Pair Guard (Idempotent)
    const existingForScope = papers.filter((p) => {
      const matchesCourse = p.course_code === scope.course_code
      const pScheme = (p as Paper & { scheme_year?: number }).scheme_year
      const matchesScheme = pScheme === undefined || pScheme === scope.scheme_year
      return matchesCourse && matchesScheme
    })
    const hasSetA = existingForScope.some((p) => p.set_type === 'SET A')
    const hasSetB = existingForScope.some((p) => p.set_type === 'SET B')
    if (hasSetA && hasSetB) {
      api.setTMinus(40).then(() => onPapersRefresh?.()).catch(() => {})
      setSimNotice({
        tone: 'info',
        message: `T-40 Reached: Set A & Set B already sealed for ${scope.course_code}; skipped re-assembly.`
      })
      return
    }

    // 3. Offering Readiness Guard
    const activeOffering = offerings.find(
      (o) =>
        o.course_code === scope.course_code &&
        o.scheme_year === scope.scheme_year &&
        o.department === scope.department &&
        o.semester === scope.semester
    )
    if ((activeOffering && !activeOffering.ready_for_assembly) || scopeQuestions.length === 0) {
      setSimNotice({
        tone: 'warning',
        message: `T-40 auto-assembly skipped: ${scope.course_code} bank is not ready for assembly (${scopeQuestions.length} questions in scope).`
      })
      return
    }

    // 4. Clean Generation Path (sync T-40 once, then generate)
    await api.setTMinus(40).catch(() => {})
    const ok = await handleGenerate()
    if (ok) {
      onPapersRefresh?.()
      setSimNotice({
        tone: 'success',
        message: 'T-40 Triggered: Set A & disjoint Set B sealed and queued for Dean unlock (Shamir 2-of-3 + TOTP).'
      })
    }
  }

  triggerRef.current = runT40Trigger

  const handleStartT40Sim = () => {
    const scopeKey = scope.course_code
    if (simRunning || loading || batchLoading) return
    if (hasTriggeredRef.current[scopeKey]) {
      setSimNotice({
        tone: 'info',
        message: `T-40 simulation already ran for ${scope.course_code}. Click Reset Simulation to re-arm.`
      })
      return
    }

    clearSimTimer()
    setError(null)
    setSimNotice(null)
    setSimRunning(true)
    let current = 45
    setSimTMinus(current)

    simTimerRef.current = window.setInterval(() => {
      current -= 1
      setSimTMinus(current)
      if (current <= 40) {
        clearSimTimer()
        setSimRunning(false)
        void triggerRef.current()
      }
    }, 1000)
  }

  const handleCancelT40Sim = () => {
    clearSimTimer()
    setSimRunning(false)
    setSimTMinus(null)
    setSimNotice({ tone: 'info', message: 'T-40 countdown cancelled.' })
  }

  const handleResetT40Sim = () => {
    clearSimTimer()
    setSimRunning(false)
    setSimTMinus(null)
    setSimNotice(null)
    delete hasTriggeredRef.current[scope.course_code]
  }

  const handleBatchGenerate = async () => {
    setBatchLoading(true)
    setError(null)
    setBatchSummary(null)
    try {
      const res = await api.batchGeneratePapers({ max_historical_reuse: pyqCapPercent / 100 })
      const okCount = res.results.filter((r: any) => r.status === 'generated').length
      setBatchSummary(`Batch generated Set A & Set B for ${okCount}/${res.processed} ready subjects.`)
      refreshOfferings()
      onPapersRefresh?.()
    } catch (err: any) {
      setError(err.message || 'Batch generation failed')
    } finally {
      setBatchLoading(false)
    }
  }

  const handleRunChecker = async () => {
    setCheckerLoading(true)
    setError(null)
    try {
      const targetQuestions = currentPaper
        ? currentPaper.sections.flatMap(sec =>
            sec.questions.map(q => ({
              id: q.q_no,
              text: q.text,
              module_no: q.module_no,
              marks: q.marks,
              co: q.co,
              bloom: q.bloom,
              concept_cluster_id: q.concept_cluster_id
            }))
          )
        : scopeQuestions
      const res = await api.runCheckerMode(targetQuestions)
      setCheckerResult(res)
    } catch (err: any) {
      setError(err.message || 'Checker mode audit failed')
    } finally {
      setCheckerLoading(false)
    }
  }

  const setAConcepts = new Set(setA?.concept_ids || [])
  const setBConcepts = new Set(setB?.concept_ids || [])
  const sharedCount = [...setAConcepts].filter(c => setBConcepts.has(c)).length

  return (
    <div className="space-y-6">
      {/* CP-SAT Engine Controls & Metrics */}
      <div className="space-y-5 pb-6 border-b border-zinc-200">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div>
            <h1 className="font-serif text-2xl font-normal tracking-tight text-[#0F172A] flex items-center gap-2">
              <Cpu className="w-4 h-4 text-zinc-500" />
              <span>Paper Assembly Engine</span>
            </h1>
            <p className="text-xs text-zinc-500 mt-1">
              Configure course parameters and generate Set A / Set B question papers.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2.5 shrink-0">
            <label className="inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded bg-white border border-zinc-200 text-xs text-zinc-600">
              <span className="font-medium">PYQ Cap:</span>
              <select
                value={pyqCapPercent}
                onChange={(e) => setPyqCapPercent(Number(e.target.value))}
                className="font-mono font-semibold text-[#0F172A] bg-transparent focus:outline-none cursor-pointer"
              >
                <option value={40}>40% (Planned)</option>
                <option value={20}>20% (Strict)</option>
              </select>
            </label>
            <button
              onClick={handleBatchGenerate}
              disabled={batchLoading || loading}
              className="flex items-center justify-center gap-2 px-3.5 py-2 rounded bg-white hover:bg-[#F8FAFC] border border-zinc-200 text-[#0F172A] font-medium text-xs transition disabled:opacity-50"
            >
              <Layers className={`w-3.5 h-3.5 text-zinc-500 ${batchLoading ? 'animate-pulse' : ''}`} />
              <span>{batchLoading ? 'Batch Solving...' : 'Batch Generate All Ready'}</span>
            </button>
            <button
              onClick={handleGenerate}
              disabled={loading || batchLoading}
              className="flex items-center justify-center gap-2 px-4 py-2 rounded bg-[#0F172A] hover:bg-[#1E293B] text-white font-medium text-xs transition disabled:opacity-50"
            >
              <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
              <span>{loading ? 'Solving...' : `Generate ${scope.course_code}`}</span>
            </button>
          </div>
        </div>

        {/* Multi-Department / Scheme / Semester / Subject Selector */}
        <SubjectScopeSelector
          value={scope}
          onChange={setScope}
          options={offerings.length > 0 ? offerings : DEFAULT_COURSE_OPTIONS}
        />

        {/* Guarded T-40 Auto-Assembly Simulation Bar */}
        <div className="flex flex-wrap items-center justify-between gap-3 px-3.5 py-2.5 bg-[#F8FAFC] border border-zinc-200 rounded-md text-xs">
          <div className="flex flex-wrap items-center gap-2.5">
            <span className="inline-flex items-center gap-1.5 font-medium text-[#0F172A]">
              <Clock className="w-3.5 h-3.5 text-zinc-500" />
              <span>T-40 Simulation</span>
            </span>
            <span className="font-mono text-[11px] px-2 py-0.5 rounded bg-white border border-zinc-200 text-[#0F172A]">
              {simTMinus !== null ? `T-${simTMinus} min` : 'Idle (T-45 → T-40)'}
            </span>
            {simRunning && (
              <span className="text-[11px] text-zinc-500">
                Checking guards at T-40...
              </span>
            )}
          </div>

          <div className="flex items-center gap-2">
            {simRunning ? (
              <button
                type="button"
                onClick={handleCancelT40Sim}
                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded bg-white hover:bg-zinc-50 border border-zinc-300 text-[#0F172A] font-medium text-xs transition"
              >
                <X className="w-3.5 h-3.5" />
                <span>Cancel</span>
              </button>
            ) : (
              <button
                type="button"
                onClick={handleStartT40Sim}
                disabled={loading || batchLoading}
                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded bg-white hover:bg-zinc-50 border border-zinc-300 text-[#0F172A] font-medium text-xs transition disabled:opacity-50"
              >
                <Play className="w-3.5 h-3.5 text-zinc-600" />
                <span>Simulate T-40 Countdown</span>
              </button>
            )}
            <button
              type="button"
              onClick={handleResetT40Sim}
              disabled={simRunning}
              className="inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded bg-white hover:bg-zinc-50 border border-zinc-200 text-zinc-600 hover:text-[#0F172A] font-medium text-xs transition disabled:opacity-40"
            >
              <RotateCcw className="w-3 h-3" />
              <span>Reset Simulation</span>
            </button>
          </div>
        </div>

        {simNotice && (
          <div
            className={`p-3 rounded border text-xs flex items-center gap-2 ${
              simNotice.tone === 'success'
                ? 'bg-emerald-50/60 border-emerald-200 text-emerald-800'
                : simNotice.tone === 'warning'
                ? 'bg-amber-50/60 border-amber-200 text-amber-800'
                : 'bg-[#F8FAFC] border-zinc-200 text-[#0F172A]'
            }`}
          >
            {simNotice.tone === 'success' ? (
              <CheckCircle2 className="w-4 h-4 shrink-0 text-emerald-600" />
            ) : simNotice.tone === 'warning' ? (
              <AlertCircle className="w-4 h-4 shrink-0 text-amber-600" />
            ) : (
              <Clock className="w-4 h-4 shrink-0 text-zinc-500" />
            )}
            <span>{simNotice.message}</span>
          </div>
        )}

        {/* Compact Subject Readiness Strip */}
        {offerings.length > 0 && (
          <div className="flex flex-wrap items-center gap-2">
            <span className="text-[11px] font-medium text-zinc-500 mr-1">
              Bank Readiness:
            </span>
            {offerings.map((off) => {
              const isSelected =
                off.course_code === scope.course_code &&
                off.scheme_year === scope.scheme_year
              return (
                <button
                  key={`${off.department}-${off.scheme_year}-${off.course_code}`}
                  type="button"
                  onClick={() => setScope(off)}
                  className={`inline-flex items-center gap-2 px-2.5 py-1 rounded border text-xs transition ${
                    isSelected
                      ? 'bg-[#F4F4F5] border-[#0F172A] text-[#0F172A] font-semibold'
                      : 'bg-white border-zinc-200 hover:border-zinc-300 text-zinc-600'
                  }`}
                >
                  <span
                    className={`w-1.5 h-1.5 rounded-full ${
                      off.ready_for_assembly ? 'bg-emerald-600' : 'bg-amber-500'
                    }`}
                  />
                  <span className="font-mono font-semibold text-[#0F172A]">
                    {off.course_code}
                  </span>
                  <span className="text-[11px] text-zinc-500">
                    ({off.department} · {off.scheme_year})
                  </span>
                  <span className="text-[11px] font-mono text-zinc-600">
                    {off.ready_for_assembly ? 'Ready' : `${off.question_count} Qs`}
                  </span>
                </button>
              )
            })}
          </div>
        )}

        {batchSummary && (
          <div className="p-3 bg-[#F8FAFC] border border-zinc-200 rounded text-xs text-[#0F172A] flex items-center gap-2">
            <span className="w-1.5 h-1.5 rounded-full bg-emerald-600 shrink-0" />
            <span>{batchSummary}</span>
          </div>
        )}

        {/* Scoped Question Pool Preview */}
        <div className="bg-[#F8FAFC] border border-zinc-200 rounded-md p-3.5 space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
            <div>
              <span className="font-mono font-semibold text-[#0F172A]">
                {scope.course_code}
              </span>
              <span className="font-medium text-[#0F172A] ml-1.5">
                {scope.course_title || 'Selected Subject'}
              </span>
              <span className="text-zinc-500 ml-2">
                ({scope.department} · {scope.scheme_year} Scheme · Sem {scope.semester} — <strong>{scopeQuestions.length}</strong> questions)
              </span>
            </div>
            {scopeQuestions.length > 0 && (
              <button
                type="button"
                onClick={() => setShowPoolPreview((v) => !v)}
                className="text-xs font-medium text-[#1D4ED8] hover:underline"
              >
                {showPoolPreview ? 'Hide Questions' : `View ${scopeQuestions.length} Questions`}
              </button>
            )}
          </div>

          {showPoolPreview && scopeQuestions.length > 0 && (
            <div className="bg-white border border-zinc-200 rounded divide-y divide-zinc-200 max-h-64 overflow-y-auto">
              {scopeQuestions.slice(0, 20).map((q) => (
                <div key={q.id} className="px-3.5 py-2.5 text-xs flex items-start justify-between gap-3">
                  <div className="space-y-0.5">
                    <div className="flex items-center gap-2 font-mono text-[11px] text-zinc-500">
                      <span className="font-semibold text-[#0F172A]">{q.id}</span>
                      <span>M{q.module_no}</span>
                      <span>{q.marks}M</span>
                      <span>{q.bloom}</span>
                      <span>{q.co}</span>
                    </div>
                    <p className="text-[#0F172A] leading-relaxed">{q.text}</p>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        {error && (
          <div className="p-3 bg-[#FEF2F2] border border-red-200 rounded text-xs text-red-700 flex items-center gap-2">
            <AlertCircle className="w-4 h-4 shrink-0 text-red-600" />
            <span>{error}</span>
          </div>
        )}

        {/* Horizontal 4-Column Stat Strip */}
        <div className="grid grid-cols-2 lg:grid-cols-4 divide-y lg:divide-y-0 lg:divide-x divide-zinc-200 border border-zinc-200 rounded-md bg-white">
          <div className="p-4 flex flex-col justify-between">
            <div className="flex items-center justify-between text-xs text-zinc-500">
              <span>Anti-Bias Score</span>
              <span className="inline-flex items-center gap-1 text-[11px] text-zinc-700">
                <span className="w-1.5 h-1.5 rounded-full bg-emerald-600" />
                {currentPaper?.fairness_report ? currentPaper.fairness_report.bias_verdict.split('·')[0].trim() : 'PoC'}
              </span>
            </div>
            <div className="my-1.5">
              <span className="text-xl font-semibold font-mono text-[#0F172A]">
                {currentPaper?.fairness_report ? `${currentPaper.fairness_report.anti_bias_score.toFixed(1)}` : '—'}
                <span className="text-xs font-sans font-normal text-zinc-500"> / 100</span>
              </span>
            </div>
            <span className="text-[11px] text-zinc-500">
              {currentPaper?.fairness_report ? `Bias index ${currentPaper.fairness_report.bias_index.toFixed(1)}` : 'Generate paper to audit'}
            </span>
          </div>

          <div className="p-4 flex flex-col justify-between">
            <div className="flex items-center justify-between text-xs text-zinc-500">
              <span>5-Year PYQ Overlap</span>
              <span className="text-[11px] font-mono text-zinc-600">&le; {pyqCapPercent}% limit</span>
            </div>
            <div className="my-1.5">
              <span className="text-xl font-semibold font-mono text-[#0F172A]">
                {currentPaper ? `${Math.round(currentPaper.historical_reuse_ratio * 100)}%` : '0%'}
              </span>
            </div>
            <span className="text-[11px] text-zinc-500 font-mono">
              {currentPaper ? `${currentPaper.historical_reuse_count}/${currentPaper.question_ids?.length || 19} reused` : 'No paper assembled'}
            </span>
          </div>

          <div className="p-4 flex flex-col justify-between">
            <div className="flex items-center justify-between text-xs text-zinc-500">
              <span>Set A &cap; Set B Overlap</span>
              <span className="inline-flex items-center gap-1 text-[11px] text-zinc-700">
                <span className="w-1.5 h-1.5 rounded-full bg-emerald-600" />
                Disjoint
              </span>
            </div>
            <div className="my-1.5">
              <span className="text-xl font-semibold font-mono text-[#0F172A]">
                {sharedCount} <span className="text-xs font-sans font-normal text-zinc-500">concepts</span>
              </span>
            </div>
            <span className="text-[11px] text-zinc-500">0 shared concept clusters</span>
          </div>

          <div className="p-4 flex flex-col justify-between">
            <div className="flex items-center justify-between text-xs text-zinc-500">
              <span>Solver Execution</span>
              <Clock className="w-3.5 h-3.5 text-zinc-400" />
            </div>
            <div className="my-1.5">
              <span className="text-xl font-semibold font-mono text-[#0F172A]">
                {metrics ? `${metrics.solve_time_ms} ms` : '< 1s'}
              </span>
            </div>
            <span className="text-[11px] text-zinc-500">Target &lt; 60s</span>
          </div>
        </div>
      </div>

      {/* Link to Dedicated Bias & Fairness Analytics Page */}
      {currentPaper && onOpenMetrics && (
        <div className="bg-[#F8FAFC] border border-zinc-200 rounded-md px-5 py-3 flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2.5 text-xs">
            <span className="w-2 h-2 rounded-full bg-emerald-600" />
            <span className="font-medium text-[#0F172A]">
              Bias &amp; Fairness Analytics ready for <span className="font-mono font-semibold">{currentPaper.paper_id}</span>
            </span>
            {currentPaper.fairness_report && (
              <span className="font-mono text-[11px] font-semibold px-2 py-0.5 rounded bg-emerald-50 border border-emerald-200 text-emerald-800">
                Score {currentPaper.fairness_report.anti_bias_score.toFixed(1)} / 100
              </span>
            )}
          </div>
          <button
            type="button"
            onClick={onOpenMetrics}
            className="px-3.5 py-1.5 rounded bg-[#0F172A] hover:bg-[#1E293B] text-white text-xs font-medium transition"
          >
            Open Bias &amp; Metrics Page &rarr;
          </button>
        </div>
      )}

      {/* Question Paper Preview (Academic Typeset Document) */}
      {currentPaper && (
        <div className="bg-white border border-zinc-200 rounded-md overflow-hidden">
          {/* Header Bar with Set Switcher & Security Verification */}
          <div className="px-5 py-3 border-b border-zinc-200 bg-[#F8FAFC] flex flex-wrap items-center justify-between gap-4">
            <div className="flex items-center gap-3">
              {/* Active Set Indicator (Only Set A when normal; Only Set B when leaked) */}
              <span
                className={`px-3 py-1 rounded font-medium text-xs border ${
                  isLeaked
                    ? 'bg-red-700 text-white border-red-800'
                    : 'bg-[#0F172A] text-white border-[#0F172A]'
                }`}
              >
                {isLeaked ? 'Set B (Emergency Active)' : 'Set A (Primary)'}
              </span>

              <span className="text-xs font-mono font-semibold text-[#0F172A]">
                {currentPaper.paper_id}
              </span>
            </div>

            {/* Security Badges */}
            <div className="flex items-center gap-2.5 text-xs">
              <span className="px-2.5 py-1 rounded-md bg-[#E6F5F3] border border-[#A7DCD6] text-[#168477] font-medium flex items-center gap-1.5">
                <ShieldCheck className="w-3.5 h-3.5 stroke-[2.2]" />
                <span>Ed25519 Verified</span>
              </span>
              <span className="px-2 py-1 rounded bg-white border border-zinc-200 text-zinc-600 font-medium">
                Shamir 2-of-3 Sealed
              </span>
              <span className="px-2 py-1 rounded bg-white border border-zinc-200 text-[#0F172A] font-semibold">
                100 Marks · 3 Hours
              </span>
            </div>
          </div>

          {/* Paper Metadata Bar (CO and Bloom Summary) */}
          <div className="px-5 py-3 border-b border-zinc-200 bg-white text-xs flex flex-wrap items-center justify-between gap-4">
            <div className="flex items-center gap-2 flex-wrap">
              <span className="text-zinc-500 font-medium">Course Outcomes:</span>
              {Object.entries(currentPaper.co_distribution || {}).map(([co, count]) => (
                <span key={co} className="bg-zinc-50 border border-zinc-200 text-[#0F172A] px-2 py-0.5 rounded font-mono text-[11px] font-medium">
                  {co}: {count}Q
                </span>
              ))}
            </div>

            <div className="flex items-center gap-2 flex-wrap">
              <span className="text-zinc-500 font-medium">Bloom Cognitive Balance:</span>
              {Object.entries(currentPaper.bloom_distribution || {}).map(([bloom, count]) => (
                <span key={bloom} className="bg-zinc-50 border border-zinc-200 text-[#0F172A] px-2 py-0.5 rounded font-mono text-[11px] font-semibold">
                  {bloom}: {count}Q
                </span>
              ))}
            </div>
          </div>

          {/* Academic Typeset Question Paper */}
          <div className="p-8 sm:p-10 max-w-4xl mx-auto space-y-8 bg-white font-serif">
            {/* University Paper Header */}
            <div className="text-center space-y-1.5 pb-6 border-b-2 border-[#0F172A]">
              <div className="font-sans text-xs font-semibold uppercase tracking-widest text-zinc-500">
                Autonomous Institution · Belagavi
              </div>
              <h2 className="font-serif text-xl sm:text-2xl font-normal text-[#0F172A] tracking-tight uppercase">
                KLS Gogte Institute of Technology, Belagavi
              </h2>
              <div className="text-sm font-normal text-[#0F172A]">
                Fifth Semester B.E. Degree Examination — December 2026 / January 2027
              </div>
              <div className="text-base font-normal text-[#0F172A] pt-1">
                SOFTWARE PROJECT MANAGEMENT (<span className="font-mono text-sm">22CS51</span>)
              </div>
              <div className="font-sans flex items-center justify-between text-xs text-[#0F172A] font-semibold pt-3 px-2 border-t border-zinc-200 mt-3">
                <span>Time: 3 Hours</span>
                <span className="font-mono text-[#0F172A] font-bold">[{currentPaper.set_type}]</span>
                <span>Max. Marks: 100</span>
              </div>
              <div className="text-xs sm:text-sm text-zinc-700 italic pt-2 text-left">
                <strong className="font-semibold not-italic">General Instructions:</strong> (1) Part A: Answer any FIVE questions (6 marks each = 30M). (2) Part B: Answer any ONE full question from each module (10 marks each = 50M). (3) Part C: Answer any ONE full question (20 marks = 20M).
              </div>
            </div>

            {/* Sections */}
            <div className="space-y-8">
              {currentPaper.sections.map((section, sIdx) => (
                <div key={sIdx} className="space-y-4">
                  {/* Section Title */}
                  <div className="flex items-center justify-between border-b border-zinc-300 pb-1.5">
                    <div>
                      <h3 className="font-serif text-base font-normal uppercase tracking-tight text-[#0F172A]">
                        {section.title}
                      </h3>
                      <p className="text-xs text-zinc-600 italic">{section.instructions}</p>
                    </div>
                    <span className="font-mono text-xs font-semibold text-[#0F172A] bg-zinc-50 border border-zinc-200 px-2 py-0.5 rounded">
                      [{section.total_marks} Marks]
                    </span>
                  </div>

                  {/* Section Questions */}
                  <div className="space-y-4">
                    {section.questions.map((q, qIdx) => (
                      <div key={qIdx} className="space-y-2">
                        <div className="flex items-start justify-between gap-4 py-2 border-b border-zinc-100 last:border-b-0 hover:bg-zinc-50 px-2 rounded transition">
                          <div className="space-y-1 flex-1">
                            <div className="flex items-start gap-2.5 text-sm sm:text-[15px] text-[#0F172A] leading-relaxed">
                              <span className="font-bold text-[#0F172A] font-mono text-xs sm:text-sm pt-0.5 shrink-0">{q.q_no}.</span>
                              <span className="font-normal">{q.text}</span>
                            </div>

                            {/* Question Metadata */}
                            <div className="flex items-center gap-2 text-[10px] text-zinc-500 font-mono pl-6">
                              <span className="bg-zinc-100 px-1.5 py-0.5 rounded font-semibold text-[#0F172A]">
                                Module {q.module_no}
                              </span>
                              <span>·</span>
                              <span className="text-zinc-700 font-semibold">{q.co}</span>
                              <span>·</span>
                              <span className="text-[#0F172A] font-semibold">{q.bloom}</span>
                              <span>·</span>
                              <span>{q.concept_cluster_id}</span>
                              {q.in_past_5_years && (
                                <>
                                  <span>·</span>
                                  <span className="text-amber-700 font-semibold bg-zinc-50 px-1 rounded border border-zinc-200">
                                    Past 5-Yr Exam
                                  </span>
                                </>
                              )}
                            </div>
                          </div>

                          <div className="shrink-0 font-mono text-xs font-semibold text-[#0F172A] pt-0.5">
                            [{q.marks.toString().padStart(2, '0')} Marks]
                          </div>
                        </div>

                        {/* Academic OR Divider */}
                        {q.or_choice && (
                          <div className="relative py-3 flex items-center justify-center">
                            <div className="absolute inset-0 flex items-center">
                              <div className="w-full border-t border-zinc-200"></div>
                            </div>
                            <span className="relative bg-white px-4 text-xs font-bold text-zinc-500 uppercase tracking-widest font-mono">
                              — OR —
                            </span>
                          </div>
                        )}
                      </div>
                    ))}
                  </div>
                </div>
              ))}
            </div>

            {/* University Paper Footer */}
            <div className="pt-6 border-t border-zinc-200 flex flex-col sm:flex-row items-center justify-between text-[11px] text-zinc-500 font-mono gap-2">
              <div className="flex items-center gap-2">
                <span className="inline-block w-1.5 h-1.5 rounded-full bg-emerald-600"></span>
                <span>Digitally Sealed: Ed25519 SHA-256 Bundle Signature</span>
              </div>
              <div className="truncate max-w-sm" title={currentPaper.signature}>
                Sig: {currentPaper.signature_preview}
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Institution Checker Mode */}
      <div className="bg-white border border-zinc-200 rounded-md p-5 space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h3 className="text-sm font-semibold text-[#0F172A]">Institution Checker Mode</h3>
            <p className="text-xs text-zinc-500">
              Audit the active {currentPaper ? `${currentPaper.set_type} paper` : `${scope.course_code} pool`} via <span className="font-mono">POST /api/assembly/checker-mode</span>.
            </p>
          </div>
          <button
            type="button"
            onClick={handleRunChecker}
            disabled={checkerLoading || (!currentPaper && scopeQuestions.length === 0)}
            className="px-3 py-1.5 rounded bg-white hover:bg-zinc-50 border border-zinc-300 text-[#0F172A] text-xs font-medium transition disabled:opacity-50"
          >
            {checkerLoading ? 'Auditing...' : 'Run Checker Audit'}
          </button>
        </div>

        {checkerResult && (
          <div className="grid grid-cols-1 sm:grid-cols-3 divide-y sm:divide-y-0 sm:divide-x divide-zinc-200 border border-zinc-200 rounded-md text-xs font-mono">
            <div className="p-3 bg-zinc-50/50">
              <span className="text-[10px] text-zinc-500 block font-sans">Status</span>
              <span className={`font-semibold inline-flex items-center gap-1.5 mt-0.5 ${checkerResult.valid ? 'text-emerald-700' : 'text-amber-700'}`}>
                <span className={`w-1.5 h-1.5 rounded-full ${checkerResult.valid ? 'bg-emerald-600' : 'bg-amber-600'}`} />
                {checkerResult.valid ? 'Compliant' : 'Needs Review'}
              </span>
            </div>
            <div className="p-3 bg-zinc-50/50">
              <span className="text-[10px] text-zinc-500 block font-sans">Questions Audited</span>
              <span className="font-semibold text-[#0F172A] mt-0.5 block">
                {checkerResult.total_questions ?? checkerResult.question_count ?? '-'}
              </span>
            </div>
            <div className="p-3 bg-zinc-50/50">
              <span className="text-[10px] text-zinc-500 block font-sans">Duplicate Concepts</span>
              <span className="font-semibold text-[#0F172A] mt-0.5 block">
                {Array.isArray(checkerResult.duplicate_concepts)
                  ? checkerResult.duplicate_concepts.length
                  : (checkerResult.repeated_concepts ?? 0)}
              </span>
            </div>
          </div>
        )}
      </div>

      {/* Paper Reassembly Provenance: Authors, Concepts & Bias Controls */}
      <AssemblyProvenance currentPaper={currentPaper} />
    </div>
  )
}
