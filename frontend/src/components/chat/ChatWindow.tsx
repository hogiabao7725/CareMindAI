import React, { useRef, useEffect } from 'react';
import { MessageSquare, Heart, BookOpen, ShieldCheck } from 'lucide-react';
import type { ChatMessage } from '../../types/api';
import { MessageBubble } from './MessageBubble';
import { TypingIndicator } from './TypingIndicator';
import botAvatar from '../../assets/bot_avatar.svg';
import mindfulnessImg from '../../assets/mindfulness_wellness.jpg';

interface ChatWindowProps {
  messages: ChatMessage[];
  isLoading: boolean;
  onOpenAppointmentModal: () => void;
  onQuickPrompt: (text: string) => void;
}

export const ChatWindow: React.FC<ChatWindowProps> = ({
  messages,
  isLoading,
  onOpenAppointmentModal,
  onQuickPrompt,
}) => {
  const messagesEndRef = useRef<HTMLDivElement>(null);

  // Auto-scroll to bottom
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, isLoading]);

  return (
    <div className="flex-1 overflow-y-auto px-3 sm:px-5 py-3">
      {messages.length === 0 ? (
        /* Empty Welcoming State */
        <div className="w-full max-w-3xl mx-auto py-6 sm:py-10 space-y-6 text-center animate-fade-in">
          <div className="relative inline-block">
            <img
              src={botAvatar}
              alt="CareMind"
              className="w-18 h-18 sm:w-22 sm:h-22 mx-auto shadow-md rounded-full border-2 border-white ring-4 ring-teal-100"
            />
            <span className="absolute bottom-0 right-1 w-4 h-4 bg-emerald-500 border-2 border-white rounded-full"></span>
          </div>

          <div>
            <h2 className="text-2xl sm:text-3xl font-bold text-slate-800">
              Chào bạn! Mình là CareMind
            </h2>
            <p className="text-sm sm:text-base text-slate-600 max-w-xl mx-auto mt-2 leading-relaxed">
              Người bạn đồng hành chia sẻ và hỗ trợ sức khỏe tinh thần dành riêng cho sinh viên Trường Đại học Công nghệ Thông tin & Truyền thông Việt - Hàn (VKU).
            </p>
          </div>

          {/* Calming visual banner */}
          <div className="relative rounded-2xl overflow-hidden border border-slate-200 shadow-xs h-40 max-w-xl mx-auto">
            <img
              src={mindfulnessImg}
              alt="Không gian an yên"
              className="w-full h-full object-cover"
            />
            <div className="absolute inset-0 bg-gradient-to-t from-slate-900/80 via-slate-900/30 to-transparent p-4 sm:p-5 flex flex-col justify-end text-white text-left">
              <span className="text-sm text-teal-300 font-semibold flex items-center gap-1.5">
                <ShieldCheck className="w-4 h-4" /> Không Gian Riêng Tư & Hoàn Toàn Bảo Mật
              </span>
              <p className="text-xs sm:text-sm text-slate-200 mt-1">
                Mọi chia sẻ của bạn đều được lắng nghe thấu cảm, không phán xét và giữ kín tuyệt đối.
              </p>
            </div>
          </div>

          {/* Starter Prompts Grid */}
          <div className="text-left max-w-xl mx-auto space-y-2.5">
            <span className="text-sm font-semibold text-slate-500 block px-1">
              Bạn có thể bắt đầu bằng các chủ đề:
            </span>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
              {[
                {
                  icon: MessageSquare,
                  title: 'Áp lực học tập & đồ án',
                  desc: 'Dạo này đồ án dí ngập đầu, mình mất ngủ quá...',
                },
                {
                  icon: BookOpen,
                  title: 'Quy chế tín chỉ VKU',
                  desc: 'Quy chế xử lý điểm F và thủ tục hoãn thi thế nào?',
                },
                {
                  icon: Heart,
                  title: 'Mẹo xoa dịu tâm trí',
                  desc: 'Làm sao để bớt lo âu và thở chậm lại trước kỳ thi?',
                },
                {
                  icon: ShieldCheck,
                  title: 'Phòng Tư vấn A104',
                  desc: 'Phòng tư vấn tâm lý trường mình ở đâu và giờ nào?',
                },
              ].map((item, idx) => (
                <button
                  key={idx}
                  type="button"
                  onClick={() => onQuickPrompt(item.desc)}
                  className="p-3.5 bg-white hover:bg-teal-50/60 border border-slate-200 hover:border-teal-300 rounded-xl text-left transition-all group shadow-2xs cursor-pointer"
                >
                  <div className="flex items-center gap-2 mb-1.5">
                    <item.icon className="w-4 h-4 text-teal-600 group-hover:scale-110 transition-transform" />
                    <span className="text-sm font-semibold text-slate-800 group-hover:text-teal-900">
                      {item.title}
                    </span>
                  </div>
                  <p className="text-xs sm:text-sm text-slate-500 line-clamp-2 leading-relaxed">
                    "{item.desc}"
                  </p>
                </button>
              ))}
            </div>
          </div>
        </div>
      ) : (
        /* Active Message Thread - Full Width */
        <div className="w-full space-y-3">
          {messages.map((msg) => (
            <MessageBubble
              key={msg.id}
              message={msg}
              onOpenAppointmentModal={onOpenAppointmentModal}
            />
          ))}

          {isLoading && <TypingIndicator />}
          <div ref={messagesEndRef} />
        </div>
      )}
    </div>
  );
};
