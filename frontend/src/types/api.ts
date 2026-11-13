export interface ApiErrorResponse {
  code?: string;
  detail: string;
  field_errors?: Record<string, string[]>;
}

export interface PaginatedResponse<T> {
  count: number;
  next: string | null;
  previous: string | null;
  results: T[];
}

