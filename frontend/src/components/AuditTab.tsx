import React, { useEffect, useState } from 'react'
import { RefreshCw, CheckCircle2, XCircle } from 'lucide-react'
import { api } from '../api'
import { AuditEntry } from '../types'

export const AuditTab: React.FC = () => {
  const [logs, setLogs] = useState<AuditEntry[]>([])
  const [integrity, setIntegrity] = useState<{
    valid: boolean
    total_blocks: number
    latest_hash: string
    message: string
  } | null>(null)
  const [loading, setLoading] = useState(true)
  const [verifying, setVerifying] = useState(false)

  const fetchLogs = async () => {
    setLoading(true)
    try {
      const res = await api.getAuditLogs()
      setLogs(res)
    } catch (err) {
      console.error(err)
    } finally {
      setLoading(false)
    }
  }

  const handleVerify = async () => {
    setVerifying(true)
    try {
      const res = await api.verifyAuditIntegrity()
      setIntegrity(res)
    } catch (err) {
      console.error(err)
    } finally {
      setVerifying(false)
    }
  }

  useEffect(() => {
    fetchLogs()
    handleVerify()
  }, [])

  return (
    <div className="space-y-6">
      {/* Header & Inline Chain Verification */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-5 border-b border-zinc-200">
        <div>
          <h1 className="font-serif text-2xl font-normal tracking-tight text-[#0F172A]">
            Cryptographic Audit Trail
          </h1>
          <p className="text-xs text-zinc-500 mt-1">
            Append-only SHA-256 hash chain recording all examination lifecycle events.
          </p>
        </div>

        <div className="flex items-center gap-3 flex-wrap">
          {integrity && (
            <span
              className={`inline-flex items-center gap-1.5 text-xs font-medium ${
                integrity.valid ? 'text-emerald-700' : 'text-red-700'
              }`}
              title={integrity.message}
            >
              {integrity.valid ? (
                <CheckCircle2 className="w-4 h-4 shrink-0" />
              ) : (
                <XCircle className="w-4 h-4 shrink-0" />
              )}
              <span>
                {integrity.valid
                  ? `✓ Chain Verified · ${integrity.total_blocks} block${integrity.total_blocks === 1 ? '' : 's'}`
                  : 'Chain Integrity Alert'}
              </span>
            </span>
          )}

          <button
            onClick={fetchLogs}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded bg-white hover:bg-zinc-50 border border-zinc-300 text-[#0F172A] text-xs font-medium transition"
          >
            <RefreshCw className={`w-3.5 h-3.5 text-zinc-500 ${loading ? 'animate-spin' : ''}`} />
            <span>Refresh</span>
          </button>

          <button
            onClick={handleVerify}
            disabled={verifying}
            className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded bg-[#0F172A] hover:bg-[#1E293B] text-white text-xs font-medium transition disabled:opacity-60"
          >
            <span>{verifying ? 'Verifying...' : 'Verify Chain Integrity'}</span>
          </button>
        </div>
      </div>

      {/* Dense Monospace Audit Table */}
      <div className="border border-zinc-200 rounded-md overflow-hidden bg-white">
        {logs.length === 0 ? (
          <div className="p-8 text-center text-xs text-zinc-500">
            {loading ? 'Loading audit log entries...' : 'No audit blocks recorded.'}
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse">
              <thead>
                <tr className="bg-[#F8FAFC] border-b border-zinc-200 text-[11px] font-semibold uppercase tracking-wider text-zinc-500">
                  <th className="py-2.5 px-3 w-20">Block #</th>
                  <th className="py-2.5 px-3 whitespace-nowrap">Timestamp</th>
                  <th className="py-2.5 px-3">Event</th>
                  <th className="py-2.5 px-3">Actor</th>
                  <th className="py-2.5 px-3">Hash</th>
                  <th className="py-2.5 px-3">Payload</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-zinc-200 text-xs">
                {logs.map((entry) => (
                  <tr key={entry.index} className="hover:bg-zinc-50/80 transition align-top">
                    <td className="py-2.5 px-3 font-mono font-semibold text-[#0F172A] whitespace-nowrap">
                      #{entry.index.toString().padStart(3, '0')}
                    </td>
                    <td className="py-2.5 px-3 font-mono text-[11px] text-zinc-600 whitespace-nowrap">
                      {new Date(entry.timestamp).toLocaleString()}
                    </td>
                    <td className="py-2.5 px-3 font-mono font-medium text-[#0F172A] whitespace-nowrap">
                      {entry.action}
                    </td>
                    <td className="py-2.5 px-3 text-zinc-700 whitespace-nowrap">
                      <span>{entry.actor}</span>
                      <span className="text-zinc-400 ml-1 font-mono text-[11px]">({entry.role})</span>
                    </td>
                    <td className="py-2.5 px-3 font-mono text-[11px] text-zinc-600 whitespace-nowrap">
                      <span title={`Prev: ${entry.prev_hash} | Hash: ${entry.hash}`}>
                        {entry.hash.slice(0, 14)}…
                      </span>
                    </td>
                    <td className="py-2.5 px-3 font-mono text-[11px] text-zinc-600 max-w-md break-all">
                      {Object.keys(entry.details || {}).length > 0
                        ? JSON.stringify(entry.details)
                        : '—'}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  )
}
