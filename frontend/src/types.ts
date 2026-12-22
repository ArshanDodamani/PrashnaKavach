export interface User {
  id: string
  email: string
  name: string
  role: 'CONTROLLER' | 'SETTER' | 'DEAN' | 'DEPUTY_DEAN' | 'SENIOR_FACULTY'
  institution?: string
  college_code?: string
  college_name?: string
  must_reset_password?: boolean
}

export interface FacultyAssignment {
  id: string
  setter_email: string
  name: string
  blind_alias: string
  department: string
  scheme_year: number
  semester: number
  course_code: string
  course_title: string
  status: 'ACTIVE' | 'INVITED' | 'SUBMITTED' | 'APPROVED'
  last_invited_at: string
  must_reset_password: boolean
}

export interface InviteEmailPreview {
  to: string
  name: string
  subject: string
  temp_password: string
  course_code: string
  blind_alias: string
  body: string
}

export interface PaperSubmission {
  submission_id: string
  author_label: string
  author_email: string
  blind_alias: string
  is_blinded: boolean
  department: string
  scheme_year: number
  semester: number
  course_code: string
  filename: string
  question_count: number
  questions: Array<{
    text: string
    module_no: number
    marks: number
    co: string
    bloom: string
    po_tags?: string[]
  }>
  status: 'PENDING_REVIEW' | 'APPROVED' | 'REJECTED'
  review_notes: string
  submitted_at: string
  reviewed_at: string
}

export interface QuorumApproval {
  role: string
  email: string
  name: string
  approved_at: string
}

export interface QuorumStatus {
  active_set: 'SET A' | 'SET B'
  paper_id: string
  required: number
  total_holders: number
  approved_count: number
  quorum_met: boolean
  approvals: QuorumApproval[]
  is_set_a_revoked: boolean
  leak_alert_active: boolean
  t_minus_minutes_remaining?: number
  t_minus_release_minutes?: number
  is_window_open?: boolean
  paper?: Paper | null
  signature_verified?: boolean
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

export interface FairnessReport {
  anti_bias_score: number
  bias_index: number
  bias_verdict: string
  total_questions: number
  total_pool_marks: number
  effective_max_marks: number
  repeated_concepts_count: number
  component_scores: {
    setter_fairness: number
    difficulty_balance: number
    module_weightage: number
    bloom_balance: number
    co_coverage: number
    pyq_freshness: number
  }
  module_weightage: Array<{
    module_no: number
    question_count: number
    pool_marks: number
    part_a: number
    part_b: number
    part_c: number
    pyq_count: number
    marks_percent: number
    target_percent: number
    deviation_pct: number
  }>
  difficulty: {
    avg_raw_difficulty: number
    avg_calibrated_difficulty: number
    target_band: [number, number]
    max_bias_shift_corrected: number
    raw_tiers: Record<'EASY' | 'MEDIUM' | 'HARD', number>
    calibrated_tiers: Record<'EASY' | 'MEDIUM' | 'HARD', number>
  }
  bloom: {
    counts: Record<string, number>
    tier_counts: { lower: number; medium: number; higher: number }
    tier_percentages: { lower: number; medium: number; higher: number }
    target_percentages: { lower: number; medium: number; higher: number }
  }
  co_coverage: Array<{
    co: string
    question_count: number
    pool_marks: number
    marks_percent: number
  }>
  setter_fairness: {
    unique_setters: number
    max_setter_share_pct: number
    concentration_hhi: number
    evenness_ratio: number
    setters: Array<{
      setter_id: string
      question_count: number
      share_percent: number
      pool_marks: number
      avg_raw_difficulty: number
      avg_calibrated_difficulty: number
      bias_correction_delta: number
    }>
  }
  pyq_overlap: {
    reused_count: number
    total_questions: number
    reused_percent: number
    reused_marks: number
    reused_marks_percent: number
    fresh_percent: number
    target_cap_percent: number
    previous_repo_cap_percent: number
    within_target_cap: boolean
    year_breakdown: Array<{ year: number; count: number }>
    reused_items: Array<{
      q_no: string
      module_no: number
      marks: number
      co: string
      concept_cluster_id: string
      years: number[]
      text_preview: string
    }>
  }
  expected_performance: {
    is_modeled_estimate: boolean
    methodology: string
    expected_average_percent: number
    expected_std_dev: number
    expected_pass_rate: number
    expected_first_class_rate: number
    expected_distinction_rate: number
    difficulty_level_verdict: string
    difficulty_level_summary: string
    score_histogram: Array<{ range: string; percent: number }>
  }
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
  fairness_report?: FairnessReport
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
  t_minus_release_minutes?: number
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

export interface QuestionSyllabusCheck {
  status: 'MATCH' | 'WARN' | 'MISMATCH'
  target_course_code: string
  target_hits: number
  best_other_code: string | null
  best_other_title: string | null
  best_other_hits: number
  reason: string
}

export interface SubjectDetectionResult {
  detected: CourseScope | null
  confidence: number
  confidence_level: 'HIGH' | 'MEDIUM' | 'LOW'
  signals: string[]
  conflict: boolean
  conflict_message: string | null
  candidates: Array<CourseScope & { score: number; keyword_hits: number }>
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
  syllabus_check?: QuestionSyllabusCheck
}

export interface OcrExtractResponse {
  status: string
  file_type: string
  page_count: number
  engine_used: string
  draft_questions: OcrDraftQuestion[]
  detected_subject?: SubjectDetectionResult
}

export interface OcrConfirmRowResult {
  index: number
  status: 'saved' | 'failed' | 'quarantined'
  question_id: string | null
  cleaned_text?: string
  is_duplicate_cluster?: boolean
  concept_cluster_id?: string
  raw_difficulty?: number
  calibrated_difficulty?: number
  z_score?: number
  difficulty_label?: string
  syllabus_check?: QuestionSyllabusCheck
  encrypted_preview?: {
    algorithm: string
    ciphertext_preview: string
    nonce_preview: string
    wrapped_dek_preview: string
  } | null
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
  quarantined_count?: number
  failed_count: number
  results: OcrConfirmRowResult[]
}
