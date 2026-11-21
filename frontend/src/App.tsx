import React, { useState, useEffect, useCallback } from 'react';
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
  checkSystemHealth,
} from './services/api';
import type { ChatMessage, AssessmentResult } from './types/api';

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
  const [conversationId, setConversationId] = useState<string | null>(() => {
    return localStorage.getItem('caremind_conv_id') || null;
  });

  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [isEmergency, setIsEmergency] = useState(false);
  const [currentAssessment, setCurrentAssessment] = useState<AssessmentResult | null>(null);
  const [slotCompletionPercentage, setSlotCompletionPercentage] = useState(0);

  const [isAppointmentModalOpen, setIsAppointmentModalOpen] = useState(false);
  const [isMobileSidebarOpen, setIsMobileSidebarOpen] = useState(false);

  // System Health query
  const { data: healthData } = useQuery({
    queryKey: ['systemHealth'],
    queryFn: checkSystemHealth,
    refetchInterval: 30000,
  });

  // Initialize or resume conversation session
  const initSession = useCallback(async (forcedNew = false) => {
    try {
      if (!forcedNew && conversationId) {
        // Attempt to load existing conversation history
        const hist = await fetchConversationHistory(conversationId);
        if (hist && hist.messages) {
          const loaded: ChatMessage[] = hist.messages.map((m, idx) => ({
            id: `hist-${idx}`,
            role: m.role,
            content: m.content,
            timestamp: m.timestamp,
            intent: m.intent as any,
          }));
          setMessages(loaded);
          if (hist.status === 'emergency') {
            setIsEmergency(true);
          }
          return;
        }
      }

      // Create new session
      const newSession = await createNewChatSession();
      setConversationId(newSession.conversation_id);
      localStorage.setItem('caremind_conv_id', newSession.conversation_id);
      setMessages([]);
      setCurrentAssessment(null);
      setIsEmergency(false);
      setSlotCompletionPercentage(0);
    } catch {
      // If error occurs, create a fresh session
      const newSession = await createNewChatSession().catch(() => ({
        conversation_id: crypto.randomUUID(),
        status: 'active',
      }));
      setConversationId(newSession.conversation_id);
      localStorage.setItem('caremind_conv_id', newSession.conversation_id);
    }
  }, [conversationId]);

  useEffect(() => {
    initSession();
  }, [initSession]);

  const handleNewChat = () => {
    initSession(true);
    setActiveTab('chat');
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

      // Save/persist conversationId if updated
      if (response.conversation_id && response.conversation_id !== conversationId) {
        setConversationId(response.conversation_id);
        localStorage.setItem('caremind_conv_id', response.conversation_id);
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
