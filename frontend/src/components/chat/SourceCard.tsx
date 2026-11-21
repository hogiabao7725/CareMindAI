import React, { useState } from 'react';
import { BookOpen, ChevronDown, ChevronUp, FileText, Bookmark } from 'lucide-react';
import type { RAGSource } from '../../types/api';
import { formatFactorName, formatSourceTitle } from '../../utils/formatters';

interface SourceCardProps {
  sources: RAGSource[];
}

export const SourceCardList: React.FC<SourceCardProps> = ({ sources }) => {
  const [expandedId, setExpandedId] = useState<number | null>(null);

  if (!sources || sources.length === 0) return null;

  return (
    <div className="mt-3.5 pt-3.5 border-t border-slate-200/80">
      <div className="flex items-center gap-1.5 text-xs sm:text-sm font-semibold text-teal-800 mb-2.5">
        <Bookmark className="w-4 h-4 text-teal-600" />
        <span>Thông tin & Hướng dẫn hữu ích từ Nhà trường:</span>
      </div>

      <div className="space-y-2.5">
        {sources.map((src, index) => {
          const isExpanded = expandedId === src.id;
          const displayTitle = formatSourceTitle(src.title, src.file_name);

          return (
            <div
              key={src.id || index}
              className="bg-white/90 hover:bg-white border border-slate-200 rounded-xl p-3 text-xs sm:text-sm shadow-xs transition-all"
            >
              <div
                className="flex items-start justify-between gap-2.5 cursor-pointer select-none"
                onClick={() => setExpandedId(isExpanded ? null : src.id)}
              >
                <div className="flex items-start gap-2.5 min-w-0">
                  <div className="p-1.5 bg-teal-50 text-teal-700 rounded-lg mt-0.5 shrink-0">
                    <FileText className="w-4 h-4" />
                  </div>
                  <div>
                    <h4 className="font-semibold text-slate-800 truncate leading-snug text-xs sm:text-sm">
                      {displayTitle}
                    </h4>
                    <div className="flex flex-wrap items-center gap-2 mt-1.5 text-xs text-slate-500">
                      {src.prescribed_for_factor && (
                        <span className="bg-teal-50 text-teal-700 px-2 py-0.5 rounded-md font-medium text-xs">
                          🌱 {formatFactorName(src.prescribed_for_factor)}
                        </span>
                      )}
                      {src.section && (
                        <span className="bg-slate-100 text-slate-600 px-2 py-0.5 rounded-md text-xs">
                          {src.section}
                        </span>
                      )}
                    </div>
                  </div>
                </div>

                <button
                  type="button"
                  className="text-slate-400 hover:text-slate-600 p-1 shrink-0 transition-colors cursor-pointer"
                  aria-label={isExpanded ? 'Thu gọn' : 'Xem nội dung'}
                >
                  {isExpanded ? (
                    <ChevronUp className="w-4 h-4" />
                  ) : (
                    <ChevronDown className="w-4 h-4" />
                  )}
                </button>
              </div>

              {isExpanded && (
                <div className="mt-2.5 pt-2.5 border-t border-slate-100 text-slate-700 text-xs sm:text-sm leading-relaxed pl-6">
                  <p className="whitespace-pre-line bg-slate-50 p-3 rounded-lg border border-slate-100 font-sans">
                    {src.content}
                  </p>
                  <div className="mt-2 flex items-center justify-between text-xs text-slate-400">
                    <span className="flex items-center gap-1.5">
                      <BookOpen className="w-3.5 h-3.5" />
                      Nguồn trích dẫn: {displayTitle}
                    </span>
                  </div>
                </div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
};
