import React, { useState } from 'react';
import {
  ClipboardCheck,
  Heart,
  Smile,
  Meh,
  Frown,
  Calendar,
  Sparkles,
  ShieldCheck,
  MapPin,
  Clock,
  PhoneCall,
  CheckCircle,
} from 'lucide-react';
import { runDirectPrediction } from '../../services/api';
import type { DirectPredictResponse, RiskLevel } from '../../types/api';
import { formatFactorName } from '../../utils/formatters';
import studentLifeImg from '../../assets/student_life.jpg';
import counselingRoomImg from '../../assets/counseling_room.jpg';

interface DirectSurveyProps {
  onOpenAppointmentModal: () => void;
}

export const DirectSurvey: React.FC<DirectSurveyProps> = ({ onOpenAppointmentModal }) => {
  const [academicPressure, setAcademicPressure] = useState(3);
  const [studySatisfaction, setStudySatisfaction] = useState(3);
  const [sleepDuration, setSleepDuration] = useState('7-8 hours');
  const [workStudyHours, setWorkStudyHours] = useState(8);
  const [financialStress, setFinancialStress] = useState(2);
  const [dietaryHabits, setDietaryHabits] = useState('Moderate');
  const [suicidalThoughts, setSuicidalThoughts] = useState(0);

  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<DirectPredictResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError(null);

    try {
      const res = await runDirectPrediction({
        academic_pressure: academicPressure,
        study_satisfaction: studySatisfaction,
        sleep_duration: sleepDuration,
        work_study_hours: workStudyHours,
        financial_stress: financialStress,
        dietary_habits: dietaryHabits,
        suicidal_thoughts: suicidalThoughts,
      });
      setResult(res);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Đánh giá thất bại.');
    } finally {
      setLoading(false);
    }
  };

  const getLevelBadge = (level: RiskLevel) => {
    switch (level) {
      case 'Red':
        return {
          bg: 'bg-rose-50 border-rose-200 text-rose-800',
          bar: 'bg-rose-500',
          icon: Frown,
          title: 'Cần chú ý & Chăm sóc',
        };
      case 'Amber':
        return {
          bg: 'bg-amber-50 border-amber-200 text-amber-800',
          bar: 'bg-amber-500',
          icon: Meh,
          title: 'Áp lực vừa phải',
        };
      case 'Green':
      default:
        return {
          bg: 'bg-emerald-50 border-emerald-200 text-emerald-800',
          bar: 'bg-emerald-500',
          icon: Smile,
          title: 'Tâm trạng cân bằng',
        };
    }
  };

  return (
    <div className="w-full h-full overflow-y-auto px-4 sm:px-6 lg:px-8 py-5 sm:py-6 space-y-6">
      {/* Hero Banner - Full Width */}
      <div className="relative rounded-2xl overflow-hidden shadow-xs border border-slate-200 h-40 sm:h-48">
        <img
          src={studentLifeImg}
          alt="Đời sống sinh viên VKU"
          className="w-full h-full object-cover"
        />
        <div className="absolute inset-0 bg-gradient-to-t from-slate-900/90 via-slate-900/40 to-transparent p-5 sm:p-6 flex flex-col justify-end text-white">
          <div className="inline-flex items-center gap-2 px-3 py-1 bg-teal-950/70 border border-teal-400/30 rounded-full text-xs sm:text-sm font-semibold text-teal-200 mb-2 w-fit backdrop-blur-xs">
            <ClipboardCheck className="w-4 h-4 text-teal-400" />
            <span>Trắc Nghiệm Lắng Nghe Bản Thân • Đại học VKU</span>
          </div>
          <h2 className="text-xl sm:text-2xl font-bold">Khảo Sát Nhanh Cảm Xúc & Nhịp Sống Sinh Viên</h2>
          <p className="text-xs sm:text-sm text-slate-200 mt-1 max-w-2xl leading-relaxed">
            Dành 2 phút để tự nhìn nhận lại việc học, giấc ngủ và những cảm xúc gần đây của bạn trong không gian hoàn toàn riêng tư.
          </p>
        </div>
      </div>

      {/* Main 2-Column Responsive Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        {/* Left / Main Survey Column (8 cols) */}
        <div className="lg:col-span-8 space-y-6">
          {/* Result Display if calculated */}
          {result && (
            <div className="bg-white border border-slate-200 rounded-2xl p-5 sm:p-6 shadow-xs space-y-4 animate-fade-in">
              <div className="flex items-center justify-between pb-3 border-b border-slate-100">
                <div className="flex items-center gap-2.5">
                  <div className="p-2 bg-teal-50 text-teal-700 rounded-xl">
                    <Heart className="w-5 h-5" />
                  </div>
                  <div>
                    <span className="text-xs text-slate-400 font-medium">KẾT QUẢ ĐÁNH GIÁ SỨC KHỎE TINH THẦN</span>
                    <h3 className="text-base sm:text-lg font-bold text-slate-800">
                      Mức độ áp lực hiện tại: <span className="text-teal-700">{result.risk_percentage}</span>
                    </h3>
                  </div>
                </div>

                <span className={`text-xs sm:text-sm px-3 py-1 rounded-full font-bold border ${getLevelBadge(result.risk_level).bg}`}>
                  {getLevelBadge(result.risk_level).title}
                </span>
              </div>

              {/* Progress bar */}
              <div>
                <div className="h-3 bg-slate-100 rounded-full overflow-hidden">
                  <div
                    className={`h-full rounded-full transition-all duration-700 ${getLevelBadge(result.risk_level).bar}`}
                    style={{ width: `${Math.round(result.risk_score * 100)}%` }}
                  />
                </div>
                <div className="flex justify-between text-xs text-slate-400 mt-1">
                  <span>Thư thái (0%)</span>
                  <span>Cân bằng</span>
                  <span>Căng thẳng cao (100%)</span>
                </div>
              </div>

              {/* Top factors */}
              {result.top_factors && result.top_factors.length > 0 && (
                <div className="p-3.5 bg-slate-50 border border-slate-100 rounded-xl space-y-2">
                  <span className="font-semibold text-slate-700 block text-xs sm:text-sm">
                    Những yếu tố đang ảnh hưởng đến tâm trạng của bạn:
                  </span>
                  <div className="flex flex-col sm:flex-row sm:flex-wrap gap-2">
                    {result.top_factors.map((f, idx) => (
                      <span
                        key={idx}
                        className="inline-flex items-center gap-2 bg-white border border-slate-200 px-3 py-1.5 rounded-xl text-xs sm:text-sm font-medium text-slate-800 shadow-2xs leading-snug"
                      >
                        <span className="w-2 h-2 bg-amber-500 rounded-full shrink-0"></span>
                        {formatFactorName(f)}
                      </span>
                    ))}
                  </div>
                </div>
              )}

              {/* Action recommendation */}
              <div className="p-4 bg-teal-50/80 border border-teal-200 rounded-xl text-xs sm:text-sm text-teal-900 flex items-start gap-3">
                <Sparkles className="w-5 h-5 text-teal-600 shrink-0 mt-0.5" />
                <div>
                  <strong className="block text-sm font-bold">Gợi ý dành cho bạn:</strong>
                  <p className="mt-1 text-teal-800 leading-relaxed">{result.recommended_action}</p>
                </div>
              </div>

              {result.risk_level !== 'Green' && (
                <button
                  type="button"
                  onClick={onOpenAppointmentModal}
                  className="w-full flex items-center justify-center gap-2 py-3 bg-teal-600 hover:bg-teal-700 text-white rounded-xl text-sm font-bold shadow-xs transition-colors cursor-pointer"
                >
                  <Calendar className="w-4 h-4" />
                  <span>Gặp Thầy/Cô Tư Vấn Kín Tại Phòng A104</span>
                </button>
              )}
            </div>
          )}

          {error && (
            <div className="p-3 bg-rose-50 border border-rose-200 text-rose-700 text-xs sm:text-sm rounded-xl">
              {error}
            </div>
          )}

          {/* Survey Form */}
          <form onSubmit={handleSubmit} className="bg-white border border-slate-200 rounded-2xl p-5 sm:p-6 shadow-xs space-y-6">
            <div className="pb-3 border-b border-slate-100 flex items-center justify-between">
              <h3 className="font-bold text-slate-800 text-base sm:text-lg flex items-center gap-2">
                <ClipboardCheck className="w-5 h-5 text-teal-600" />
                <span>Phiếu Lắng Nghe Bản Thân (7 Câu Hỏi)</span>
              </h3>
              <span className="text-xs text-slate-400 font-medium">Hoàn toàn riêng tư</span>
            </div>

            {/* 1. Academic pressure */}
            <div className="space-y-2.5">
              <div className="flex justify-between text-sm sm:text-base font-semibold text-slate-800">
                <span>1. Mức độ áp lực học tập & thi cử hiện tại:</span>
                <span className="font-bold text-teal-700">{academicPressure} / 5</span>
              </div>
              <input
                type="range"
                min={1}
                max={5}
                value={academicPressure}
                onChange={(e) => setAcademicPressure(Number(e.target.value))}
                className="w-full accent-teal-600 cursor-pointer"
              />
              <div className="flex justify-between text-xs text-slate-400">
                <span>1: Rất nhẹ tênh</span>
                <span>3: Bình thường</span>
                <span>5: Bế tắc / Ngập đầu</span>
              </div>
            </div>

            {/* 2. Study satisfaction */}
            <div className="space-y-2.5">
              <div className="flex justify-between text-sm sm:text-base font-semibold text-slate-800">
                <span>2. Mức độ yêu thích và hài lòng với ngành học:</span>
                <span className="font-bold text-teal-700">{studySatisfaction} / 5</span>
              </div>
              <input
                type="range"
                min={1}
                max={5}
                value={studySatisfaction}
                onChange={(e) => setStudySatisfaction(Number(e.target.value))}
                className="w-full accent-teal-600 cursor-pointer"
              />
              <div className="flex justify-between text-xs text-slate-400">
                <span>1: Chán ghét / Hối hận</span>
                <span>3: Bình thường</span>
                <span>5: Rất đam mê</span>
              </div>
            </div>

            {/* 3. Sleep duration */}
            <div className="space-y-2.5">
              <label className="block text-sm sm:text-base font-semibold text-slate-800">
                3. Thời gian ngủ trung bình mỗi đêm của bạn:
              </label>
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-2.5 text-xs sm:text-sm">
                {['<5 hours', '5-6 hours', '7-8 hours', '>8 hours'].map((choice) => (
                  <button
                    key={choice}
                    type="button"
                    onClick={() => setSleepDuration(choice)}
                    className={`py-2.5 px-3 rounded-xl border text-center font-medium transition-all cursor-pointer ${
                      sleepDuration === choice
                        ? 'bg-teal-600 text-white border-teal-600 shadow-xs'
                        : 'bg-slate-50 text-slate-700 border-slate-200 hover:bg-slate-100'
                    }`}
                  >
                    {choice === '<5 hours' ? 'Dưới 5 tiếng' : choice === '5-6 hours' ? '5 - 6 tiếng' : choice === '7-8 hours' ? '7 - 8 tiếng' : 'Trên 8 tiếng'}
                  </button>
                ))}
              </div>
            </div>

            {/* 4. Work/study hours */}
            <div className="space-y-2.5">
              <div className="flex justify-between text-sm sm:text-base font-semibold text-slate-800">
                <span>4. Tổng số giờ học và làm việc/ngày:</span>
                <span className="font-bold text-teal-700">{workStudyHours} giờ / ngày</span>
              </div>
              <input
                type="range"
                min={2}
                max={18}
                value={workStudyHours}
                onChange={(e) => setWorkStudyHours(Number(e.target.value))}
                className="w-full accent-teal-600 cursor-pointer"
              />
              <div className="flex justify-between text-xs text-slate-400">
                <span>2 giờ (Thoải mái)</span>
                <span>8 giờ (Tiêu chuẩn)</span>
                <span>18 giờ (Quá tải)</span>
              </div>
            </div>

            {/* 5. Financial stress */}
            <div className="space-y-2.5">
              <div className="flex justify-between text-sm sm:text-base font-semibold text-slate-800">
                <span>5. Áp lực về chi phí sinh hoạt & tiền học phí:</span>
                <span className="font-bold text-teal-700">{financialStress} / 5</span>
              </div>
              <input
                type="range"
                min={1}
                max={5}
                value={financialStress}
                onChange={(e) => setFinancialStress(Number(e.target.value))}
                className="w-full accent-teal-600 cursor-pointer"
              />
              <div className="flex justify-between text-xs text-slate-400">
                <span>1: Không lo lắng</span>
                <span>3: Thỉnh thoảng khó khăn</span>
                <span>5: Rất căng thẳng</span>
              </div>
            </div>

            {/* 6. Dietary habits */}
            <div className="space-y-2.5">
              <label className="block text-sm sm:text-base font-semibold text-slate-800">
                6. Thói quen ăn uống hàng ngày:
              </label>
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-2.5 text-xs sm:text-sm">
                {[
                  { val: 'Healthy', label: 'Lành mạnh (Ăn đúng bữa)' },
                  { val: 'Moderate', label: 'Bình thường (Cơm quán)' },
                  { val: 'Unhealthy', label: 'Thất thường (Bỏ bữa, mì tôm)' },
                ].map((diet) => (
                  <button
                    key={diet.val}
                    type="button"
                    onClick={() => setDietaryHabits(diet.val)}
                    className={`py-2.5 px-3 rounded-xl border text-center font-medium transition-all cursor-pointer ${
                      dietaryHabits === diet.val
                        ? 'bg-teal-600 text-white border-teal-600 shadow-xs'
                        : 'bg-slate-50 text-slate-700 border-slate-200 hover:bg-slate-100'
                    }`}
                  >
                    {diet.label}
                  </button>
                ))}
              </div>
            </div>

            {/* 7. Suicidal thoughts */}
            <div className="space-y-2.5 pt-2 border-t border-slate-100">
              <label className="block text-sm sm:text-base font-semibold text-slate-800">
                7. Bạn đã từng có ý nghĩ tiêu cực hoặc buông xuôi cuộc sống chưa?
              </label>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5 text-xs sm:text-sm">
                <button
                  type="button"
                  onClick={() => setSuicidalThoughts(0)}
                  className={`py-3 px-4 rounded-xl border text-center font-medium transition-all cursor-pointer ${
                    suicidalThoughts === 0
                      ? 'bg-emerald-600 text-white border-emerald-600 shadow-xs'
                      : 'bg-slate-50 text-slate-700 border-slate-200 hover:bg-slate-100'
                  }`}
                >
                  Chưa bao giờ
                </button>
                <button
                  type="button"
                  onClick={() => setSuicidalThoughts(1)}
                  className={`py-3 px-4 rounded-xl border text-center font-medium transition-all cursor-pointer ${
                    suicidalThoughts === 1
                      ? 'bg-rose-600 text-white border-rose-600 shadow-xs'
                      : 'bg-slate-50 text-slate-700 border-slate-200 hover:bg-slate-100'
                  }`}
                >
                  Đã từng có suy nghĩ đó
                </button>
              </div>
            </div>

            <button
              type="submit"
              disabled={loading}
              className="w-full py-3.5 bg-teal-600 hover:bg-teal-700 text-white rounded-xl text-sm sm:text-base font-bold shadow-xs transition-colors disabled:opacity-50 mt-4 cursor-pointer"
            >
              {loading ? 'Đang tổng hợp kết quả của bạn...' : 'Xem Kết Quả Đánh Giá Tinh Thần'}
            </button>
          </form>
        </div>

        {/* Right / Information & Support Column (4 cols) */}
        <div className="lg:col-span-4 space-y-5">
          {/* Card 1: Meaning & Purpose */}
          <div className="bg-white border border-slate-200 rounded-2xl p-5 shadow-xs space-y-3">
            <div className="flex items-center gap-2 text-teal-800">
              <Sparkles className="w-5 h-5 text-teal-600" />
              <h4 className="font-bold text-sm sm:text-base text-slate-800">Mục Đích Khảo Sát</h4>
            </div>
            <p className="text-xs sm:text-sm text-slate-600 leading-relaxed">
              Bài trắc nghiệm đánh giá nhanh dựa trên 7 yếu tố ảnh hưởng trực tiếp đến sức khỏe tinh thần sinh viên:
            </p>
            <ul className="space-y-2 text-xs sm:text-sm text-slate-600">
              <li className="flex items-start gap-2">
                <CheckCircle className="w-4 h-4 text-teal-600 shrink-0 mt-0.5" />
                <span><strong>Học vụ:</strong> Áp lực điểm số, thi cử & đồ án.</span>
              </li>
              <li className="flex items-start gap-2">
                <CheckCircle className="w-4 h-4 text-teal-600 shrink-0 mt-0.5" />
                <span><strong>Nhịp sống:</strong> Giờ ngủ & thói quen ăn uống.</span>
              </li>
              <li className="flex items-start gap-2">
                <CheckCircle className="w-4 h-4 text-teal-600 shrink-0 mt-0.5" />
                <span><strong>Tâm trạng:</strong> Lo lắng tài chính & cảm xúc cá nhân.</span>
              </li>
            </ul>
          </div>

          {/* Card 2: Privacy Guarantee */}
          <div className="bg-teal-50/70 border border-teal-200/80 rounded-2xl p-5 shadow-xs space-y-2.5">
            <div className="flex items-center gap-2 text-teal-900 font-bold text-sm sm:text-base">
              <ShieldCheck className="w-5 h-5 text-teal-600" />
              <span>Bảo Mật & Riêng Tư 100%</span>
            </div>
            <p className="text-xs sm:text-sm text-teal-800 leading-relaxed">
              Kết quả khảo sát mang tính chất tham khảo cá nhân, hoàn toàn ẩn danh và không lưu trữ vào hồ sơ học bạ hay điểm rèn luyện của sinh viên.
            </p>
          </div>

          {/* Card 3: Room A104 Info */}
          <div className="bg-white border border-slate-200 rounded-2xl p-5 shadow-xs space-y-3.5">
            <div className="relative rounded-xl overflow-hidden h-28 border border-slate-200">
              <img
                src={counselingRoomImg}
                alt="Phòng tư vấn A104"
                className="w-full h-full object-cover"
              />
              <div className="absolute inset-0 bg-gradient-to-t from-slate-900/70 to-transparent flex items-end p-2.5">
                <span className="text-white text-xs font-semibold flex items-center gap-1">
                  <MapPin className="w-3.5 h-3.5 text-teal-300" /> Tầng 1 Khu A trường VKU
                </span>
              </div>
            </div>

            <div>
              <h4 className="font-bold text-sm sm:text-base text-slate-800">
                Phòng Tư Vấn Tâm Lý A104
              </h4>
              <p className="text-xs text-slate-500 mt-1 flex items-center gap-1.5">
                <Clock className="w-3.5 h-3.5 text-slate-400" />
                Thứ 2 - Thứ 6 (08:00 - 16:30)
              </p>
            </div>

            <p className="text-xs text-slate-600 leading-relaxed">
              Không gian lắng nghe thấu cảm, tách biệt và kín đáo, đồng hành cùng bạn vượt qua những giai đoạn khó khăn.
            </p>

            <button
              type="button"
              onClick={onOpenAppointmentModal}
              className="w-full flex items-center justify-center gap-2 py-2.5 bg-teal-600 hover:bg-teal-700 text-white rounded-xl text-xs sm:text-sm font-semibold shadow-xs transition-colors cursor-pointer"
            >
              <Calendar className="w-4 h-4" />
              <span>Đặt Hẹn Tư Vấn 1-on-1</span>
            </button>
          </div>

          {/* Card 4: Hotline */}
          <div className="p-4 bg-slate-50 border border-slate-200 rounded-2xl space-y-2">
            <span className="text-xs font-semibold text-slate-700 flex items-center gap-1.5">
              <PhoneCall className="w-3.5 h-3.5 text-rose-600" />
              Hỗ trợ khẩn cấp 24/7:
            </span>
            <div className="flex items-center justify-between text-xs">
              <span className="text-slate-500">Đường dây nóng hỗ trợ:</span>
              <strong className="text-rose-600 font-mono text-sm">096 306 1414</strong>
            </div>
            <div className="flex items-center justify-between text-xs">
              <span className="text-slate-500">Cấp cứu Y tế:</span>
              <strong className="text-rose-600 font-mono text-sm">115</strong>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
