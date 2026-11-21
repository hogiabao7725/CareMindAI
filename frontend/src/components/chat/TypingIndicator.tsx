import React from 'react';
import botAvatar from '../../assets/bot_avatar.svg';

export const TypingIndicator: React.FC = () => {
  return (
    <div className="flex items-start gap-3 my-2 animate-fade-in">
      <img
        src={botAvatar}
        alt="CareMindAI"
        className="w-8 h-8 rounded-full shadow-xs shrink-0 mt-0.5"
      />
      <div className="bg-white border border-slate-200/90 rounded-2xl rounded-tl-sm px-4 py-3 shadow-xs">
        <div className="flex items-center gap-1.5">
          <span className="text-xs text-slate-500 font-medium mr-1.5">CareMindAI đang lắng nghe và suy ngẫm</span>
          <span className="w-1.5 h-1.5 bg-teal-600 rounded-full animate-bounce [animation-delay:-0.3s]"></span>
          <span className="w-1.5 h-1.5 bg-teal-600 rounded-full animate-bounce [animation-delay:-0.15s]"></span>
          <span className="w-1.5 h-1.5 bg-teal-600 rounded-full animate-bounce"></span>
        </div>
      </div>
    </div>
  );
};
