/**
 * Shared formatters to translate internal factor names & metrics into
 * friendly, empathetic Vietnamese terms for university students.
 */

const FACTOR_MAP: Record<string, string> = {
  // Suicidal / Crisis factors (all variations from Student Depression Dataset & ML models)
  'Have you ever had suicidal thoughts ?': 'Cảm giác bế tắc hoặc suy nghĩ tiêu cực',
  'Have you ever had suicidal thoughts?': 'Cảm giác bế tắc hoặc suy nghĩ tiêu cực',
  'have you ever had suicidal thoughts ?': 'Cảm giác bế tắc hoặc suy nghĩ tiêu cực',
  'have you ever had suicidal thoughts?': 'Cảm giác bế tắc hoặc suy nghĩ tiêu cực',
  'Suicidal Thoughts': 'Cảm giác bế tắc hoặc suy nghĩ tiêu cực',
  'suicidal_thoughts': 'Cảm giác bế tắc hoặc suy nghĩ tiêu cực',
  'Suicidal thoughts': 'Cảm giác bế tắc hoặc suy nghĩ tiêu cực',

  // Academic factors
  'Academic Pressure': 'Áp lực học tập & thi cử',
  'academic_pressure': 'Áp lực học tập & thi cử',
  'Study Satisfaction': 'Mức độ hài lòng với ngành học',
  'study_satisfaction': 'Mức độ hài lòng với ngành học',
  'CGPA': 'Kết quả học tập (Điểm GPA)',
  'cgpa': 'Kết quả học tập (Điểm GPA)',
  'Degree': 'Chương trình & bậc học',
  'degree': 'Chương trình & bậc học',

  // Lifestyle & sleep
  'Sleep Duration': 'Thời gian & chất lượng giấc ngủ',
  'sleep_duration': 'Thời gian & chất lượng giấc ngủ',
  'Sleep Issues': 'Khó ngủ hoặc ngủ không sâu giấc',
  'sleep_issues': 'Khó ngủ hoặc ngủ không sâu giấc',
  'Work/Study Hours': 'Thời gian học tập & làm việc kéo dài',
  'work_study_hours': 'Thời gian học tập & làm việc kéo dài',
  'Work Pressure': 'Áp lực công việc / làm thêm',
  'work_pressure': 'Áp lực công việc / làm thêm',
  'Job Satisfaction': 'Mức độ hài lòng với công việc',
  'job_satisfaction': 'Mức độ hài lòng với công việc',
  'Dietary Habits': 'Chế độ ăn uống & sinh hoạt hàng ngày',
  'dietary_habits': 'Chế độ ăn uống & sinh hoạt hàng ngày',

  // Emotional, Social & Financial
  'Financial Stress': 'Lo lắng về chi phí sinh hoạt & học phí',
  'financial_stress': 'Lo lắng về chi phí sinh hoạt & học phí',
  'Depression History': 'Tâm trạng chùng xuống hoặc buồn bã kéo dài',
  'depression_history': 'Tâm trạng chùng xuống hoặc buồn bã kéo dài',
  'Family History': 'Tiền sử căng thẳng trong gia đình',
  'family_history': 'Tiền sử căng thẳng trong gia đình',
  'Family History of Mental Illness': 'Tiền sử căng thẳng trong gia đình',
  'family_history_of_mental_illness': 'Tiền sử căng thẳng trong gia đình',
  'Social Isolation': 'Cảm giác cô đơn, thiếu người chia sẻ',
  'Anxiety': 'Lo âu, căng thẳng hồi hộp',
};

/**
 * Convert technical/English factors to natural Vietnamese descriptions.
 */
export function formatFactorName(factor: string): string {
  if (!factor) return '';
  const trimmed = factor.trim();

  // Direct map check
  if (FACTOR_MAP[trimmed]) return FACTOR_MAP[trimmed];

  // Case-insensitive direct map check
  const lower = trimmed.toLowerCase();
  for (const [key, val] of Object.entries(FACTOR_MAP)) {
    if (key.toLowerCase() === lower) return val;
  }

  // Fallback pattern matching for complex question strings
  if (lower.includes('suicid') || lower.includes('tự hại') || lower.includes('bế tắc') || lower.includes('tổn thương')) {
    return 'Cảm giác bế tắc hoặc suy nghĩ tiêu cực';
  }
  if (lower.includes('academic') || lower.includes('học tập') || lower.includes('thi cử')) {
    return 'Áp lực học tập & thi cử';
  }
  if (lower.includes('sleep') || lower.includes('giấc ngủ') || lower.includes('mất ngủ')) {
    return 'Thời gian & chất lượng giấc ngủ';
  }
  if (lower.includes('financial') || lower.includes('tài chính') || lower.includes('học phí')) {
    return 'Lo lắng về chi phí sinh hoạt & học phí';
  }
  if (lower.includes('diet') || lower.includes('ăn uống')) {
    return 'Chế độ ăn uống & sinh hoạt hàng ngày';
  }
  if (lower.includes('work') || lower.includes('làm việc') || lower.includes('hours')) {
    return 'Thời gian học tập & làm việc kéo dài';
  }
  if (lower.includes('satisfaction') || lower.includes('hài lòng')) {
    return 'Mức độ hài lòng với ngành học';
  }

  return trimmed;
}

/**
 * Format document sources cleanly without file extensions or database tags.
 */
export function formatSourceTitle(title?: string, fileName?: string): string {
  if (title && title.trim()) return title.trim();
  if (!fileName) return 'Hướng dẫn & Quy định VKU';

  const cleanName = fileName.replace(/\.[^/.]+$/, '').replace(/[_-]/g, ' ');
  if (cleanName.toLowerCase().includes('counseling') || cleanName.toLowerCase().includes('kb')) {
    return 'Cẩm nang Tư vấn Tâm lý & Kỹ năng Sống VKU';
  }
  if (cleanName.toLowerCase().includes('academic') || cleanName.toLowerCase().includes('regulation')) {
    return 'Quy chế Đào tạo & Khảo thí VKU';
  }
  return cleanName;
}
