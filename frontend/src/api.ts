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

  async getQuestions(decrypt: boolean = true): Promise<{ total: number; questions: Question[] }> {
    const res = await fetch(`${BASE_URL}/questions?decrypt=${decrypt}`, { headers: getAuthHeaders() })
    return res.json()
  },

  async validateQuestion(
    text: string,
    module_no: number,
    options?: { marks?: number; setter_id?: string; co?: string; po_tags?: string[] }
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
  }) {
    const res = await fetch(`${BASE_URL}/questions/ingest`, {
      method: 'POST',
      headers: getAuthHeaders(),
      body: JSON.stringify(data)
    })
    return res.json()
  },

  async generatePapers(max_historical_reuse: number = 0.20): Promise<{
    status: string
    solver_metrics: any
    set_a: Paper
    set_b: Paper
  }> {
    const res = await fetch(`${BASE_URL}/assembly/generate`, {
      method: 'POST',
      headers: getAuthHeaders(),
      body: JSON.stringify({ max_historical_reuse })
    })
    if (!res.ok) {
      const err = await res.json()
      throw new Error(err.detail || 'Assembly failed')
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
    return res.json()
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

  async confirmOcrQuestions(questions: Array<{
    text: string
    module_no: number
    marks: number
    co: string
    bloom: string
    setter_id: string
    po_tags?: string[]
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
