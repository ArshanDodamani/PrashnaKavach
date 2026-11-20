import React, { useState } from 'react'
import { CheckCircle2, AlertTriangle, Lock, ArrowRight, BookOpen, Sparkles, Brain, Award, ShieldCheck, Check } from 'lucide-react'
import { api } from '../api'
import { User } from '../types'

interface AuthoringTabProps {
  currentUser: User | null
  onQuestionAdded: () => void
}

export const AuthoringTab: React.FC<AuthoringTabProps> = ({ currentUser, onQuestionAdded }) => {
  const [moduleNo, setModuleNo] = useState<number>(1)
  const [marks, setMarks] = useState<number>(8)
  const [questionText, setQuestionText] = useState<string>('')
  const [validation, setValidation] = useState<any>(null)
  const [validating, setValidating] = useState<boolean>(false)
  const [ingesting, setIngesting] = useState<boolean>(false)
  const [successMsg, setSuccessMsg] = useState<string | null>(null)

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
      const res = await api.validateQuestion(questionText, moduleNo)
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
        co: validation.quality_gate.suggested_co || `CO${moduleNo}`,
        bloom: validation.quality_gate.bloom.bloom_level || 'L2',
        setter_id: currentUser?.email || 'SETTER_SHARMA'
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
        <div className="bg-white border border-[#E2E8F0] rounded-xl p-6 shadow-subtle space-y-5">
          <div className="flex items-center justify-between border-b border-[#F1F5F9] pb-4">
            <div>
              <h2 className="text-base font-bold text-[#192B45] flex items-center gap-2">
                <div className="w-8 h-8 rounded-lg bg-[#EEF2FF] border border-[#C7D2FE] flex items-center justify-center text-[#465CC8]">
                  <BookOpen className="w-4 h-4 stroke-[2.2]" />
                </div>
                <span>Faculty Question Authoring</span>
              </h2>
              <p className="text-xs text-[#64748B] mt-1">
                Draft syllabus-aligned questions with automated NLP quality gate validation.
              </p>
            </div>
            <span className="text-xs font-mono font-medium px-2.5 py-1 rounded-md bg-[#F4F6FA] text-[#192B45] border border-[#E2E8F0]">
              {currentUser?.name || 'Dr. Sharma'}
            </span>
          </div>

          {/* Module & Marks Selectors */}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="text-xs font-semibold text-[#192B45] block mb-1.5">
                Target Syllabus Module
              </label>
              <select
                value={moduleNo}
                onChange={(e) => setModuleNo(Number(e.target.value))}
                className="w-full bg-[#F4F6FA] border border-[#E2E8F0] focus:border-[#465CC8] focus:bg-white rounded-lg px-3 py-2 text-xs text-[#192B45] outline-none transition"
              >
                <option value={1}>Module 1: Introduction & Project Evaluation (CO1)</option>
                <option value={2}>Module 2: Life Cycle Approaches & Estimation (CO2)</option>
                <option value={3}>Module 3: Activity Planning & Networks (CO3)</option>
                <option value={4}>Module 4: Risk Management & Resource Allocation (CO4)</option>
                <option value={5}>Module 5: Monitoring, Contracts & Managing People (CO5)</option>
              </select>
            </div>

            <div>
              <label className="text-xs font-semibold text-[#192B45] block mb-1.5">
                Marks Allocation
              </label>
              <select
                value={marks}
                onChange={(e) => setMarks(Number(e.target.value))}
                className="w-full bg-[#F4F6FA] border border-[#E2E8F0] focus:border-[#465CC8] focus:bg-white rounded-lg px-3 py-2 text-xs text-[#192B45] outline-none transition"
              >
                <option value={2}>02 Marks (Part A Compulsory)</option>
                <option value={8}>08 Marks (Part B Module Question)</option>
                <option value={16}>16 Marks (Part B Full Module Question)</option>
              </select>
            </div>
          </div>

          {/* Question Text */}
          <div>
            <label className="text-xs font-semibold text-[#192B45] block mb-1.5">
              Question Description
            </label>
            <textarea
              rows={4}
              value={questionText}
              onChange={(e) => setQuestionText(e.target.value)}
              placeholder="e.g. Discuss the role of Work Breakdown Structure (WBS) in project activity planning. Formulate the steps to construct an activity network diagram..."
              className="w-full bg-[#F4F6FA] border border-[#E2E8F0] focus:border-[#465CC8] focus:bg-white rounded-lg p-3 text-xs text-[#192B45] outline-none transition leading-relaxed"
            />
          </div>

          {/* Quick Test Prompt Chips */}
          <div>
            <span className="text-[11px] font-semibold text-[#64748B] block mb-2">
              Demonstration Samples:
            </span>
            <div className="flex flex-wrap gap-2">
              {testSamples.map((s, i) => (
                <button
                  key={i}
                  onClick={() => {
                    setQuestionText(s.text)
                    setModuleNo(s.module)
                    setMarks(s.marks)
                  }}
                  className="text-[11px] bg-[#F8FAFC] hover:bg-[#EEF2FF] border border-[#E2E8F0] hover:border-[#C7D2FE] text-[#192B45] px-2.5 py-1 rounded-md transition"
                >
                  {s.title}
                </button>
              ))}
            </div>
          </div>

          {/* Action Row */}
          <div className="flex items-center justify-between pt-2 border-t border-[#F1F5F9]">
            <button
              onClick={handleValidate}
              disabled={validating || !questionText.trim()}
              className="flex items-center gap-2 px-5 py-2.5 rounded-lg bg-[#465CC8] hover:bg-[#3A4EB0] text-white font-medium text-xs transition shadow-subtle disabled:opacity-50"
            >
              <Sparkles className="w-3.5 h-3.5" />
              <span>{validating ? 'Running Quality Gate...' : 'Run NLP Quality Gate'}</span>
            </button>

            {validation && (
              <button
                onClick={handleIngest}
                disabled={ingesting || !validation.can_ingest}
                className="flex items-center gap-2 px-5 py-2.5 rounded-lg bg-[#168477] hover:bg-[#126C62] text-white font-medium text-xs transition shadow-subtle disabled:opacity-50"
              >
                <Lock className="w-3.5 h-3.5" />
                <span>{ingesting ? 'Encrypting & Storing...' : 'Seal with AES-256-GCM'}</span>
              </button>
            )}
          </div>

          {/* Ingestion Success Feedback */}
          {successMsg && (
            <div className="p-3.5 bg-[#E6F5F3] border border-[#A7DCD6] rounded-lg text-xs text-[#168477] flex items-center gap-2.5 font-medium">
              <CheckCircle2 className="w-4 h-4 shrink-0 text-[#168477]" />
              <span>{successMsg}</span>
            </div>
          )}
        </div>
      </div>

      {/* Real-time Quality Gate Results Column */}
      <div className="lg:col-span-5">
        <div className="bg-white border border-[#E2E8F0] rounded-xl p-6 shadow-subtle space-y-4">
          <div className="border-b border-[#F1F5F9] pb-3 flex items-center justify-between">
            <h3 className="text-sm font-bold text-[#192B45] flex items-center gap-2">
              <Brain className="w-4 h-4 text-[#465CC8]" />
              Quality Gate Inspection
            </h3>
            {validation && (
              <span className={`text-[11px] font-semibold px-2 py-0.5 rounded-full ${
                validation.can_ingest
                  ? 'bg-[#E6F5F3] text-[#168477] border border-[#A7DCD6]'
                  : 'bg-[#FDF2F2] text-[#C44747] border border-[#F5C2C2]'
              }`}>
                {validation.can_ingest ? 'Clear to Ingest' : 'Action Required'}
              </span>
            )}
          </div>

          {!validation ? (
            <div className="text-center py-12 text-[#64748B] text-xs space-y-2">
              <div className="w-10 h-10 rounded-full bg-[#F4F6FA] border border-[#E2E8F0] flex items-center justify-center mx-auto text-[#94A3B8]">
                <Sparkles className="w-5 h-5" />
              </div>
              <p className="font-semibold text-[#192B45]">Quality Gate Awaiting Input</p>
              <p className="max-w-xs mx-auto text-[11px] text-[#64748B]">
                Type a question on the left and click <strong>Run NLP Quality Gate</strong> to analyze spelling, Bloom taxonomy, and concept duplicates.
              </p>
            </div>
          ) : (
            <div className="space-y-3.5 text-xs">
              {/* Spelling & Grammar */}
              <div className="p-3.5 bg-[#F8FAFC] border border-[#E2E8F0] rounded-lg space-y-2">
                <div className="flex items-center justify-between">
                  <span className="font-semibold text-[#192B45]">Spelling & Grammar</span>
                  {validation.quality_gate.spelling.passed ? (
                    <span className="text-[11px] text-[#168477] font-semibold flex items-center gap-1">
                      <CheckCircle2 className="w-3.5 h-3.5" /> Passed
                    </span>
                  ) : (
                    <span className="text-[11px] text-[#D99532] font-semibold flex items-center gap-1">
                      <AlertTriangle className="w-3.5 h-3.5" /> Typos Corrected
                    </span>
                  )}
                </div>
                {validation.quality_gate.spelling.typos.length > 0 ? (
                  <div className="space-y-1.5 pt-1">
                    {validation.quality_gate.spelling.typos.map((t: any, i: number) => (
                      <div key={i} className="flex items-center gap-2 bg-white px-2.5 py-1 rounded border border-[#E2E8F0] text-[11px] font-mono">
                        <span className="line-through text-[#C44747]">{t.typo}</span>
                        <ArrowRight className="w-3 h-3 text-[#94A3B8]" />
                        <span className="text-[#168477] font-semibold">{t.suggestion}</span>
                      </div>
                    ))}
                  </div>
                ) : (
                  <p className="text-[11px] text-[#64748B]">No spelling or grammatical defects detected.</p>
                )}
              </div>

              {/* Syllabus Topic Alignment */}
              <div className="p-3.5 bg-[#F8FAFC] border border-[#E2E8F0] rounded-lg space-y-1.5">
                <div className="flex items-center justify-between">
                  <span className="font-semibold text-[#192B45]">Syllabus Boundary</span>
                  <span className="text-[11px] font-semibold text-[#465CC8]">
                    CO{validation.quality_gate.suggested_co ? validation.quality_gate.suggested_co.replace('CO', '') : moduleNo}
                  </span>
                </div>
                <p className="text-[11px] text-[#64748B]">
                  Matched Module: <strong className="text-[#192B45]">Module {moduleNo}</strong>
                </p>
                {validation.quality_gate.matched_topic && (
                  <div className="text-[11px] bg-white p-2 rounded border border-[#E2E8F0] text-[#192B45] font-mono">
                    Topic: {validation.quality_gate.matched_topic}
                  </div>
                )}
              </div>

              {/* Bloom's Taxonomy Classification */}
              <div className="p-3.5 bg-[#F8FAFC] border border-[#E2E8F0] rounded-lg space-y-2">
                <div className="flex items-center justify-between">
                  <span className="font-semibold text-[#192B45]">Bloom's Taxonomy Classification</span>
                  <span className="text-[11px] font-mono font-bold px-2 py-0.5 rounded bg-[#EEF2FF] text-[#465CC8] border border-[#C7D2FE]">
                    {validation.quality_gate.bloom.bloom_level}
                  </span>
                </div>
                <div className="text-[11px] text-[#64748B] flex items-center justify-between">
                  <span>Category: <strong className="text-[#192B45]">{validation.quality_gate.bloom.category_name}</strong></span>
                  <span className="font-mono text-[#465CC8]">Confidence: {Math.round(validation.quality_gate.bloom.confidence * 100)}%</span>
                </div>
                {validation.quality_gate.bloom.detected_verb && (
                  <p className="text-[11px] text-[#64748B]">
                    Detected Cognitive Verb: <strong className="text-[#192B45] font-mono">"{validation.quality_gate.bloom.detected_verb}"</strong>
                  </p>
                )}
              </div>

              {/* Paraphrase & Duplicate Concept Check */}
              <div className="p-3.5 bg-[#F8FAFC] border border-[#E2E8F0] rounded-lg space-y-2">
                <div className="flex items-center justify-between">
                  <span className="font-semibold text-[#192B45]">SBERT Paraphrase & Duplicate Filter</span>
                  {!(validation.dedup?.is_duplicate ?? validation.dedup_analysis?.has_duplicate) ? (
                    <span className="text-[11px] text-[#168477] font-semibold flex items-center gap-1">
                      <CheckCircle2 className="w-3.5 h-3.5" /> Unique Concept
                    </span>
                  ) : (
                    <span className="text-[11px] text-[#D99532] font-semibold flex items-center gap-1">
                      <AlertTriangle className="w-3.5 h-3.5" /> Duplicate Cluster
                    </span>
                  )}
                </div>
                <div className="text-[11px] text-[#64748B] flex items-center justify-between font-mono">
                  <span>Cluster ID: {validation.dedup?.concept_cluster_id || 'CONCEPT-NEW'}</span>
                  <span>Cluster Size: {validation.dedup?.cluster_size || 1}</span>
                </div>
                {(validation.dedup?.max_similarity || validation.dedup_analysis?.max_similarity || 0) > 0 && (
                  <p className="text-[11px] text-[#64748B]">
                    Cosine Similarity to Nearest Question: <strong className="text-[#192B45] font-mono">{Math.round((validation.dedup?.max_similarity || validation.dedup_analysis?.max_similarity || 0) * 100)}%</strong>
                  </p>
                )}
              </div>

              {/* Setter Calibration & Difficulty */}
              <div className="p-3.5 bg-[#F8FAFC] border border-[#E2E8F0] rounded-lg space-y-2">
                <div className="flex items-center justify-between">
                  <span className="font-semibold text-[#192B45]">Difficulty Calibration (Z-Score)</span>
                  <span className="text-[11px] font-semibold px-2 py-0.5 rounded bg-white border border-[#E2E8F0] text-[#192B45]">
                    {validation.calibration?.difficulty_label || 'MEDIUM'}
                  </span>
                </div>
                <div className="grid grid-cols-2 gap-2 text-[11px] font-mono pt-1">
                  <div className="bg-white p-2 rounded border border-[#E2E8F0]">
                    <span className="text-[#64748B] block text-[10px]">Calibrated Score</span>
                    <span className="font-bold text-[#192B45]">{validation.calibration?.calibrated_difficulty ?? 3.0}</span>
                  </div>
                  <div className="bg-white p-2 rounded border border-[#E2E8F0]">
                    <span className="text-[#64748B] block text-[10px]">Setter Bias Z-Score</span>
                    <span className="font-bold text-[#465CC8]">{validation.calibration?.z_score ?? 0.0}</span>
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
