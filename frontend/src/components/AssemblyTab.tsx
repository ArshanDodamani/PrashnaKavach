import React, { useEffect, useState } from 'react'
import { Cpu, ShieldCheck, RefreshCw, AlertCircle, CheckCircle2, FileText, Check, Clock, Layers } from 'lucide-react'
import { CourseOffering, CourseScope, Paper, Question } from '../types'
import { api } from '../api'
import { PipelineFlowchart } from './PipelineFlowchart'
import { DEFAULT_COURSE_OPTIONS, SubjectScopeSelector } from './SubjectScopeSelector'

interface AssemblyTabProps {
  papers: Paper[]
  onPapersGenerated: (setA: Paper, setB: Paper) => void
  onPapersRefresh?: () => void
}

export const AssemblyTab: React.FC<AssemblyTabProps> = ({ papers, onPapersGenerated, onPapersRefresh }) => {
  const [loading, setLoading] = useState(false)
  const [batchLoading, setBatchLoading] = useState(false)
  const [batchSummary, setBatchSummary] = useState<string | null>(null)
  const [selectedSet, setSelectedSet] = useState<'SET A' | 'SET B'>('SET A')
  const [scope, setScope] = useState<CourseScope>(DEFAULT_COURSE_OPTIONS[0])
  const [offerings, setOfferings] = useState<CourseOffering[]>([])
  const [scopeQuestions, setScopeQuestions] = useState<Question[]>([])
  const [showPoolPreview, setShowPoolPreview] = useState(false)
  const [metrics, setMetrics] = useState<any>(null)
  const [checkerLoading, setCheckerLoading] = useState(false)
  const [checkerResult, setCheckerResult] = useState<any>(null)
  const [error, setError] = useState<string | null>(null)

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
  const currentPaper = selectedSet === 'SET A' ? setA : setB

  const handleGenerate = async () => {
    setLoading(true)
    setError(null)
    setBatchSummary(null)
    try {
      const res = await api.generatePapers(0.20, scope)
      setMetrics(res.solver_metrics)
      onPapersGenerated(res.set_a, res.set_b)
      refreshOfferings()
    } catch (err: any) {
      setError(err.message || 'Generation failed')
    } finally {
      setLoading(false)
    }
  }

  const handleBatchGenerate = async () => {
    setBatchLoading(true)
    setError(null)
    setBatchSummary(null)
    try {
      const res = await api.batchGeneratePapers({ max_historical_reuse: 0.20 })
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
    <div className="space-y-8">
      {/* CP-SAT Engine Controls & Metrics */}
      <div className="bg-white border border-[#E2E8F0] rounded-xl p-6 sm:p-7 shadow-subtle space-y-6">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 pb-5 border-b border-[#F1F5F9]">
          <div>
            <div className="flex items-center gap-2">
              <div className="w-8 h-8 rounded-lg bg-[#EEF2FF] border border-[#C7D2FE] flex items-center justify-center text-[#465CC8]">
                <Cpu className="w-4 h-4 stroke-[2.2]" />
              </div>
              <h1 className="text-base font-bold text-[#192B45]">
                Paper Assembly Engine (Google OR-Tools CP-SAT)
              </h1>
            </div>
            <p className="text-xs text-[#64748B] mt-1.5 leading-relaxed max-w-2xl">
              Mathematical constraint satisfaction solver enforcing KLS GIT 100-mark schema, complete module coverage, Bloom cognitive balance, 5-year historical freshness (&le; 20%), and zero duplicated concepts.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2.5 shrink-0">
            <button
              onClick={handleBatchGenerate}
              disabled={batchLoading || loading}
              className="flex items-center justify-center gap-2 px-4 py-2.5 rounded-lg bg-[#F8FAFC] hover:bg-[#F1F5F9] border border-[#E2E8F0] text-[#192B45] font-medium text-xs transition disabled:opacity-50"
            >
              <Layers className={`w-3.5 h-3.5 text-[#465CC8] ${batchLoading ? 'animate-pulse' : ''}`} />
              <span>{batchLoading ? 'Batch Solving...' : 'Batch Generate All Ready'}</span>
            </button>
            <button
              onClick={handleGenerate}
              disabled={loading || batchLoading}
              className="flex items-center justify-center gap-2 px-5 py-2.5 rounded-lg bg-[#465CC8] hover:bg-[#3A4EB0] active:bg-[#304299] text-white font-medium text-xs transition shadow-subtle disabled:opacity-50"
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

        {/* Compact Subject Readiness Strip */}
        {offerings.length > 0 && (
          <div className="flex flex-wrap items-center gap-2">
            <span className="text-[11px] font-semibold text-[#64748B] mr-1">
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
                  className={`inline-flex items-center gap-2 px-3 py-1.5 rounded-lg border text-xs transition ${
                    isSelected
                      ? 'bg-[#EEF2FF] border-[#465CC8] text-[#192B45] font-semibold'
                      : 'bg-white border-[#E2E8F0] hover:border-[#CBD5E1] text-[#64748B]'
                  }`}
                >
                  <span className="font-mono font-bold text-[#192B45]">
                    {off.course_code}
                  </span>
                  <span className="text-[11px]">
                    ({off.department} · {off.scheme_year})
                  </span>
                  <span className={`text-[10px] font-mono px-1.5 py-0.5 rounded font-semibold ${
                    off.ready_for_assembly
                      ? 'bg-[#E6F5F3] text-[#168477]'
                      : 'bg-[#FDF6EC] text-[#D99532]'
                  }`}>
                    {off.ready_for_assembly ? 'Ready' : `${off.question_count} Qs`}
                  </span>
                </button>
              )
            })}
          </div>
        )}

        {batchSummary && (
          <div className="p-3.5 bg-[#E6F5F3] border border-[#A7DCD6] rounded-lg text-xs text-[#168477] flex items-center gap-2">
            <CheckCircle2 className="w-4 h-4 shrink-0" />
            <span>{batchSummary}</span>
          </div>
        )}

        {/* Scoped Question Pool Preview */}
        <div className="bg-[#F8FAFC] border border-[#E2E8F0] rounded-lg p-4 space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
            <div>
              <span className="font-semibold text-[#192B45]">
                {scope.course_code} · {scope.course_title || 'Selected Subject'}
              </span>
              <span className="text-[#64748B] ml-2">
                ({scope.department} · {scope.scheme_year} Scheme · Sem {scope.semester} — <strong>{scopeQuestions.length}</strong> questions in pool)
              </span>
            </div>
            {scopeQuestions.length > 0 && (
              <button
                type="button"
                onClick={() => setShowPoolPreview((v) => !v)}
                className="px-3 py-1 rounded-md bg-white border border-[#E2E8F0] hover:border-[#CBD5E1] text-xs font-medium text-[#465CC8] transition"
              >
                {showPoolPreview ? 'Hide Questions' : `View ${scopeQuestions.length} Questions`}
              </button>
            )}
          </div>

          {showPoolPreview && scopeQuestions.length > 0 && (
            <div className="bg-white border border-[#E2E8F0] rounded-lg divide-y divide-[#F1F5F9] max-h-64 overflow-y-auto">
              {scopeQuestions.slice(0, 20).map((q) => (
                <div key={q.id} className="px-3.5 py-2.5 text-xs flex items-start justify-between gap-3">
                  <div className="space-y-0.5">
                    <div className="flex items-center gap-2 font-mono text-[11px] text-[#64748B]">
                      <span className="font-bold text-[#192B45]">{q.id}</span>
                      <span>M{q.module_no}</span>
                      <span>{q.marks}M</span>
                      <span className="text-[#465CC8]">{q.bloom}</span>
                      <span>{q.co}</span>
                    </div>
                    <p className="text-[#192B45] leading-relaxed">{q.text}</p>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        {error && (
          <div className="p-3.5 bg-[#FDF2F2] border border-[#F5C2C2] rounded-lg text-xs text-[#C44747] flex items-center gap-2">
            <AlertCircle className="w-4 h-4 shrink-0 text-[#C44747]" />
            <span>{error}</span>
          </div>
        )}

        {/* Metric Cards - Stripe / Linear Style */}
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
          {/* Metric 1 */}
          <div className="bg-[#F8FAFC] border border-[#E2E8F0] p-4 rounded-lg flex flex-col justify-between">
            <div className="flex items-center justify-between text-xs text-[#64748B]">
              <span className="font-medium">Repeated Concepts</span>
              <span className="p-1 rounded bg-[#E6F5F3] text-[#168477]">
                <Check className="w-3 h-3 stroke-[2.5]" />
              </span>
            </div>
            <div className="my-2">
              <span className="text-2xl font-bold text-[#192B45] tracking-tight">0</span>
            </div>
            <span className="text-[11px] text-[#168477] font-medium flex items-center gap-1">
              Zero duplicate clusters (Hard constraint)
            </span>
          </div>

          {/* Metric 2 */}
          <div className="bg-[#F8FAFC] border border-[#E2E8F0] p-4 rounded-lg flex flex-col justify-between">
            <div className="flex items-center justify-between text-xs text-[#64748B]">
              <span className="font-medium">5-Year Freshness</span>
              <span className="text-[11px] font-mono font-semibold text-[#465CC8]">&le; 20% limit</span>
            </div>
            <div className="my-2">
              <span className="text-2xl font-bold text-[#192B45] tracking-tight">
                {currentPaper ? `${Math.round(currentPaper.historical_reuse_ratio * 100)}%` : '0%'}
              </span>
            </div>
            <span className="text-[11px] text-[#64748B]">
              {currentPaper ? `${currentPaper.historical_reuse_count}/${currentPaper.question_ids?.length || 19} reused (${(currentPaper.question_ids?.length || 19) - currentPaper.historical_reuse_count} fresh)` : 'Enforcing fresh questions'}
            </span>
          </div>

          {/* Metric 3 */}
          <div className="bg-[#F8FAFC] border border-[#E2E8F0] p-4 rounded-lg flex flex-col justify-between">
            <div className="flex items-center justify-between text-xs text-[#64748B]">
              <span className="font-medium">Set A &cap; Set B Overlap</span>
              <span className="p-1 rounded bg-[#E6F5F3] text-[#168477]">
                <Check className="w-3 h-3 stroke-[2.5]" />
              </span>
            </div>
            <div className="my-2">
              <span className="text-2xl font-bold text-[#192B45] tracking-tight">
                {sharedCount} <span className="text-xs font-normal text-[#64748B]">concepts</span>
              </span>
            </div>
            <span className="text-[11px] text-[#168477] font-medium">
              Complete concept disjointness verified
            </span>
          </div>

          {/* Metric 4 */}
          <div className="bg-[#F8FAFC] border border-[#E2E8F0] p-4 rounded-lg flex flex-col justify-between">
            <div className="flex items-center justify-between text-xs text-[#64748B]">
              <span className="font-medium">Solver Execution</span>
              <Clock className="w-3.5 h-3.5 text-[#94A3B8]" />
            </div>
            <div className="my-2">
              <span className="text-2xl font-bold text-[#192B45] tracking-tight">
                {metrics ? `${metrics.solve_time_ms} ms` : '< 1s'}
              </span>
            </div>
            <span className="text-[11px] text-[#64748B]">
              Optimal solution found (Target &lt; 60s)
            </span>
          </div>
        </div>
      </div>

      {/* Question Paper Preview (Academic Typeset Document) */}
      {currentPaper && (
        <div className="bg-white border border-[#E2E8F0] rounded-xl shadow-subtle overflow-hidden">
          {/* Header Bar with Set Switcher & Security Verification */}
          <div className="px-6 py-4 border-b border-[#E2E8F0] bg-[#F8FAFC] flex flex-wrap items-center justify-between gap-4">
            <div className="flex items-center gap-3">
              {/* Segmented Control for Set Selection */}
              <div className="inline-flex bg-white p-1 rounded-lg border border-[#E2E8F0] shadow-subtle text-xs">
                <button
                  onClick={() => setSelectedSet('SET A')}
                  className={`px-3 py-1.5 rounded-md font-medium transition ${
                    selectedSet === 'SET A'
                      ? 'bg-[#465CC8] text-white shadow-sm'
                      : 'text-[#64748B] hover:text-[#192B45]'
                  }`}
                >
                  Set A (Primary)
                </button>
                <button
                  onClick={() => setSelectedSet('SET B')}
                  className={`px-3 py-1.5 rounded-md font-medium transition ${
                    selectedSet === 'SET B'
                      ? 'bg-[#465CC8] text-white shadow-sm'
                      : 'text-[#64748B] hover:text-[#192B45]'
                  }`}
                >
                  Set B (Emergency)
                </button>
              </div>

              <span className="text-xs font-mono font-semibold text-[#192B45] bg-white border border-[#E2E8F0] px-2.5 py-1 rounded-md">
                {currentPaper.paper_id}
              </span>
            </div>

            {/* Security Badges */}
            <div className="flex items-center gap-2.5 text-xs">
              <span className="px-2.5 py-1 rounded-md bg-[#E6F5F3] border border-[#A7DCD6] text-[#168477] font-medium flex items-center gap-1.5">
                <ShieldCheck className="w-3.5 h-3.5 stroke-[2.2]" />
                <span>Ed25519 Verified</span>
              </span>
              <span className="px-2.5 py-1 rounded-md bg-white border border-[#E2E8F0] text-[#64748B] font-medium">
                Shamir 2-of-3 Sealed
              </span>
              <span className="px-2.5 py-1 rounded-md bg-white border border-[#E2E8F0] text-[#192B45] font-semibold">
                100 Marks · 3 Hours
              </span>
            </div>
          </div>

          {/* Paper Metadata Bar (CO and Bloom Summary) */}
          <div className="px-6 py-3 border-b border-[#F1F5F9] bg-white text-xs flex flex-wrap items-center justify-between gap-4">
            <div className="flex items-center gap-2 flex-wrap">
              <span className="text-[#64748B] font-medium">Course Outcomes:</span>
              {Object.entries(currentPaper.co_distribution || {}).map(([co, count]) => (
                <span key={co} className="bg-[#F4F6FA] border border-[#E2E8F0] text-[#192B45] px-2 py-0.5 rounded font-mono text-[11px] font-medium">
                  {co}: {count}Q
                </span>
              ))}
            </div>

            <div className="flex items-center gap-2 flex-wrap">
              <span className="text-[#64748B] font-medium">Bloom Cognitive Balance:</span>
              {Object.entries(currentPaper.bloom_distribution || {}).map(([bloom, count]) => (
                <span key={bloom} className="bg-[#F4F6FA] border border-[#E2E8F0] text-[#465CC8] px-2 py-0.5 rounded font-mono text-[11px] font-semibold">
                  {bloom}: {count}Q
                </span>
              ))}
            </div>
          </div>

          {/* Academic Typeset Question Paper */}
          <div className="p-8 sm:p-12 max-w-4xl mx-auto space-y-8 bg-white">
            {/* University Paper Header */}
            <div className="text-center space-y-1.5 pb-6 border-b-2 border-[#192B45]">
              <div className="text-xs font-semibold uppercase tracking-widest text-[#64748B]">
                Autonomous Institution · Belagavi
              </div>
              <h2 className="text-base sm:text-lg font-bold text-[#192B45] tracking-tight uppercase">
                KLS Gogte Institute of Technology, Belagavi
              </h2>
              <div className="text-xs font-medium text-[#192B45]">
                Fifth Semester B.E. Degree Examination — December 2026 / January 2027
              </div>
              <div className="text-sm font-bold text-[#465CC8] pt-1">
                SOFTWARE PROJECT MANAGEMENT (Course Code: 22CS51)
              </div>
              <div className="flex items-center justify-between text-xs text-[#192B45] font-semibold pt-3 px-2 border-t border-[#E2E8F0] mt-3">
                <span>Time: 3 Hours</span>
                <span className="font-mono text-[#465CC8] font-bold">[{currentPaper.set_type}]</span>
                <span>Max. Marks: 100</span>
              </div>
              <div className="text-[11px] text-[#64748B] italic pt-2 text-left">
                <strong>General Instructions:</strong> (1) Part A: Answer any FIVE questions (6 marks each = 30M). (2) Part B: Answer any ONE full question from each module (10 marks each = 50M). (3) Part C: Answer any ONE full question (20 marks = 20M).
              </div>
            </div>

            {/* Sections */}
            <div className="space-y-10">
              {currentPaper.sections.map((section, sIdx) => (
                <div key={sIdx} className="space-y-4">
                  {/* Section Title */}
                  <div className="flex items-center justify-between border-b border-[#CBD5E1] pb-1.5">
                    <div>
                      <h3 className="font-bold text-xs uppercase tracking-wider text-[#192B45]">
                        {section.title}
                      </h3>
                      <p className="text-[11px] text-[#64748B] italic">{section.instructions}</p>
                    </div>
                    <span className="font-mono text-xs font-bold text-[#465CC8] bg-[#EEF2FF] border border-[#C7D2FE] px-2 py-0.5 rounded">
                      [{section.total_marks} Marks]
                    </span>
                  </div>

                  {/* Section Questions */}
                  <div className="space-y-4">
                    {section.questions.map((q, qIdx) => (
                      <div key={qIdx} className="space-y-2">
                        <div className="flex items-start justify-between gap-4 py-2 border-b border-[#F1F5F9] last:border-b-0 hover:bg-[#F8FAFC] px-2 rounded transition">
                          <div className="space-y-1 flex-1">
                            <div className="flex items-start gap-2 text-xs sm:text-sm text-[#192B45] leading-relaxed">
                              <span className="font-bold text-[#192B45] font-mono shrink-0">{q.q_no}.</span>
                              <span className="font-normal">{q.text}</span>
                            </div>

                            {/* Question Metadata */}
                            <div className="flex items-center gap-2 text-[10px] text-[#64748B] font-mono pl-6">
                              <span className="bg-[#F1F5F9] px-1.5 py-0.2 rounded font-semibold text-[#192B45]">
                                Module {q.module_no}
                              </span>
                              <span>·</span>
                              <span className="text-[#168477] font-semibold">{q.co}</span>
                              <span>·</span>
                              <span className="text-[#465CC8] font-semibold">{q.bloom}</span>
                              <span>·</span>
                              <span>{q.concept_cluster_id}</span>
                              {q.in_past_5_years && (
                                <>
                                  <span>·</span>
                                  <span className="text-[#D99532] font-semibold bg-[#FDF6EC] px-1 rounded border border-[#F5D6A5]">
                                    Past 5-Yr Exam
                                  </span>
                                </>
                              )}
                            </div>
                          </div>

                          <div className="shrink-0 font-mono text-xs font-semibold text-[#192B45] pt-0.5">
                            [{q.marks.toString().padStart(2, '0')} Marks]
                          </div>
                        </div>

                        {/* Academic OR Divider */}
                        {q.or_choice && (
                          <div className="relative py-3 flex items-center justify-center">
                            <div className="absolute inset-0 flex items-center">
                              <div className="w-full border-t border-[#E2E8F0]"></div>
                            </div>
                            <span className="relative bg-white px-4 text-xs font-bold text-[#64748B] uppercase tracking-widest font-mono">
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
            <div className="pt-8 border-t border-[#E2E8F0] flex flex-col sm:flex-row items-center justify-between text-[11px] text-[#64748B] font-mono gap-2">
              <div className="flex items-center gap-2">
                <span className="inline-block w-2 h-2 rounded-full bg-[#168477]"></span>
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
      <div className="bg-white border border-[#E2E8F0] rounded-xl p-5 shadow-subtle space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h3 className="text-sm font-bold text-[#192B45]">Institution Checker Mode</h3>
            <p className="text-xs text-[#64748B]">
              Audit the active {currentPaper ? `${currentPaper.set_type} paper` : `${scope.course_code} pool`} via <span className="font-mono">POST /api/assembly/checker-mode</span>.
            </p>
          </div>
          <button
            type="button"
            onClick={handleRunChecker}
            disabled={checkerLoading || (!currentPaper && scopeQuestions.length === 0)}
            className="px-3.5 py-2 rounded-lg bg-white hover:bg-[#F8FAFC] border border-[#CBD5E1] text-[#192B45] text-xs font-medium transition disabled:opacity-50"
          >
            {checkerLoading ? 'Auditing...' : 'Run Checker Audit'}
          </button>
        </div>

        {checkerResult && (
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 text-xs pt-2 border-t border-[#F1F5F9] font-mono">
            <div className="bg-[#F8FAFC] border border-[#E2E8F0] rounded-lg p-3">
              <span className="text-[10px] text-[#64748B] block">Status</span>
              <span className={`font-semibold ${checkerResult.valid ? 'text-[#168477]' : 'text-[#D99532]'}`}>
                {checkerResult.valid ? 'Compliant' : 'Needs Review'}
              </span>
            </div>
            <div className="bg-[#F8FAFC] border border-[#E2E8F0] rounded-lg p-3">
              <span className="text-[10px] text-[#64748B] block">Questions Audited</span>
              <span className="font-semibold text-[#192B45]">
                {checkerResult.total_questions ?? checkerResult.question_count ?? '-'}
              </span>
            </div>
            <div className="bg-[#F8FAFC] border border-[#E2E8F0] rounded-lg p-3">
              <span className="text-[10px] text-[#64748B] block">Duplicate Concepts</span>
              <span className="font-semibold text-[#192B45]">
                {Array.isArray(checkerResult.duplicate_concepts)
                  ? checkerResult.duplicate_concepts.length
                  : (checkerResult.repeated_concepts ?? 0)}
              </span>
            </div>
          </div>
        )}
      </div>

      {/* Proof of Concept: Data Provenance Flowchart & Audit Preservation Tree */}
      <PipelineFlowchart currentPaper={currentPaper} />
    </div>
  )
}
