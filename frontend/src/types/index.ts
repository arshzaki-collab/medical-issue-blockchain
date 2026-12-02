export type UserRole = "ADMIN" | "DOCTOR" | "PATIENT";

export interface User {
  id: string;
  email: string;
  full_name: string;
  role: UserRole;
  organization_name?: string | null;
  organization_code?: string | null;
  specialty?: string | null;
  wallet_address?: string | null;
  is_active: boolean;
  created_at: string;
}

export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in_minutes: number;
  user: User;
}

export interface Patient {
  id: string;
  pseudo_id: string;
  full_name: string;
  date_of_birth?: string | null;
  sex: string;
  blood_group?: string | null;
  contact_phone?: string | null;
  clinical_notes?: string | null;
  assigned_doctor_id?: string | null;
  created_at: string;
  updated_at: string;
}

export interface MedicalImage {
  id: string;
  patient_id: string;
  uploaded_by_id: string;
  modality: string;
  body_part: string;
  original_filename: string;
  mime_type: string;
  file_size_bytes: number;
  width: number;
  height: number;
  sha256_hash: string;
  scan_date: string;
  created_at: string;
}

export interface AIModelInfo {
  architecture: string;
  model_version: string;
  modality: string;
  modality_name: string;
  classes: string[];
  status: string;
  active: boolean;
  test_metrics?: Record<string, any> | null;
  dataset_stats?: Record<string, any> | null;
  trained_at?: string | null;
}

export interface AIAnalysis {
  id: string;
  image_id: string;
  patient_id: string;
  architecture: string;
  model_version: string;
  predicted_class: string;
  confidence: number;
  probabilities_json: Record<string, number>;
  inference_time_ms: number;
  status: string;
  disclaimer: string;
  created_at: string;
}

export interface MedicalRecord {
  id: string;
  record_code: string;
  patient_id: string;
  patient_pseudo_id?: string | null;
  image_id: string;
  analysis_id: string;
  doctor_id: string;
  doctor_name?: string | null;
  scan_type: string;
  scan_date: string;
  ai_prediction: string;
  confidence_score: number;
  model_version: string;
  doctor_review_status: string;
  doctor_diagnosis: string;
  doctor_notes: string;
  record_hash: string;
  blockchain_tx_hash?: string | null;
  blockchain_verification_status: string;
  created_at: string;
  updated_at: string;
}

export interface BlockchainTransaction {
  id: string;
  medical_record_id: string;
  tx_hash: string;
  block_number?: number | null;
  contract_address: string;
  chain_record_id_hex: string;
  patient_pseudo_id_hash_hex: string;
  record_hash_hex: string;
  submitted_by_address: string;
  gas_used?: number | null;
  status: string;
  error_message?: string | null;
  onchain_timestamp?: number | null;
  created_at: string;
}

export interface BlockchainVerification {
  record_id: string;
  record_code: string;
  stored_db_hash: string;
  recomputed_hash: string;
  db_hash_matches: boolean;
  onchain_exists: boolean;
  onchain_integrity_valid: boolean;
  onchain_stored_hash?: string | null;
  onchain_timestamp?: number | null;
  tx_hash?: string | null;
  contract_address?: string | null;
  verification_status: string;
  message: string;
}

export interface BlockchainStatus {
  connected: boolean;
  rpc_url: string;
  chain_id: number;
  block_number?: number | null;
  contract_address?: string | null;
  signer_address?: string | null;
  signer_authorized: boolean;
  onchain_record_count?: number | null;
  error?: string | null;
}

export interface AuditLog {
  id: string;
  actor_email: string;
  actor_role: string;
  action: string;
  resource_type: string;
  resource_id: string;
  ip_address?: string | null;
  details_json?: Record<string, any> | null;
  created_at: string;
}

export interface DashboardOverview {
  total_patients: number;
  total_scans: number;
  ai_analyses_completed: number;
  doctor_reviewed_records: number;
  blockchain_records: number;
  verified_records: number;
  recent_activity: Array<{
    id: string;
    action: string;
    actor_email: string;
    actor_role: string;
    resource_type: string;
    resource_id: string;
    created_at: string;
  }>;
}
