/**
 * Type definitions matching CareMindAI FastAPI Backend Schemas.
 */

export type RiskLevel = 'Green' | 'Amber' | 'Red';

export type IntentType = 'EMERGENCY' | 'FAQ' | 'COUNSELING' | 'GREETING';

export interface AssessmentResult {
  id?: number;
  risk_score: number;
  risk_percentage: string;
  risk_level: RiskLevel;
  verdict: string;
  top_factors: string[];
  model_inputs?: Record<string, unknown>;
  created_at?: string;
}

export interface RAGSource {
  id: number;
  title: string;
  section?: string;
  subsection?: string;
  category?: string;
  file_name?: string;
  target_factors?: string[];
  content: string;
  score?: number | null;
  prescribed_for_factor?: string;
}

export interface ChatResponse {
  conversation_id: string;
  message: string;
  intent: IntentType;
  assessment?: AssessmentResult | null;
  prescribed_factors: string[];
  retrieved_sources: RAGSource[];
  slot_completion_percentage: number;
  is_emergency: boolean;
  suggest_appointment: boolean;
}

export interface ChatMessage {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  timestamp: string;
  intent?: IntentType;
  assessment?: AssessmentResult | null;
  prescribed_factors?: string[];
  retrieved_sources?: RAGSource[];
  suggest_appointment?: boolean;
  is_emergency?: boolean;
}

export interface ChatSessionMeta {
  id: string;
  title: string;
  updatedAt: string;
  riskLevel?: RiskLevel | null;
  isEmergency?: boolean;
}

export interface ConversationHistoryResponse {
  conversation_id: string;
  student_code?: string | null;
  status: string;
  extracted_slots: Record<string, unknown>;
  messages: Array<{
    role: 'user' | 'assistant';
    content: string;
    timestamp: string;
    intent?: string;
  }>;
  assessment?: AssessmentResult | null;
  slot_completion_percentage?: number;
  created_at?: string | null;
  updated_at?: string | null;
}

export interface DirectPredictRequest {
  academic_pressure: number;
  study_satisfaction: number;
  sleep_duration: string;
  work_study_hours: number;
  financial_stress: number;
  dietary_habits: string;
  suicidal_thoughts: number;
  age?: number;
  cgpa?: number;
  gender?: string;
}

export interface DirectPredictResponse {
  prediction: number;
  risk_score: number;
  risk_percentage: string;
  risk_level: RiskLevel;
  verdict: string;
  top_factors: string[];
  recommended_action: string;
}

export interface AppointmentCreateRequest {
  student_name: string;
  contact: string;
  preferred_date: string;
  time_slot: string;
  conversation_id?: string | null;
}

export interface AppointmentResponse {
  id: number;
  ref_code: string;
  conversation_id?: string | null;
  student_name: string;
  contact: string;
  preferred_date: string;
  time_slot: string;
  status: 'Pending' | 'Confirmed' | 'Completed' | 'Cancelled';
  created_at?: string | null;
}

export interface HealthCheckResponse {
  status: string;
  database: string;
  knowledge_base_chunks: number;
  model_service: string;
  environment: string;
}
