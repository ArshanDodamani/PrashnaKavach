import {
  User,
  Question,
  Paper,
  ExamState,
  AuditEntry,
  OcrHealthResponse,
  OcrExtractResponse,
  OcrConfirmResponse,
} from './types'

const BASE_URL = '/api'

function getAuthHeaders(): HeadersInit {
  const token = localStorage.getItem('pk_token')
  const headers: Record<string, string> = {
    'Content-Type': 'application/json'
  }
  if (token) {
    headers['Authorization'] = `Bearer ${token}`
  }
  return headers
}

export const api = {
  getStoredUser(): User | null {
    const raw = localStorage.getItem('pk_user')
    if (!raw) return null
    try {
      return JSON.parse(raw)
    } catch {
      return null
    }
  },

  getStoredToken(): string | null {
    return localStorage.getItem('pk_token')
  },

  logout() {
    localStorage.removeItem('pk_token')
    localStorage.removeItem('pk_user')
  },

  async login(email: string, password?: string, role?: string): Promise<{ status: string; token: string; user: User }> {
    const res = await fetch(`${BASE_URL}/auth/login`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ email, password, role })
    })
    if (!res.ok) {
      const err = await res.json()
      throw new Error(err.detail || 'Login failed')
    }
    const data = await res.json()
    localStorage.setItem('pk_token', data.token)
    localStorage.setItem('pk_user', JSON.stringify(data.user))
    return data
  },

  async resetPassword(new_password: string) {
    const res = await fetch(`${BASE_URL}/auth/reset-password`, {
      method: 'POST',
      headers: getAuthHeaders(),
      body: JSON.stringify({ new_password })
    })
    if (!res.ok) {
      const err = await res.json().catch(() => ({}))
      throw new Error(err.detail || 'Password reset failed')
    }
    return res.json()
  },

  async getFacultyAssignments(): Promise<{ assignments: import('./types').FacultyAssignment[] }> {
    const res = await fetch(`${BASE_URL}/faculty/assignments`, { headers: getAuthHeaders() })
    if (!res.ok) throw new Error('Failed to load faculty assignments')
    return res.json()
  },

  async inviteFaculty(email: string, name?: string, course_code: string = '22CS51'): Promise<{
    status: string
    delivery_mode: string
    email_preview: import('./types').InviteEmailPreview
  }> {
    const res = await fetch(`${BASE_URL}/faculty/invite`, {
      method: 'POST',
      headers: getAuthHeaders(),
      body: JSON.stringify({ email, name, course_code })
    })
    if (!res.ok) {
      const err = await res.json().catch(() => ({}))
      throw new Error(err.detail || 'Failed to send invite')
    }
    return res.json()
  },

  async submitFacultyPaper(payload: {
    course_code: string
    department: string
    scheme_year: number
    semester: number
    filename: string
    questions: any[]
  }) {
    const res = await fetch(`${BASE_URL}/faculty/submissions`, {
      method: 'POST',
      headers: getAuthHeaders(),
      body: JSON.stringify(payload)
    })
    if (!res.ok) {
      const err = await res.json().catch(() => ({}))
      throw new Error(err.detail || 'Submission failed')
    }
    return res.json()
  },

  async getFacultySubmissions(blind: boolean = true): Promise<{ submissions: import('./types').PaperSubmission[] }> {
    const res = await fetch(`${BASE_URL}/faculty/submissions?blind=${blind}`, { headers: getAuthHeaders() })
    if (!res.ok) throw new Error('Failed to load submissions')
    return res.json()
  },

  async approveSubmission(submissionId: string, notes: string = '') {
    const res = await fetch(`${BASE_URL}/faculty/submissions/${encodeURIComponent(submissionId)}/approve`, {
      method: 'POST',
      headers: getAuthHeaders(),
      body: JSON.stringify({ notes })
    })
    if (!res.ok) {
      const err = await res.json().catch(() => ({}))
      throw new Error(err.detail || 'Approval failed')
    }
    return res.json()
  },

  async rejectSubmission(submissionId: string, notes: string = '') {
    const res = await fetch(`${BASE_URL}/faculty/submissions/${encodeURIComponent(submissionId)}/reject`, {
      method: 'POST',
      headers: getAuthHeaders(),
      body: JSON.stringify({ notes })
    })
    if (!res.ok) {
      const err = await res.json().catch(() => ({}))
      throw new Error(err.detail || 'Rejection failed')
    }
    return res.json()
  },

  async getUsers(): Promise<User[]> {
    const res = await fetch(`${BASE_URL}/auth/users`, { headers: getAuthHeaders() })
    return res.json()
  },

  async getSyllabus() {
    const res = await fetch(`${BASE_URL}/syllabus`, { headers: getAuthHeaders() })
    return res.json()
  },

  async updateSyllabusVersion(version: string) {
    const res = await fetch(`${BASE_URL}/syllabus/version`, {
      method: 'POST',
      headers: getAuthHeaders(),
      body: JSON.stringify({ version })
    })
    return res.json()
  },

  async revalidateBank() {
    const res = await fetch(`${BASE_URL}/syllabus/revalidate`, {
      method: 'POST',
      headers: getAuthHeaders(),
      body: JSON.stringify({})
    })
    return res.json()
  },

  async runCheckerMode(questions: any[]) {
    const res = await fetch(`${BASE_URL}/assembly/checker-mode`, {
      method: 'POST',
      headers: getAuthHeaders(),
      body: JSON.stringify({ questions })
    })
    return res.json()
  },

  async getQuestions(
    decrypt: boolean = true,
    scope?: {
      department?: string
      scheme_year?: number
      semester?: number
      course_code?: string
    }
  ): Promise<{ total: number; questions: Question[] }> {
    const params = new URLSearchParams({ decrypt: String(decrypt) })
    if (scope?.department) params.set('department', scope.department)
    if (scope?.scheme_year !== undefined) params.set('scheme_year', String(scope.scheme_year))
    if (scope?.semester !== undefined) params.set('semester', String(scope.semester))
    if (scope?.course_code) params.set('course_code', scope.course_code)
    const res = await fetch(`${BASE_URL}/questions?${params.toString()}`, { headers: getAuthHeaders() })
    return res.json()
  },

  async validateQuestion(
    text: string,
    module_no: number,
    options?: {
      marks?: number
      setter_id?: string
      co?: string
      po_tags?: string[]
      department?: string
      scheme_year?: number
      semester?: number
      course_code?: string
    }
  ) {
    const res = await fetch(`${BASE_URL}/questions/validate`, {
      method: 'POST',
      headers: getAuthHeaders(),
      body: JSON.stringify({ text, module_no, ...options })
    })
    return res.json()
  },

  async ingestQuestion(data: {
    text: string
    module_no: number
    marks: number
    co: string
    bloom: string
    setter_id: string
    po_tags?: string[]
    department?: string
    scheme_year?: number
    semester?: number
    course_code?: string
  }) {
    const res = await fetch(`${BASE_URL}/questions/ingest`, {
      method: 'POST',
      headers: getAuthHeaders(),
      body: JSON.stringify(data)
    })
    return res.json()
  },

  async getOfferings(): Promise<{ offerings: import('./types').CourseOffering[] }> {
    const res = await fetch(`${BASE_URL}/assembly/offerings`, {
      headers: getAuthHeaders()
    })
    return res.json()
  },

  async generatePapers(
    max_historical_reuse: number = 0.40,
    scope?: {
      department?: string
      scheme_year?: number
      semester?: number
      course_code?: string
      course_title?: string
    }
  ): Promise<{
    status: string
    solver_metrics: any
    set_a: Paper
    set_b: Paper
  }> {
    const res = await fetch(`${BASE_URL}/assembly/generate`, {
      method: 'POST',
      headers: getAuthHeaders(),
      body: JSON.stringify({ max_historical_reuse, ...scope })
    })
    if (!res.ok) {
      const err = await res.json()
      throw new Error(err.detail || 'Assembly failed')
    }
    return res.json()
  },

  async getPaperFairness(
    paperId: string,
    max_historical_reuse: number = 0.40
  ): Promise<{
    paper_id: string
    set_type: string
    course_code: string
    fairness_report: import('./types').FairnessReport
  }> {
    const params = new URLSearchParams({ max_historical_reuse: String(max_historical_reuse) })
    const res = await fetch(`${BASE_URL}/assembly/papers/${encodeURIComponent(paperId)}/fairness?${params.toString()}`, {
      headers: getAuthHeaders()
    })
    if (!res.ok) {
      const err = await res.json().catch(() => ({}))
      throw new Error(err.detail || 'Failed to load fairness report')
    }
    return res.json()
  },

  async batchGeneratePapers(filters?: {
    max_historical_reuse?: number
    department?: string
    scheme_year?: number
    semester?: number
  }): Promise<{ status: string; processed: number; results: any[] }> {
    const res = await fetch(`${BASE_URL}/assembly/batch-generate`, {
      method: 'POST',
      headers: getAuthHeaders(),
      body: JSON.stringify(filters || {})
    })
    if (!res.ok) {
      const err = await res.json().catch(() => ({}))
      throw new Error(err.detail || 'Batch generation failed')
    }
    return res.json()
  },

  async getPapers(): Promise<Paper[]> {
    const res = await fetch(`${BASE_URL}/assembly/papers`, { headers: getAuthHeaders() })
    return res.json()
  },

  async getReleaseStatus(): Promise<{
    exam_state: ExamState
    is_unlocked: boolean
    active_paper: Paper | null
    ed25519_university_public_key: string
  }> {
    const res = await fetch(`${BASE_URL}/release/status`, { headers: getAuthHeaders() })
    return res.json()
  },

  async setTMinus(minutes: number) {
    const res = await fetch(`${BASE_URL}/release/set-t-minus`, {
      method: 'POST',
      headers: getAuthHeaders(),
      body: JSON.stringify({ minutes_remaining: minutes })
    })
    return res.json()
  },

  async unlockPaper(dean_id: string, totp_code: string, shares: any[]) {
    const res = await fetch(`${BASE_URL}/release/unlock`, {
      method: 'POST',
      headers: getAuthHeaders(),
      body: JSON.stringify({ dean_id, totp_code, shares })
    })
    if (!res.ok) {
      const err = await res.json()
      throw new Error(err.detail || 'Unlock failed')
    }
    return res.json()
  },

  async triggerLeakAlert(reporter: string, details: string, source: string = 'CONTROLLER_CONSOLE') {
    const res = await fetch(`${BASE_URL}/release/leak-alert`, {
      method: 'POST',
      headers: getAuthHeaders(),
      body: JSON.stringify({ reporter, details, source })
    })
    if (!res.ok) {
      const err = await res.json().catch(() => ({}))
      throw new Error(err.detail || 'Leak alert initiation failed')
    }
    return res.json()
  },

  async triggerLeakWebhook(payload: {
    source: string
    incident_id?: string
    paper_id?: string
    center_code?: string
    watermark_trace?: string
    severity?: string
    details: string
    auto_stage_alert?: boolean
  }) {
    const res = await fetch(`${BASE_URL}/release/leak-webhook`, {
      method: 'POST',
      headers: getAuthHeaders(),
      body: JSON.stringify(payload)
    })
    if (!res.ok) {
      const err = await res.json().catch(() => ({}))
      throw new Error(err.detail || 'Webhook trigger failed')
    }
    return res.json()
  },

  async downloadWatermarkedPdf(paperId: string, collegeCode: string, deanId: string) {
    const token = localStorage.getItem('pk_token')
    const headers: Record<string, string> = {}
    if (token) headers['Authorization'] = `Bearer ${token}`
    const params = new URLSearchParams({ college_code: collegeCode, dean_id: deanId })
    const res = await fetch(`${BASE_URL}/release/pdf/${paperId}?${params.toString()}`, {
      headers
    })
    if (!res.ok) {
      const err = await res.json().catch(() => ({}))
      throw new Error(err.detail || `PDF download failed (${res.status})`)
    }
    const blob = await res.blob()
    const url = URL.createObjectURL(blob)
    window.open(url, '_blank')
    setTimeout(() => URL.revokeObjectURL(url), 60000)
  },

  async approveLeakSwitch(approver: string, notes: string = '') {
    const res = await fetch(`${BASE_URL}/release/leak-approve`, {
      method: 'POST',
      headers: getAuthHeaders(),
      body: JSON.stringify({ approver, notes })
    })
    if (!res.ok) {
      const err = await res.json()
      throw new Error(err.detail || 'Co-approval failed')
    }
    return res.json()
  },

  async revokeSetACentral(details: string, source: string = 'VTU_CENTRAL_COMMAND') {
    const res = await fetch(`${BASE_URL}/release/leak-revoke-central`, {
      method: 'POST',
      headers: getAuthHeaders(),
      body: JSON.stringify({ details, source })
    })
    if (!res.ok) {
      const err = await res.json().catch(() => ({}))
      throw new Error(err.detail || 'Central Set B activation failed')
    }
    return res.json()
  },

  async getQuorumStatus(): Promise<import('./types').QuorumStatus> {
    const res = await fetch(`${BASE_URL}/release/quorum-status`, {
      headers: getAuthHeaders()
    })
    if (!res.ok) {
      const err = await res.json().catch(() => ({}))
      throw new Error(err.detail || 'Failed to fetch quorum status')
    }
    return res.json()
  },

  async approveQuorum(totp_code: string): Promise<import('./types').QuorumStatus> {
    const res = await fetch(`${BASE_URL}/release/quorum-approve`, {
      method: 'POST',
      headers: getAuthHeaders(),
      body: JSON.stringify({ totp_code })
    })
    if (!res.ok) {
      const err = await res.json().catch(() => ({}))
      throw new Error(err.detail || 'Authorization failed')
    }
    return res.json()
  },

  async getAuditLogs(): Promise<AuditEntry[]> {
    const res = await fetch(`${BASE_URL}/audit/logs`, { headers: getAuthHeaders() })
    return res.json()
  },

  async verifyAuditIntegrity(): Promise<{
    valid: boolean
    total_blocks: number
    latest_hash: string
    message: string
  }> {
    const res = await fetch(`${BASE_URL}/audit/verify`, { headers: getAuthHeaders() })
    return res.json()
  },

  async getOcrHealth(): Promise<OcrHealthResponse> {
    const res = await fetch(`${BASE_URL}/questions/ocr/health`, { headers: getAuthHeaders() })
    if (!res.ok) {
      const err = await res.json().catch(() => ({}))
      throw new Error(err.detail || `Health check failed (${res.status})`)
    }
    return res.json()
  },

  async extractOcrQuestions(file: File, defaultSetterId?: string): Promise<OcrExtractResponse> {
    const token = localStorage.getItem('pk_token')
    const headers: Record<string, string> = {}
    if (token) {
      headers['Authorization'] = `Bearer ${token}`
    }
    const formData = new FormData()
    formData.append('file', file)
    if (defaultSetterId && defaultSetterId.trim()) {
      formData.append('default_setter_id', defaultSetterId.trim())
    }

    const res = await fetch(`${BASE_URL}/questions/ocr/extract`, {
      method: 'POST',
      headers,
      body: formData
    })
    if (!res.ok) {
      const err = await res.json().catch(() => ({}))
      throw new Error(err.detail || `OCR extraction failed (${res.status})`)
    }
    return res.json()
  },

  async checkOcrSubject(course_code: string, questions: string[]): Promise<{
    course_code: string
    mismatch_count: number
    checks: import('./types').QuestionSyllabusCheck[]
  }> {
    const res = await fetch(`${BASE_URL}/questions/ocr/check-subject`, {
      method: 'POST',
      headers: getAuthHeaders(),
      body: JSON.stringify({ course_code, questions })
    })
    if (!res.ok) {
      const err = await res.json().catch(() => ({}))
      throw new Error(err.detail || 'Subject check failed')
    }
    return res.json()
  },

  async confirmOcrQuestions(questions: Array<{
    text: string
    module_no: number
    marks: number
    co: string
    bloom: string
    setter_id: string
    po_tags?: string[]
    department?: string
    scheme_year?: number
    semester?: number
    course_code?: string
  }>): Promise<OcrConfirmResponse> {
    const res = await fetch(`${BASE_URL}/questions/ocr/confirm`, {
      method: 'POST',
      headers: getAuthHeaders(),
      body: JSON.stringify({ questions })
    })
    if (!res.ok) {
      const err = await res.json().catch(() => ({}))
      throw new Error(err.detail || `Confirm failed (${res.status})`)
    }
    return res.json()
  }
}
