import { BookOpenCheck, CalendarDays, Clock3, Flame } from 'lucide-react'
import { formatMinutes } from '../utils'

const PERIODS = [
  { key: 'week', label: '주' },
  { key: 'month', label: '월' },
  { key: 'year', label: '년' },
  { key: 'total', label: '전체' },
]

export default function StatCards({ stats, period = 'total', onPeriodChange }) {
  const cards = [
    {
      label: '오늘 공부 시간',
      value: formatMinutes(stats.today_minutes),
      caption: '오늘 기록한 시간',
      icon: Clock3,
      style: 'bg-indigo-50 text-indigo-600',
    },
    {
      label: '이번 주 공부',
      value: formatMinutes(stats.week_minutes),
      caption: '이번 주 월요일부터 일요일까지',
      icon: CalendarDays,
      style: 'bg-emerald-50 text-emerald-600',
    },
    {
      label: '연속 공부일',
      value: `${stats.streak}일`,
      caption: '꾸준함이 최고예요',
      icon: Flame,
      style: 'bg-orange-50 text-orange-600',
    },
    {
      label: '누적 공부 시간',
      value: formatMinutes(stats.selected_period_minutes ?? stats.total_minutes),
      caption: `${PERIODS.find((item) => item.key === period)?.label || '전체'} 공부 기록 합계`,
      icon: BookOpenCheck,
      style: 'bg-sky-50 text-sky-600',
      periodSelector: true,
    },
  ]

  return (
    <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
      {cards.map((card) => (
        <div
          key={card.label}
          className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm transition hover:shadow-md"
        >
          <div className="flex items-start justify-between">
            <div>
              <p className="text-sm font-medium text-slate-500">{card.label}</p>
              <p className="mt-2 text-2xl font-bold tracking-tight text-slate-900">{card.value}</p>
            </div>
            <div className={`rounded-xl p-2.5 ${card.style}`}>
              <card.icon size={20} strokeWidth={2.2} />
            </div>
          </div>
          <p className="mt-3 text-xs text-slate-400">{card.caption}</p>
          {card.periodSelector && (
            <div className="mt-3 flex gap-1 rounded-lg bg-slate-100 p-1">
              {PERIODS.map((item) => (
                <button
                  key={item.key}
                  type="button"
                  onClick={() => onPeriodChange?.(item.key)}
                  className={`flex-1 rounded-md px-2 py-1 text-[11px] font-semibold ${
                    period === item.key
                      ? 'bg-white text-indigo-600 shadow-sm'
                      : 'text-slate-500 hover:text-slate-700'
                  }`}
                >
                  {item.label}
                </button>
              ))}
            </div>
          )}
        </div>
      ))}
    </div>
  )
}
