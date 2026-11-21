import React from 'react';
import { Calendar, HeartHandshake } from 'lucide-react';
import type { ChatMessage } from '../../types/api';
import { SourceCardList } from './SourceCard';
import botAvatar from '../../assets/bot_avatar.svg';
import studentAvatar from '../../assets/student_avatar.svg';

interface MessageBubbleProps {
  message: ChatMessage;
  onOpenAppointmentModal: () => void;
}

export const MessageBubble: React.FC<MessageBubbleProps> = ({
  message,
  onOpenAppointmentModal,
}) => {
  const isUser = message.role === 'user';

  // Format simple markdown into bold and linebreaks
  const renderFormattedContent = (text: string) => {
    const lines = text.split('\n');
    return lines.map((line, lineIdx) => {
      // Parse **bold** parts
      const parts = line.split(/(\*\*.*?\*\*)/g);
      return (
        <p key={lineIdx} className={lineIdx > 0 ? 'mt-2.5' : ''}>
          {parts.map((part, partIdx) => {
            if (part.startsWith('**') && part.endsWith('**')) {
              return (
                <strong key={partIdx} className="font-semibold text-slate-900">
                  {part.slice(2, -2)}
                </strong>
              );
            }
            return <span key={partIdx}>{part}</span>;
          })}
        </p>
      );
    });
  };

  const formatTime = (isoString?: string) => {
    if (!isoString) return '';
    try {
      const d = new Date(isoString);
      return d.toLocaleTimeString('vi-VN', { hour: '2-digit', minute: '2-digit' });
    } catch {
      return '';
    }
  };

  return (
    <div
      className={`w-full flex items-start gap-3 my-2.5 transition-opacity duration-300 ${
        isUser ? 'flex-row-reverse' : 'flex-row'
      }`}
    >
      {/* Avatar */}
      <img
        src={isUser ? studentAvatar : botAvatar}
        alt={isUser ? 'Bạn' : 'CareMind'}
        className="w-9 h-9 rounded-full shadow-xs shrink-0 mt-0.5"
      />

      {/* Message Container */}
      <div className={`max-w-[92%] sm:max-w-[88%] lg:max-w-[85%] flex flex-col ${isUser ? 'items-end' : 'items-start'}`}>
        {/* Header Name & Timestamp */}
        <div className="flex items-center gap-1.5 mb-1 px-1 text-xs text-slate-500 font-medium">
          <span className="font-semibold text-slate-700">
            {isUser ? 'Bạn' : 'CareMind'}
          </span>
          <span>•</span>
          <span>{formatTime(message.timestamp)}</span>
        </div>

        {/* Message Bubble Card */}
        <div
          className={`rounded-2xl px-4 sm:px-5 py-3 sm:py-3.5 text-[15px] sm:text-base leading-relaxed shadow-xs transition-shadow ${
            isUser
              ? 'bg-teal-600 text-white rounded-tr-xs'
              : message.is_emergency
              ? 'bg-rose-50/90 border border-rose-200 text-slate-800 rounded-tl-xs'
              : 'bg-white border border-slate-200 text-slate-800 rounded-tl-xs'
          }`}
        >
          {renderFormattedContent(message.content)}

          {/* Retrieved Documents & Guides */}
          {!isUser && message.retrieved_sources && message.retrieved_sources.length > 0 && (
            <SourceCardList sources={message.retrieved_sources} />
          )}

          {/* Call to action for Room A104 appointment */}
          {!isUser && message.suggest_appointment && (
            <div className="mt-3.5 pt-3.5 border-t border-slate-100 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
              <div className="flex items-center gap-2 text-xs sm:text-sm text-teal-800 bg-teal-50 px-3 py-2 rounded-xl border border-teal-200/60">
                <HeartHandshake className="w-4 h-4 text-teal-600 shrink-0" />
                <span>Thầy/Cô tại Phòng A104 luôn sẵn sàng lắng nghe trực tiếp cùng bạn</span>
              </div>
              <button
                type="button"
                onClick={onOpenAppointmentModal}
                className="inline-flex items-center justify-center gap-1.5 px-3.5 py-2 bg-teal-600 hover:bg-teal-700 text-white text-xs sm:text-sm font-semibold rounded-xl shadow-xs transition-colors shrink-0 cursor-pointer"
              >
                <Calendar className="w-4 h-4" />
                <span>Đặt lịch trò chuyện 1-1</span>
              </button>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
