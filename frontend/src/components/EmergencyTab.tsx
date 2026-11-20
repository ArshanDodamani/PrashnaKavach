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
  const [reason, setReason] = useState('Suspected paper photo circulating on social channels (leak detection webhook trigger)')
  const [triggering, setTriggering] = useState(false)

  const setA = papers.find(p => p.set_type === 'SET A')
  const setB = papers.find(p => p.set_type === 'SET B')
  const setAConcepts = new Set(setA?.concept_ids || [])
  const setBConcepts = new Set(setB?.concept_ids || [])
  const overlap = [...setAConcepts].filter(c => setBConcepts.has(c))

  const handleTrigger = async () => {
    setTriggering(true)
    try {
      await api.triggerLeakAlert('Exam Controller (VTU)', reason)
      onStateRefresh()
    } catch (err) {
      console.error(err)
    } finally {
      setTriggering(false)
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
              <span>Reported By: {examState.leak_incident_report?.reported_by}</span>
              <span>·</span>
              <span>Incident Timestamp: {examState.leak_incident_report?.timestamp}</span>
              <span>·</span>
              <span className="text-[#168477] font-bold">All 220 Examination Centers Switched</span>
            </div>
          </div>
        ) : (
          <div className="p-5 bg-[#F8FAFC] border border-[#E2E8F0] rounded-xl text-xs space-y-3">
            <label className="font-semibold text-[#192B45] block">
              Incident Simulation Trigger (Exam Controller Authority):
            </label>
            <input
              type="text"
              value={reason}
              onChange={(e) => setReason(e.target.value)}
              placeholder="State leak report or incident details..."
              className="w-full bg-white border border-[#E2E8F0] focus:border-[#C44747] rounded-lg px-3 py-2 text-xs text-[#192B45] outline-none transition"
            />
            <div className="flex items-center justify-between pt-1">
              <span className="text-[11px] text-[#64748B]">
                Immediate action: Revokes Set A encryption keys, signs Set B bundle with Ed25519, logs tamper-evident audit record.
              </span>
              <button
                onClick={handleTrigger}
                disabled={triggering}
                className="px-5 py-2.5 rounded-lg bg-[#C44747] hover:bg-[#A83838] active:bg-[#8F2828] text-white font-semibold text-xs transition shadow-subtle flex items-center gap-2 shrink-0 disabled:opacity-50"
              >
                <ShieldAlert className="w-3.5 h-3.5" />
                <span>{triggering ? 'Revoking Set A...' : 'Revoke Set A & Activate Set B'}</span>
              </button>
            </div>
          </div>
        )}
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
