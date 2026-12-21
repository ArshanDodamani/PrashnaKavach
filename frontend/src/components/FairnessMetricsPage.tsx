import React, { useEffect, useMemo, useState } from 'react'
import {
  Scale,
  ShieldCheck,
  TrendingUp,
  History,
  BarChart3,
  Users,
  Sparkles,
  ArrowLeft,
  ChevronDown,
  ChevronUp,
} from 'lucide-react'
import { FairnessReport, Paper } from '../types'
import { api } from '../api'

interface FairnessMetricsPageProps {
  papers: Paper[]
  defaultPaper: Paper | null
  onGoToAssembly?: () => void
}

/* -------------------------------------------------------------------------- */
/* Animated Number Hook                                                       */
/* -------------------------------------------------------------------------- */
function useCountUp(target: number, durationMs = 750, decimals = 1): string {
  const [display, setDisplay] = useState(0)

  useEffect(() => {
    let raf = 0
    const start = performance.now()
    const tick = (now: number) => {
      const progress = Math.min(1, (now - start) / durationMs)
      const eased = 1 - Math.pow(1 - progress, 3)
      setDisplay(target * eased)
      if (progress < 1) raf = requestAnimationFrame(tick)
    }
    raf = requestAnimationFrame(tick)
    return () => cancelAnimationFrame(raf)
  }, [target, durationMs])

  return display.toFixed(decimals)
}

/* -------------------------------------------------------------------------- */
/* SVG Circular Radial Gauge                                                  */
/* -------------------------------------------------------------------------- */
const RadialGauge: React.FC<{
  value: number
  max?: number
  size?: number
  stroke?: number
  color: string
  trackColor?: string
  label: string
  sublabel?: string
}> = ({ value, max = 100, size = 108, stroke = 9, color, trackColor = '#E4E4E7', label, sublabel }) => {
  const radius = (size - stroke) / 2
  const circumference = 2 * Math.PI * radius
  const pct = Math.max(0, Math.min(1, value / max))
  const [animatedPct, setAnimatedPct] = useState(0)

  useEffect(() => {
    const id = requestAnimationFrame(() => setAnimatedPct(pct))
    return () => cancelAnimationFrame(id)
  }, [pct])

  const offset = circumference * (1 - animatedPct)

  return (
    <div className="relative inline-flex items-center justify-center" style={{ width: size, height: size }}>
      <svg width={size} height={size} className="-rotate-90">
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          fill="none"
          stroke={trackColor}
          strokeWidth={stroke}
        />
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          fill="none"
          stroke={color}
          strokeWidth={stroke}
          strokeLinecap="round"
          strokeDasharray={circumference}
          strokeDashoffset={offset}
          style={{ transition: 'stroke-dashoffset 0.9s cubic-bezier(0.22, 1, 0.36, 1)' }}
        />
      </svg>
      <div className="absolute inset-0 flex flex-col items-center justify-center text-center leading-tight">
        <span className="font-mono font-bold text-lg text-[#0F172A]">{label}</span>
        {sublabel && <span className="text-[10px] font-mono text-zinc-500">{sublabel}</span>}
      </div>
    </div>
  )
}

/* -------------------------------------------------------------------------- */
/* 6-Axis Fairness Radar Chart (SVG)                                          */
/* -------------------------------------------------------------------------- */
const RadarChart: React.FC<{ scores: FairnessReport['component_scores'] }> = ({ scores }) => {
  const axes = [
    { key: 'setter_fairness' as const, label: 'Setter' },
    { key: 'difficulty_balance' as const, label: 'Difficulty' },
    { key: 'module_weightage' as const, label: 'Modules' },
    { key: 'bloom_balance' as const, label: "Bloom's" },
    { key: 'co_coverage' as const, label: 'COs' },
    { key: 'pyq_freshness' as const, label: 'PYQ Cap' },
  ]

  const cx = 140
  const cy = 128
  const rMax = 88
  const levels = [0.25, 0.5, 0.75, 1]

  const point = (index: number, ratio: number) => {
    const angle = (Math.PI * 2 * index) / axes.length - Math.PI / 2
    return [cx + Math.cos(angle) * rMax * ratio, cy + Math.sin(angle) * rMax * ratio] as const
  }

  const [scale, setScale] = useState(0.08)
  useEffect(() => {
    const id = requestAnimationFrame(() => setScale(1))
    return () => cancelAnimationFrame(id)
  }, [scores])

  const dataPoly = axes
    .map((a, i) => point(i, ((scores[a.key] || 0) / 100) * scale).join(','))
    .join(' ')

  return (
    <svg viewBox="0 0 280 256" className="w-full max-w-[300px] mx-auto overflow-visible">
      {/* Grid Rings */}
      {levels.map((lvl) => (
        <polygon
          key={lvl}
          points={axes.map((_, i) => point(i, lvl).join(',')).join(' ')}
          fill={lvl === 1 ? '#F8FAFC' : 'none'}
          stroke="#E4E4E7"
          strokeWidth={lvl === 1 ? 1.2 : 0.9}
        />
      ))}

      {/* Axis Spokes */}
      {axes.map((a, i) => {
        const [x, y] = point(i, 1)
        const [lx, ly] = point(i, 1.22)
        const val = scores[a.key] || 0
        return (
          <g key={a.key}>
            <line x1={cx} y1={cy} x2={x} y2={y} stroke="#E4E4E7" strokeWidth={1} />
            <text
              x={lx}
              y={ly - 4}
              textAnchor="middle"
              dominantBaseline="middle"
              className="fill-[#0F172A] text-[10px] font-semibold"
            >
              {a.label}
            </text>
            <text
              x={lx}
              y={ly + 8}
              textAnchor="middle"
              dominantBaseline="middle"
              className="fill-emerald-700 font-mono text-[9.5px] font-bold"
            >
              {val.toFixed(0)}
            </text>
          </g>
        )
      })}

      {/* Animated Data Polygon */}
      <polygon
        points={dataPoly}
        fill="rgba(16, 185, 129, 0.22)"
        stroke="#059669"
        strokeWidth={2.2}
        strokeLinejoin="round"
        style={{ transition: 'all 0.85s cubic-bezier(0.22, 1, 0.36, 1)' }}
      />

      {/* Vertex Dots */}
      {axes.map((a, i) => {
        const [x, y] = point(i, ((scores[a.key] || 0) / 100) * scale)
        return (
          <circle
            key={a.key}
            cx={x}
            cy={y}
            r={4}
            fill="#0F172A"
            stroke="#FFFFFF"
            strokeWidth={1.5}
            style={{ transition: 'all 0.85s cubic-bezier(0.22, 1, 0.36, 1)' }}
          />
        )
      })}
    </svg>
  )
}

/* -------------------------------------------------------------------------- */
/* Bloom Donut Chart (SVG)                                                    */
/* -------------------------------------------------------------------------- */
const BloomDonut: React.FC<{ tierCounts: FairnessReport['bloom']['tier_counts'] }> = ({ tierCounts }) => {
  const segments = [
    { key: 'lower', label: 'L1–L2', value: tierCounts.lower, color: '#0EA5E9' },
    { key: 'medium', label: 'L3–L4', value: tierCounts.medium, color: '#0F172A' },
    { key: 'higher', label: 'L5–L6', value: tierCounts.higher, color: '#10B981' },
  ]
  const total = segments.reduce((s, x) => s + x.value, 0) || 1
  const r = 46
  const circ = 2 * Math.PI * r
  let acc = 0

  return (
    <div className="flex flex-col sm:flex-row items-center justify-center gap-6">
      <div className="relative w-32 h-32 shrink-0">
        <svg viewBox="0 0 120 120" className="w-full h-full -rotate-90">
          <circle cx={60} cy={60} r={r} fill="none" stroke="#F4F4F5" strokeWidth={16} />
          {segments.map((seg) => {
            const frac = seg.value / total
            const dash = frac * circ
            const offset = -acc * circ
            acc += frac
            return (
              <circle
                key={seg.key}
                cx={60}
                cy={60}
                r={r}
                fill="none"
                stroke={seg.color}
                strokeWidth={16}
                strokeDasharray={`${dash} ${circ - dash}`}
                strokeDashoffset={offset}
                className="transition-all duration-700"
              />
            )
          })}
        </svg>
        <div className="absolute inset-0 flex flex-col items-center justify-center">
          <span className="font-mono font-bold text-base text-[#0F172A]">{total}Q</span>
          <span className="text-[9px] uppercase tracking-wider text-zinc-500">Total</span>
        </div>
      </div>

      <div className="space-y-2.5 w-full max-w-[190px]">
        {segments.map((seg) => {
          const pct = (seg.value / total) * 100
          return (
            <div key={seg.key} className="flex items-center justify-between text-xs">
              <div className="flex items-center gap-2">
                <span className="w-2.5 h-2.5 rounded-sm shrink-0" style={{ backgroundColor: seg.color }} />
                <span className="font-mono font-semibold text-[#0F172A]">{seg.label}</span>
              </div>
              <span className="font-mono text-zinc-600">
                <strong className="text-[#0F172A]">{pct.toFixed(0)}%</strong> ({seg.value}Q)
              </span>
            </div>
          )
        })}
      </div>
    </div>
  )
}

/* -------------------------------------------------------------------------- */
/* Color Palette for Setters                                                  */
/* -------------------------------------------------------------------------- */
const SETTER_COLORS = ['#0F172A', '#0284C7', '#059669', '#D97706', '#6366F1', '#EC4899', '#64748B']

function getToneColor(score: number) {
  if (score >= 82) return { hex: '#059669', badge: 'bg-emerald-50 border-emerald-200 text-emerald-800' }
  if (score >= 68) return { hex: '#0284C7', badge: 'bg-sky-50 border-sky-200 text-sky-800' }
  if (score >= 50) return { hex: '#D97706', badge: 'bg-amber-50 border-amber-200 text-amber-800' }
  return { hex: '#DC2626', badge: 'bg-red-50 border-red-200 text-red-800' }
}

/* -------------------------------------------------------------------------- */
/* Main Dedicated Page                                                        */
/* -------------------------------------------------------------------------- */
export const FairnessMetricsPage: React.FC<FairnessMetricsPageProps> = ({
  papers,
  defaultPaper,
  onGoToAssembly,
}) => {
  const [selectedPaperId, setSelectedPaperId] = useState<string>(defaultPaper?.paper_id || papers[0]?.paper_id || '')
  const [pyqCapPercent, setPyqCapPercent] = useState<number>(40)
  const [report, setReport] = useState<FairnessReport | null>(null)
  const [loading, setLoading] = useState(false)
  const [showReused, setShowReused] = useState(false)

  useEffect(() => {
    if (!selectedPaperId && (defaultPaper?.paper_id || papers[0]?.paper_id)) {
      setSelectedPaperId(defaultPaper?.paper_id || papers[0]?.paper_id || '')
    }
  }, [defaultPaper, papers, selectedPaperId])

  const selectedPaper = useMemo(
    () => papers.find((p) => p.paper_id === selectedPaperId) || defaultPaper || papers[0] || null,
    [papers, selectedPaperId, defaultPaper]
  )

  useEffect(() => {
    if (!selectedPaper) {
      setReport(null)
      return
    }
    let cancelled = false
    const needsFetch =
      !selectedPaper.fairness_report ||
      Math.abs(selectedPaper.fairness_report.pyq_overlap.target_cap_percent - pyqCapPercent) > 0.5

    if (selectedPaper.fairness_report && !needsFetch) {
      setReport(selectedPaper.fairness_report)
      return
    }

    setLoading(true)
    api.getPaperFairness(selectedPaper.paper_id, pyqCapPercent / 100)
      .then((res) => {
        if (!cancelled) setReport(res.fairness_report)
      })
      .catch(() => {
        if (!cancelled && selectedPaper.fairness_report) setReport(selectedPaper.fairness_report)
      })
      .finally(() => {
        if (!cancelled) setLoading(false)
      })
    return () => {
      cancelled = true
    }
  }, [selectedPaper?.paper_id, selectedPaper?.fairness_report, pyqCapPercent])

  const antiBiasAnim = useCountUp(report?.anti_bias_score || 0, 800, 1)
  const expectedAvgAnim = useCountUp(report?.expected_performance.expected_average_percent || 0, 800, 1)
  const pyqAnim = useCountUp(report?.pyq_overlap.reused_percent || 0, 800, 1)
  const diffAnim = useCountUp(report?.difficulty.avg_calibrated_difficulty || 0, 800, 2)

  if (!selectedPaper || !report) {
    return (
      <div className="bg-white border border-zinc-200 rounded-lg p-12 text-center max-w-lg mx-auto my-10 space-y-4 pk-fade-up">
        <Scale className="w-8 h-8 text-zinc-400 mx-auto" />
        <div className="space-y-1">
          <h2 className="font-serif text-xl text-[#0F172A]">No Generated Paper Selected</h2>
          <p className="text-xs text-zinc-500">
            {loading
              ? 'Loading fairness and anti-bias analytics...'
              : 'Generate a question paper first to inspect its bias score, balance charts, and expected performance.'}
          </p>
        </div>
        {onGoToAssembly && (
          <button
            onClick={onGoToAssembly}
            className="inline-flex items-center gap-1.5 px-4 py-2 rounded bg-[#0F172A] hover:bg-[#1E293B] text-white text-xs font-medium transition"
          >
            <ArrowLeft className="w-3.5 h-3.5" />
            <span>Go to Paper Assembly</span>
          </button>
        )}
      </div>
    )
  }

  const tone = getToneColor(report.anti_bias_score)
  const diff = report.difficulty
  const perf = report.expected_performance
  const pyq = report.pyq_overlap
  const maxModPct = Math.max(...report.module_weightage.map((m) => m.marks_percent), 28)
  const maxHistPct = Math.max(...perf.score_histogram.map((b) => b.percent), 1)
  const diffPosPct = Math.max(0, Math.min(100, ((diff.avg_calibrated_difficulty - 1) / 4) * 100))

  // Build SVG bell-curve polyline matching histogram centers
  const curvePoints = perf.score_histogram
    .map((b, i) => {
      const x = 10 + i * 20
      const y = 92 - (b.percent / maxHistPct) * 74
      return `${x},${y}`
    })
    .join(' ')

  return (
    <div key={`${selectedPaper.paper_id}-${pyqCapPercent}`} className="space-y-6 pb-8">
      {/* Page Header & Controls */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 pb-5 border-b border-zinc-200 pk-fade-up">
        <div className="space-y-1">
          <div className="flex items-center gap-2">
            <h1 className="font-serif text-2xl font-normal tracking-tight text-[#0F172A] flex items-center gap-2">
              <Scale className="w-5 h-5 text-zinc-600" />
              <span>Bias &amp; Fairness Analytics</span>
            </h1>
            <span className={`px-2.5 py-0.5 rounded-full border text-[11px] font-semibold inline-flex items-center gap-1 ${tone.badge}`}>
              <ShieldCheck className="w-3 h-3" />
              {report.bias_verdict}
            </span>
          </div>
          <p className="text-xs text-zinc-500">
            Visual proof of concept showing anti-bias balancing, calibrated difficulty, chapter weightage, and PYQ reuse.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          {papers.length > 0 && (
            <select
              value={selectedPaper.paper_id}
              onChange={(e) => setSelectedPaperId(e.target.value)}
              className="px-3 py-1.5 rounded bg-white border border-zinc-200 text-xs font-mono font-semibold text-[#0F172A] focus:outline-none focus:border-[#0F172A]"
            >
              {papers.map((p) => (
                <option key={p.paper_id} value={p.paper_id}>
                  {p.course_code} · {p.set_type} · {p.paper_id.slice(-6)}
                </option>
              ))}
            </select>
          )}
          <div className="inline-flex rounded border border-zinc-200 bg-zinc-50 p-0.5 text-xs">
            {[40, 20].map((cap) => (
              <button
                key={cap}
                type="button"
                onClick={() => setPyqCapPercent(cap)}
                className={`px-2.5 py-1 rounded font-mono font-semibold transition ${
                  pyqCapPercent === cap
                    ? 'bg-[#0F172A] text-white shadow-sm'
                    : 'text-zinc-600 hover:text-[#0F172A]'
                }`}
              >
                {cap}% PYQ
              </button>
            ))}
          </div>
        </div>
      </div>

      {/* HERO HIGHLIGHTED KPI STRIP */}
      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        {/* KPI 1: Anti-Bias Score */}
        <div
          className="bg-white border-2 border-emerald-500/40 rounded-lg p-5 flex items-center justify-between gap-3 shadow-sm hover:shadow-md transition pk-fade-up"
          style={{ animationDelay: '60ms' }}
        >
          <div className="space-y-1.5">
            <span className="text-[11px] font-semibold uppercase tracking-wider text-zinc-500">
              Anti-Bias Score
            </span>
            <div className="flex items-center gap-1.5">
              <span className="px-2 py-0.5 rounded bg-zinc-100 text-[10px] font-mono font-semibold text-zinc-700">
                Bias: {report.bias_index.toFixed(1)}
              </span>
            </div>
            <div className="text-[11px] text-emerald-700 font-medium flex items-center gap-1">
              <Sparkles className="w-3 h-3" />
              {report.repeated_concepts_count === 0 ? '0 Repeat Concepts' : `${report.repeated_concepts_count} Overlap`}
            </div>
          </div>
          <RadialGauge
            value={report.anti_bias_score}
            color={tone.hex}
            label={antiBiasAnim}
            sublabel="/ 100"
          />
        </div>

        {/* KPI 2: Difficulty Balance */}
        <div
          className="bg-white border border-zinc-200 rounded-lg p-5 flex flex-col justify-between gap-3 shadow-sm hover:shadow-md transition pk-fade-up"
          style={{ animationDelay: '120ms' }}
        >
          <div className="flex items-center justify-between">
            <span className="text-[11px] font-semibold uppercase tracking-wider text-zinc-500">
              Difficulty Level
            </span>
            <span className={`px-2 py-0.5 rounded-full text-[10px] font-semibold border ${
              perf.difficulty_level_verdict === 'Optimal / Balanced'
                ? 'bg-emerald-50 border-emerald-200 text-emerald-800'
                : 'bg-amber-50 border-amber-200 text-amber-800'
            }`}>
              {perf.difficulty_level_verdict}
            </span>
          </div>

          <div className="flex items-baseline gap-2">
            <span className="font-mono font-bold text-3xl text-[#0F172A]">{diffAnim}</span>
            <span className="font-mono text-xs text-zinc-400">/ 5.0</span>
            <span className="ml-auto font-mono text-[10px] px-1.5 py-0.5 rounded bg-zinc-100 text-zinc-600">
              Raw {diff.avg_raw_difficulty.toFixed(2)}
            </span>
          </div>

          <div className="space-y-1">
            <div className="relative h-2.5 rounded-full bg-gradient-to-r from-emerald-200 via-sky-200 to-amber-300">
              <div
                className="absolute top-0 bottom-0 bg-emerald-600/25 border-x border-emerald-700/50"
                style={{ left: '40%', width: '20%' }}
              />
              <div
                className="absolute -top-1 w-3 h-4.5 rounded-sm bg-[#0F172A] border border-white shadow transition-all duration-700"
                style={{ left: `calc(${diffPosPct}% - 6px)` }}
              />
            </div>
            <div className="flex justify-between text-[9px] font-mono text-zinc-500">
              <span>Easy</span>
              <span className="text-emerald-700 font-bold">2.6–3.4 Target</span>
              <span>Tough</span>
            </div>
          </div>
        </div>

        {/* KPI 3: Expected Performance */}
        <div
          className="bg-white border border-zinc-200 rounded-lg p-5 flex items-center justify-between gap-3 shadow-sm hover:shadow-md transition pk-fade-up"
          style={{ animationDelay: '180ms' }}
        >
          <div className="space-y-1.5">
            <span className="text-[11px] font-semibold uppercase tracking-wider text-zinc-500">
              Expected Avg
            </span>
            <div className="flex flex-wrap gap-1.5">
              <span className="px-2 py-0.5 rounded bg-emerald-50 border border-emerald-200 text-[10px] font-mono font-semibold text-emerald-800">
                Pass {perf.expected_pass_rate.toFixed(0)}%
              </span>
              <span className="px-2 py-0.5 rounded bg-sky-50 border border-sky-200 text-[10px] font-mono font-semibold text-sky-800">
                Dist {perf.expected_distinction_rate.toFixed(0)}%
              </span>
            </div>
            <div className="text-[10px] font-mono text-zinc-400">Modeled Estimate</div>
          </div>
          <RadialGauge
            value={perf.expected_average_percent}
            color="#0284C7"
            label={`${expectedAvgAnim}%`}
            sublabel="avg score"
          />
        </div>

        {/* KPI 4: PYQ Overlap vs Cap */}
        <div
          className="bg-white border border-zinc-200 rounded-lg p-5 flex items-center justify-between gap-3 shadow-sm hover:shadow-md transition pk-fade-up"
          style={{ animationDelay: '240ms' }}
        >
          <div className="space-y-1.5">
            <span className="text-[11px] font-semibold uppercase tracking-wider text-zinc-500">
              PYQ Repeat
            </span>
            <div className="flex items-center gap-1.5">
              <span className={`px-2 py-0.5 rounded border text-[10px] font-mono font-semibold ${
                pyq.within_target_cap
                  ? 'bg-emerald-50 border-emerald-200 text-emerald-800'
                  : 'bg-red-50 border-red-200 text-red-800'
              }`}>
                Cap {pyq.target_cap_percent.toFixed(0)}%
              </span>
            </div>
            <div className="text-[11px] font-mono text-zinc-500">
              {pyq.reused_count}/{pyq.total_questions} Qs · <strong className="text-emerald-700">{pyq.fresh_percent.toFixed(0)}% New</strong>
            </div>
          </div>
          <RadialGauge
            value={pyq.reused_percent}
            color={pyq.within_target_cap ? '#0F172A' : '#DC2626'}
            label={`${pyqAnim}%`}
            sublabel="reused"
          />
        </div>
      </div>

      {/* VISUAL CHARTS ROW 1: 6-Axis Radar + Module Weightage Columns */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        {/* 6-Axis Fairness Radar */}
        <div
          className="lg:col-span-5 bg-white border border-zinc-200 rounded-lg p-5 flex flex-col justify-between shadow-sm pk-fade-up"
          style={{ animationDelay: '280ms' }}
        >
          <div className="flex items-center justify-between mb-2">
            <h2 className="text-xs font-semibold uppercase tracking-wider text-[#0F172A]">
              Fairness Radar
            </h2>
            <span className="text-[10px] font-mono text-zinc-500">6 Dimensions</span>
          </div>
          <RadarChart scores={report.component_scores} />
        </div>

        {/* Module Weightage & Marks Vertical Bar Chart */}
        <div
          className="lg:col-span-7 bg-white border border-zinc-200 rounded-lg p-5 flex flex-col justify-between shadow-sm pk-fade-up"
          style={{ animationDelay: '340ms' }}
        >
          <div className="flex flex-wrap items-center justify-between gap-2 mb-4">
            <h2 className="text-xs font-semibold uppercase tracking-wider text-[#0F172A] flex items-center gap-1.5">
              <BarChart3 className="w-3.5 h-3.5 text-zinc-500" />
              <span>Chapter / Module Marks Weightage</span>
            </h2>
            <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-zinc-100 text-zinc-600">
              {report.total_pool_marks}M Pool · {report.effective_max_marks}M Exam
            </span>
          </div>

          <div className="relative h-52 flex items-end justify-around gap-3 pt-6 pb-1 px-2 border-b border-zinc-200">
            {/* 20% Ideal Dashed Target Line */}
            <div
              className="absolute left-0 right-0 border-t border-dashed border-emerald-600/70 pointer-events-none"
              style={{ bottom: `${(20 / maxModPct) * 82}%` }}
            >
              <span className="absolute right-1 -top-4 text-[9px] font-mono font-semibold text-emerald-700 bg-white px-1">
                20% target
              </span>
            </div>

            {report.module_weightage.map((m, idx) => {
              const barHeight = Math.max(8, (m.marks_percent / maxModPct) * 82)
              return (
                <div key={m.module_no} className="flex-1 flex flex-col items-center justify-end h-full gap-1.5 z-10">
                  <div className="text-center leading-tight">
                    <div className="font-mono text-[11px] font-bold text-[#0F172A]">
                      {m.marks_percent.toFixed(0)}%
                    </div>
                    <div className="font-mono text-[9.5px] text-zinc-500">
                      {m.pool_marks}M · {m.question_count}Q
                    </div>
                  </div>
                  <div
                    className="w-full max-w-[56px] rounded-t-md bg-gradient-to-t from-[#0F172A] to-sky-700 hover:to-emerald-600 transition-colors pk-grow-y shadow-sm"
                    style={{ height: `${barHeight}%`, animationDelay: `${360 + idx * 70}ms` }}
                    title={`Module ${m.module_no}: ${m.pool_marks} marks (${m.marks_percent}%), PYQ: ${m.pyq_count}Q`}
                  />
                </div>
              )
            })}
          </div>

          <div className="grid grid-cols-5 text-center pt-2">
            {report.module_weightage.map((m) => (
              <div key={m.module_no} className="text-[11px] font-mono font-semibold text-[#0F172A]">
                M{m.module_no}
                {m.pyq_count > 0 && (
                  <span className="block text-[9px] font-normal text-amber-700">{m.pyq_count} PYQ</span>
                )}
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* VISUAL CHARTS ROW 2: Score Distribution Curve + Difficulty Calibration + Bloom Donut */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
        {/* Expected Score Distribution Bell Curve */}
        <div
          className="bg-white border border-zinc-200 rounded-lg p-5 space-y-3 shadow-sm pk-fade-up"
          style={{ animationDelay: '380ms' }}
        >
          <div className="flex items-center justify-between">
            <h2 className="text-xs font-semibold uppercase tracking-wider text-[#0F172A] flex items-center gap-1.5">
              <TrendingUp className="w-3.5 h-3.5 text-zinc-500" />
              <span>Expected Score Curve</span>
            </h2>
            <span className="text-[9px] font-mono px-1.5 py-0.5 rounded bg-zinc-100 text-zinc-500">
              Modeled
            </span>
          </div>

          <div className="relative h-40">
            {/* Histogram Bars */}
            <div className="absolute inset-0 grid grid-cols-5 gap-2 items-end pb-5 px-1">
              {perf.score_histogram.map((b, idx) => {
                const hPct = Math.max(8, (b.percent / maxHistPct) * 80)
                return (
                  <div key={b.range} className="flex flex-col items-center justify-end h-full gap-1">
                    <span className="text-[9.5px] font-mono font-semibold text-[#0F172A]">
                      {b.percent.toFixed(0)}%
                    </span>
                    <div
                      className="w-full rounded-t bg-sky-500/25 border border-sky-600/40 pk-grow-y"
                      style={{ height: `${hPct}%`, animationDelay: `${420 + idx * 60}ms` }}
                    />
                  </div>
                )
              })}
            </div>

            {/* Smooth Bell Overlay Stroke */}
            <svg viewBox="0 0 100 100" preserveAspectRatio="none" className="absolute inset-0 w-full h-[calc(100%-20px)] pointer-events-none">
              <polyline
                points={curvePoints}
                fill="none"
                stroke="#0F172A"
                strokeWidth={2}
                strokeLinecap="round"
                strokeLinejoin="round"
                className="pk-draw-line"
              />
            </svg>

            <div className="absolute bottom-0 inset-x-0 grid grid-cols-5 text-center text-[9.5px] font-mono text-zinc-500">
              {perf.score_histogram.map((b) => (
                <span key={b.range}>{b.range}</span>
              ))}
            </div>
          </div>
        </div>

        {/* Raw vs Calibrated Difficulty Shift */}
        <div
          className="bg-white border border-zinc-200 rounded-lg p-5 space-y-4 shadow-sm pk-fade-up"
          style={{ animationDelay: '440ms' }}
        >
          <div className="flex items-center justify-between">
            <h2 className="text-xs font-semibold uppercase tracking-wider text-[#0F172A]">
              Bias Calibration Shift
            </h2>
            <span className="text-[10px] font-mono text-emerald-700 font-semibold">
              ±{diff.max_bias_shift_corrected.toFixed(2)} max Δ
            </span>
          </div>

          <div className="space-y-3.5 pt-1">
            {(['EASY', 'MEDIUM', 'HARD'] as const).map((tier, idx) => {
              const rawVal = diff.raw_tiers[tier] || 0
              const calVal = diff.calibrated_tiers[tier] || 0
              const maxT = Math.max(report.total_questions, 1)
              const color = tier === 'EASY' ? 'bg-emerald-500' : tier === 'MEDIUM' ? 'bg-sky-600' : 'bg-amber-500'
              return (
                <div key={tier} className="space-y-1">
                  <div className="flex justify-between text-[11px] font-mono">
                    <span className="font-semibold text-[#0F172A]">{tier}</span>
                    <span className="text-zinc-500">
                      {rawVal}Q → <strong className="text-[#0F172A]">{calVal}Q</strong>
                    </span>
                  </div>
                  <div className="space-y-1">
                    <div className="h-2 bg-zinc-100 rounded-full overflow-hidden">
                      <div
                        className="h-full bg-zinc-400 rounded-full pk-grow-x"
                        style={{ width: `${(rawVal / maxT) * 100}%`, animationDelay: `${460 + idx * 80}ms` }}
                        title={`Before calibration: ${rawVal}Q`}
                      />
                    </div>
                    <div className="h-2 bg-zinc-100 rounded-full overflow-hidden">
                      <div
                        className={`h-full rounded-full pk-grow-x ${color}`}
                        style={{ width: `${(calVal / maxT) * 100}%`, animationDelay: `${520 + idx * 80}ms` }}
                        title={`After calibration: ${calVal}Q`}
                      />
                    </div>
                  </div>
                </div>
              )
            })}
          </div>

          <div className="flex items-center gap-4 text-[10px] font-mono text-zinc-500 pt-1">
            <span className="inline-flex items-center gap-1.5">
              <span className="w-2.5 h-2 rounded-sm bg-zinc-400" /> Raw
            </span>
            <span className="inline-flex items-center gap-1.5">
              <span className="w-2.5 h-2 rounded-sm bg-sky-600" /> Z-Score Calibrated
            </span>
          </div>
        </div>

        {/* Bloom's Donut */}
        <div
          className="bg-white border border-zinc-200 rounded-lg p-5 flex flex-col justify-between shadow-sm pk-fade-up"
          style={{ animationDelay: '500ms' }}
        >
          <div className="flex items-center justify-between mb-3">
            <h2 className="text-xs font-semibold uppercase tracking-wider text-[#0F172A]">
              Bloom&apos;s Taxonomy Mix
            </h2>
            <span className="text-[10px] font-mono text-zinc-500">Target 30/50/20</span>
          </div>
          <BloomDonut tierCounts={report.bloom.tier_counts} />
          <div className="grid grid-cols-5 gap-1.5 pt-4 mt-2 border-t border-zinc-100">
            {report.co_coverage.map((c) => (
              <div key={c.co} className="rounded bg-zinc-50 border border-zinc-200 py-1 text-center">
                <div className="text-[9.5px] font-mono font-bold text-[#0F172A]">{c.co}</div>
                <div className="text-[10px] font-mono text-emerald-700 font-semibold">{c.marks_percent.toFixed(0)}%</div>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* VISUAL STRIP ROW 3: Setter Share Stacked Bar + PYQ Gauge */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        {/* Setter Representation Stacked Bar */}
        <div
          className="bg-white border border-zinc-200 rounded-lg p-5 space-y-4 shadow-sm pk-fade-up"
          style={{ animationDelay: '540ms' }}
        >
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-xs font-semibold uppercase tracking-wider text-[#0F172A] flex items-center gap-1.5">
              <Users className="w-3.5 h-3.5 text-zinc-500" />
              <span>Paper Setter Distribution</span>
            </h2>
            <div className="flex gap-2 text-[10px] font-mono text-zinc-600">
              <span>{report.setter_fairness.unique_setters} setters</span>
              <span>·</span>
              <span>HHI {report.setter_fairness.concentration_hhi.toFixed(2)}</span>
            </div>
          </div>

          {/* Stacked Share Bar */}
          <div className="h-6 rounded-md overflow-hidden flex border border-zinc-200">
            {report.setter_fairness.setters.map((s, idx) => (
              <div
                key={s.setter_id}
                className="h-full pk-grow-x transition-opacity hover:opacity-85 flex items-center justify-center text-[9.5px] font-mono font-bold text-white truncate px-1"
                style={{
                  width: `${s.share_percent}%`,
                  backgroundColor: SETTER_COLORS[idx % SETTER_COLORS.length],
                  animationDelay: `${560 + idx * 50}ms`,
                }}
                title={`${s.setter_id}: ${s.question_count}Q (${s.share_percent}%) | Raw ${s.avg_raw_difficulty} → Cal ${s.avg_calibrated_difficulty}`}
              >
                {s.share_percent >= 12 ? `${s.share_percent.toFixed(0)}%` : ''}
              </div>
            ))}
          </div>

          {/* Compact Setter Legend Pills */}
          <div className="flex flex-wrap gap-2">
            {report.setter_fairness.setters.map((s, idx) => (
              <div
                key={s.setter_id}
                className="inline-flex items-center gap-1.5 px-2 py-1 rounded bg-zinc-50 border border-zinc-200 text-[10.5px] font-mono"
              >
                <span
                  className="w-2 h-2 rounded-full shrink-0"
                  style={{ backgroundColor: SETTER_COLORS[idx % SETTER_COLORS.length] }}
                />
                <span className="font-semibold text-[#0F172A]">{s.setter_id}</span>
                <span className="text-zinc-500">{s.question_count}Q</span>
                <span className={Math.abs(s.bias_correction_delta) > 0.2 ? 'text-amber-700 font-semibold' : 'text-emerald-700'}>
                  {s.bias_correction_delta >= 0 ? '+' : ''}{s.bias_correction_delta.toFixed(2)}Δ
                </span>
              </div>
            ))}
          </div>
        </div>

        {/* PYQ Overlap Visual Gauge */}
        <div
          className="bg-white border border-zinc-200 rounded-lg p-5 space-y-4 shadow-sm pk-fade-up"
          style={{ animationDelay: '600ms' }}
        >
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-xs font-semibold uppercase tracking-wider text-[#0F172A] flex items-center gap-1.5">
              <History className="w-3.5 h-3.5 text-zinc-500" />
              <span>Previous Year Syllabus Overlap</span>
            </h2>
            <span className={`text-[10px] font-mono font-semibold px-2 py-0.5 rounded border ${
              pyq.within_target_cap
                ? 'bg-emerald-50 border-emerald-200 text-emerald-800'
                : 'bg-red-50 border-red-200 text-red-800'
            }`}>
              {pyq.within_target_cap ? 'Compliant' : 'Over Cap'} · {pyq.target_cap_percent.toFixed(0)}% Max
            </span>
          </div>

          <div className="space-y-2">
            <div className="relative h-6 rounded-md bg-zinc-100 border border-zinc-200 overflow-hidden">
              <div
                className={`h-full pk-grow-x flex items-center pl-2 text-[10px] font-mono font-bold text-white ${
                  pyq.within_target_cap ? 'bg-[#0F172A]' : 'bg-red-600'
                }`}
                style={{ width: `${Math.min(100, Math.max(pyq.reused_percent, 0))}%` }}
              >
                {pyq.reused_percent >= 12 ? `${pyq.reused_percent.toFixed(0)}%` : ''}
              </div>
              <div
                className="absolute top-0 bottom-0 w-0.5 bg-amber-600"
                style={{ left: '20%' }}
                title="Prior repo default (20%)"
              />
              <div
                className="absolute top-0 bottom-0 w-0.5 bg-emerald-700"
                style={{ left: `${Math.min(100, pyq.target_cap_percent)}%` }}
                title={`Active cap (${pyq.target_cap_percent}%)`}
              />
            </div>

            <div className="flex flex-wrap justify-between text-[10px] font-mono text-zinc-500">
              <span>0% Fresh</span>
              <span className="text-amber-700">20% prior default</span>
              <span className="text-emerald-700 font-semibold">{pyq.target_cap_percent.toFixed(0)}% cap</span>
              <span>100%</span>
            </div>
          </div>

          <div className="flex flex-wrap items-center justify-between gap-2 pt-1">
            <div className="flex flex-wrap gap-1.5">
              {pyq.year_breakdown.map((yb) => (
                <span key={yb.year} className="px-2 py-0.5 rounded bg-amber-50 border border-amber-200 text-amber-800 text-[10px] font-mono font-semibold">
                  {yb.year}: {yb.count}Q
                </span>
              ))}
              {pyq.year_breakdown.length === 0 && (
                <span className="text-[11px] font-mono text-emerald-700 font-semibold">
                  100% Fresh Questions
                </span>
              )}
            </div>

            {pyq.reused_items.length > 0 && (
              <button
                type="button"
                onClick={() => setShowReused((v) => !v)}
                className="text-[11px] font-medium text-[#1D4ED8] hover:underline inline-flex items-center gap-1"
              >
                {showReused ? <ChevronUp className="w-3.5 h-3.5" /> : <ChevronDown className="w-3.5 h-3.5" />}
                {pyq.reused_items.length} PYQ Qs
              </button>
            )}
          </div>

          {showReused && pyq.reused_items.length > 0 && (
            <div className="border border-zinc-200 rounded divide-y divide-zinc-100 bg-zinc-50/50 max-h-40 overflow-y-auto">
              {pyq.reused_items.map((item, idx) => (
                <div key={idx} className="px-3 py-1.5 text-[11px] flex items-center justify-between gap-2">
                  <span className="truncate text-zinc-700">
                    <strong className="font-mono text-[#0F172A]">Q{item.q_no}</strong> · {item.text_preview}
                  </span>
                  <span className="font-mono text-[10px] text-amber-800 shrink-0">
                    M{item.module_no} · {item.marks}M
                  </span>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
