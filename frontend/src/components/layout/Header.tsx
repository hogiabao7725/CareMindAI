import React from 'react';
import { Menu, Calendar } from 'lucide-react';
import type { ActiveTab } from './Sidebar';

interface HeaderProps {
  activeTab: ActiveTab;
  onOpenMobileSidebar: () => void;
  onOpenAppointmentModal: () => void;
  isSystemHealthy?: boolean;
}

export const Header: React.FC<HeaderProps> = ({
  activeTab,
  onOpenMobileSidebar,
  onOpenAppointmentModal,
}) => {
  const getTabTitle = () => {
    switch (activeTab) {
      case 'survey':
        return 'Đánh Giá Nhanh Sức Khỏe Tinh Thần';
      case 'appointments':
        return 'Tra Cứu Lịch Hẹn Tư Vấn Phòng A104';
      case 'chat':
      default:
        return 'Không Gian Lắng Nghe & Chia Sẻ';
    }
  };

  return (
    <header className="h-14 sm:h-16 bg-white border-b border-slate-200 px-4 sm:px-6 flex items-center justify-between shrink-0">
      <div className="flex items-center gap-3">
        <button
          onClick={onOpenMobileSidebar}
          className="lg:hidden text-slate-500 hover:text-slate-800 p-1.5 rounded-lg hover:bg-slate-100 transition-colors"
          aria-label="Mở Menu"
        >
          <Menu className="w-5 h-5" />
        </button>

        <h2 className="text-base sm:text-lg font-bold text-slate-800 leading-tight">
          {getTabTitle()}
        </h2>
      </div>

      <div className="flex items-center gap-2">
        <button
          type="button"
          onClick={onOpenAppointmentModal}
          className="inline-flex items-center gap-1.5 px-3 py-1.5 sm:px-4 sm:py-2 bg-teal-50 hover:bg-teal-100 text-teal-800 border border-teal-200/80 rounded-xl text-xs sm:text-sm font-semibold shadow-2xs transition-colors"
        >
          <Calendar className="w-4 h-4 text-teal-600" />
          <span className="hidden sm:inline">Đặt Hẹn</span>
          <span>Phòng A104</span>
        </button>
      </div>
    </header>
  );
};
