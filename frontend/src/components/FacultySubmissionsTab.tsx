import React, { useEffect, useState } from 'react'
import {
  CheckCircle2,
  Eye,
  EyeOff,
  Mail,
  RefreshCw,
  Send,
  ShieldCheck,
  UserPlus,
  Users,
  X,
  FileText,
  XCircle,
} from 'lucide-react'
import { api } from '../api'
import { FacultyAssignment, InviteEmailPreview, PaperSubmission } from '../types'

interface FacultySubmissionsTabProps {
  onApproved?: () => void
}

const STATUS_STYLES: Record<string, string> = {
  ACTIVE: 'bg-zinc-100 border-zinc-200 text-zinc-700',
  INVITED: 'bg-sky-50 border-sky-200 text-sky-800',
  SUBMITTED: 'bg-amber-50 border-amber-200 text-amber-800',
  PENDING_REVIEW: 'bg-amber-50 border-amber-200 text-amber-800',
  APPROVED: 'bg-emerald-50 border-emerald-200 text-emerald-800',
  REJECTED: 'bg-red-50 border-red-200 text-red-800',
}

export const FacultySubmissionsTab: React.FC<FacultySubmissionsTabProps> = ({ onApproved }) => {
  const [assignments, setAssignments] = useState<FacultyAssignment[]>([])
  const [submissions, setSubmissions] = useState<PaperSubmission[]>([])
  const [blindReview, setBlindReview] = useState(true)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [notice, setNotice] = useState<string | null>(null)

  // Invite form state
  const [inviteEmail, setInviteEmail] = useState('')
  const [inviteName, setInviteName] = useState('')
  const [inviting, setInviting] = useState(false)
  const [emailPreview, setEmailPreview] = useState<{
    deliveryMode: string
    preview: InviteEmailPreview
  } | null>(null)

  // Review modal state
  const [previewSub, setPreviewSub] = useState<PaperSubmission | null>(null)
  const [actionId, setActionId] = useState<string | null>(null)

  const loadData = async (blind = blindReview) => {
    setLoading(true)
    setError(null)
    try {
      const [asnRes, subRes] = await Promise.all([
        api.getFacultyAssignments(),
        api.getFacultySubmissions(blind),
      ])
      setAssignments(asnRes.assignments || [])
      setSubmissions(subRes.submissions || [])
    } catch (err: any) {
      setError(err?.message || 'Failed to load faculty data')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadData(blindReview)
  }, [blindReview])

  const handleSendInvite = async (email: string, name?: string) => {
    if (!email.trim()) return
    setInviting(true)
    setError(null)
    setNotice(null)
    try {
      const res = await api.inviteFaculty(email.trim(), name?.trim() || undefined, '22CS51')
      setEmailPreview({ deliveryMode: res.delivery_mode, preview: res.email_preview })
      setInviteEmail('')
      setInviteName('')
      loadData(blindReview)
    } catch (err: any) {
      setError(err?.message || 'Failed to generate invite')
    } finally {
      setInviting(false)
    }
  }

  const handleApprove = async (sub: PaperSubmission) => {
    setActionId(sub.submission_id)
    setError(null)
    setNotice(null)
    try {
      const res = await api.approveSubmission(sub.submission_id)
      setNotice(
        `Approved ${sub.submission_id}: ${res.saved_count} question(s) cleaned, calibrated, AES-256 encrypted & saved to 22CS51.`
      )
      setPreviewSub(null)
      loadData(blindReview)
      onApproved?.()
    } catch (err: any) {
      setError(err?.message || 'Approval failed')
    } finally {
      setActionId(null)
    }
  }

  const handleReject = async (sub: PaperSubmission) => {
    setActionId(sub.submission_id)
    setError(null)
    try {
      await api.rejectSubmission(sub.submission_id, 'Returned for revision by VTU Controller.')
      setNotice(`Returned submission ${sub.submission_id} for revision.`)
      setPreviewSub(null)
      loadData(blindReview)
    } catch (err: any) {
      setError(err?.message || 'Rejection failed')
    } finally {
      setActionId(null)
    }
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="pb-5 border-b border-zinc-200 flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="font-serif text-2xl font-normal tracking-tight text-[#0F172A] flex items-center gap-2">
            <Users className="w-5 h-5 text-zinc-500" />
            <span>Faculty Assignments &amp; Blind Review (22CS51)</span>
          </h1>
          <p className="text-xs text-zinc-500 mt-1">
            3 faculty setters mapped to <strong>22CS51 · Software Project Management</strong>. Send temporary-password invites (forced reset on first login) and review submissions blindly before sealing into the DB.
          </p>
        </div>

        <button
          type="button"
          onClick={() => loadData(blindReview)}
          disabled={loading}
          className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded border border-zinc-200 bg-white hover:bg-zinc-50 text-xs font-medium text-[#0F172A]"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
          Refresh
        </button>
      </div>

      {error && (
        <div className="p-3 rounded bg-red-50 border border-red-200 text-xs text-red-700 font-medium">
          {error}
        </div>
      )}
      {notice && (
        <div className="p-3 rounded bg-emerald-50 border border-emerald-200 text-xs text-emerald-800 font-medium flex items-center gap-2">
          <CheckCircle2 className="w-4 h-4 shrink-0" />
          <span>{notice}</span>
        </div>
      )}

      {/* 3-Faculty Assignment Table */}
      <section className="bg-white border border-zinc-200 rounded-md overflow-hidden">
        <div className="px-5 py-3.5 border-b border-zinc-200 bg-[#F8FAFC] flex flex-wrap items-center justify-between gap-3">
          <h2 className="text-sm font-semibold text-[#0F172A]">
            Assigned Faculty Setters · 22CS51 (Software Project Management)
          </h2>
          <span className="font-mono text-[11px] text-zinc-500">
            {assignments.length} mapped faculty
          </span>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-xs text-left border-collapse">
            <thead>
              <tr className="border-b border-zinc-200 text-[11px] text-zinc-500 bg-zinc-50/50">
                <th className="py-2.5 px-4 font-medium">Blind Alias</th>
                <th className="py-2.5 px-4 font-medium">Faculty Name</th>
                <th className="py-2.5 px-4 font-medium">Institutional Email</th>
                <th className="py-2.5 px-4 font-medium">Status</th>
                <th className="py-2.5 px-4 font-medium">Password State</th>
                <th className="py-2.5 px-4 font-medium text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-zinc-100">
              {assignments.map((a) => (
                <tr key={a.id} className="hover:bg-zinc-50/70">
                  <td className="py-2.5 px-4 font-mono font-bold text-[#0F172A]">{a.blind_alias}</td>
                  <td className="py-2.5 px-4 font-medium text-[#0F172A]">{a.name}</td>
                  <td className="py-2.5 px-4 font-mono text-zinc-600">{a.setter_email}</td>
                  <td className="py-2.5 px-4">
                    <span className={`px-2 py-0.5 rounded-full border font-mono text-[10px] font-semibold ${STATUS_STYLES[a.status] || STATUS_STYLES.ACTIVE}`}>
                      {a.status}
                    </span>
                  </td>
                  <td className="py-2.5 px-4 font-mono text-[10.5px]">
                    {a.must_reset_password ? (
                      <span className="text-amber-700 font-semibold">Reset required on login</span>
                    ) : (
                      <span className="text-emerald-700">Active</span>
                    )}
                  </td>
                  <td className="py-2.5 px-4 text-right">
                    <button
                      type="button"
                      disabled={inviting}
                      onClick={() => handleSendInvite(a.setter_email, a.name)}
                      className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded bg-[#0F172A] hover:bg-[#1E293B] text-white text-[11px] font-medium transition disabled:opacity-50"
                    >
                      <Mail className="w-3 h-3" />
                      <span>Send Temp Pass Invite</span>
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        {/* Add / Re-Invite Faculty Form */}
        <form
          onSubmit={(e) => {
            e.preventDefault()
            handleSendInvite(inviteEmail, inviteName)
          }}
          className="p-4 border-t border-zinc-200 bg-[#F8FAFC] flex flex-wrap items-center gap-2.5"
        >
          <span className="text-xs font-semibold text-[#0F172A] inline-flex items-center gap-1.5 mr-1">
            <UserPlus className="w-3.5 h-3.5 text-zinc-500" />
            Add Faculty:
          </span>
          <input
            type="text"
            value={inviteName}
            onChange={(e) => setInviteName(e.target.value)}
            placeholder="Name (e.g. Dr. Patil)"
            className="px-3 py-1.5 rounded bg-white border border-zinc-300 text-xs focus:outline-none focus:border-[#0F172A]"
          />
          <input
            type="email"
            required
            value={inviteEmail}
            onChange={(e) => setInviteEmail(e.target.value)}
            placeholder="faculty@git.edu"
            className="px-3 py-1.5 rounded bg-white border border-zinc-300 text-xs font-mono focus:outline-none focus:border-[#0F172A] flex-1 min-w-[200px]"
          />
          <button
            type="submit"
            disabled={inviting || !inviteEmail.trim()}
            className="inline-flex items-center gap-1.5 px-4 py-1.5 rounded bg-[#0F172A] hover:bg-[#1E293B] text-white text-xs font-medium disabled:opacity-50"
          >
            <Send className="w-3.5 h-3.5" />
            <span>Generate &amp; Send Invite</span>
          </button>
        </form>
      </section>

      {/* Submissions Queue with Blind Review Toggle */}
      <section className="bg-white border border-zinc-200 rounded-md overflow-hidden">
        <div className="px-5 py-3.5 border-b border-zinc-200 bg-[#F8FAFC] flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-sm font-semibold text-[#0F172A]">
              Faculty Paper Submissions Queue
            </h2>
            <p className="text-[11px] text-zinc-500">
              Approve a submission to clean, dedup, calibrate, and seal all questions into 22CS51 with AES-256-GCM.
            </p>
          </div>

          <button
            type="button"
            onClick={() => setBlindReview((b) => !b)}
            className={`inline-flex items-center gap-2 px-3 py-1.5 rounded-full border text-xs font-semibold transition ${
              blindReview
                ? 'bg-[#0F172A] border-[#0F172A] text-white'
                : 'bg-white border-zinc-300 text-[#0F172A]'
            }`}
          >
            {blindReview ? <EyeOff className="w-3.5 h-3.5" /> : <Eye className="w-3.5 h-3.5" />}
            <span>Blind Review: {blindReview ? 'ON' : 'OFF'}</span>
          </button>
        </div>

        {submissions.length === 0 ? (
          <div className="p-10 text-center text-xs text-zinc-500 space-y-1">
            <FileText className="w-6 h-6 text-zinc-400 mx-auto" />
            <p className="font-medium text-[#0F172A]">No faculty submissions yet</p>
            <p>Sign in as one of the 3 assigned faculty setters, upload a PDF via OCR, and click Submit to VTU.</p>
          </div>
        ) : (
          <div className="divide-y divide-zinc-100">
            {submissions.map((sub) => (
              <div
                key={sub.submission_id}
                className="px-5 py-4 flex flex-wrap items-center justify-between gap-4 hover:bg-zinc-50/70"
              >
                <div className="space-y-1 min-w-0">
                  <div className="flex flex-wrap items-center gap-2 text-xs">
                    <span className="font-mono font-bold text-[#0F172A]">{sub.submission_id}</span>
                    <span className={`px-2 py-0.5 rounded-full border font-mono text-[10px] font-semibold ${STATUS_STYLES[sub.status] || STATUS_STYLES.PENDING_REVIEW}`}>
                      {sub.status}
                    </span>
                    <span className="font-mono text-[11px] px-2 py-0.5 rounded bg-zinc-100 text-[#0F172A]">
                      {sub.author_label}
                    </span>
                    <span className="font-mono text-[10.5px] text-zinc-500">
                      ({sub.author_email})
                    </span>
                  </div>
                  <div className="text-[11px] font-mono text-zinc-500">
                    {sub.course_code} · {sub.filename} · <strong>{sub.question_count}</strong> question(s) · {sub.submitted_at}
                  </div>
                </div>

                <div className="flex items-center gap-2">
                  <button
                    type="button"
                    onClick={() => setPreviewSub(sub)}
                    className="px-3 py-1.5 rounded bg-white hover:bg-zinc-50 border border-zinc-300 text-xs font-medium text-[#0F172A]"
                  >
                    Preview Questions
                  </button>
                  {sub.status === 'PENDING_REVIEW' && (
                    <>
                      <button
                        type="button"
                        disabled={actionId === sub.submission_id}
                        onClick={() => handleApprove(sub)}
                        className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded bg-emerald-700 hover:bg-emerald-800 text-white text-xs font-medium disabled:opacity-50"
                      >
                        <ShieldCheck className="w-3.5 h-3.5" />
                        <span>{actionId === sub.submission_id ? 'Ingesting...' : 'Approve & Push to DB'}</span>
                      </button>
                      <button
                        type="button"
                        disabled={actionId === sub.submission_id}
                        onClick={() => handleReject(sub)}
                        className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded bg-white hover:bg-red-50 border border-red-200 text-red-700 text-xs font-medium"
                      >
                        <XCircle className="w-3.5 h-3.5" />
                      </button>
                    </>
                  )}
                </div>
              </div>
            ))}
          </div>
        )}
      </section>

      {/* Email Invite Preview Modal */}
      {emailPreview && (
        <div
          className="fixed inset-0 z-50 bg-[#0F172A]/60 backdrop-blur-sm flex items-center justify-center p-4"
          onClick={() => setEmailPreview(null)}
        >
          <div
            className="bg-white border border-zinc-200 rounded-lg max-w-lg w-full p-5 space-y-4 shadow-xl"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-center justify-between border-b border-zinc-200 pb-3">
              <div className="flex items-center gap-2">
                <Mail className="w-4 h-4 text-[#0F172A]" />
                <h3 className="text-sm font-semibold text-[#0F172A]">Temporary Password Email Generated</h3>
              </div>
              <button onClick={() => setEmailPreview(null)} className="text-zinc-400 hover:text-[#0F172A]">
                <X className="w-4 h-4" />
              </button>
            </div>

            <div className="text-xs space-y-2">
              <div className="inline-block px-2 py-0.5 rounded bg-sky-50 border border-sky-200 text-sky-800 font-mono text-[10.5px] font-semibold">
                Delivery: {emailPreview.deliveryMode === 'SENT_VIA_SMTP' ? 'Sent via SMTP' : 'Demo Preview (no SMTP configured)'}
              </div>
              <div className="p-3 rounded bg-zinc-50 border border-zinc-200 font-mono space-y-1">
                <div><strong>To:</strong> {emailPreview.preview.to}</div>
                <div><strong>Subject:</strong> {emailPreview.preview.subject}</div>
                <div><strong>Blind Alias:</strong> {emailPreview.preview.blind_alias}</div>
                <div className="pt-1 text-emerald-700 font-bold text-sm">
                  Temp Password: {emailPreview.preview.temp_password}
                </div>
              </div>
              <p className="text-[11px] text-zinc-500">
                When this faculty signs in with this temporary password, they are <strong>forced to set a new password</strong> before accessing their dashboard.
              </p>
            </div>

            <div className="flex justify-end">
              <button
                onClick={() => setEmailPreview(null)}
                className="px-4 py-1.5 rounded bg-[#0F172A] text-white text-xs font-medium"
              >
                Close
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Submission Questions Preview Modal */}
      {previewSub && (
        <div
          className="fixed inset-0 z-50 bg-[#0F172A]/60 backdrop-blur-sm flex items-center justify-center p-4"
          onClick={() => setPreviewSub(null)}
        >
          <div
            className="bg-white border border-zinc-200 rounded-lg max-w-3xl w-full max-h-[85vh] flex flex-col overflow-hidden shadow-xl"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="px-5 py-3.5 border-b border-zinc-200 bg-[#F8FAFC] flex items-center justify-between">
              <div>
                <h3 className="text-sm font-semibold text-[#0F172A]">
                  {previewSub.submission_id} · {previewSub.author_label}
                </h3>
                <p className="text-[11px] font-mono text-zinc-500">
                  {previewSub.course_code} · {previewSub.filename} · {previewSub.question_count} questions
                </p>
              </div>
              <button onClick={() => setPreviewSub(null)} className="text-zinc-400 hover:text-[#0F172A]">
                <X className="w-4 h-4" />
              </button>
            </div>

            <div className="p-5 overflow-y-auto divide-y divide-zinc-100">
              {previewSub.questions.map((q, idx) => (
                <div key={idx} className="py-3 text-xs space-y-1">
                  <div className="flex items-center justify-between font-mono text-[10.5px] text-zinc-500">
                    <span className="font-bold text-[#0F172A]">Q{idx + 1}</span>
                    <span>M{q.module_no} · {q.marks}M · {q.co} · {q.bloom}</span>
                  </div>
                  <p className="text-[#0F172A] leading-relaxed">{q.text}</p>
                </div>
              ))}
            </div>

            <div className="px-5 py-3 border-t border-zinc-200 bg-[#F8FAFC] flex justify-end gap-2">
              {previewSub.status === 'PENDING_REVIEW' && (
                <button
                  onClick={() => handleApprove(previewSub)}
                  disabled={actionId === previewSub.submission_id}
                  className="px-4 py-1.5 rounded bg-emerald-700 hover:bg-emerald-800 text-white text-xs font-medium"
                >
                  Approve &amp; Push to Encrypted DB
                </button>
              )}
              <button
                onClick={() => setPreviewSub(null)}
                className="px-4 py-1.5 rounded border border-zinc-300 bg-white text-xs font-medium text-[#0F172A]"
              >
                Close
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
