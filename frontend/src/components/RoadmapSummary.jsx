import { useEffect, useState } from 'react'
import { ArrowRight, ListTree, Route } from 'lucide-react'
import { api } from '../api'

const formatDate = (value) => (value ? String(value).slice(0, 10) : '')

const period = (start, end) => {
  if (!start && !end) return '일정 미정'
  return `${formatDate(start) || '?'} → ${formatDate(end) || '?'}`
}

function TaskCard({ task, active }) {
  const rows = task.child_rows || []
  const filled = rows.filter((row) => row.end_time).length
  const percent = rows.length ? Math.round((filled / rows.length) * 100) : 0

  return (
    <div className="rounded-xl border border-slate-200 bg-slate-50/60 p-3">
      <div className="flex flex-wrap items-center gap-1.5">
        {task.tag && (
          <span className="rounded-full bg-white px-2 py-0.5 text-[11px] font-semibold text-slate-600">
            {task.tag}
          </span>
        )}
        <span
          className={`rounded-full px-2 py-0.5 text-[11px] font-semibold ${
            active ? 'bg-indigo-100 text-indigo-700' : 'bg-slate-200 text-slate-600'
          }`}
        >
          {active ? '진행 중' : '다음 예정'}
        </span>
      </div>

      <p className="mt-1.5 text-sm font-semibold text-slate-800">{task.title}</p>
      <p className="mt-0.5 text-[11px] text-slate-400">
        실제 {period(task.actual_start, task.actual_end)}
      </p>

      {rows.length > 0 ? (
        <div className="mt-2">
          <div className="flex items-center justify-between text-[11px] text-slate-500">
            <span className="flex items-center gap-1">
              <ListTree size={11} /> 강의 목차
            </span>
            <span>
              {filled}/{rows.length} · {percent}%
            </span>
          </div>
          <div className="mt-1 h-1.5 overflow-hidden rounded-full bg-slate-200">
            <div
              className="h-full rounded-full bg-indigo-500 transition-all"
              style={{ width: `${percent}%` }}
            />
          </div>
        </div>
      ) : (
        <p className="mt-2 text-[11px] text-slate-400">연결된 강의 목차가 없습니다.</p>
      )}
    </div>
  )
}

export default function RoadmapSummary({ onOpen, version }) {
  const [tasks, setTasks] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    let cancelled = false
    setLoading(true)
    api
      .getRoadmapOptions()
      .then((rows) => {
        if (cancelled) return
        setTasks(rows)
        setError('')
      })
      .catch((err) => {
        if (!cancelled) setError(err.message)
      })
      .finally(() => {
        if (!cancelled) setLoading(false)
      })
    return () => {
      cancelled = true
    }
  }, [version])

  const active = tasks.filter((task) => task.status === 'in_progress' && !task.done)
  const upcoming = tasks.filter((task) => task.status === 'not_started' && !task.done)
  const visible = active.length ? active : upcoming.slice(0, 1)
  const isActive = active.length > 0

  return (
    <section className="rounded-2xl border border-indigo-100 bg-white p-5 shadow-sm">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2.5">
          <span className="rounded-xl bg-indigo-50 p-2 text-indigo-600">
            <Route size={18} />
          </span>
          <div>
            <h2 className="text-sm font-bold text-slate-900">지금 진행 중인 로드맵</h2>
            <p className="text-[11px] text-slate-400">
              {loading
                ? '불러오는 중...'
                : isActive
                  ? `${active.length}개 일정을 진행하고 있어요`
                  : '아직 시작한 일정이 없어요'}
            </p>
          </div>
        </div>
        <button
          type="button"
          onClick={onOpen}
          className="flex items-center gap-1 rounded-lg border border-slate-200 px-2.5 py-1.5 text-[11px] font-semibold text-slate-600 hover:border-indigo-300 hover:text-indigo-700"
        >
          전체 로드맵 <ArrowRight size={12} />
        </button>
      </div>

      {error && (
        <p className="mt-3 rounded-lg bg-rose-50 px-3 py-2 text-xs text-rose-700">{error}</p>
      )}

      {!loading && !error && visible.length === 0 && (
        <p className="mt-4 rounded-xl border border-dashed border-slate-200 px-3 py-6 text-center text-xs text-slate-400">
          진행 중이거나 예정된 로드맵이 없습니다.
        </p>
      )}

      {visible.length > 0 && (
        <div className="mt-4 grid grid-cols-1 gap-2 sm:grid-cols-2">
          {visible.map((task) => (
            <TaskCard key={task.id} task={task} active={isActive} />
          ))}
        </div>
      )}
    </section>
  )
}
