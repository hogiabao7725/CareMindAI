import React from 'react';
import { AlertTriangle, PhoneCall, ShieldAlert, HeartHandshake, X } from 'lucide-react';

interface EmergencyBannerProps {
  onDismiss?: () => void;
}

export const EmergencyBanner: React.FC<EmergencyBannerProps> = ({ onDismiss }) => {
  return (
    <div className="bg-rose-50 border-b border-rose-200 px-4 py-3 sm:px-6 transition-all duration-300">
      <div className="max-w-7xl mx-auto flex flex-col md:flex-row md:items-center justify-between gap-3">
        <div className="flex items-start gap-3">
          <div className="p-2 bg-rose-100 text-rose-700 rounded-lg shrink-0 mt-0.5">
            <ShieldAlert className="w-5 h-5 animate-pulse" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <span className="font-semibold text-rose-900 text-sm sm:text-base flex items-center gap-1.5">
                <AlertTriangle className="w-4 h-4 text-rose-600" />
                Hỗ trợ Khẩn cấp & An toàn Sinh viên VKU
              </span>
              <span className="bg-rose-200 text-rose-800 text-xs px-2 py-0.5 rounded-full font-medium">
                24/7 Miễn phí
              </span>
            </div>
            <p className="text-xs sm:text-sm text-rose-800 mt-0.5">
              Bạn không hề cô độc. Nếu bạn đang cảm thấy bế tắc, đau khổ hoặc có ý nghĩ làm tổn thương bản thân, hãy kết nối ngay với các kênh trợ giúp an toàn:
            </p>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2 sm:gap-3 pl-10 md:pl-0">
          <a
            href="tel:0963061414"
            className="inline-flex items-center gap-1.5 px-3 py-1.5 bg-rose-600 hover:bg-rose-700 text-white rounded-lg text-xs sm:text-sm font-medium shadow-sm transition-colors"
          >
            <PhoneCall className="w-3.5 h-3.5" />
            <span>Đường dây nóng: <strong>096 306 1414</strong></span>
          </a>

          <a
            href="tel:115"
            className="inline-flex items-center gap-1.5 px-3 py-1.5 bg-white hover:bg-rose-50 text-rose-700 border border-rose-300 rounded-lg text-xs sm:text-sm font-medium transition-colors"
          >
            <PhoneCall className="w-3.5 h-3.5 text-rose-600" />
            <span>Cấp cứu: <strong>115</strong></span>
          </a>

          <div className="inline-flex items-center gap-1 text-xs text-rose-800 bg-rose-100 px-2.5 py-1.5 rounded-lg font-medium">
            <HeartHandshake className="w-3.5 h-3.5 text-rose-600" />
            <span>Phòng A104 VKU</span>
          </div>

          {onDismiss && (
            <button
              onClick={onDismiss}
              className="text-rose-400 hover:text-rose-600 p-1 rounded-md transition-colors ml-auto md:ml-0"
              title="Đóng thông báo"
            >
              <X className="w-4 h-4" />
            </button>
          )}
        </div>
      </div>
    </div>
  );
};
