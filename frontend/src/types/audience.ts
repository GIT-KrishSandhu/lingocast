export interface AudienceRecord {
  id: string;
  organization_id: string;
  recipient?: string | null;
  recipient_email?: string | null;
  full_name: string;
  email: string;
  phone?: string;
  age?: number | null;
  gender?: string;
  occupation?: string;
  preferred_language: string;
  state?: string;
  district?: string;
  city?: string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface AudienceRecordInput {
  full_name: string;
  email: string;
  phone?: string;
  age?: number | null;
  gender?: string;
  occupation?: string;
  preferred_language: string;
  state?: string;
  district?: string;
  city?: string;
}

export interface AudienceImportRowError {
  row: number;
  email: string;
  error: string;
}

export interface AudienceImportResult {
  total_rows: number;
  created_count: number;
  skipped_count: number;
  duplicate_count: number;
  linked_count: number;
  error_count: number;
  row_errors: AudienceImportRowError[];
}

