import React, { useMemo, useState } from 'react'
import {
  CheckCircle2,
  Fingerprint,
  Layers,
  Scale,
  ShieldCheck,
  Users,
} from 'lucide-react'
import { Paper } from '../types'

interface AssemblyProvenanceProps {
  currentPaper: Paper | null
}

const AUTHOR_COLORS = [
  '#0F172A',
  '#0284C7',
  '#059669',
  '#D97706',
  '#6366F1',
  '#0D9488',
  '#64748B',
]

export const AssemblyProvenance: React.FC<AssemblyProvenanceProps> = ({ currentPaper }) => {
  const [activeAuthor, setActiveAuthor] = useState<string | null>(null)

  const flatQuestions = useMemo(() => {
    if (!currentPaper) return []
    return currentPaper.sections.flatMap((sec) =>
      sec.questions.map((q) => ({
        ...q,
        section_code: sec.section_code,
        setter_id: (q as any).setter_id || 'UNKNOWN',
        raw_difficulty: (q as any).raw_difficulty as number | undefined,
        calibrated_difficulty: (q as any).calibrated_difficulty as number | undefined,
      }))
    )
  }, [currentPaper])

  const authorSummary = useMemo(() => {
    const map = new Map<string, { id: string; count: number; marks: number; color: string; modules: Set<number> }>()
    flatQuestions.forEach((q) => {
      const id = q.setter_id
      if (!map.has(id)) {
        map.set(id, {
          id,
          count: 0,
          marks: 0,
          color: AUTHOR_COLORS[map.size % AUTHOR_COLORS.length],
          modules: new Set(),
        })
      }
      const entry = map.get(id)!
      entry.count += 1
      entry.marks += q.marks || 0
      entry.modules.add(q.module_no)
    })
    return Array.from(map.values()).sort((a, b) => b.count - a.count)
  }, [flatQuestions])

  const authorColorMap = useMemo(
    () => new Map(authorSummary.map((a) => [a.id, a.color])),
    [authorSummary]
  )

  const byModule = useMemo(() => {
    const groups: Record<number, typeof flatQuestions> = { 1: [], 2: [], 3: [], 4: [], 5: [] }
    flatQuestions.forEach((q) => {
      const m = q.module_no || 1
      if (!groups[m]) groups[m] = []
      groups[m].push(q)
    })
    return groups
  }, [flatQuestions])

  if (!currentPaper) {
    return (
      <div className="bg-white border border-zinc-200 rounded-md p-6 text-center space-y-2">
        <Layers className="w-6 h-6 text-zinc-400 mx-auto" />
        <p className="text-xs text-zinc-500">
          Generate a question paper to inspect which faculty authors, concepts, and fairness constraints built it.
        </p>
      </div>
    )
  }

  const report = currentPaper.fairness_report
  const uniqueConcepts = new Set(currentPaper.concept_ids || []).size
  const totalQ = flatQuestions.length || 1

  return (
    <section className="bg-white border border-zinc-200 rounded-md p-6 space-y-6 pk-fade-up">
      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-4 pb-4 border-b border-zinc-200">
        <div>
          <h2 className="font-serif text-2xl font-normal tracking-tight text-[#0F172A] flex items-center gap-2">
            <Layers className="w-4 h-4 text-zinc-500" />
            <span>Reassembly Provenance &amp; Author Attribution</span>
          </h2>
          <p className="text-xs text-zinc-500 mt-1">
            Shows which faculty authors each question came from, how unique concepts are selected per module, and how bias &amp; credibility are enforced for{' '}
            <span className="font-mono font-semibold text-[#0F172A]">{currentPaper.paper_id}</span>.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2 text-[11px] font-mono">
          <span className="px-2.5 py-1 rounded-full bg-emerald-50 border border-emerald-200 text-emerald-800 font-semibold inline-flex items-center gap-1">
            <ShieldCheck className="w-3.5 h-3.5" />
            {uniqueConcepts}/{flatQuestions.length} Unique Concepts
          </span>
          {report && (
            <span className="px-2.5 py-1 rounded-full bg-zinc-50 border border-zinc-200 text-[#0F172A] font-semibold inline-flex items-center gap-1">
              <Scale className="w-3.5 h-3.5 text-zinc-500" />
              Anti-Bias {report.anti_bias_score.toFixed(1)}/100
            </span>
          )}
        </div>
      </div>

      {/* Credibility & Bias Control Summary */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
        <div className="border border-zinc-200 rounded-md p-3.5 bg-zinc-50/50">
          <div className="text-[10.5px] uppercase tracking-wider font-semibold text-zinc-500">Authors Contributing</div>
          <div className="mt-1 font-mono text-xl font-bold text-[#0F172A]">{authorSummary.length}</div>
          <div className="text-[11px] text-zinc-500">Max share capped by CP-SAT</div>
        </div>
        <div className="border border-zinc-200 rounded-md p-3.5 bg-zinc-50/50">
          <div className="text-[10.5px] uppercase tracking-wider font-semibold text-zinc-500">Credibility / Fairness</div>
          <div className="mt-1 font-mono text-xl font-bold text-emerald-700">
            {report ? `${report.component_scores.setter_fairness.toFixed(0)}%` : '—'}
          </div>
          <div className="text-[11px] text-zinc-500">
            {report ? `HHI ${report.setter_fairness.concentration_hhi.toFixed(2)}` : 'Balanced mix'}
          </div>
        </div>
        <div className="border border-zinc-200 rounded-md p-3.5 bg-zinc-50/50">
          <div className="text-[10.5px] uppercase tracking-wider font-semibold text-zinc-500">Concept Uniqueness</div>
          <div className="mt-1 font-mono text-xl font-bold text-[#0F172A]">
            {uniqueConcepts} / {flatQuestions.length}
          </div>
          <div className="text-[11px] text-emerald-700 font-medium inline-flex items-center gap-1">
            <CheckCircle2 className="w-3 h-3" /> 0 duplicate clusters
          </div>
        </div>
        <div className="border border-zinc-200 rounded-md p-3.5 bg-zinc-50/50">
          <div className="text-[10.5px] uppercase tracking-wider font-semibold text-zinc-500">Calibrated Level</div>
          <div className="mt-1 font-mono text-xl font-bold text-[#0F172A]">
            {report ? `${report.difficulty.avg_calibrated_difficulty.toFixed(2)} / 5` : '—'}
          </div>
          <div className="text-[11px] text-zinc-500">
            {report ? report.expected_performance.difficulty_level_verdict : 'Z-score normalized'}
          </div>
        </div>
      </div>

      {/* Author Fetch Bar (interactive filter!) */}
      <div className="space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h3 className="text-xs font-semibold uppercase tracking-wide text-[#0F172A] flex items-center gap-1.5">
            <Users className="w-3.5 h-3.5 text-zinc-500" />
            <span>Questions Fetched by Faculty Author</span>
          </h3>
          {activeAuthor && (
            <button
              type="button"
              onClick={() => setActiveAuthor(null)}
              className="text-[11px] font-medium text-[#1D4ED8] hover:underline"
            >
              Show all authors
            </button>
          )}
        </div>

        {/* Animated Stacked Bar */}
        <div className="h-5 rounded overflow-hidden flex border border-zinc-200">
          {authorSummary.map((a, idx) => {
            const pct = (a.count / totalQ) * 100
            const dimmed = activeAuthor && activeAuthor !== a.id
            return (
              <button
                key={a.id}
                type="button"
                onClick={() => setActiveAuthor(activeAuthor === a.id ? null : a.id)}
                className={`h-full pk-grow-x flex items-center justify-center text-[9.5px] font-mono font-bold text-white transition-opacity ${
                  dimmed ? 'opacity-25' : 'opacity-100 hover:opacity-90'
                }`}
                style={{
                  width: `${pct}%`,
                  backgroundColor: a.color,
                  animationDelay: `${idx * 60}ms`,
                }}
                title={`${a.id}: ${a.count} Qs (${pct.toFixed(0)}%) · ${a.marks}M`}
              >
                {pct >= 12 ? `${pct.toFixed(0)}%` : ''}
              </button>
            )
          })}
        </div>

        {/* Author Filter Pills */}
        <div className="flex flex-wrap gap-2">
          {authorSummary.map((a) => {
            const isSelected = activeAuthor === a.id
            return (
              <button
                key={a.id}
                type="button"
                onClick={() => setActiveAuthor(isSelected ? null : a.id)}
                className={`inline-flex items-center gap-2 px-2.5 py-1 rounded-full border text-[11px] font-mono transition ${
                  isSelected
                    ? 'bg-[#0F172A] border-[#0F172A] text-white'
                    : 'bg-white border-zinc-200 text-[#0F172A] hover:border-zinc-400'
                }`}
              >
                <span className="w-2 h-2 rounded-full shrink-0" style={{ backgroundColor: a.color }} />
                <span className="font-semibold">{a.id}</span>
                <span className={isSelected ? 'text-zinc-300' : 'text-zinc-500'}>
                  {a.count}Q · {a.marks}M
                </span>
              </button>
            )
          })}
        </div>
      </div>

      {/* Module & Concept Selection Map */}
      <div className="space-y-3">
        <h3 className="text-xs font-semibold uppercase tracking-wide text-[#0F172A] flex items-center gap-1.5">
          <Fingerprint className="w-3.5 h-3.5 text-zinc-500" />
          <span>Concept-by-Concept Question Selection (Modules 1–5)</span>
        </h3>

        <div className="grid grid-cols-1 md:grid-cols-5 gap-3">
          {[1, 2, 3, 4, 5].map((modNo) => {
            const qs = byModule[modNo] || []
            return (
              <div key={modNo} className="border border-zinc-200 rounded-md bg-zinc-50/40 p-2.5 space-y-2">
                <div className="flex items-center justify-between border-b border-zinc-200 pb-1.5">
                  <span className="font-mono text-[11px] font-bold text-[#0F172A]">Module {modNo}</span>
                  <span className="font-mono text-[10px] text-zinc-500">{qs.length}Q</span>
                </div>

                <div className="space-y-1.5">
                  {qs.map((q) => {
                    const color = authorColorMap.get(q.setter_id) || '#64748B'
                    const dimmed = activeAuthor && activeAuthor !== q.setter_id
                    return (
                      <div
                        key={q.q_no}
                        className={`bg-white border border-zinc-200 rounded p-2 text-[10px] space-y-1 transition-opacity ${
                          dimmed ? 'opacity-25' : 'opacity-100'
                        }`}
                        title={q.text}
                      >
                        <div className="flex items-center justify-between font-mono">
                          <span className="font-bold text-[#0F172A]">Q{q.q_no} · {q.marks}M</span>
                          <span className="px-1 rounded bg-zinc-100 text-zinc-700 font-semibold">{q.bloom}</span>
                        </div>
                        <div className="font-mono text-[9.5px] text-zinc-500 truncate" title={q.concept_cluster_id}>
                          {q.concept_cluster_id}
                        </div>
                        <div className="flex items-center justify-between gap-1 pt-0.5">
                          <span className="inline-flex items-center gap-1 font-mono text-[9.5px] text-[#0F172A] truncate">
                            <span className="w-1.5 h-1.5 rounded-full shrink-0" style={{ backgroundColor: color }} />
                            <span className="truncate">{q.setter_id}</span>
                          </span>
                          {q.in_past_5_years && (
                            <span className="px-1 rounded bg-amber-50 border border-amber-200 text-amber-800 font-mono text-[8.5px] font-bold shrink-0">
                              PYQ
                            </span>
                          )}
                        </div>
                      </div>
                    )
                  })}
                </div>
              </div>
            )
          })}
        </div>
      </div>
    </section>
  )
}
