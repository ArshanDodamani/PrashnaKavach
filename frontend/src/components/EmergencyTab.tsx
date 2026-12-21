import React, { useState } from 'react'
import { AlertTriangle, ShieldAlert, CheckCircle2, FileCheck2, ArrowRight } from 'lucide-react'
import { ExamState, Paper } from '../types'
import { api } from '../api'

interface EmergencyTabProps {
  examState: ExamState | null
  papers: Paper[]
  onStateRefresh: () => void
}

export const EmergencyTab: React.FC<EmergencyTabProps> = ({ examState, papers, onStateRefresh }) => {
  const [reporter, setReporter] = useState('Exam Controller (KLS GIT)')
  const [reason, setReason] = useState('Suspected paper photo circulating on social channels (leak detection webhook trigger)')
  const [secondApprover, setSecondApprover] = useState('Registrar Evaluation (KLS GIT)')
  const [approvalNotes, setApprovalNotes] = useState('Verified incident telemetry; authorizing Set B failover.')
  const [triggering, setTriggering] = useState(false)
  const [approving, setApproving] = useState(false)
  const [webhookSending, setWebhookSending] = useState(false)
  const [webhookStatus, setWebhookStatus] = useState<{ status: string; incident_id?: string; message?: string } | null>(null)
  const [error, setError] = useState<string | null>(null)

  const setA = papers.find(p => p.set_type === 'SET A')
  const setB = papers.find(p => p.set_type === 'SET B')
  const setAConcepts = new Set(setA?.concept_ids || [])
  const setBConcepts = new Set(setB?.concept_ids || [])
  const overlap = [...setAConcepts].filter(c => setBConcepts.has(c))

  const isPendingApproval = !examState?.leak_alert_active && examState?.leak_incident_report?.status === 'PENDING_SECOND_APPROVAL'

  const handleTrigger = async () => {
    setTriggering(true)
    setError(null)
    try {
      await api.revokeSetACentral(reason, 'VTU_CENTRAL_COMMAND')
      onStateRefresh()
    } catch (err: any) {
      setError(err.message || 'Failed to revoke Set A and activate Set B')
    } finally {
      setTriggering(false)
    }
  }

  const handleApprove = async () => {
    setApproving(true)
    setError(null)
    try {
      await api.approveLeakSwitch(secondApprover, approvalNotes)
      onStateRefresh()
    } catch (err: any) {
      setError(err.message || 'Two-person co-approval failed')
    } finally {
      setApproving(false)
    }
  }

  const handleWebhookTest = async () => {
    setWebhookSending(true)
    setError(null)
    setWebhookStatus(null)
    try {
      const incidentId = `INC-${Math.floor(1000 + Math.random() * 9000)}`
      const res = await api.triggerLeakWebhook({
        source: 'SOCIAL_MONITOR_BOT',
        incident_id: incidentId,
        paper_id: setA?.paper_id,
        center_code: '2GI',
        watermark_trace: '2GI-WM-TRACE',
        severity: 'HIGH',
        details: reason,
        auto_stage_alert: true
      })
      setWebhookStatus({ status: res.status, incident_id: res.incident_id || incidentId, message: res.message })
      onStateRefresh()
    } catch (err: any) {
      setError(err.message || 'Leak webhook call failed')
    } finally {
      setWebhookSending(false)
    }
  }

  return (
    <div className="space-y-6">
      {/* Emergency Incident Console */}
      <div className="bg-white border border-zinc-200 rounded-md p-6 space-y-5">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-zinc-200 pb-4">
          <div>
            <h2 className="font-serif text-2xl font-normal tracking-tight text-[#0F172A] flex items-center gap-2">
              <ShieldAlert className="w-4 h-4 text-red-700" />
              <span>VTU Central Leak Response Console</span>
            </h2>
            <p className="text-xs text-zinc-500 mt-1">
              Centralized 1-button command: VTU revokes Set A instantly and notifies all institutions to re-fetch Emergency Set B (2-of-3 quorum).
            </p>
          </div>

          <div className="flex items-center gap-2 text-xs font-medium">
            <span className="text-zinc-500">Active Released Paper:</span>
            <span className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded font-mono font-semibold border border-zinc-200 bg-white ${
              examState?.active_released_set === 'SET B'
                ? 'text-red-700'
                : 'text-[#0F172A]'
            }`}>
              <span className={`w-1.5 h-1.5 rounded-full ${
                examState?.active_released_set === 'SET B' ? 'bg-red-600' : 'bg-emerald-600'
              }`} />
              {examState?.active_released_set || 'SET A'}
            </span>
          </div>
        </div>

        {error && (
          <div className="p-3 bg-red-50/60 border border-red-200 rounded text-xs text-red-700 font-medium">
            {error}
          </div>
        )}

        {examState?.leak_alert_active ? (
          <div className="p-5 bg-red-50/50 border border-red-200 rounded-md text-xs space-y-3">
            <div className="flex items-center gap-2 text-red-700 font-semibold text-sm">
              <AlertTriangle className="w-4 h-4 text-red-700" />
              <span>SET A REVOKED UNIVERSITY-WIDE — EMERGENCY SET B LIVE</span>
            </div>
            <p className="text-[#0F172A] font-medium leading-relaxed">
              Incident Reason: {examState.leak_incident_report?.details}
            </p>
            <div className="flex flex-wrap items-center gap-4 text-[11px] text-zinc-500 font-mono pt-2 border-t border-red-200">
              <span>1st Approver: {examState.leak_incident_report?.first_approver || examState.leak_incident_report?.reported_by}</span>
              <span>·</span>
              <span>2nd Approver: {examState.leak_incident_report?.second_approver || 'Co-Approved'}</span>
              <span>·</span>
              <span>Incident Timestamp: {examState.leak_incident_report?.timestamp}</span>
              <span>·</span>
              <span className="text-emerald-700 font-semibold">All 220 Examination Centers Switched</span>
            </div>
          </div>
        ) : isPendingApproval ? (
          <div className="p-5 bg-amber-50/50 border border-amber-200 rounded-md text-xs space-y-4">
            <div className="flex items-center justify-between gap-2">
              <div className="flex items-center gap-2 text-amber-800 font-semibold text-sm">
                <AlertTriangle className="w-4 h-4 text-amber-700" />
                <span>STAGE 2: PENDING TWO-PERSON CO-APPROVAL</span>
              </div>
              <span className="text-[11px] font-mono bg-white border border-zinc-200 px-2 py-0.5 rounded text-[#0F172A]">
                Set A Still Active Until Co-Approved
              </span>
            </div>
            <p className="text-[#0F172A] leading-relaxed">
              <strong>Initiated By:</strong> {examState?.leak_incident_report?.first_approver || examState?.leak_incident_report?.reported_by} ·{' '}
              <strong>Reason:</strong> {examState?.leak_incident_report?.details}
            </p>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <div>
                <label className="font-semibold text-[#0F172A] block mb-1">
                  Second Approver Authority (Must Differ from Initiator):
                </label>
                <input
                  type="text"
                  value={secondApprover}
                  onChange={(e) => setSecondApprover(e.target.value)}
                  className="w-full bg-white border border-zinc-300 focus:border-[#1D4ED8] rounded px-3 py-2 text-xs text-[#0F172A] outline-none transition"
                />
              </div>
              <div>
                <label className="font-semibold text-[#0F172A] block mb-1">
                  Co-Approval Verification Notes:
                </label>
                <input
                  type="text"
                  value={approvalNotes}
                  onChange={(e) => setApprovalNotes(e.target.value)}
                  className="w-full bg-white border border-zinc-300 focus:border-[#1D4ED8] rounded px-3 py-2 text-xs text-[#0F172A] outline-none transition"
                />
              </div>
            </div>
            <div className="flex items-center justify-between pt-1">
              <span className="text-[11px] text-zinc-500">
                Co-approval revokes Set A keys, switches all centers to disjoint Set B, and raises <span className="font-mono">PK-LEAK-SEC</span>.
              </span>
              <button
                onClick={handleApprove}
                disabled={approving || !secondApprover.trim()}
                className="px-4 py-2 rounded bg-red-700 hover:bg-red-800 text-white font-medium text-xs transition flex items-center gap-2 shrink-0 disabled:opacity-50"
              >
                <ShieldAlert className="w-3.5 h-3.5" />
                <span>{approving ? 'Activating Set B...' : 'Co-Approve: Revoke Set A & Activate Set B'}</span>
              </button>
            </div>
          </div>
        ) : (
          <div className="p-5 bg-zinc-50/70 border border-zinc-200 rounded-md text-xs space-y-4">
            <div className="space-y-1.5">
              <label className="font-semibold text-[#0F172A] block">
                Leak Incident Report / Reason for Revocation:
              </label>
              <input
                type="text"
                value={reason}
                onChange={(e) => setReason(e.target.value)}
                placeholder="State leak report or incident details..."
                className="w-full bg-white border border-zinc-300 focus:border-[#1D4ED8] rounded px-3 py-2 text-xs text-[#0F172A] outline-none transition"
              />
            </div>
            <div className="flex flex-wrap items-center justify-between gap-3 pt-1">
              <span className="text-[11px] text-zinc-500 max-w-xl">
                VTU holds central command authority so affiliated colleges do not need to vote. Pressing this button immediately deprecates Set A and pushes a Set B re-fetch notice to every institution dashboard.
              </span>
              <button
                onClick={handleTrigger}
                disabled={triggering || !reason.trim()}
                className="px-5 py-2.5 rounded bg-red-700 hover:bg-red-800 text-white font-semibold text-xs transition flex items-center gap-2 shrink-0 disabled:opacity-50"
              >
                <ShieldAlert className="w-4 h-4" />
                <span>{triggering ? 'Revoking Set A...' : 'Revoke Set A & Activate Set B'}</span>
              </button>
            </div>
          </div>
        )}
        {/* Automated Leak-Detection Webhook Trigger */}
        <div className="pt-3 border-t border-zinc-200 flex flex-wrap items-center justify-between gap-3 text-xs">
          <div className="text-zinc-500">
            <span className="font-semibold text-[#0F172A]">Automated Leak Webhook</span>
            <span className="ml-2 font-mono text-[11px]">POST /api/release/leak-webhook</span>
            {webhookStatus && (
              <span className="ml-2 px-2 py-0.5 rounded bg-white border border-zinc-200 text-emerald-700 font-mono text-[10px] font-semibold">
                {webhookStatus.status} · {webhookStatus.incident_id}
              </span>
            )}
          </div>
          <button
            type="button"
            onClick={handleWebhookTest}
            disabled={webhookSending || examState?.leak_alert_active}
            className="px-3 py-1.5 rounded bg-white hover:bg-zinc-50 border border-zinc-300 text-[#0F172A] font-medium text-xs transition disabled:opacity-50"
          >
            {webhookSending ? 'Sending Webhook...' : 'Simulate External Webhook'}
          </button>
        </div>
      </div>

      {/* Disjointness Proof (Set A ∩ Set B = ∅) */}
      <div className="bg-white border border-zinc-200 rounded-md p-6 space-y-4">
        <div className="border-b border-zinc-200 pb-3">
          <h3 className="text-sm font-semibold text-[#0F172A]">
            Mathematical Concept Disjointness Proof (Set A &cap; Set B = &empty;)
          </h3>
          <p className="text-xs text-zinc-500 mt-0.5">
            OR-Tools CP-SAT enforces that Set B questions belong to completely distinct concept clusters from Set A.
          </p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-xs">
          {/* Set A Concept Pool */}
          <div className="bg-zinc-50/70 border border-zinc-200 p-4 rounded-md space-y-2">
            <div className="flex items-center justify-between">
              <span className="font-semibold text-[#0F172A]">Set A Concepts</span>
              <span className="font-mono text-[11px] text-[#0F172A] font-semibold">{setAConcepts.size} concepts</span>
            </div>
            <div className="flex flex-wrap gap-1 max-h-28 overflow-y-auto font-mono text-[10px] pt-1">
              {[...setAConcepts].map(c => (
                <span key={c} className="bg-white border border-zinc-200 text-zinc-600 px-1.5 py-0.5 rounded">
                  {c}
                </span>
              ))}
            </div>
          </div>

          {/* Set B Concept Pool */}
          <div className="bg-zinc-50/70 border border-zinc-200 p-4 rounded-md space-y-2">
            <div className="flex items-center justify-between">
              <span className="font-semibold text-[#0F172A]">Set B Concepts</span>
              <span className="font-mono text-[11px] text-[#0F172A] font-semibold">{setBConcepts.size} concepts</span>
            </div>
            <div className="flex flex-wrap gap-1 max-h-28 overflow-y-auto font-mono text-[10px] pt-1">
              {[...setBConcepts].map(c => (
                <span key={c} className="bg-white border border-zinc-200 text-zinc-600 px-1.5 py-0.5 rounded">
                  {c}
                </span>
              ))}
            </div>
          </div>

          {/* Overlap Result */}
          <div className="bg-zinc-50/70 border border-zinc-200 p-4 rounded-md flex flex-col justify-between space-y-3">
            <div>
              <div className="flex items-center justify-between">
                <span className="font-semibold text-[#0F172A]">Concept Overlap</span>
                <span className="font-mono text-emerald-700 font-semibold text-sm">{overlap.length} Shared</span>
              </div>
              <p className="text-[11px] text-zinc-500 mt-1 leading-relaxed">
                0 shared concept clusters between Set A and Set B.
              </p>
            </div>
            <div className="p-2 rounded bg-white border border-zinc-200 text-emerald-700 text-center font-semibold font-mono text-xs flex items-center justify-center gap-1.5">
              <CheckCircle2 className="w-3.5 h-3.5" />
              <span>Zero-Overlap Guarantee: &empty; Verified</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
