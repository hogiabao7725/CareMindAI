/**
 * API Service for CareMindAI endpoints.
 */

import type {
  AppointmentCreateRequest,
  AppointmentResponse,
  ChatResponse,
  ConversationHistoryResponse,
  DirectPredictRequest,
  DirectPredictResponse,
  HealthCheckResponse,
} from '../types/api';

const API_BASE = '/api';

/**
 * Sends a message in the conversational consultation session.
 */
export async function sendChatMessage(
  message: string,
  conversationId?: string | null,
  studentCode?: string | null
): Promise<ChatResponse> {
  const res = await fetch(`${API_BASE}/chat`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      message,
      conversation_id: conversationId || null,
      student_code: studentCode || null,
    }),
  });

  if (!res.ok) {
    const errorData = await res.json().catch(() => ({}));
    throw new Error(errorData.detail || `Server error (${res.status})`);
  }

  return res.json();
}

/**
 * Initializes a new conversation session in PostgreSQL.
 */
export async function createNewChatSession(studentCode?: string): Promise<{ conversation_id: string; status: string }> {
  const query = studentCode ? `?student_code=${encodeURIComponent(studentCode)}` : '';
  const res = await fetch(`${API_BASE}/chat/new${query}`, {
    method: 'POST',
  });

  if (!res.ok) {
    throw new Error(`Failed to create new session: ${res.statusText}`);
  }

  return res.json();
}

/**
 * Retrieves past messages and state for a conversation.
 */
export async function fetchConversationHistory(conversationId: string): Promise<ConversationHistoryResponse> {
  const res = await fetch(`${API_BASE}/chat/history/${encodeURIComponent(conversationId)}`);
  if (!res.ok) {
    throw new Error(`Failed to load history (${res.status})`);
  }
  return res.json();
}

/**
 * Deletes a conversation session from PostgreSQL.
 */
export async function deleteChatSession(conversationId: string): Promise<void> {
  const res = await fetch(`${API_BASE}/chat/${encodeURIComponent(conversationId)}`, {
    method: 'DELETE',
  });
  if (!res.ok && res.status !== 404) {
    throw new Error(`Failed to delete session (${res.status})`);
  }
}

/**
 * Standalone direct ML risk screening survey.
 */
export async function runDirectPrediction(payload: DirectPredictRequest): Promise<DirectPredictResponse> {
  const res = await fetch(`${API_BASE}/predict`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });

  if (!res.ok) {
    const errorData = await res.json().catch(() => ({}));
    throw new Error(errorData.detail || `Prediction failed (${res.status})`);
  }

  return res.json();
}

/**
 * Books an appointment at Room A104.
 */
export async function bookCounselingAppointment(payload: AppointmentCreateRequest): Promise<AppointmentResponse> {
  const res = await fetch(`${API_BASE}/appointments`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });

  if (!res.ok) {
    const errorData = await res.json().catch(() => ({}));
    throw new Error(errorData.detail || `Booking failed (${res.status})`);
  }

  return res.json();
}

/**
 * Tracks an existing appointment by reference code.
 */
export async function trackAppointmentByRef(refCode: string): Promise<AppointmentResponse> {
  const res = await fetch(`${API_BASE}/appointments/${encodeURIComponent(refCode.trim())}`);
  if (!res.ok) {
    const errorData = await res.json().catch(() => ({}));
    throw new Error(errorData.detail || `Appointment not found (${res.status})`);
  }
  return res.json();
}

/**
 * Checks system readiness and PostgreSQL connectivity.
 */
export async function checkSystemHealth(): Promise<HealthCheckResponse> {
  const res = await fetch(`${API_BASE}/health`);
  if (!res.ok) {
    throw new Error(`Health check failed (${res.status})`);
  }
  return res.json();
}
