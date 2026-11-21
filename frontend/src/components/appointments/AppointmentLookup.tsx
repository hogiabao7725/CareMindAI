import React, { useState } from 'react';
import {
  Search,
  Calendar,
  Clock,
  User,
  Phone,
  CheckCircle,
  Clock4,
  AlertCircle,
  MapPin,
  ShieldCheck,
  CalendarPlus,
  ArrowRight,
  PhoneCall,
  Sparkles,
} from 'lucide-react';
import { trackAppointmentByRef } from '../../services/api';
import type { AppointmentResponse } from '../../types/api';
import campusImg from '../../assets/campus_vku.jpg';
import counselingRoomImg from '../../assets/counseling_room.jpg';

interface AppointmentLookupProps {
  onOpenAppointmentModal?: () => void;
}

export const AppointmentLookup: React.FC<AppointmentLookupProps> = ({
  onOpenAppointmentModal,
}) => {
  const [refCode, setRefCode] = useState('');
  const [loading, setLoading] = useState(false);
  const [record, setRecord] = useState<AppointmentResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  const handleSearch = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!refCode.trim()) return;

    setLoading(true);
    setError(null);
    setRecord(null);

    try {
      const res = await trackAppointmentByRef(refCode.trim());
      setRecord(res);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Không tìm thấy lịch hẹn với mã này.');
    } finally {
      setLoading(false);
    }
  };

  const getStatusBadge = (status: string) => {
    switch (status) {
      case 'Confirmed':
        return (
          <span className="inline-flex items-center gap-1.5 bg-emerald-50 text-emerald-700 border border-emerald-200 px-3 py-1 rounded-full text-xs sm:text-sm font-semibold">
            <CheckCircle className="w-4 h-4" />
            Đã Xác Nhận
          </span>
        );
      case 'Completed':
        return (
          <span className="inline-flex items-center gap-1.5 bg-blue-50 text-blue-700 border border-blue-200 px-3 py-1 rounded-full text-xs sm:text-sm font-semibold">
            <CheckCircle className="w-4 h-4" />
            Đã Hoàn Tất
          </span>
        );
      case 'Cancelled':
        return (
          <span className="inline-flex items-center gap-1.5 bg-rose-50 text-rose-700 border border-rose-200 px-3 py-1 rounded-full text-xs sm:text-sm font-semibold">
            <AlertCircle className="w-4 h-4" />
            Đã Hủy
          </span>
        );
      case 'Pending':
      default:
        return (
          <span className="inline-flex items-center gap-1.5 bg-amber-50 text-amber-700 border border-amber-200 px-3 py-1 rounded-full text-xs sm:text-sm font-semibold">
            <Clock4 className="w-4 h-4" />
            Đang Chờ Duyệt
          </span>
        );
    }
  };

  return (
    <div className="w-full h-full overflow-y-auto px-4 sm:px-6 lg:px-8 py-5 sm:py-6 space-y-6">
      {/* Hero Banner Card - Full Width */}
      <div className="relative rounded-2xl overflow-hidden shadow-xs border border-slate-200 h-40 sm:h-48">
        <img
          src={campusImg}
          alt="Khuôn viên trường VKU"
          className="w-full h-full object-cover"
        />
        <div className="absolute inset-0 bg-gradient-to-t from-slate-900/90 via-slate-900/40 to-transparent p-5 sm:p-6 flex flex-col justify-end text-white">
          <div className="inline-flex items-center gap-2 px-3 py-1 bg-teal-950/70 border border-teal-400/30 rounded-full text-xs sm:text-sm font-semibold text-teal-200 mb-2 w-fit backdrop-blur-xs">
            <MapPin className="w-4 h-4 text-teal-400" />
            <span>Phòng Tư Vấn Tâm Lý A104 • Đại học VKU</span>
          </div>
          <h2 className="text-xl sm:text-2xl font-bold">Tra Cứu Hồ Sơ & Lịch Hẹn Tham Vấn</h2>
          <p className="text-xs sm:text-sm text-slate-200 mt-1 max-w-2xl leading-relaxed">
            Kiểm tra trạng thái xác nhận và thông tin buổi gặp gỡ trực tiếp 1-on-1 cùng chuyên viên tại <span className="whitespace-nowrap font-medium text-white">Phòng A104</span>.
          </p>
        </div>
      </div>

      {/* Main 2-Column Responsive Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        {/* Left / Search & Status Column (7 cols) */}
        <div className="lg:col-span-7 space-y-6">
          {/* Search Card */}
          <div className="bg-white border border-slate-200 rounded-2xl p-5 sm:p-6 shadow-xs space-y-4">
            <div>
              <h3 className="font-bold text-slate-800 text-base sm:text-lg flex items-center gap-2">
                <Search className="w-5 h-5 text-teal-600" />
                <span>Nhập Mã Tra Cứu Hồ Sơ</span>
              </h3>
              <p className="text-xs sm:text-sm text-slate-500 mt-1">
                Nhập mã định danh gồm 6 ký tự (ví dụ: <strong className="font-mono text-teal-700">VKU-CARE-XXXXXX</strong>) được cấp khi bạn hoàn tất đặt lịch.
              </p>
            </div>

            <form onSubmit={handleSearch} className="flex flex-col sm:flex-row gap-2.5">
              <div className="relative flex-1">
                <Search className="w-4 h-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
                <input
                  type="text"
                  required
                  value={refCode}
                  onChange={(e) => setRefCode(e.target.value)}
                  placeholder="Ví dụ: VKU-CARE-8F2A1C..."
                  className="w-full pl-10 pr-4 py-3 text-sm sm:text-base bg-slate-50 border border-slate-200 rounded-xl focus:bg-white focus:outline-none focus:border-teal-500 focus:ring-1 focus:ring-teal-500 shadow-2xs font-mono uppercase"
                />
              </div>
              <button
                type="submit"
                disabled={loading || !refCode.trim()}
                className="px-6 py-3 bg-teal-600 hover:bg-teal-700 text-white rounded-xl text-sm sm:text-base font-semibold shadow-xs transition-colors disabled:opacity-50 shrink-0 cursor-pointer"
              >
                {loading ? 'Đang tra cứu...' : 'Tra Cứu'}
              </button>
            </form>

            {/* Error Message */}
            {error && (
              <div className="p-3.5 bg-rose-50 border border-rose-200 text-rose-700 text-xs sm:text-sm rounded-xl flex items-center gap-2.5">
                <AlertCircle className="w-4 h-4 shrink-0" />
                <span>{error}</span>
              </div>
            )}
          </div>

          {/* Result Card if found */}
          {record && (
            <div className="bg-white border border-slate-200 rounded-2xl p-5 sm:p-6 shadow-xs space-y-5 animate-fade-in">
              <div className="flex items-start justify-between pb-3 border-b border-slate-100">
                <div>
                  <span className="text-xs text-slate-400 font-medium">MÃ HỒ SƠ THAM VẤN</span>
                  <h3 className="text-xl font-bold font-mono text-teal-700 mt-0.5">{record.ref_code}</h3>
                </div>
                {getStatusBadge(record.status)}
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs sm:text-sm">
                <div className="flex items-center gap-3 p-3 bg-slate-50 rounded-xl border border-slate-100">
                  <User className="w-5 h-5 text-slate-400 shrink-0" />
                  <div>
                    <span className="text-slate-400 block text-xs">Sinh viên:</span>
                    <span className="font-semibold text-slate-800">{record.student_name}</span>
                  </div>
                </div>

                <div className="flex items-center gap-3 p-3 bg-slate-50 rounded-xl border border-slate-100">
                  <Phone className="w-5 h-5 text-slate-400 shrink-0" />
                  <div>
                    <span className="text-slate-400 block text-xs">Liên hệ:</span>
                    <span className="font-semibold text-slate-800">{record.contact}</span>
                  </div>
                </div>

                <div className="flex items-center gap-3 p-3 bg-slate-50 rounded-xl border border-slate-100">
                  <Calendar className="w-5 h-5 text-slate-400 shrink-0" />
                  <div>
                    <span className="text-slate-400 block text-xs">Ngày hẹn:</span>
                    <span className="font-semibold text-slate-800">{record.preferred_date}</span>
                  </div>
                </div>

                <div className="flex items-center gap-3 p-3 bg-slate-50 rounded-xl border border-slate-100">
                  <Clock className="w-5 h-5 text-slate-400 shrink-0" />
                  <div>
                    <span className="text-slate-400 block text-xs">Khung giờ:</span>
                    <span className="font-semibold text-slate-800">{record.time_slot}</span>
                  </div>
                </div>
              </div>

              <div className="p-3.5 bg-teal-50 border border-teal-100 rounded-xl text-xs sm:text-sm text-teal-800 flex items-start gap-2.5">
                <MapPin className="w-4 h-4 text-teal-600 shrink-0 mt-0.5" />
                <div>
                  <strong className="block font-semibold">Địa điểm tham vấn:</strong>
                  <span>Phòng Tư vấn Tâm lý A104 (Tầng 1 Khu A, bên cạnh sảnh hành chính trường VKU). Bạn hãy đến trước 5 phút nhé!</span>
                </div>
              </div>
            </div>
          )}

          {/* 3-Step Process Card (Fills empty space with clear visual value!) */}
          {!record && (
            <div className="bg-white border border-slate-200 rounded-2xl p-5 sm:p-6 shadow-xs space-y-4">
              <div className="flex items-center justify-between pb-3 border-b border-slate-100">
                <h4 className="font-bold text-slate-800 text-base flex items-center gap-2">
                  <Sparkles className="w-4 h-4 text-teal-600" />
                  <span>Quy Trình 3 Bước Tham Vấn Tâm Lý Tại VKU</span>
                </h4>
              </div>

              <div className="space-y-3">
                <div className="flex items-start gap-3.5 p-3 rounded-xl bg-slate-50 border border-slate-100">
                  <div className="w-7 h-7 rounded-full bg-teal-100 text-teal-800 font-bold text-xs flex items-center justify-center shrink-0 mt-0.5">
                    1
                  </div>
                  <div className="text-xs sm:text-sm">
                    <strong className="text-slate-800 block font-semibold">Đặt lịch trực tuyến</strong>
                    <span className="text-slate-500 leading-relaxed">
                      Chọn ngày và khung giờ bạn rảnh nhất. Thông tin được chuyển kín đến Thầy/Cô cố vấn.
                    </span>
                  </div>
                </div>

                <div className="flex items-start gap-3.5 p-3 rounded-xl bg-slate-50 border border-slate-100">
                  <div className="w-7 h-7 rounded-full bg-teal-100 text-teal-800 font-bold text-xs flex items-center justify-center shrink-0 mt-0.5">
                    2
                  </div>
                  <div className="text-xs sm:text-sm">
                    <strong className="text-slate-800 block font-semibold">Lưu mã hồ sơ theo dõi</strong>
                    <span className="text-slate-500 leading-relaxed">
                      Hệ thống tự động cấp mã dạng <code>VKU-CARE-XXXXXX</code> để bạn tra cứu trạng thái bất kỳ lúc nào.
                    </span>
                  </div>
                </div>

                <div className="flex items-start gap-3.5 p-3 rounded-xl bg-slate-50 border border-slate-100">
                  <div className="w-7 h-7 rounded-full bg-teal-100 text-teal-800 font-bold text-xs flex items-center justify-center shrink-0 mt-0.5">
                    3
                  </div>
                  <div className="text-xs sm:text-sm">
                    <strong className="text-slate-800 block font-semibold">Gặp gỡ 1-on-1 tại Phòng A104</strong>
                    <span className="text-slate-500 leading-relaxed">
                      Đến đúng giờ tại Tầng 1 Khu A để được lắng nghe và hỗ trợ tháo gỡ mọi áp lực.
                    </span>
                  </div>
                </div>
              </div>

              {onOpenAppointmentModal && (
                <div className="pt-2 flex flex-col sm:flex-row items-center justify-between gap-3 bg-teal-50/70 p-3.5 rounded-xl border border-teal-100">
                  <span className="text-xs sm:text-sm text-teal-900 font-medium">
                    Bạn chưa có lịch hẹn tham vấn kín?
                  </span>
                  <button
                    type="button"
                    onClick={onOpenAppointmentModal}
                    className="inline-flex items-center gap-1.5 px-4 py-2 bg-teal-600 hover:bg-teal-700 text-white rounded-xl text-xs sm:text-sm font-semibold shadow-xs transition-colors shrink-0 cursor-pointer"
                  >
                    <CalendarPlus className="w-4 h-4" />
                    <span>Đặt Lịch Mới Ngay</span>
                    <ArrowRight className="w-3.5 h-3.5" />
                  </button>
                </div>
              )}
            </div>
          )}
        </div>

        {/* Right / Information & Room A104 Column (5 cols) */}
        <div className="lg:col-span-5 space-y-5">
          {/* Card 1: Room A104 Space */}
          <div className="bg-white border border-slate-200 rounded-2xl p-5 shadow-xs space-y-3.5">
            <div className="relative rounded-xl overflow-hidden h-36 border border-slate-200">
              <img
                src={counselingRoomImg}
                alt="Không gian phòng A104"
                className="w-full h-full object-cover"
              />
              <div className="absolute inset-0 bg-gradient-to-t from-slate-900/80 via-slate-900/30 to-transparent flex items-end p-3">
                <span className="text-white text-xs font-semibold flex items-center gap-1.5">
                  <MapPin className="w-4 h-4 text-teal-300" /> Tầng 1 Khu A trường VKU
                </span>
              </div>
            </div>

            <div>
              <h4 className="font-bold text-base text-slate-800">
                Phòng Tư Vấn Tâm Lý A104
              </h4>
              <p className="text-xs text-slate-500 mt-0.5">
                Trường Đại học Công nghệ Thông tin & Truyền thông Việt - Hàn
              </p>
            </div>

            <div className="space-y-2 text-xs sm:text-sm text-slate-600">
              <div className="flex items-center gap-2 p-2 bg-slate-50 rounded-lg">
                <Clock className="w-4 h-4 text-teal-600 shrink-0" />
                <span><strong>Giờ làm việc:</strong> Thứ 2 - Thứ 6 (08:00 - 16:30)</span>
              </div>
              <div className="flex items-center gap-2 p-2 bg-slate-50 rounded-lg">
                <MapPin className="w-4 h-4 text-teal-600 shrink-0" />
                <span><strong>Địa chỉ:</strong> Đường Nam Kỳ Khởi Nghĩa, Q. Ngũ Hành Sơn, Đà Nẵng</span>
              </div>
            </div>

            <p className="text-xs text-slate-500 leading-relaxed">
              Phòng tư vấn được trang bị cách âm, không gian bài trí ấm cúng, riêng tư tuyệt đối, mang lại cảm giác thoải mái nhất cho sinh viên khi chia sẻ.
            </p>
          </div>

          {/* Card 2: Ethics & Confidentiality */}
          <div className="bg-white border border-slate-200 rounded-2xl p-5 shadow-xs space-y-3">
            <div className="flex items-center gap-2 text-teal-900 font-bold text-sm sm:text-base">
              <ShieldCheck className="w-5 h-5 text-teal-600" />
              <span>Cam Kết Đạo Đức & Bảo Mật</span>
            </div>
            <ul className="space-y-2 text-xs sm:text-sm text-slate-600">
              <li className="flex items-start gap-2">
                <span className="w-1.5 h-1.5 bg-teal-500 rounded-full shrink-0 mt-2"></span>
                <span><strong>Giữ kín danh tính:</strong> Không tiết lộ thông tin cho giảng viên, bạn bè hoặc gia đình nếu không có sự đồng ý của bạn.</span>
              </li>
              <li className="flex items-start gap-2">
                <span className="w-1.5 h-1.5 bg-teal-500 rounded-full shrink-0 mt-2"></span>
                <span><strong>Lắng nghe không phán xét:</strong> Thầy/Cô luôn tôn trọng mọi cảm xúc và góc nhìn cá nhân của sinh viên.</span>
              </li>
              <li className="flex items-start gap-2">
                <span className="w-1.5 h-1.5 bg-teal-500 rounded-full shrink-0 mt-2"></span>
                <span><strong>Hoàn toàn miễn phí:</strong> Chương trình phúc lợi hỗ trợ sinh viên của trường VKU.</span>
              </li>
            </ul>
          </div>

          {/* Card 3: Emergency Hotline */}
          <div className="p-4 bg-slate-50 border border-slate-200 rounded-2xl space-y-2">
            <span className="text-xs font-semibold text-slate-700 flex items-center gap-1.5">
              <PhoneCall className="w-3.5 h-3.5 text-rose-600" />
              Cần hỗ trợ khẩn cấp trong ngày?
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
