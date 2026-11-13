import { AudienceRecord } from './audience';

export type RuleGroupOperator = 'AND' | 'OR';

export interface SegmentCondition {
  field: string;
  operator: string;
  value: string | number | boolean;
}

export interface SegmentCriteria {
  operator: RuleGroupOperator;
  conditions: SegmentCondition[];
}

export interface AudienceSegment {
  id: string;
  name: string;
  description: string;
  criteria: SegmentCriteria;
  created_by?: string;
  created_by_name?: string;
  matching_count: number;
  created_at: string;
  updated_at: string;
}

export interface SegmentPreviewResponse {
  matching_count: number;
  sample_records: AudienceRecord[];
}

