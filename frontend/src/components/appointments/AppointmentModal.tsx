import React, { useState } from 'react';
import { Calendar, Clock, User, Phone, CheckCircle, X, ShieldCheck, MapPin } from 'lucide-react';
import { bookCounselingAppointment } from '../../services/api';
import type { AppointmentResponse } from '../../types/api';
import counselingRoomImg from '../../assets/counseling_room.jpg';

interface AppointmentModalProps {
  isOpen: boolean;
  onClose: () => void;
  conversationId?: string | null;
}

const TIME_SLOTS = [
  '08:00 - 09:30 (Sáng)',
  '09:30 - 11:00 (Sáng)',
  '13:30 - 15:00 (Chiều)',
  '15:00 - 16:30 (Chiều)',
];

export const AppointmentModal: React.FC<AppointmentModalProps> = ({
  isOpen,
  onClose,
  conversationId,
}) => {
  const [name, setName] = useState('');
  const [contact, setContact] = useState('');
  // Default to 2 days ahead
  const defaultDate = new Date(Date.now() + 2 * 24 * 3600 * 1000).toISOString().split('T')[0];
  const [preferredDate, setPreferredDate] = useState(defaultDate);
  const [timeSlot, setTimeSlot] = useState(TIME_SLOTS[0]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [confirmedRecord, setConfirmedRecord] = useState<AppointmentResponse | null>(null);

  if (!isOpen) return null;

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!name.trim() || !contact.trim()) {
      setError('Vui lòng điền đầy đủ họ tên và phương thức liên hệ.');
      return;
    }

    setLoading(true);
    setError(null);

    try {
      const res = await bookCounselingAppointment({
        student_name: name.trim(),
        contact: contact.trim(),
        preferred_date: preferredDate,
        time_slot: timeSlot,
        conversation_id: conversationId || null,
      });
      setConfirmedRecord(res);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Đặt lịch không thành công. Vui lòng thử lại.');
    } finally {
      setLoading(false);
    }
  };

  const handleReset = () => {
    setConfirmedRecord(null);
    setName('');
    setContact('');
    onClose();
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-900/60 backdrop-blur-xs animate-fade-in">
      <div className="bg-white border border-slate-200 rounded-2xl w-full max-w-lg shadow-xl overflow-hidden relative">
        {/* Header Image & Title */}
        <div className="relative h-28 bg-teal-800">
          <img
            src={counselingRoomImg}
            alt="Phòng A104 VKU"
            className="w-full h-full object-cover opacity-35"
          />
          <div className="absolute inset-0 p-4 sm:p-5 flex flex-col justify-end text-white">
            <div className="flex items-center gap-1.5 text-xs text-teal-200 font-medium mb-0.5">
              <MapPin className="w-3.5 h-3.5" />
              <span>Phòng Tư vấn Tâm lý A104 trường VKU</span>
            </div>
            <h3 className="font-bold text-lg sm:text-xl text-white">
              Đặt Lịch Hẹn Tham Vấn Kín 1-on-1
            </h3>
          </div>
          <button
            onClick={handleReset}
            className="absolute top-3 right-3 text-white/80 hover:text-white p-1.5 rounded-full bg-black/20 hover:bg-black/40 transition-colors"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        {confirmedRecord ? (
          /* Success Screen */
          <div className="p-6 text-center space-y-4">
            <div className="w-12 h-12 bg-emerald-100 text-emerald-600 rounded-full flex items-center justify-center mx-auto">
              <CheckCircle className="w-6 h-6" />
            </div>

            <div>
              <h4 className="font-bold text-lg text-slate-800">
                Đặt Lịch Hẹn Thành Công!
              </h4>
              <p className="text-xs text-slate-500 mt-1">
                Thông tin của bạn đã được chuyển đến Thầy/Cô Cố vấn tại Phòng A104.
              </p>
            </div>

            <div className="bg-slate-50 border border-slate-200 rounded-xl p-4 text-left text-xs space-y-2">
              <div className="flex justify-between py-1 border-b border-slate-100">
                <span className="text-slate-500">Mã tra cứu hồ sơ:</span>
                <span className="font-mono font-bold text-teal-700 text-sm">
                  {confirmedRecord.ref_code}
                </span>
              </div>
              <div className="flex justify-between py-1 border-b border-slate-100">
                <span className="text-slate-500">Họ và tên:</span>
                <span className="font-medium text-slate-800">{confirmedRecord.student_name}</span>
              </div>
              <div className="flex justify-between py-1 border-b border-slate-100">
                <span className="text-slate-500">Ngày hẹn:</span>
                <span className="font-medium text-slate-800">{confirmedRecord.preferred_date}</span>
              </div>
              <div className="flex justify-between py-1">
                <span className="text-slate-500">Khung giờ:</span>
                <span className="font-medium text-slate-800">{confirmedRecord.time_slot}</span>
              </div>
            </div>

            <div className="p-3 bg-teal-50 border border-teal-100 rounded-xl text-left text-xs text-teal-800 flex items-start gap-2">
              <ShieldCheck className="w-4 h-4 text-teal-600 shrink-0 mt-0.5" />
              <span>
                Toàn bộ nội dung trao đổi được bảo mật tuyệt đối theo Quy chế Đạo đức Tham vấn Tâm lý VKU. Bạn hãy đến đúng giờ hẹn tại Phòng A104 nhé!
              </span>
            </div>

            <button
              onClick={handleReset}
              className="w-full py-2.5 bg-teal-600 hover:bg-teal-700 text-white rounded-xl text-xs sm:text-sm font-semibold transition-colors"
            >
              Đã hiểu & Hoàn tất
            </button>
          </div>
        ) : (
          /* Form Screen */
          <form onSubmit={handleSubmit} className="p-5 sm:p-6 space-y-4">
            {error && (
              <div className="p-2.5 bg-rose-50 border border-rose-200 text-rose-700 text-xs rounded-lg">
                {error}
              </div>
            )}

            <div className="space-y-1.5">
              <label className="block text-xs font-semibold text-slate-700 flex items-center gap-1.5">
                <User className="w-3.5 h-3.5 text-slate-500" />
                <span>Họ và tên sinh viên:</span>
              </label>
              <input
                type="text"
                required
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="Ví dụ: Nguyễn Văn An"
                className="w-full text-xs sm:text-sm px-3 py-2 bg-slate-50 border border-slate-200 rounded-xl focus:bg-white focus:outline-none focus:border-teal-500 focus:ring-1 focus:ring-teal-500"
              />
            </div>

            <div className="space-y-1.5">
              <label className="block text-xs font-semibold text-slate-700 flex items-center gap-1.5">
                <Phone className="w-3.5 h-3.5 text-slate-500" />
                <span>Số điện thoại / Zalo / Email liên hệ:</span>
              </label>
              <input
                type="text"
                required
                value={contact}
                onChange={(e) => setContact(e.target.value)}
                placeholder="Ví dụ: 0912345678 hoặc email sinh viên"
                className="w-full text-xs sm:text-sm px-3 py-2 bg-slate-50 border border-slate-200 rounded-xl focus:bg-white focus:outline-none focus:border-teal-500 focus:ring-1 focus:ring-teal-500"
              />
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <div className="space-y-1.5">
                <label className="block text-xs font-semibold text-slate-700 flex items-center gap-1.5">
                  <Calendar className="w-3.5 h-3.5 text-slate-500" />
                  <span>Ngày hẹn mong muốn:</span>
                </label>
                <input
                  type="date"
                  required
                  value={preferredDate}
                  min={new Date().toISOString().split('T')[0]}
                  onChange={(e) => setPreferredDate(e.target.value)}
                  className="w-full text-xs sm:text-sm px-3 py-2 bg-slate-50 border border-slate-200 rounded-xl focus:bg-white focus:outline-none focus:border-teal-500"
                />
              </div>

              <div className="space-y-1.5">
                <label className="block text-xs font-semibold text-slate-700 flex items-center gap-1.5">
                  <Clock className="w-3.5 h-3.5 text-slate-500" />
                  <span>Khung giờ tư vấn:</span>
                </label>
                <select
                  value={timeSlot}
                  onChange={(e) => setTimeSlot(e.target.value)}
                  className="w-full text-xs sm:text-sm px-3 py-2 bg-slate-50 border border-slate-200 rounded-xl focus:bg-white focus:outline-none focus:border-teal-500"
                >
                  {TIME_SLOTS.map((slot) => (
                    <option key={slot} value={slot}>
                      {slot}
                    </option>
                  ))}
                </select>
              </div>
            </div>

            <p className="text-[11px] text-slate-400">
              * Buổi tư vấn diễn ra hoàn toàn riêng tư tại Phòng A104 (Tầng 1 Khu A trường VKU).
            </p>

            <div className="flex items-center justify-end gap-2 pt-2 border-t border-slate-100">
              <button
                type="button"
                onClick={onClose}
                className="px-3.5 py-2 text-xs font-semibold text-slate-600 hover:text-slate-800 transition-colors"
              >
                Hủy
              </button>
              <button
                type="submit"
                disabled={loading}
                className="px-4 py-2 bg-teal-600 hover:bg-teal-700 text-white rounded-xl text-xs sm:text-sm font-semibold shadow-xs transition-colors disabled:opacity-50"
              >
                {loading ? 'Đang đặt lịch...' : 'Xác Nhận Đặt Lịch'}
              </button>
            </div>
          </form>
        )}
      </div>
    </div>
  );
};
