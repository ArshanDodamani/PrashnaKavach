import React, { useState, useEffect } from 'react'
import { Hash, ShieldCheck, CheckCircle2, RefreshCw, AlertTriangle, Shield } from 'lucide-react'
import { AuditEntry } from '../types'
import { api } from '../api'

export const AuditTab: React.FC = () => {
  const [logs, setLogs] = useState<AuditEntry[]>([])
  const [integrity, setIntegrity] = useState<any>(null)
  const [loading, setLoading] = useState(false)
  const [verifying, setVerifying] = useState(false)

  const fetchLogs = async () => {
    setLoading(true)
    try {
      const data = await api.getAuditLogs()
      setLogs(data)
    } catch {}
    finally {
      setLoading(false)
    }
  }

  const handleVerify = async () => {
    setVerifying(true)
    try {
      const res = await api.verifyAuditIntegrity()
      setIntegrity(res)
    } catch {}
    finally {
      setVerifying(false)
    }
  }

  useEffect(() => {
    fetchLogs()
    handleVerify()
  }, [])

  return (
    <div className="space-y-6">
      {/* Header & Verification Controls */}
      <div className="bg-white border border-[#E2E8F0] rounded-xl p-6 shadow-subtle flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2">
            <div className="w-8 h-8 rounded-lg bg-[#EEF2FF] border border-[#C7D2FE] flex items-center justify-center text-[#465CC8]">
              <Hash className="w-4 h-4 stroke-[2.2]" />
            </div>
            <h2 className="text-base font-bold text-[#192B45]">
              Cryptographic Audit Trail (RFC 6962)
            </h2>
          </div>
          <p className="text-xs text-[#64748B] mt-1.5 font-mono">
            Chain formulation: <code className="text-[#465CC8] font-bold">hash_i = SHA-256(prev_hash + actor + role + action + payload)</code>
          </p>
        </div>

        <div className="flex items-center gap-2.5">
          <button
            onClick={fetchLogs}
            disabled={loading}
            title="Refresh Logs"
            className="p-2.5 rounded-lg bg-white border border-[#E2E8F0] hover:bg-[#F8FAFC] text-[#64748B] hover:text-[#192B45] transition shadow-subtle"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
          </button>
          <button
            onClick={handleVerify}
            disabled={verifying}
            className="flex items-center gap-2 px-4 py-2.5 rounded-lg bg-[#168477] hover:bg-[#126C62] text-white font-medium text-xs transition shadow-subtle disabled:opacity-50"
          >
            <ShieldCheck className="w-4 h-4" />
            <span>{verifying ? 'Verifying Hashes...' : 'Verify Chain Integrity'}</span>
          </button>
        </div>
      </div>

      {/* Integrity Result Banner */}
      {integrity && (
        <div className={`p-4 rounded-xl border flex items-center justify-between gap-4 text-xs ${
          integrity.valid
            ? 'bg-[#E6F5F3] border-[#A7DCD6] text-[#168477]'
            : 'bg-[#FDF2F2] border-[#F5C2C2] text-[#C44747]'
        }`}>
          <div className="flex items-center gap-3">
            {integrity.valid ? (
              <CheckCircle2 className="w-5 h-5 shrink-0 text-[#168477]" />
            ) : (
              <AlertTriangle className="w-5 h-5 shrink-0 text-[#C44747]" />
            )}
            <div>
              <p className="font-bold tracking-wide uppercase">
                {integrity.valid ? 'Audit Chain Integrity Confirmed' : 'Integrity Breach Detected'}
              </p>
              <p className="text-[11px] text-[#64748B] mt-0.5">{integrity.message}</p>
            </div>
          </div>
          <div className="text-right font-mono text-[11px] text-[#64748B] shrink-0">
            <span>Blocks Verified: <strong className="text-[#192B45]">{integrity.total_blocks}</strong></span>
            <span className="block text-[10px] text-[#94A3B8]">{integrity.latest_hash?.slice(0, 16)}...</span>
          </div>
        </div>
      )}

      {/* Audit Blocks Table */}
      <div className="bg-white border border-[#E2E8F0] rounded-xl shadow-subtle overflow-hidden">
        <div className="px-6 py-3.5 border-b border-[#E2E8F0] bg-[#F8FAFC] flex items-center justify-between text-xs font-semibold text-[#192B45]">
          <span>Sequential Immutable Blocks</span>
          <span className="font-mono text-[#64748B] font-normal">{logs.length} Blocks Recorded</span>
        </div>

        <div className="divide-y divide-[#F1F5F9] max-h-[550px] overflow-y-auto">
          {logs.map((entry) => (
            <div key={entry.index} className="p-4 sm:p-5 hover:bg-[#F8FAFC] transition text-xs space-y-2.5">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2.5">
                  <span className="font-mono px-2 py-0.5 rounded bg-[#EEF2FF] border border-[#C7D2FE] text-[#465CC8] font-bold text-[11px]">
                    #{entry.index.toString().padStart(3, '0')}
                  </span>
                  <span className="font-bold text-[#192B45] font-mono">{entry.action}</span>
                </div>
                <span className="text-[11px] text-[#64748B] font-mono">{entry.timestamp}</span>
              </div>

              <div className="flex items-center gap-2 text-[11px] text-[#64748B]">
                <span className="font-semibold text-[#192B45]">Actor:</span>
                <span className="font-mono text-[#192B45]">{entry.actor}</span>
                <span>·</span>
                <span className="px-1.5 py-0.2 rounded bg-[#F4F6FA] border border-[#E2E8F0] font-mono text-[10px] font-semibold text-[#465CC8]">
                  {entry.role}
                </span>
              </div>

              {/* Hashes Container */}
              <div className="bg-[#F8FAFC] p-3 rounded-lg border border-[#E2E8F0] text-[10px] font-mono space-y-1.5">
                <div className="flex items-center gap-2">
                  <span className="text-[#94A3B8] font-semibold w-12 shrink-0">PREV:</span>
                  <span className="text-[#64748B] truncate">{entry.prev_hash}</span>
                </div>
                <div className="flex items-center gap-2">
                  <span className="text-[#168477] font-bold w-12 shrink-0">HASH:</span>
                  <span className="text-[#192B45] font-semibold truncate">{entry.hash}</span>
                </div>
              </div>

              {entry.details && Object.keys(entry.details).length > 0 && (
                <div className="text-[10px] text-[#64748B] bg-white p-2.5 rounded border border-[#E2E8F0] font-mono truncate">
                  Details: {JSON.stringify(entry.details)}
                </div>
              )}
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}
