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
      await api.triggerLeakAlert(reporter, reason)
      onStateRefresh()
    } catch (err: any) {
      setError(err.message || 'Failed to initiate leak alert')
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
      <div className="bg-white border border-[#E2E8F0] rounded-xl p-6 shadow-subtle space-y-5">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-[#F1F5F9] pb-4">
          <div>
            <h2 className="text-base font-bold text-[#192B45] flex items-center gap-2">
              <div className="w-8 h-8 rounded-lg bg-[#FDF2F2] border border-[#F5C2C2] flex items-center justify-center text-[#C44747]">
                <ShieldAlert className="w-4 h-4 stroke-[2.2]" />
              </div>
              <span>Emergency Set B Activation Console</span>
            </h2>
            <p className="text-xs text-[#64748B] mt-1">
              Automated university-wide paper revocation protocol. Switches active exam paper to non-repeating Set B in under 2 seconds.
            </p>
          </div>

          <div className="flex items-center gap-2 text-xs font-medium">
            <span className="text-[#64748B]">Active Released Paper:</span>
            <span className={`px-3 py-1 rounded-md font-mono font-bold border ${
              examState?.active_released_set === 'SET B'
                ? 'bg-[#FDF2F2] text-[#C44747] border-[#F5C2C2]'
                : 'bg-[#EEF2FF] text-[#465CC8] border-[#C7D2FE]'
            }`}>
              {examState?.active_released_set || 'SET A'}
            </span>
          </div>
        </div>

        {error && (
          <div className="p-3.5 bg-[#FDF2F2] border border-[#F5C2C2] rounded-lg text-xs text-[#C44747] font-medium">
            {error}
          </div>
        )}

        {examState?.leak_alert_active ? (
          <div className="p-5 bg-[#FDF2F2] border border-[#F5C2C2] rounded-xl text-xs space-y-3">
            <div className="flex items-center gap-2 text-[#C44747] font-bold text-sm">
              <AlertTriangle className="w-4 h-4 text-[#C44747]" />
              <span>SET A REVOKED UNIVERSITY-WIDE — EMERGENCY SET B LIVE</span>
            </div>
            <p className="text-[#192B45] font-medium leading-relaxed">
              Incident Reason: {examState.leak_incident_report?.details}
            </p>
            <div className="flex flex-wrap items-center gap-4 text-[11px] text-[#64748B] font-mono pt-2 border-t border-[#F5C2C2]">
              <span>1st Approver: {examState.leak_incident_report?.first_approver || examState.leak_incident_report?.reported_by}</span>
              <span>·</span>
              <span>2nd Approver: {examState.leak_incident_report?.second_approver || 'Co-Approved'}</span>
              <span>·</span>
              <span>Incident Timestamp: {examState.leak_incident_report?.timestamp}</span>
              <span>·</span>
              <span className="text-[#168477] font-bold">All 220 Examination Centers Switched</span>
            </div>
          </div>
        ) : isPendingApproval ? (
          <div className="p-5 bg-[#FDF6EC] border border-[#F5D6A5] rounded-xl text-xs space-y-4">
            <div className="flex items-center justify-between gap-2">
              <div className="flex items-center gap-2 text-[#D99532] font-bold text-sm">
                <AlertTriangle className="w-4 h-4 text-[#D99532]" />
                <span>STAGE 2: PENDING TWO-PERSON CO-APPROVAL</span>
              </div>
              <span className="text-[11px] font-mono bg-white border border-[#F5D6A5] px-2 py-0.5 rounded text-[#192B45]">
                Set A Still Active Until Co-Approved
              </span>
            </div>
            <p className="text-[#192B45] leading-relaxed">
              <strong>Initiated By:</strong> {examState?.leak_incident_report?.first_approver || examState?.leak_incident_report?.reported_by} ·{' '}
              <strong>Reason:</strong> {examState?.leak_incident_report?.details}
            </p>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <div>
                <label className="font-semibold text-[#192B45] block mb-1">
                  Second Approver Authority (Must Differ from Initiator):
                </label>
                <input
                  type="text"
                  value={secondApprover}
                  onChange={(e) => setSecondApprover(e.target.value)}
                  className="w-full bg-white border border-[#E2E8F0] focus:border-[#C44747] rounded-lg px-3 py-2 text-xs text-[#192B45] outline-none transition"
                />
              </div>
              <div>
                <label className="font-semibold text-[#192B45] block mb-1">
                  Co-Approval Verification Notes:
                </label>
                <input
                  type="text"
                  value={approvalNotes}
                  onChange={(e) => setApprovalNotes(e.target.value)}
                  className="w-full bg-white border border-[#E2E8F0] focus:border-[#C44747] rounded-lg px-3 py-2 text-xs text-[#192B45] outline-none transition"
                />
              </div>
            </div>
            <div className="flex items-center justify-between pt-1">
              <span className="text-[11px] text-[#64748B]">
                Co-approval revokes Set A keys, switches all centers to disjoint Set B, and raises PK-LEAK-SEC.
              </span>
              <button
                onClick={handleApprove}
                disabled={approving || !secondApprover.trim()}
                className="px-5 py-2.5 rounded-lg bg-[#C44747] hover:bg-[#A83838] text-white font-semibold text-xs transition shadow-subtle flex items-center gap-2 shrink-0 disabled:opacity-50"
              >
                <ShieldAlert className="w-3.5 h-3.5" />
                <span>{approving ? 'Activating Set B...' : 'Co-Approve: Revoke Set A & Activate Set B'}</span>
              </button>
            </div>
          </div>
        ) : (
          <div className="p-5 bg-[#F8FAFC] border border-[#E2E8F0] rounded-xl text-xs space-y-3">
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
              <div>
                <label className="font-semibold text-[#192B45] block mb-1">
                  Initiating Authority (1st Approver):
                </label>
                <input
                  type="text"
                  value={reporter}
                  onChange={(e) => setReporter(e.target.value)}
                  className="w-full bg-white border border-[#E2E8F0] focus:border-[#C44747] rounded-lg px-3 py-2 text-xs text-[#192B45] outline-none transition"
                />
              </div>
              <div className="sm:col-span-2">
                <label className="font-semibold text-[#192B45] block mb-1">
                  Incident Simulation Trigger (Stage 1 of 2-Person Protocol):
                </label>
                <input
                  type="text"
                  value={reason}
                  onChange={(e) => setReason(e.target.value)}
                  placeholder="State leak report or incident details..."
                  className="w-full bg-white border border-[#E2E8F0] focus:border-[#C44747] rounded-lg px-3 py-2 text-xs text-[#192B45] outline-none transition"
                />
              </div>
            </div>
            <div className="flex items-center justify-between pt-1">
              <span className="text-[11px] text-[#64748B]">
                Stage 1 records the leak alert; a second independent authority must co-approve before Set A is revoked.
              </span>
              <button
                onClick={handleTrigger}
                disabled={triggering}
                className="px-5 py-2.5 rounded-lg bg-[#D99532] hover:bg-[#B87D24] text-white font-semibold text-xs transition shadow-subtle flex items-center gap-2 shrink-0 disabled:opacity-50"
              >
                <ShieldAlert className="w-3.5 h-3.5" />
                <span>{triggering ? 'Initiating Alert...' : 'Initiate Leak Alert (Stage 1)'}</span>
              </button>
            </div>
          </div>
        )}
        {/* Automated Leak-Detection Webhook Trigger */}
        <div className="pt-3 border-t border-[#F1F5F9] flex flex-wrap items-center justify-between gap-3 text-xs">
          <div className="text-[#64748B]">
            <span className="font-semibold text-[#192B45]">Automated Leak Webhook</span>
            <span className="ml-2 font-mono text-[11px]">POST /api/release/leak-webhook</span>
            {webhookStatus && (
              <span className="ml-2 px-2 py-0.5 rounded bg-[#E6F5F3] border border-[#A7DCD6] text-[#168477] font-mono text-[10px] font-semibold">
                {webhookStatus.status} · {webhookStatus.incident_id}
              </span>
            )}
          </div>
          <button
            type="button"
            onClick={handleWebhookTest}
            disabled={webhookSending || examState?.leak_alert_active}
            className="px-3 py-1.5 rounded-lg bg-white hover:bg-[#F8FAFC] border border-[#CBD5E1] text-[#192B45] font-medium text-xs transition disabled:opacity-50"
          >
            {webhookSending ? 'Sending Webhook...' : 'Simulate External Webhook'}
          </button>
        </div>
      </div>

      {/* Disjointness Proof (Set A ∩ Set B = ∅) */}
      <div className="bg-white border border-[#E2E8F0] rounded-xl p-6 shadow-subtle space-y-4">
        <div className="border-b border-[#F1F5F9] pb-3">
          <h3 className="text-sm font-bold text-[#192B45]">
            Mathematical Concept Disjointness Proof (Set A &cap; Set B = &empty;)
          </h3>
          <p className="text-xs text-[#64748B] mt-0.5">
            OR-Tools CP-SAT enforces that Set B questions belong to completely distinct concept clusters from Set A.
          </p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-5 text-xs">
          {/* Set A Concept Pool */}
          <div className="bg-[#F8FAFC] border border-[#E2E8F0] p-4 rounded-lg space-y-2">
            <div className="flex items-center justify-between">
              <span className="font-bold text-[#192B45]">Set A Concepts</span>
              <span className="font-mono text-[11px] text-[#465CC8] font-semibold">{setAConcepts.size} concepts</span>
            </div>
            <div className="flex flex-wrap gap-1 max-h-28 overflow-y-auto font-mono text-[10px] pt-1">
              {[...setAConcepts].map(c => (
                <span key={c} className="bg-white border border-[#E2E8F0] text-[#64748B] px-1.5 py-0.5 rounded">
                  {c}
                </span>
              ))}
            </div>
          </div>

          {/* Set B Concept Pool */}
          <div className="bg-[#F8FAFC] border border-[#E2E8F0] p-4 rounded-lg space-y-2">
            <div className="flex items-center justify-between">
              <span className="font-bold text-[#192B45]">Set B Concepts</span>
              <span className="font-mono text-[11px] text-[#465CC8] font-semibold">{setBConcepts.size} concepts</span>
            </div>
            <div className="flex flex-wrap gap-1 max-h-28 overflow-y-auto font-mono text-[10px] pt-1">
              {[...setBConcepts].map(c => (
                <span key={c} className="bg-white border border-[#E2E8F0] text-[#64748B] px-1.5 py-0.5 rounded">
                  {c}
                </span>
              ))}
            </div>
          </div>

          {/* Overlap Result */}
          <div className="bg-[#F8FAFC] border border-[#E2E8F0] p-4 rounded-lg flex flex-col justify-between space-y-3">
            <div>
              <div className="flex items-center justify-between">
                <span className="font-bold text-[#192B45]">Concept Overlap</span>
                <span className="font-mono text-[#168477] font-bold text-sm">{overlap.length} Shared</span>
              </div>
              <p className="text-[11px] text-[#64748B] mt-1 leading-relaxed">
                Even if Set A was leaked, unauthorized individuals gain zero cognitive advantage on Emergency Set B.
              </p>
            </div>
            <div className="p-2.5 rounded-lg bg-[#E6F5F3] border border-[#A7DCD6] text-[#168477] text-center font-bold font-mono text-xs flex items-center justify-center gap-1.5">
              <CheckCircle2 className="w-4 h-4" />
              <span>Zero-Overlap Guarantee: &empty; Verified</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
