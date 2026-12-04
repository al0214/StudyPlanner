import { BookOpen, Pencil, Trash2 } from 'lucide-react'
import { colorForSubject, formatDate, formatMinutes } from '../utils'

export default function LogList({ logs, date, onEdit, onDelete }) {
  const dayMinutes = logs.reduce((sum, log) => sum + log.minutes, 0)

  return (
    <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
      <div className="mb-5 flex flex-wrap items-center justify-between gap-2">
        <div>
          <h2 className="text-lg font-bold text-slate-900">공부 기록</h2>
          <p className="mt-1 text-sm text-slate-500">{formatDate(date)}의 기록</p>
        </div>
        <span className="rounded-full bg-indigo-50 px-3 py-1.5 text-sm font-semibold text-indigo-700">
          총 {formatMinutes(dayMinutes)}
        </span>
      </div>

      {logs.length === 0 ? (
        <div className="flex flex-col items-center gap-2 rounded-xl bg-slate-50 py-12 text-slate-400">
          <BookOpen size={28} />
          <p className="text-sm">이 날짜에는 아직 기록이 없어요.</p>
        </div>
      ) : (
        <ul className="divide-y divide-slate-100">
          {logs.map((log) => (
            <li key={log.id} className="group flex items-center gap-4 py-3.5">
              <span
                className={`shrink-0 rounded-lg px-2.5 py-1 text-xs font-bold ${colorForSubject(log.subject)}`}
              >
                {log.subject}
              </span>
              <div className="min-w-0 flex-1">
                <p className="text-sm font-semibold text-slate-800">{formatMinutes(log.minutes)}</p>
                {log.memo && <p className="mt-0.5 break-words text-xs text-slate-500">{log.memo}</p>}
              </div>
              <div className="flex shrink-0 gap-1">
                <button
                  type="button"
                  onClick={() => onEdit(log)}
                  aria-label="기록 수정"
                  className="rounded-lg p-2 text-slate-400 hover:bg-indigo-50 hover:text-indigo-600"
                >
                  <Pencil size={15} />
                </button>
                <button
                  type="button"
                  onClick={() => onDelete(log)}
                  aria-label="기록 삭제"
                  className="rounded-lg p-2 text-slate-400 hover:bg-rose-50 hover:text-rose-600"
                >
                  <Trash2 size={15} />
                </button>
              </div>
            </li>
          ))}
        </ul>
      )}
    </section>
  )
}
