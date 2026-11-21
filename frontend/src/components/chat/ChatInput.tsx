import React, { useState, useRef, useEffect } from 'react';
import { Send, CornerDownLeft } from 'lucide-react';

interface ChatInputProps {
  onSendMessage: (message: string) => void;
  isLoading: boolean;
}

const QUICK_PROMPTS = [
  'Dạo này đồ án dí ngập đầu, mình mất ngủ quá...',
  'Phòng tư vấn tâm lý A104 trường VKU ở đâu vậy?',
  'Làm sao để bớt lo âu trước kỳ thi tín chỉ?',
  'Quy định hoãn thi và xử lý điểm F thế nào ạ?',
];

export const ChatInput: React.FC<ChatInputProps> = ({ onSendMessage, isLoading }) => {
  const [text, setText] = useState('');
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  // Auto-resize textarea height
  useEffect(() => {
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto';
      textareaRef.current.style.height = `${Math.min(textareaRef.current.scrollHeight, 160)}px`;
    }
  }, [text]);

  const handleSubmit = (e?: React.FormEvent) => {
    if (e) e.preventDefault();
    const cleanText = text.trim();
    if (!cleanText || isLoading) return;

    onSendMessage(cleanText);
    setText('');
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto';
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSubmit();
    }
  };

  const handleQuickPromptClick = (prompt: string) => {
    if (isLoading) return;
    onSendMessage(prompt);
  };

  return (
    <div className="border-t border-slate-200 bg-white/95 backdrop-blur-sm px-3 sm:px-5 py-2.5">
      <div className="w-full space-y-2">
        {/* Quick Prompts Suggestions */}
        <div className="flex items-center gap-2 overflow-x-auto pb-0.5 scrollbar-none">
          <span className="text-sm font-semibold text-slate-600 shrink-0">
            Gợi ý:
          </span>
          {QUICK_PROMPTS.map((prompt, idx) => (
            <button
              key={idx}
              type="button"
              disabled={isLoading}
              onClick={() => handleQuickPromptClick(prompt)}
              className="text-sm text-slate-700 hover:text-teal-700 bg-slate-100 hover:bg-teal-50 border border-slate-200 hover:border-teal-300 rounded-full px-3.5 py-1.5 whitespace-nowrap transition-colors shrink-0 disabled:opacity-50 font-medium cursor-pointer"
            >
              {prompt}
            </button>
          ))}
        </div>

        {/* Input Box */}
        <form
          onSubmit={handleSubmit}
          className="relative flex items-end gap-2 bg-slate-50 border border-slate-200 rounded-xl p-1.5 sm:p-2 focus-within:border-teal-500 focus-within:ring-2 focus-within:ring-teal-100 transition-all"
        >
          <textarea
            ref={textareaRef}
            rows={1}
            value={text}
            onChange={(e) => setText(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="Chia sẻ áp lực học tập, hỏi quy chế VKU hoặc tâm sự cùng CareMind..."
            disabled={isLoading}
            className="w-full resize-none bg-transparent px-3 py-2 text-base text-slate-800 placeholder:text-slate-400 focus:outline-none disabled:opacity-60 max-h-40 leading-relaxed"
          />

          <button
            type="submit"
            disabled={!text.trim() || isLoading}
            className="p-2.5 sm:p-3 bg-teal-600 hover:bg-teal-700 text-white rounded-xl shadow-xs transition-colors shrink-0 disabled:opacity-40 disabled:hover:bg-teal-600 cursor-pointer"
            aria-label="Gửi tin nhắn"
          >
            <Send className="w-5 h-5" />
          </button>
        </form>

        <div className="flex items-center justify-between text-xs text-slate-400 px-1">
          <span className="hidden sm:inline-flex items-center gap-1">
            <CornerDownLeft className="w-3.5 h-3.5 text-slate-400 inline" /> Nhấn <strong>Enter</strong> để gửi, <strong>Shift + Enter</strong> để xuống dòng
          </span>
          <span className="ml-auto text-slate-400 font-medium">
            CareMind bảo mật tuyệt đối danh tính sinh viên VKU
          </span>
        </div>
      </div>
    </div>
  );
};
