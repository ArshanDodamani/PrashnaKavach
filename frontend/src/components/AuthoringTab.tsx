import React, { useState } from 'react'
import { CheckCircle2, AlertTriangle, Lock, ArrowRight, BookOpen, Sparkles, Brain, Award, ShieldCheck, Check } from 'lucide-react'
import { api } from '../api'
import { CourseScope, User } from '../types'
import { DEFAULT_COURSE_OPTIONS, SubjectScopeSelector } from './SubjectScopeSelector'

interface AuthoringTabProps {
  currentUser: User | null
  onQuestionAdded: () => void
}

const MODULE_PO_MAP: Record<number, string[]> = {
  1: ['PO1', 'PO2', 'PO11'],
  2: ['PO1', 'PO2', 'PO3', 'PO11'],
  3: ['PO2', 'PO3', 'PO5', 'PO11'],
  4: ['PO2', 'PO4', 'PO11', 'PO12'],
  5: ['PO6', 'PO9', 'PO10', 'PO11'],
}

export const AuthoringTab: React.FC<AuthoringTabProps> = ({ currentUser, onQuestionAdded }) => {
  const [scope, setScope] = useState<CourseScope>(DEFAULT_COURSE_OPTIONS[0])
  const [moduleNo, setModuleNo] = useState<number>(1)
  const [marks, setMarks] = useState<number>(8)
  const [selectedCO, setSelectedCO] = useState<string>('CO1')
  const [selectedPOs, setSelectedPOs] = useState<string[]>(MODULE_PO_MAP[1])
  const [questionText, setQuestionText] = useState<string>('')
  const [validation, setValidation] = useState<any>(null)
  const [validating, setValidating] = useState<boolean>(false)
  const [ingesting, setIngesting] = useState<boolean>(false)
  const [successMsg, setSuccessMsg] = useState<string | null>(null)

  const togglePO = (po: string) => {
    setSelectedPOs(prev =>
      prev.includes(po) ? prev.filter(p => p !== po) : [...prev, po]
    )
  }

  const testSamples = [
    { title: "Paraphrased duplicate", text: "Explain the salient features and characteristics of software project management.", module: 1, marks: 8 },
    { title: "Typo auto-correction", text: "Explain softare project managment activitiess and risk evaluation.", module: 1, marks: 8 },
    { title: "High-order L4 analysis", text: "Formulate a comprehensive disaster recovery and risk mitigation strategy for an autonomous vehicle telemetry system.", module: 4, marks: 8 }
  ]

  const handleValidate = async () => {
    if (!questionText.trim()) return
    setValidating(true)
    setValidation(null)
    setSuccessMsg(null)
    try {
      const res = await api.validateQuestion(questionText, moduleNo, {
        marks,
        setter_id: currentUser?.email || 'SETTER_SHARMA',
        co: selectedCO,
        po_tags: selectedPOs,
        department: scope.department,
        scheme_year: scope.scheme_year,
        semester: scope.semester,
        course_code: scope.course_code,
      })
      setValidation(res)
    } catch (err) {
      console.error(err)
    } finally {
      setValidating(false)
    }
  }

  const handleIngest = async () => {
    if (!validation) return
    setIngesting(true)
    try {
      await api.ingestQuestion({
        text: questionText,
        module_no: moduleNo,
        marks,
        co: selectedCO || validation.quality_gate.suggested_co || `CO${moduleNo}`,
        bloom: validation.quality_gate.bloom.bloom_level || 'L2',
        setter_id: currentUser?.email || 'SETTER_SHARMA',
        po_tags: selectedPOs,
        department: scope.department,
        scheme_year: scope.scheme_year,
        semester: scope.semester,
        course_code: scope.course_code,
      })
      setSuccessMsg('Question successfully sealed with AES-256-GCM envelope encryption and ingested into database.')
      setQuestionText('')
      setValidation(null)
      onQuestionAdded()
    } catch (err) {
      console.error(err)
    } finally {
      setIngesting(false)
    }
  }

  return (
    <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
      {/* Question Drafting Column */}
      <div className="lg:col-span-7 space-y-6">
        <div className="bg-white border border-zinc-200 rounded-md p-6 space-y-5">
          <div className="flex items-center justify-between border-b border-zinc-200 pb-4">
            <div>
              <h1 className="font-serif text-2xl font-normal tracking-tight text-[#0F172A] flex items-center gap-2">
                <BookOpen className="w-4 h-4 text-zinc-500" />
                <span>Faculty Question Authoring</span>
              </h1>
              <p className="text-xs text-zinc-500 mt-1">
                Draft syllabus-aligned questions with automated NLP quality gate validation.
              </p>
            </div>
            <span className="text-xs font-mono font-medium px-2.5 py-1 rounded bg-zinc-50 text-[#0F172A] border border-zinc-200">
              {currentUser?.name || 'Dr. Sharma'}
            </span>
          </div>

          <SubjectScopeSelector value={scope} onChange={setScope} />

          {/* Module & Marks Selectors */}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="text-xs font-semibold text-[#0F172A] block mb-1.5">
                Target Syllabus Module
              </label>
              <select
                value={moduleNo}
                onChange={(e) => {
                  const m = Number(e.target.value)
                  setModuleNo(m)
                  setSelectedCO(`CO${m}`)
                  setSelectedPOs(MODULE_PO_MAP[m] || ['PO1', 'PO2', 'PO11'])
                }}
                className="w-full bg-white border border-zinc-300 focus:border-[#1D4ED8] rounded px-3 py-2 text-xs text-[#0F172A] outline-none transition"
              >
                <option value={1}>Module 1: Project Management &amp; Risk Management (CO1)</option>
                <option value={2}>Module 2: Project Planning, Scheduling &amp; COCOMO II (CO2)</option>
                <option value={3}>Module 3: Security Engineering &amp; System Survivability (CO3)</option>
                <option value={4}>Module 4: Software Testing &amp; Test Case Design (CO4)</option>
                <option value={5}>Module 5: Boundary Value &amp; Equivalence Class Testing (CO5)</option>
              </select>
            </div>

            <div>
              <label className="text-xs font-semibold text-[#0F172A] block mb-1.5">
                Marks Allocation
              </label>
              <select
                value={marks}
                onChange={(e) => setMarks(Number(e.target.value))}
                className="w-full bg-white border border-zinc-300 focus:border-[#1D4ED8] rounded px-3 py-2 text-xs text-[#0F172A] outline-none transition"
              >
                <option value={2}>02 Marks (Part A Compulsory)</option>
                <option value={8}>08 Marks (Part B / C)</option>
                <option value={12}>12 Marks (Part B Module OR-Pair)</option>
                <option value={20}>20 Marks (Part C Scenario OR-Pair)</option>
              </select>
            </div>
          </div>

          {/* CO & PO Outcome Mapping */}
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <div>
              <label className="text-xs font-semibold text-[#0F172A] block mb-1.5">
                Course Outcome (CO)
              </label>
              <select
                value={selectedCO}
                onChange={(e) => setSelectedCO(e.target.value)}
                className="w-full bg-white border border-zinc-300 focus:border-[#1D4ED8] rounded px-3 py-2 text-xs text-[#0F172A] outline-none transition"
              >
                {['CO1', 'CO2', 'CO3', 'CO4', 'CO5'].map(co => (
                  <option key={co} value={co}>{co}</option>
                ))}
              </select>
            </div>
            <div className="sm:col-span-2">
              <label className="text-xs font-semibold text-[#0F172A] block mb-1.5">
                Program Outcome (PO) Tags
              </label>
              <div className="flex flex-wrap gap-1.5">
                {['PO1', 'PO2', 'PO3', 'PO4', 'PO5', 'PO6', 'PO9', 'PO10', 'PO11', 'PO12'].map(po => {
                  const active = selectedPOs.includes(po)
                  return (
                    <button
                      type="button"
                      key={po}
                      onClick={() => togglePO(po)}
                      className={`px-2 py-1 rounded text-[11px] font-mono font-semibold border transition ${
                        active
                          ? 'bg-[#0F172A] border-[#0F172A] text-white'
                          : 'bg-white border-zinc-200 text-zinc-600 hover:text-[#0F172A]'
                      }`}
                    >
                      {po}
                    </button>
                  )
                })}
              </div>
            </div>
          </div>

          {/* Question Text */}
          <div>
            <label className="text-xs font-semibold text-[#0F172A] block mb-1.5">
              Question Description
            </label>
            <textarea
              rows={4}
              value={questionText}
              onChange={(e) => setQuestionText(e.target.value)}
              placeholder="e.g. Discuss the role of Work Breakdown Structure (WBS) in project activity planning. Formulate the steps to construct an activity network diagram..."
              className="w-full bg-white border border-zinc-300 focus:border-[#1D4ED8] rounded p-3 text-xs text-[#0F172A] outline-none transition leading-relaxed"
            />
          </div>

          {/* Quick Test Prompt Chips */}
          <div>
            <span className="text-[11px] font-semibold text-zinc-500 block mb-2">
              Demonstration Samples:
            </span>
            <div className="flex flex-wrap gap-2">
              {testSamples.map((s, i) => (
                <button
                  key={i}
                  onClick={() => {
                    setQuestionText(s.text)
                    setModuleNo(s.module)
                    setSelectedCO(`CO${s.module}`)
                    setSelectedPOs(MODULE_PO_MAP[s.module] || ['PO1', 'PO2', 'PO11'])
                    setMarks(s.marks)
                  }}
                  className="text-[11px] bg-zinc-50 hover:bg-zinc-100 border border-zinc-200 text-[#0F172A] px-2.5 py-1 rounded transition"
                >
                  {s.title}
                </button>
              ))}
            </div>
          </div>

          {/* Action Row */}
          <div className="flex items-center justify-between pt-3 border-t border-zinc-200">
            <button
              onClick={handleValidate}
              disabled={validating || !questionText.trim()}
              className="flex items-center gap-2 px-4 py-2 rounded bg-[#0F172A] hover:bg-[#1E293B] text-white font-medium text-xs transition disabled:opacity-50"
            >
              <Sparkles className="w-3.5 h-3.5" />
              <span>{validating ? 'Running Quality Gate...' : 'Run NLP Quality Gate'}</span>
            </button>

            {validation && (
              <button
                onClick={handleIngest}
                disabled={ingesting || !validation.can_ingest}
                className="flex items-center gap-2 px-4 py-2 rounded bg-[#0F172A] hover:bg-[#1E293B] text-white font-medium text-xs transition disabled:opacity-50"
              >
                <Lock className="w-3.5 h-3.5" />
                <span>{ingesting ? 'Encrypting & Storing...' : 'Seal with AES-256-GCM'}</span>
              </button>
            )}
          </div>

          {/* Ingestion Success Feedback */}
          {successMsg && (
            <div className="p-3 bg-emerald-50/50 border border-emerald-200 rounded text-xs text-emerald-700 flex items-center gap-2 font-medium">
              <CheckCircle2 className="w-4 h-4 shrink-0 text-emerald-700" />
              <span>{successMsg}</span>
            </div>
          )}
        </div>
      </div>

      {/* Real-time Quality Gate Results Column */}
      <div className="lg:col-span-5">
        <div className="bg-white border border-zinc-200 rounded-md p-6 space-y-4">
          <div className="border-b border-zinc-200 pb-3 flex items-center justify-between">
            <h3 className="text-sm font-semibold text-[#0F172A] flex items-center gap-2">
              <Brain className="w-4 h-4 text-zinc-500" />
              <span>Quality Gate Inspection</span>
            </h3>
            {validation && (
              <span className={`inline-flex items-center gap-1.5 text-[11px] font-medium px-2 py-0.5 rounded border border-zinc-200 bg-white ${
                validation.can_ingest ? 'text-emerald-700' : 'text-red-700'
              }`}>
                <span className={`w-1.5 h-1.5 rounded-full ${validation.can_ingest ? 'bg-emerald-600' : 'bg-red-600'}`} />
                {validation.can_ingest ? 'Clear to Ingest' : 'Action Required'}
              </span>
            )}
          </div>

          {!validation ? (
            <div className="text-center py-12 text-zinc-500 text-xs space-y-2">
              <Sparkles className="w-5 h-5 text-zinc-400 mx-auto" />
              <p className="font-semibold text-[#0F172A]">Quality Gate Awaiting Input</p>
              <p className="max-w-xs mx-auto text-[11px] text-zinc-500">
                Type a question on the left and click <strong>Run NLP Quality Gate</strong> to analyze spelling, Bloom taxonomy, and concept duplicates.
              </p>
            </div>
          ) : (
            <div className="divide-y divide-zinc-200 text-xs">
              {/* Spelling & Grammar */}
              <div className="pb-3.5 space-y-2">
                <div className="flex items-center justify-between">
                  <span className="font-semibold text-[#0F172A]">Spelling & Grammar</span>
                  {validation.quality_gate.spelling.passed ? (
                    <span className="text-[11px] text-emerald-700 font-medium inline-flex items-center gap-1.5">
                      <span className="w-1.5 h-1.5 rounded-full bg-emerald-600" /> Passed
                    </span>
                  ) : (
                    <span className="text-[11px] text-amber-700 font-medium inline-flex items-center gap-1.5">
                      <span className="w-1.5 h-1.5 rounded-full bg-amber-600" /> Typos Corrected
                    </span>
                  )}
                </div>
                {validation.quality_gate.spelling.typos.length > 0 ? (
                  <div className="space-y-1.5 pt-1">
                    {validation.quality_gate.spelling.typos.map((t: any, i: number) => (
                      <div key={i} className="flex items-center gap-2 bg-white px-2.5 py-1 rounded border border-zinc-200 text-[11px] font-mono">
                        <span className="line-through text-red-700">{t.typo}</span>
                        <ArrowRight className="w-3 h-3 text-zinc-400" />
                        <span className="text-emerald-700 font-semibold">{t.suggestion}</span>
                      </div>
                    ))}
                    {validation.quality_gate.spelling.clean_text && (
                      <button
                        type="button"
                        onClick={async () => {
                          const fixedText = validation.quality_gate.spelling.clean_text
                          setQuestionText(fixedText)
                          setValidating(true)
                          try {
                            const res = await api.validateQuestion(fixedText, moduleNo, {
                              marks,
                              setter_id: currentUser?.email || 'SETTER_SHARMA',
                              co: selectedCO,
                              po_tags: selectedPOs
                            })
                            setValidation(res)
                          } finally {
                            setValidating(false)
                          }
                        }}
                        className="mt-1 px-2.5 py-1 rounded bg-[#0F172A] hover:bg-[#1E293B] text-white text-[11px] font-medium transition"
                      >
                        Apply Auto-Fix & Re-Validate
                      </button>
                    )}
                  </div>
                ) : (
                  <p className="text-[11px] text-zinc-500">No spelling or grammatical defects detected.</p>
                )}
                {validation.quality_gate.spelling.warnings?.length > 0 && (
                  <div className="space-y-1 pt-1">
                    {validation.quality_gate.spelling.warnings.map((w: string, i: number) => (
                      <p key={i} className="text-[11px] text-amber-700 font-medium">• {w}</p>
                    ))}
                  </div>
                )}
              </div>

              {/* Syllabus Topic Alignment */}
              <div className="py-3.5 space-y-1.5">
                <div className="flex items-center justify-between">
                  <span className="font-semibold text-[#0F172A]">Syllabus Boundary</span>
                  <div className="flex items-center gap-2">
                    {validation.quality_gate.syllabus?.in_syllabus &&
                    validation.quality_gate.syllabus?.is_target_consistent &&
                    validation.quality_gate.syllabus?.co_consistent !== false ? (
                      <span className="text-[11px] text-emerald-700 font-medium inline-flex items-center gap-1.5">
                        <span className="w-1.5 h-1.5 rounded-full bg-emerald-600" /> In Syllabus
                      </span>
                    ) : (
                      <span className="text-[11px] text-red-700 font-medium inline-flex items-center gap-1.5">
                        <span className="w-1.5 h-1.5 rounded-full bg-red-600" /> Syllabus / CO Mismatch
                      </span>
                    )}
                    <span className="text-[11px] font-mono font-semibold text-[#0F172A]">
                      CO{validation.quality_gate.suggested_co ? validation.quality_gate.suggested_co.replace('CO', '') : moduleNo}
                    </span>
                  </div>
                </div>
                <p className="text-[11px] text-zinc-500">
                  Matched Module: <strong className="text-[#0F172A]">Module {validation.quality_gate.syllabus?.matched_module || moduleNo}</strong>
                </p>
                {validation.quality_gate.syllabus?.reason && (
                  <p className="text-[11px] text-red-700 font-medium">
                    {validation.quality_gate.syllabus.reason}
                  </p>
                )}
                {!validation.quality_gate.syllabus?.is_target_consistent && validation.quality_gate.syllabus?.in_syllabus && (
                  <p className="text-[11px] text-amber-700 font-medium">
                    Selected Module {moduleNo} does not match detected Module {validation.quality_gate.syllabus.matched_module}.
                  </p>
                )}
                {validation.quality_gate.suggested_pos && (
                  <div className="flex flex-wrap gap-1 pt-0.5">
                    {validation.quality_gate.suggested_pos.map((po: string) => (
                      <span key={po} className="text-[10px] font-mono px-1.5 py-0.5 rounded bg-white text-[#0F172A] border border-zinc-200">
                        {po}
                      </span>
                    ))}
                  </div>
                )}
                {validation.quality_gate.matched_topic && (
                  <div className="text-[11px] bg-white p-2 rounded border border-zinc-200 text-[#0F172A] font-mono">
                    Topic: {validation.quality_gate.matched_topic}
                  </div>
                )}
              </div>

              {/* Bloom's Taxonomy Classification */}
              <div className="py-3.5 space-y-2">
                <div className="flex items-center justify-between">
                  <span className="font-semibold text-[#0F172A]">Bloom's Taxonomy Classification</span>
                  <span className="text-[11px] font-mono font-semibold px-2 py-0.5 rounded bg-white text-[#0F172A] border border-zinc-200">
                    {validation.quality_gate.bloom.bloom_level}
                  </span>
                </div>
                <div className="text-[11px] text-zinc-500 flex items-center justify-between">
                  <span>Category: <strong className="text-[#0F172A]">{validation.quality_gate.bloom.category_name}</strong></span>
                  <span className="font-mono text-[#0F172A]">Confidence: {Math.round(validation.quality_gate.bloom.confidence * 100)}%</span>
                </div>
                {validation.quality_gate.bloom.detected_verb && (
                  <p className="text-[11px] text-zinc-500">
                    Detected Cognitive Verb: <strong className="text-[#0F172A] font-mono">"{validation.quality_gate.bloom.detected_verb}"</strong>
                  </p>
                )}
              </div>

              {/* Paraphrase & Duplicate Concept Check */}
              <div className="py-3.5 space-y-2">
                <div className="flex items-center justify-between">
                  <span className="font-semibold text-[#0F172A]">SBERT Paraphrase & Duplicate Filter</span>
                  {!(validation.dedup?.is_duplicate ?? validation.dedup_analysis?.has_duplicate) ? (
                    <span className="text-[11px] text-emerald-700 font-medium inline-flex items-center gap-1.5">
                      <span className="w-1.5 h-1.5 rounded-full bg-emerald-600" /> Unique Concept
                    </span>
                  ) : (
                    <span className="text-[11px] text-amber-700 font-medium inline-flex items-center gap-1.5">
                      <span className="w-1.5 h-1.5 rounded-full bg-amber-600" /> Duplicate Cluster
                    </span>
                  )}
                </div>
                <div className="text-[11px] text-zinc-500 flex items-center justify-between font-mono">
                  <span>Cluster ID: {validation.dedup?.concept_cluster_id || 'CONCEPT-NEW'}</span>
                  <span>Cluster Size: {validation.dedup?.cluster_size || 1}</span>
                </div>
                {(validation.dedup?.max_similarity || validation.dedup_analysis?.max_similarity || 0) > 0 && (
                  <p className="text-[11px] text-zinc-500">
                    Cosine Similarity to Nearest Question: <strong className="text-[#0F172A] font-mono">{Math.round((validation.dedup?.max_similarity || validation.dedup_analysis?.max_similarity || 0) * 100)}%</strong>
                  </p>
                )}
              </div>

              {/* Setter Calibration & Difficulty */}
              <div className="pt-3.5 space-y-2">
                <div className="flex items-center justify-between">
                  <span className="font-semibold text-[#0F172A]">Difficulty Calibration (Z-Score)</span>
                  <span className="text-[11px] font-mono font-semibold px-2 py-0.5 rounded bg-white border border-zinc-200 text-[#0F172A]">
                    {validation.calibration?.difficulty_label || 'MEDIUM'}
                  </span>
                </div>
                <div className="grid grid-cols-2 gap-2 text-[11px] font-mono pt-1">
                  <div className="bg-white p-2 rounded border border-zinc-200">
                    <span className="text-zinc-500 block text-[10px] font-sans">Raw Difficulty ({validation.calibration?.raw_difficulty_label || 'MEDIUM'})</span>
                    <span className="font-semibold text-[#0F172A]">
                      {validation.calibration?.raw_difficulty ?? 3.0} (z={validation.calibration?.raw_z_score ?? 0.0})
                    </span>
                  </div>
                  <div className="bg-white p-2 rounded border border-zinc-200">
                    <span className="text-zinc-500 block text-[10px] font-sans">Per-Setter Normalized</span>
                    <span className="font-semibold text-[#0F172A]">
                      {validation.calibration?.calibrated_difficulty ?? 3.0} (z={validation.calibration?.setter_z_score ?? validation.calibration?.z_score ?? 0.0})
                    </span>
                  </div>
                </div>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
