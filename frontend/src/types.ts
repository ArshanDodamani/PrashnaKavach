export interface User {
  id: string
  email: string
  name: string
  role: 'CONTROLLER' | 'SETTER' | 'DEAN'
  institution?: string
  college_code?: string
  college_name?: string
}

export interface Question {
  id: string
  text: string
  module_no: number
  marks: number
  co: string
  bloom: string
  setter_id: string
  concept_cluster_id: string
  calibrated_difficulty: number
  difficulty_label: string
  in_past_5_years: boolean
  past_years_appeared: number[]
  needs_revalidation?: boolean
  syllabus_version?: string
  encrypted_payload?: {
    ciphertext: string
    nonce: string
    wrapped_dek: string
    dek_nonce: string
  }
}

export interface PaperQuestion {
  q_no: string
  text: string
  marks: number
  co: string
  bloom: string
  module_no: number
  concept_cluster_id: string
  or_choice?: boolean
  in_past_5_years?: boolean
}

export interface PaperSection {
  title: string
  section_code: string
  instructions: string
  total_marks: number
  questions: PaperQuestion[]
}

export interface Paper {
  paper_id: string
  course_title: string
  course_code: string
  set_type: 'SET A' | 'SET B'
  max_marks: number
  academic_year: string
  status: string
  sections: PaperSection[]
  concept_ids: string[]
  question_ids: string[]
  historical_reuse_count: number
  historical_reuse_ratio: number
  bloom_distribution: Record<string, number>
  co_distribution: Record<string, number>
  signature: string
  signature_preview: string
  created_at: string
  key_shares?: Array<{
    x: number
    share_hex: string
    holder: string
  }>
  release_key?: string
}

export interface ExamState {
  course_code: string
  course_title: string
  exam_date: string
  exam_time: string
  t_minus_minutes_remaining: number
  active_released_set: 'SET A' | 'SET B'
  is_set_a_revoked: boolean
  leak_alert_active: boolean
  leak_incident_report?: {
    reported_by: string
    first_approver?: string
    second_approver?: string | null
    source?: string
    timestamp: string
    approved_at?: string
    approval_notes?: string
    details: string
    status: string
  }
}

export interface AuditEntry {
  index: number
  timestamp: string
  actor: string
  role: string
  action: string
  details: any
  prev_hash: string
  hash: string
}

export interface OcrHealthResponse {
  status: string
  url?: string
  detail?: string
  python_version?: string
  paddle_version?: string
  paddleocr_version?: string
  vl_enabled?: boolean
}

export interface OcrDraftQuestion {
  temp_id: string
  text: string
  module_no: number | null
  marks: number | null
  co: string | null
  bloom: string | null
  setter_id: string | null
  po_tags?: string[]
  in_past_5_years: boolean
  past_years_appeared: number[]
  source_page: number
  bbox: number[] | null
  crop_image: string | null
  confidence: number | null
  needs_review: boolean
  warnings: string[]
}

export interface OcrExtractResponse {
  status: string
  file_type: string
  page_count: number
  engine_used: string
  draft_questions: OcrDraftQuestion[]
}

export interface OcrConfirmRowResult {
  index: number
  status: 'saved' | 'failed'
  question_id: string | null
  is_duplicate_cluster?: boolean
  concept_cluster_id?: string
  difficulty_label?: string
  error: string | null
}

export interface CourseScope {
  department: string
  scheme_year: number
  semester: number
  course_code: string
  course_title?: string
}

export interface CourseOffering extends CourseScope {
  course_title: string
  question_count: number
  modules_covered: number
  ready_for_assembly: boolean
  generated_papers: number
}

export interface OcrConfirmResponse {
  saved_count: number
  failed_count: number
  results: OcrConfirmRowResult[]
}
