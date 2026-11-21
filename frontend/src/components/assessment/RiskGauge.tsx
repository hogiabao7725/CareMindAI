import React from 'react';
import { Heart, Smile, Meh, Frown, Calendar, Sparkles } from 'lucide-react';
import type { AssessmentResult, RiskLevel } from '../../types/api';
import { formatFactorName } from '../../utils/formatters';
import counselingRoomImg from '../../assets/counseling_room.jpg';
import mindfulnessImg from '../../assets/mindfulness_wellness.jpg';

interface RiskGaugeProps {
  assessment?: AssessmentResult | null;
  onOpenAppointmentModal: () => void;
  slotCompletionPercentage?: number;
}

export const RiskGauge: React.FC<RiskGaugeProps> = ({
  assessment,
  onOpenAppointmentModal,
  slotCompletionPercentage = 0,
}) => {
  const getLevelConfig = (level?: RiskLevel) => {
    switch (level) {
      case 'Red':
        return {
          title: 'Căng thẳng cao',
          badgeText: 'Cần chú ý',
          bg: 'bg-rose-50',
          border: 'border-rose-200',
          text: 'text-rose-700',
          badgeBg: 'bg-rose-100 text-rose-800 border-rose-200',
          barColor: 'bg-rose-500',
          icon: Frown,
          advice: 'Bạn dường như đang phải gánh vác nhiều áp lực. Đừng giữ một mình, hãy dành thời gian trò chuyện cùng các thầy cô tại Phòng Tư vấn A104 nhé.',
        };
      case 'Amber':
        return {
          title: 'Có chút áp lực',
          badgeText: 'Áp lực vừa',
          bg: 'bg-amber-50',
          border: 'border-amber-200',
          text: 'text-amber-700',
          badgeBg: 'bg-amber-100 text-amber-800 border-amber-200',
          barColor: 'bg-amber-500',
          icon: Meh,
          advice: 'Khối lượng học tập hoặc sinh hoạt có thể đang khiến bạn mệt mỏi. Hãy cho phép bản thân nghỉ ngơi và điều hòa lại giấc ngủ nhé.',
        };
      case 'Green':
      default:
        return {
          title: 'Tâm trạng cân bằng',
          badgeText: 'Ổn định',
          bg: 'bg-emerald-50',
          border: 'border-emerald-200',
          text: 'text-emerald-700',
          badgeBg: 'bg-emerald-100 text-emerald-800 border-emerald-200',
          barColor: 'bg-emerald-500',
          icon: Smile,
          advice: 'Tuyệt vời! Bạn đang duy trì tâm lý và nhịp sinh hoạt khá tích cực. Hãy tiếp tục giữ thói quen lành mạnh này nhé!',
        };
    }
  };

  const config = getLevelConfig(assessment?.risk_level);
  const StatusIcon = config.icon;
  const scorePercent = assessment ? Math.round(assessment.risk_score * 100) : 0;

  return (
    <div className="bg-white border border-slate-200 rounded-2xl p-4 shadow-xs space-y-4">
      {/* Header */}
      <div className="flex items-center justify-between pb-3 border-b border-slate-100 gap-2">
        <div className="flex items-center gap-2 min-w-0">
          <div className="p-1.5 bg-teal-50 text-teal-700 rounded-lg shrink-0">
            <Heart className="w-4 h-4" />
          </div>
          <div>
            <h3 className="font-bold text-sm sm:text-base text-slate-800 leading-tight whitespace-nowrap">
              Trạng Thái Tâm Lý
            </h3>
            <p className="text-[11px] text-slate-400 mt-0.5 whitespace-nowrap">
              Đồng hành & lắng nghe cảm xúc
            </p>
          </div>
        </div>

        {assessment ? (
          <span className={`text-xs px-2.5 py-1 rounded-full font-semibold border shrink-0 whitespace-nowrap ${config.badgeBg}`}>
            {config.badgeText}
          </span>
        ) : (
          <span className="text-xs px-2.5 py-1 rounded-full font-medium bg-slate-100 text-slate-600 shrink-0 whitespace-nowrap">
            Thấu hiểu: {slotCompletionPercentage}%
          </span>
        )}
      </div>

      {assessment ? (
        <div className="space-y-4">
          {/* Stress / Balance Bar */}
          <div>
            <div className="flex items-center justify-between text-xs sm:text-sm mb-1.5 gap-2">
              <span className="font-medium text-slate-600 whitespace-nowrap">Mức độ áp lực:</span>
              <span className={`font-bold text-xs sm:text-sm whitespace-nowrap ${config.text}`}>
                {assessment.risk_percentage} • {config.title}
              </span>
            </div>
            <div className="h-2.5 bg-slate-100 rounded-full overflow-hidden flex">
              <div
                className={`h-full transition-all duration-700 rounded-full ${config.barColor}`}
                style={{ width: `${Math.max(scorePercent, 5)}%` }}
              />
            </div>
            <div className="flex justify-between text-[11px] text-slate-400 mt-1">
              <span>Thư thái (0%)</span>
              <span>Cân bằng</span>
              <span>Căng thẳng cao (100%)</span>
            </div>
          </div>

          {/* Top Contributing Factors */}
          {assessment.top_factors && assessment.top_factors.length > 0 && (
            <div className="p-3 bg-slate-50 border border-slate-100 rounded-xl space-y-2">
              <span className="font-semibold text-slate-700 block text-xs sm:text-sm">
                Những vấn đề đang khiến bạn bận tâm:
              </span>
              <div className="flex flex-col gap-1.5">
                {assessment.top_factors.map((factor, idx) => (
                  <div
                    key={idx}
                    className="flex items-start gap-2 bg-white border border-slate-200 text-slate-800 p-2.5 rounded-xl text-xs sm:text-sm font-medium shadow-2xs leading-snug"
                  >
                    <span className="w-2 h-2 bg-amber-500 rounded-full shrink-0 mt-1"></span>
                    <span>{formatFactorName(factor)}</span>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Advice Alert Box */}
          <div className={`p-3 rounded-xl border text-xs sm:text-sm leading-relaxed flex items-start gap-2.5 ${config.bg} ${config.border}`}>
            <StatusIcon className={`w-4 h-4 shrink-0 mt-0.5 ${config.text}`} />
            <div>
              <p className={`font-medium ${config.text}`}>
                {config.advice}
              </p>
            </div>
          </div>

          {/* CTA Booking Button */}
          {assessment.risk_level !== 'Green' && (
            <button
              type="button"
              onClick={onOpenAppointmentModal}
              className="w-full flex items-center justify-center gap-2 px-4 py-2.5 bg-teal-600 hover:bg-teal-700 text-white rounded-xl text-xs sm:text-sm font-semibold shadow-xs transition-colors cursor-pointer"
            >
              <Calendar className="w-4 h-4" />
              <span>Gặp Thầy/Cô tư vấn tại Phòng A104</span>
            </button>
          )}
        </div>
      ) : (
        /* Empty / Collecting State */
        <div className="space-y-4 text-center py-2">
          <div className="relative rounded-2xl overflow-hidden h-32 border border-slate-100 shadow-2xs">
            <img
              src={mindfulnessImg}
              alt="Cân bằng tâm trí"
              className="w-full h-full object-cover"
            />
            <div className="absolute inset-0 bg-gradient-to-t from-slate-900/60 to-transparent flex items-end p-3">
              <span className="text-white text-xs sm:text-sm font-medium flex items-center gap-1.5">
                <Sparkles className="w-4 h-4 text-teal-300" />
                Cứ thoải mái chia sẻ, CareMind luôn ở đây
              </span>
            </div>
          </div>

          <div className="text-left space-y-1.5">
            <div className="flex justify-between text-xs sm:text-sm text-slate-600">
              <span>Độ hoàn thiện thông tin chia sẻ:</span>
              <span className="font-bold text-teal-700">{slotCompletionPercentage}%</span>
            </div>
            <div className="h-2 bg-slate-100 rounded-full overflow-hidden">
              <div
                className="h-full bg-teal-600 rounded-full transition-all duration-500"
                style={{ width: `${slotCompletionPercentage}%` }}
              />
            </div>
          </div>

          <p className="text-xs sm:text-sm text-slate-500 leading-relaxed text-left">
            Khi bạn chia sẻ về việc học, giấc ngủ và sinh hoạt thường ngày, CareMind sẽ dần hiểu rõ hơn những khó khăn bạn đang gặp phải để gợi ý cách giải tỏa phù hợp nhất.
          </p>
        </div>
      )}

      {/* Room A104 Visual Card */}
      <div className="pt-3 border-t border-slate-100 flex items-center gap-2.5">
        <img
          src={counselingRoomImg}
          alt="Phòng tư vấn A104"
          className="w-12 h-12 rounded-xl object-cover shrink-0 border border-slate-200"
        />
        <div className="min-w-0 text-xs sm:text-sm">
          <h4 className="font-semibold text-slate-800 leading-snug">
            Phòng Tư vấn Tâm lý A104
          </h4>
          <p className="text-xs text-slate-500 mt-0.5 leading-snug">
            Tầng 1 Khu A • Thứ 2 - Thứ 6 (08:00 - 16:30)
          </p>
        </div>
      </div>
    </div>
  );
};
