import React from 'react';
import {
  MessageSquareHeart,
  ClipboardList,
  CalendarCheck,
  Plus,
  PhoneCall,
  MapPin,
  HeartHandshake,
  Trash2,
  X,
} from 'lucide-react';
import vkuLogo from '../../assets/vku_logo.svg';
import campusImg from '../../assets/campus_vku.jpg';
import type { ChatSessionMeta } from '../../types/api';

export type ActiveTab = 'chat' | 'survey' | 'appointments';

interface SidebarProps {
  activeTab: ActiveTab;
  onTabChange: (tab: ActiveTab) => void;
  onNewChat: () => void;
  sessions: ChatSessionMeta[];
  activeSessionId: string | null;
  onSelectSession: (sessionId: string) => void;
  onDeleteSession: (sessionId: string) => void;
  isOpen: boolean;
  onCloseMobile: () => void;
}

export const Sidebar: React.FC<SidebarProps> = ({
  activeTab,
  onTabChange,
  onNewChat,
  sessions,
  activeSessionId,
  onSelectSession,
  onDeleteSession,
  isOpen,
  onCloseMobile,
}) => {
  const getStatusDotClass = (session: ChatSessionMeta) => {
    if (session.isEmergency || session.riskLevel === 'Red') return 'bg-rose-500';
    if (session.riskLevel === 'Amber') return 'bg-amber-400';
    if (session.riskLevel === 'Green') return 'bg-emerald-500';
    return 'bg-slate-300';
  };
  return (
    <>
      {/* Mobile Backdrop */}
      {isOpen && (
        <div
          onClick={onCloseMobile}
          className="fixed inset-0 bg-slate-900/40 z-40 lg:hidden backdrop-blur-2xs transition-opacity"
        />
      )}

      {/* Sidebar Container */}
      <aside
        className={`fixed lg:static top-0 bottom-0 left-0 z-40 w-72 sm:w-80 bg-white border-r border-slate-200 flex flex-col justify-between transition-transform duration-300 ease-in-out ${
          isOpen ? 'translate-x-0' : '-translate-x-full lg:translate-x-0'
        }`}
      >
        {/* Top: Brand Header & Navigation */}
        <div className="p-4 sm:p-5 space-y-4 overflow-y-auto">
          {/* Logo & Close on mobile */}
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-3">
              <img src={vkuLogo} alt="CareMind VKU" className="w-10 h-10" />
              <div>
                <h1 className="font-bold text-slate-800 text-lg leading-tight flex items-center gap-1">
                  <span>CareMind</span>
                  <span className="text-teal-600">VKU</span>
                </h1>
                <p className="text-xs text-slate-500 font-medium">Bạn đồng hành tinh thần sinh viên</p>
              </div>
            </div>

            <button
              onClick={onCloseMobile}
              className="lg:hidden text-slate-400 hover:text-slate-600 p-1.5 rounded-lg"
              aria-label="Đóng menu"
            >
              <X className="w-5 h-5" />
            </button>
          </div>

          {/* New Chat Button */}
          <button
            type="button"
            onClick={() => {
              onNewChat();
              onCloseMobile();
            }}
            className="w-full flex items-center justify-center gap-2 py-3 px-4 bg-teal-600 hover:bg-teal-700 text-white rounded-xl text-sm font-semibold shadow-xs transition-colors cursor-pointer"
          >
            <Plus className="w-4 h-4" />
            <span>Bắt Đầu Cuộc Trò Chuyện Mới</span>
          </button>

          {/* Navigation Links */}
          <nav className="space-y-1.5">
            <button
              type="button"
              onClick={() => {
                onTabChange('chat');
                onCloseMobile();
              }}
              className={`w-full flex items-center gap-3 px-4 py-3 rounded-xl text-sm sm:text-[15px] font-medium transition-colors cursor-pointer ${
                activeTab === 'chat'
                  ? 'bg-teal-50 text-teal-800 font-semibold'
                  : 'text-slate-600 hover:bg-slate-50 hover:text-slate-900'
              }`}
            >
              <MessageSquareHeart className={`w-5 h-5 ${activeTab === 'chat' ? 'text-teal-600' : 'text-slate-400'}`} />
              <span>Trò chuyện & Tâm sự</span>
            </button>

            <button
              type="button"
              onClick={() => {
                onTabChange('survey');
                onCloseMobile();
              }}
              className={`w-full flex items-center gap-3 px-4 py-3 rounded-xl text-sm sm:text-[15px] font-medium transition-colors cursor-pointer ${
                activeTab === 'survey'
                  ? 'bg-teal-50 text-teal-800 font-semibold'
                  : 'text-slate-600 hover:bg-slate-50 hover:text-slate-900'
              }`}
            >
              <ClipboardList className={`w-5 h-5 ${activeTab === 'survey' ? 'text-teal-600' : 'text-slate-400'}`} />
              <span>Trắc nghiệm tâm lý nhanh</span>
            </button>

            <button
              type="button"
              onClick={() => {
                onTabChange('appointments');
                onCloseMobile();
              }}
              className={`w-full flex items-center gap-3 px-4 py-3 rounded-xl text-sm sm:text-[15px] font-medium transition-colors cursor-pointer ${
                activeTab === 'appointments'
                  ? 'bg-teal-50 text-teal-800 font-semibold'
                  : 'text-slate-600 hover:bg-slate-50 hover:text-slate-900'
              }`}
            >
              <CalendarCheck className={`w-5 h-5 ${activeTab === 'appointments' ? 'text-teal-600' : 'text-slate-400'}`} />
              <span>Lịch hẹn tư vấn Phòng A104</span>
            </button>
          </nav>

          {/* Chat Session History */}
          {sessions.length > 0 && (
            <div className="pt-2 border-t border-slate-100">
              <p className="px-2 pb-1.5 text-[11px] font-semibold uppercase tracking-wider text-slate-400">
                Lịch sử trò chuyện
              </p>
              <div className="max-h-44 overflow-y-auto space-y-1 pr-0.5">
                {sessions.map((session) => {
                  const isActive = activeTab === 'chat' && session.id === activeSessionId;
                  return (
                    <div
                      key={session.id}
                      onClick={() => {
                        onSelectSession(session.id);
                        onCloseMobile();
                      }}
                      role="button"
                      tabIndex={0}
                      onKeyDown={(e) => {
                        if (e.key === 'Enter' || e.key === ' ') {
                          e.preventDefault();
                          onSelectSession(session.id);
                          onCloseMobile();
                        }
                      }}
                      className={`group flex items-center justify-between gap-2 px-3 py-2 rounded-xl border text-left transition-colors cursor-pointer ${
                        isActive
                          ? 'bg-teal-50/80 text-teal-900 border-teal-200/70'
                          : 'text-slate-600 hover:bg-slate-50 hover:text-slate-900 border-transparent'
                      }`}
                    >
                      <div className="flex items-center gap-2.5 min-w-0">
                        <span className={`w-2 h-2 rounded-full shrink-0 ${getStatusDotClass(session)}`} />
                        <span className="text-[13px] font-medium truncate">
                          {session.title}
                        </span>
                      </div>

                      <button
                        type="button"
                        onClick={(e) => {
                          e.stopPropagation();
                          onDeleteSession(session.id);
                        }}
                        aria-label="Xóa cuộc trò chuyện"
                        className="opacity-0 group-hover:opacity-100 focus:opacity-100 p-1 rounded-md text-slate-400 hover:text-rose-600 hover:bg-rose-50 transition-all shrink-0 cursor-pointer"
                      >
                        <Trash2 className="w-3.5 h-3.5" />
                      </button>
                    </div>
                  );
                })}
              </div>
            </div>
          )}

          {/* Campus Card visual */}
          <div className="relative rounded-2xl overflow-hidden border border-slate-200 shadow-2xs group">
            <img
              src={campusImg}
              alt="Khuôn viên VKU"
              className="w-full h-28 object-cover group-hover:scale-105 transition-transform duration-500"
            />
            <div className="absolute inset-0 bg-gradient-to-t from-slate-900/80 via-slate-900/30 to-transparent p-3 flex flex-col justify-end text-white text-xs">
              <span className="flex items-center gap-1 font-semibold text-xs text-teal-300">
                <MapPin className="w-3.5 h-3.5" />
                Phòng Tư vấn A104
              </span>
              <span className="text-[11px] text-slate-300">Trường ĐH CNTT & TT Việt - Hàn</span>
            </div>
          </div>
        </div>

        {/* Bottom Hotline Bar */}
        <div className="p-4 sm:p-5 border-t border-slate-200 bg-slate-50 space-y-2.5">
          <div className="flex items-center gap-2 text-xs sm:text-sm font-semibold text-slate-700">
            <HeartHandshake className="w-4 h-4 text-teal-600" />
            <span>Hỗ trợ Khẩn cấp 24/7</span>
          </div>

          <div className="space-y-2 text-xs">
            <a
              href="tel:0963061414"
              className="flex items-center justify-between p-2.5 bg-white rounded-xl border border-slate-200 text-slate-700 hover:border-teal-300 transition-colors"
            >
              <span className="text-slate-500">Đường dây nóng hỗ trợ:</span>
              <strong className="text-rose-600 flex items-center gap-1 font-mono text-sm">
                <PhoneCall className="w-3.5 h-3.5" />
                096 306 1414
              </strong>
            </a>

            <a
              href="tel:115"
              className="flex items-center justify-between p-2.5 bg-white rounded-xl border border-slate-200 text-slate-700 hover:border-teal-300 transition-colors"
            >
              <span className="text-slate-500">Cấp cứu Y tế:</span>
              <strong className="text-rose-600 flex items-center gap-1 font-mono text-sm">
                <PhoneCall className="w-3.5 h-3.5" />
                115
              </strong>
            </a>
          </div>

          <div className="pt-1 text-center space-y-0.5">
            <p className="text-xs text-slate-400">
              Phòng Tư vấn Tâm lý A104 • ĐH VKU
            </p>
            <p className="text-xs text-teal-600 font-medium">
              Luôn đồng hành & lắng nghe bạn
            </p>
          </div>
        </div>
      </aside>
    </>
  );
};
