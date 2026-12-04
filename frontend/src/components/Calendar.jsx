import { useEffect, useMemo, useState } from 'react'
import { CalendarDays, ChevronLeft, ChevronRight } from 'lucide-react'
import { api } from '../api'
import {
  addDays,
  formatMinutes,
  formatTime,
  paletteForSubject,
  startOfMonth,
  startOfWeek,
  todayString,
  weekdays,
} from '../utils'

const HOUR_START = 0
const HOUR_END = 24
const HOUR_HEIGHT = 44
const hours = Array.from({ length: HOUR_END - HOUR_START }, (_, index) => HOUR_START + index)
const totalHeight = (HOUR_END - HOUR_START) * HOUR_HEIGHT

const clockMinutes = (value) => {
  const [hours, minutes, seconds = 0] = value.split(':').map(Number)
  return hours * 60 + minutes + seconds / 60
}

const layoutBlocks = (logs) => {
  const blocks = logs
    .filter((log) => log.start_time && log.end_time)
    .map((log) => ({
      ...log,
      start: clockMinutes(log.start_time),
      end: log.source === 'roadmap' && log.end_time === '00:00:00' ? 1440 : clockMinutes(log.end_time),
    }))
    .filter((block) => block.end > block.start)
    .sort((a, b) => a.date.localeCompare(b.date) || a.start - b.start || a.end - b.end)

  const laneEnds = []
  const assigned = blocks.map((block, index) => {
    if (block.date !== blocks[index - 1]?.date) laneEnds.length = 0
    let lane = laneEnds.findIndex((end) => end <= block.start)
    if (lane === -1) {
      lane = laneEnds.length
      laneEnds.push(block.end)
    } else {
      laneEnds[lane] = block.end
    }
    return { ...block, lane }
  })

  const clusters = []
  assigned.forEach((block) => {
    const last = clusters[clusters.length - 1]
    if (last && block.date === last.date && block.start < last.end) {
      last.end = Math.max(last.end, block.end)
      last.items.push(block)
    } else {
      clusters.push({ date: block.date, end: block.end, items: [block] })
    }
  })
  clusters.forEach((cluster) => {
    const laneCount = new Set(cluster.items.map((item) => item.lane)).size
    cluster.items.forEach((item) => {
      item.laneCount = laneCount
    })
  })

  return assigned
}

export default function Calendar({ version, onEdit }) {
  const [view, setView] = useState('week')
  const [cursor, setCursor] = useState(todayString())
  const [logs, setLogs] = useState([])
  const [error, setError] = useState('')

  const period = useMemo(() => {
    const start = view === 'week' ? startOfWeek(cursor) : startOfMonth(cursor)
    const gridStart = view === 'month' ? startOfWeek(start) : start
    return { start: gridStart, end: addDays(gridStart, view === 'week' ? 6 : 41) }
  }, [view, cursor])

  useEffect(() => {
    let active = true
    Promise.all([
      api.getLogs({ start: period.start, end: period.end, limit: 1000 }),
      api.getRoadmapCalendar({ start: period.start, end: period.end }),
    ])
      .then(([logData, roadmapData]) => {
        if (!active) return
        setLogs([
          ...logData.map((log) => ({ ...log, source: 'log' })),
          ...roadmapData,
        ])
        setError('')
      })
      .catch((cause) => {
        if (active) setError(cause.message)
      })
    return () => {
      active = false
    }
  }, [period.start, period.end, version])

  const blocks = useMemo(() => layoutBlocks(logs), [logs])
  const days = Array.from({ length: view === 'week' ? 7 : 42 }, (_, index) => addDays(period.start, index))
  const maxMinutes = Math.max(1, ...blocks.map((block) => block.minutes))

  const move = (delta) => {
    if (view === 'week') {
      setCursor(addDays(cursor, delta * 7))
      return
    }
    const [year, month] = cursor.split('-').map(Number)
    const next = new Date(year, month - 1 + delta, 1)
    setCursor(`${next.getFullYear()}-${String(next.getMonth() + 1).padStart(2, '0')}-01`)
  }

  const label =
    view === 'week'
      ? `${period.start.slice(5).replace('-', '.')} ~ ${period.end.slice(5).replace('-', '.')}`
      : `${cursor.slice(0, 4)}년 ${Number(cursor.slice(5, 7))}월`

  return (
    <section className="rounded-2xl border border-slate-200 bg-white shadow-sm">
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 p-5">
        <div>
          <h2 className="flex items-center gap-2 text-lg font-bold text-slate-900">
            <CalendarDays size={19} className="text-indigo-600" />
            공부 캘린더
          </h2>
          <p className="mt-1 text-sm text-slate-500">공부한 시간대가 캘린더에 표시됩니다</p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <div className="flex rounded-xl bg-slate-100 p-1">
            {['week', 'month'].map((mode) => (
              <button
                key={mode}
                type="button"
                onClick={() => setView(mode)}
                className={`rounded-lg px-3 py-1.5 text-xs font-semibold transition ${
                  view === mode ? 'bg-white text-indigo-600 shadow-sm' : 'text-slate-500'
                }`}
              >
                {mode === 'week' ? '주간' : '월간'}
              </button>
            ))}
          </div>
          <button
            type="button"
            onClick={() => move(-1)}
            aria-label="이전"
            className="rounded-lg border border-slate-200 p-2 text-slate-500 hover:bg-slate-50"
          >
            <ChevronLeft size={16} />
          </button>
          <span className="min-w-[118px] text-center text-sm font-semibold text-slate-700">{label}</span>
          <button
            type="button"
            onClick={() => move(1)}
            aria-label="다음"
            className="rounded-lg border border-slate-200 p-2 text-slate-500 hover:bg-slate-50"
          >
            <ChevronRight size={16} />
          </button>
          <button
            type="button"
            onClick={() => setCursor(todayString())}
            className="rounded-lg bg-slate-900 px-3 py-2 text-xs font-semibold text-white hover:bg-slate-700"
          >
            오늘
          </button>
        </div>
      </div>

      {error && <p className="m-5 rounded-xl bg-rose-50 p-3 text-sm text-rose-700">{error}</p>}

      {view === 'week' ? (
        <div className="overflow-x-auto">
          <div className="min-w-[760px]">
            <div className="sticky top-0 z-10 grid grid-cols-[60px_repeat(7,minmax(0,1fr))] border-b border-slate-200 bg-white">
              <div className="py-3 text-center text-[11px] text-slate-400">시간</div>
              {days.map((day, index) => {
                const isToday = day === todayString()
                return (
                  <div key={day} className={`py-2 text-center ${isToday ? 'bg-indigo-50' : ''}`}>
                    <p className="text-[11px] text-slate-400">{weekdays[index]}</p>
                    <p className={`text-sm font-bold ${isToday ? 'text-indigo-600' : 'text-slate-700'}`}>
                      {Number(day.slice(8))}
                    </p>
                  </div>
                )
              })}
            </div>

            <div className="grid grid-cols-[60px_repeat(7,minmax(0,1fr))]">
              <div className="relative" style={{ height: totalHeight }}>
                {hours.map((hour) => (
                  <span
                    key={hour}
                    className="absolute right-2 -translate-y-1/2 text-[11px] tabular-nums text-slate-400"
                    style={{ top: (hour - HOUR_START) * HOUR_HEIGHT }}
                  >
                    {String(hour).padStart(2, '0')}:00
                  </span>
                ))}
              </div>

              {days.map((day) => {
                const dayBlocks = blocks.filter((block) => block.date === day)
                return (
                  <div key={day} className="relative border-l border-slate-100">
                    {hours.map((hour) => (
                      <div
                        key={hour}
                        className="absolute inset-x-0 border-t border-slate-100"
                        style={{ top: (hour - HOUR_START) * HOUR_HEIGHT }}
                      />
                    ))}
                    {dayBlocks.map((block) => {
                      const visibleStart = Math.max(block.start, HOUR_START * 60)
                      const visibleEnd = Math.min(block.end, HOUR_END * 60)
                      if (visibleEnd <= visibleStart) return null

                      const top = ((visibleStart - HOUR_START * 60) / 60) * HOUR_HEIGHT
                      const height = Math.max(20, ((visibleEnd - visibleStart) / 60) * HOUR_HEIGHT)
                      const palette = paletteForSubject(block.subject)

                      return (
                        <button
                          key={block.id}
                          type="button"
                          onClick={() => block.source === 'log' && onEdit(block)}
                          title={`${formatTime(block.start_time)} - ${formatTime(block.end_time)} · ${block.subject} · ${block.title || formatMinutes(block.minutes)}`}
                          className={`absolute overflow-hidden rounded-md px-1.5 py-1 text-left text-white shadow-sm transition hover:z-10 hover:shadow-md ${palette.bar} ${block.source === 'roadmap' ? 'cursor-default ring-1 ring-white/70' : ''}`}
                          style={{
                            top,
                            height,
                            left: `calc(${(block.lane / block.laneCount) * 100}% + 2px)`,
                            width: `calc(${100 / block.laneCount}% - 4px)`,
                          }}
                        >
                          <span className="block truncate text-[11px] font-bold">{block.subject}</span>
                          {height > 36 && (
                            <span className="block truncate text-[10px] opacity-90">
                              {block.source === 'roadmap'
                                ? block.title
                                : `${formatTime(block.start_time)}–${formatTime(block.end_time)}`}
                            </span>
                          )}
                        </button>
                      )
                    })}
                  </div>
                )
              })}
            </div>
          </div>
        </div>
      ) : (
        <div>
          <div className="grid grid-cols-7 border-b border-slate-200 bg-slate-50">
            {weekdays.map((day) => (
              <div key={day} className="py-2 text-center text-xs font-semibold text-slate-500">
                {day}
              </div>
            ))}
          </div>
          <div className="grid grid-cols-7 border-l border-t border-slate-200">
            {days.map((day) => {
              const dayBlocks = blocks.filter((block) => block.date === day)
              const total = dayBlocks.reduce((sum, block) => sum + block.minutes, 0)
              const inMonth = day.slice(0, 7) === cursor.slice(0, 7)
              const isToday = day === todayString()

              return (
                <div
                  key={day}
                  className={`min-h-[112px] border-b border-r border-slate-200 p-1.5 ${
                    inMonth ? 'bg-white' : 'bg-slate-50'
                  }`}
                >
                  <div className="flex items-center justify-between">
                    <span
                      className={`text-xs font-bold ${
                        isToday
                          ? 'flex h-5 w-5 items-center justify-center rounded-full bg-indigo-600 text-white'
                          : inMonth
                            ? 'text-slate-700'
                            : 'text-slate-300'
                      }`}
                    >
                      {Number(day.slice(8))}
                    </span>
                    {total > 0 && <span className="text-[10px] text-slate-400">{formatMinutes(total)}</span>}
                  </div>
                  <div className="mt-1 space-y-1">
                    {dayBlocks.map((block) => {
                      const palette = paletteForSubject(block.subject)
                      const width = Math.max(35, Math.min(100, Math.round((block.minutes / maxMinutes) * 100)))
                      return (
                        <button
                          key={block.id}
                          type="button"
                          onClick={() => block.source === 'log' && onEdit(block)}
                          title={`${formatTime(block.start_time)} - ${formatTime(block.end_time)} · ${block.subject} · ${block.title || formatMinutes(block.minutes)}`}
                          className={`block truncate rounded px-1.5 py-0.5 text-left text-[10px] font-medium text-white ${palette.bar} ${block.source === 'roadmap' ? 'cursor-default ring-1 ring-white/70' : ''}`}
                          style={{ width: `${width}%` }}
                        >
                          {formatTime(block.start_time)} {block.source === 'roadmap' ? block.title : block.subject}
                        </button>
                      )
                    })}
                  </div>
                </div>
              )
            })}
          </div>
        </div>
      )}

      {blocks.length === 0 && !error && (
        <p className="m-5 rounded-xl bg-amber-50 p-3 text-xs leading-relaxed text-amber-800">
          이 기간에는 시간 구간이 표시될 기록이 없어요. 공부 기록 또는 로드맵 목차에 시작·종료 시간을 입력하면 캘린더에 나타납니다.
        </p>
      )}
      <p className="px-5 pb-5 pt-1 text-xs text-slate-400">
        로드맵의 실제 공부 시간도 표시됩니다. 기록 막대를 클릭하면 해당 기록을 수정할 수 있어요.
      </p>
    </section>
  )
}
