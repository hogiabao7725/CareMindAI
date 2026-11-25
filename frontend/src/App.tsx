import React, { useState, useEffect, useCallback, useRef } from 'react';
import { QueryClient, QueryClientProvider, useQuery } from '@tanstack/react-query';
import { Sidebar, type ActiveTab } from './components/layout/Sidebar';
import { Header } from './components/layout/Header';
import { EmergencyBanner } from './components/emergency/EmergencyBanner';
import { ChatWindow } from './components/chat/ChatWindow';
import { ChatInput } from './components/chat/ChatInput';
import { RiskGauge } from './components/assessment/RiskGauge';
import { AppointmentModal } from './components/appointments/AppointmentModal';
import { AppointmentLookup } from './components/appointments/AppointmentLookup';
import { DirectSurvey } from './components/survey/DirectSurvey';
import {
  sendChatMessage,
  createNewChatSession,
  fetchConversationHistory,
  deleteChatSession,
  checkSystemHealth,
} from './services/api';
import type { ChatMessage, AssessmentResult, ChatSessionMeta } from './types/api';

const SESSIONS_STORAGE_KEY = 'caremind_sessions';
const ACTIVE_CONV_STORAGE_KEY = 'caremind_conv_id';
const DEFAULT_SESSION_TITLE = 'Cuộc trò chuyện mới';

function buildSessionTitle(text: string): string {
  const clean = text.replace(/\s+/g, ' ').trim();
  if (!clean) return DEFAULT_SESSION_TITLE;
  return clean.length > 36 ? `${clean.slice(0, 36)}...` : clean;
}

function loadStoredSessions(): ChatSessionMeta[] {
  try {
    const raw = localStorage.getItem(SESSIONS_STORAGE_KEY);
    if (raw) {
      const parsed = JSON.parse(raw);
      if (Array.isArray(parsed)) return parsed;
    }
  } catch {
    // Ignore corrupted storage
  }
  return [];
}

function saveStoredSessions(sessions: ChatSessionMeta[]): void {
  try {
    localStorage.setItem(SESSIONS_STORAGE_KEY, JSON.stringify(sessions.slice(0, 25)));
  } catch {
    // Ignore storage quota errors
  }
}

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      refetchOnWindowFocus: false,
      retry: 1,
    },
  },
});

const CareMindApp: React.FC = () => {
  const [activeTab, setActiveTab] = useState<ActiveTab>('chat');
  const [sessions, setSessions] = useState<ChatSessionMeta[]>(() => loadStoredSessions());
  const [conversationId, setConversationId] = useState<string | null>(() => {
    return localStorage.getItem(ACTIVE_CONV_STORAGE_KEY) || null;
  });

  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [isEmergency, setIsEmergency] = useState(false);
  const [currentAssessment, setCurrentAssessment] = useState<AssessmentResult | null>(null);
  const [slotCompletionPercentage, setSlotCompletionPercentage] = useState(0);

  const [isAppointmentModalOpen, setIsAppointmentModalOpen] = useState(false);
  const [isMobileSidebarOpen, setIsMobileSidebarOpen] = useState(false);
  const hasInitializedRef = useRef(false);

  // Sync sessions list to localStorage
  const updateSessions = useCallback((updater: (prev: ChatSessionMeta[]) => ChatSessionMeta[]) => {
    setSessions((prev) => {
      const next = updater(prev);
      saveStoredSessions(next);
      return next;
    });
  }, []);

  // System Health query
  const { data: healthData } = useQuery({
    queryKey: ['systemHealth'],
    queryFn: checkSystemHealth,
    refetchInterval: 30000,
  });

  // Helper to load a conversation from backend
  const loadSessionFromBackend = useCallback(async (targetId: string): Promise<boolean> => {
    try {
      const hist = await fetchConversationHistory(targetId);
      const loaded: ChatMessage[] = (hist.messages || []).map((m, idx) => ({
        id: `hist-${targetId}-${idx}`,
        role: m.role,
        content: m.content,
        timestamp: m.timestamp,
        intent: m.intent as any,
      }));
      const emergency = hist.status === 'emergency';

      setConversationId(targetId);
      localStorage.setItem(ACTIVE_CONV_STORAGE_KEY, targetId);
      setMessages(loaded);
      setIsEmergency(emergency);
      setCurrentAssessment(hist.assessment || null);
      setSlotCompletionPercentage(hist.slot_completion_percentage ?? 0);

      // Ensure session exists in sidebar metadata with accurate title & risk level
      const firstUserMsg = loaded.find((m) => m.role === 'user')?.content;
      updateSessions((prev) => {
        const exists = prev.find((s) => s.id === targetId);
        const derivedTitle = firstUserMsg ? buildSessionTitle(firstUserMsg) : DEFAULT_SESSION_TITLE;
        const meta: ChatSessionMeta = {
          id: targetId,
          title: exists && exists.title !== DEFAULT_SESSION_TITLE ? exists.title : derivedTitle,
          updatedAt: hist.updated_at || new Date().toISOString(),
          riskLevel: hist.assessment?.risk_level || exists?.riskLevel || null,
          isEmergency: emergency || exists?.isEmergency || false,
        };
        if (exists) {
          return prev.map((s) => (s.id === targetId ? meta : s));
        }
        return [meta, ...prev];
      });

      return true;
    } catch {
      return false;
    }
  }, [updateSessions]);

  // Create a brand new session
  const startFreshSession = useCallback(async () => {
    let newId: string;
    try {
      const newSession = await createNewChatSession();
      newId = newSession.conversation_id;
    } catch {
      newId = crypto.randomUUID();
    }

    setConversationId(newId);
    localStorage.setItem(ACTIVE_CONV_STORAGE_KEY, newId);
    setMessages([]);
    setCurrentAssessment(null);
    setIsEmergency(false);
    setSlotCompletionPercentage(0);

    const newMeta: ChatSessionMeta = {
      id: newId,
      title: DEFAULT_SESSION_TITLE,
      updatedAt: new Date().toISOString(),
      riskLevel: null,
      isEmergency: false,
    };
    updateSessions((prev) => [newMeta, ...prev.filter((s) => s.id !== newId)]);
  }, [updateSessions]);

  // Run initialization exactly once on mount
  useEffect(() => {
    if (hasInitializedRef.current) return;
    hasInitializedRef.current = true;

    (async () => {
      if (conversationId) {
        const ok = await loadSessionFromBackend(conversationId);
        if (ok) return;
      }
      await startFreshSession();
    })();
  }, [conversationId, loadSessionFromBackend, startFreshSession]);

  const handleNewChat = () => {
    setActiveTab('chat');
    if (conversationId && messages.length === 0) {
      return;
    }
    startFreshSession();
  };

  const handleSelectSession = async (targetId: string) => {
    setActiveTab('chat');
    if (targetId === conversationId && messages.length > 0) return;
    const ok = await loadSessionFromBackend(targetId);
    if (!ok) {
      // Remove stale session that no longer exists in DB
      updateSessions((prev) => prev.filter((s) => s.id !== targetId));
      await startFreshSession();
    }
  };

  const handleDeleteSession = async (targetId: string) => {
    const remaining = sessions.filter((s) => s.id !== targetId);
    updateSessions(() => remaining);
    deleteChatSession(targetId).catch(() => {});

    if (targetId === conversationId) {
      if (remaining.length > 0) {
        await handleSelectSession(remaining[0].id);
      } else {
        await startFreshSession();
      }
    }
  };

  const handleSendMessage = async (text: string) => {
    if (!text.trim() || isLoading) return;

    const userMsg: ChatMessage = {
      id: `user-${Date.now()}`,
      role: 'user',
      content: text,
      timestamp: new Date().toISOString(),
    };

    setMessages((prev) => [...prev, userMsg]);
    setIsLoading(true);

    try {
      const response = await sendChatMessage(text, conversationId);
      const activeId = response.conversation_id || conversationId;

      if (activeId && activeId !== conversationId) {
        setConversationId(activeId);
        localStorage.setItem(ACTIVE_CONV_STORAGE_KEY, activeId);
      }

      const botMsg: ChatMessage = {
        id: `bot-${Date.now()}`,
        role: 'assistant',
        content: response.message,
        timestamp: new Date().toISOString(),
        intent: response.intent,
        assessment: response.assessment,
        prescribed_factors: response.prescribed_factors,
        retrieved_sources: response.retrieved_sources,
        suggest_appointment: response.suggest_appointment,
        is_emergency: response.is_emergency,
      };

      setMessages((prev) => [...prev, botMsg]);

      // Update state triggers
      if (response.is_emergency) {
        setIsEmergency(true);
      }
      if (response.assessment) {
        setCurrentAssessment(response.assessment);
      }
      if (response.slot_completion_percentage !== undefined) {
        setSlotCompletionPercentage(response.slot_completion_percentage);
      }

      // Update sidebar session title & risk badge
      if (activeId) {
        updateSessions((prev) => {
          const existing = prev.find((s) => s.id === activeId);
          const updatedMeta: ChatSessionMeta = {
            id: activeId,
            title:
              existing && existing.title !== DEFAULT_SESSION_TITLE
                ? existing.title
                : buildSessionTitle(text),
            updatedAt: new Date().toISOString(),
            riskLevel: response.assessment?.risk_level ?? existing?.riskLevel ?? null,
            isEmergency: response.is_emergency || existing?.isEmergency || false,
          };
          return [updatedMeta, ...prev.filter((s) => s.id !== activeId)];
        });
      }
    } catch (err: unknown) {
      const errorMsg: ChatMessage = {
        id: `err-${Date.now()}`,
        role: 'assistant',
        content: 'Rất xin lỗi bạn, kết nối đang bị gián đoạn đôi chút. Bạn chờ một lát và gửi lại tin nhắn nhé, CareMind vẫn luôn ở đây cùng bạn.',
        timestamp: new Date().toISOString(),
      };
      setMessages((prev) => [...prev, errorMsg]);
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="flex h-screen w-screen overflow-hidden bg-slate-50 font-sans">
      {/* Sidebar Navigation */}
      <Sidebar
        activeTab={activeTab}
        onTabChange={setActiveTab}
        onNewChat={handleNewChat}
        sessions={sessions}
        activeSessionId={conversationId}
        onSelectSession={handleSelectSession}
        onDeleteSession={handleDeleteSession}
        isOpen={isMobileSidebarOpen}
        onCloseMobile={() => setIsMobileSidebarOpen(false)}
      />

      {/* Main Workspace Area */}
      <div className="flex-1 flex flex-col min-w-0 h-full overflow-hidden">
        {/* Emergency Alert Banner */}
        {isEmergency && (
          <EmergencyBanner onDismiss={() => setIsEmergency(false)} />
        )}

        {/* Global Header */}
        <Header
          activeTab={activeTab}
          onOpenMobileSidebar={() => setIsMobileSidebarOpen(true)}
          onOpenAppointmentModal={() => setIsAppointmentModalOpen(true)}
          isSystemHealthy={healthData?.status === 'healthy'}
        />

        {/* Main Body per Tab */}
        <div className="flex-1 overflow-hidden flex">
          {activeTab === 'chat' && (
            <div className="flex-1 flex flex-col lg:flex-row h-full overflow-hidden">
              {/* Chat Thread & Input */}
              <div className="flex-1 flex flex-col h-full overflow-hidden border-r border-slate-200/80">
                <ChatWindow
                  messages={messages}
                  isLoading={isLoading}
                  onOpenAppointmentModal={() => setIsAppointmentModalOpen(true)}
                  onQuickPrompt={handleSendMessage}
                />
                <ChatInput
                  onSendMessage={handleSendMessage}
                  isLoading={isLoading}
                />
              </div>

              {/* Live Assessment Panel (Right Column on Desktop) */}
              <div className="hidden lg:block w-96 xl:w-[410px] p-3 sm:p-4 overflow-y-auto bg-slate-50/70 shrink-0">
                <RiskGauge
                  assessment={currentAssessment}
                  onOpenAppointmentModal={() => setIsAppointmentModalOpen(true)}
                  slotCompletionPercentage={slotCompletionPercentage}
                />
              </div>
            </div>
          )}

          {activeTab === 'survey' && (
            <div className="flex-1 h-full overflow-y-auto bg-slate-50">
              <DirectSurvey onOpenAppointmentModal={() => setIsAppointmentModalOpen(true)} />
            </div>
          )}

          {activeTab === 'appointments' && (
            <div className="flex-1 h-full overflow-y-auto bg-slate-50">
              <AppointmentLookup onOpenAppointmentModal={() => setIsAppointmentModalOpen(true)} />
            </div>
          )}
        </div>
      </div>

      {/* Appointment Booking Modal */}
      <AppointmentModal
        isOpen={isAppointmentModalOpen}
        onClose={() => setIsAppointmentModalOpen(false)}
        conversationId={conversationId}
      />
    </div>
  );
};

export default function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <CareMindApp />
    </QueryClientProvider>
  );
}
