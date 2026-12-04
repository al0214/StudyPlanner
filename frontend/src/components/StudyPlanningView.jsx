import { useCallback, useEffect, useMemo, useState } from 'react'
import { CalendarCheck, Check, ListTree, Plus, RefreshCw, Trash2 } from 'lucide-react'
import { api } from '../api'
import { todayString } from '../utils'

const subjectLabel = (task) => {
  const subject = task.subject || task.tag || '기타'
  return subject === 'ML' ? '머신러닝' : subject
}

export default function StudyPlanningView({ version, onChanged, notify }) {
  const [records, setRecords] = useState([])
  const [plans, setPlans] = useState([])
  const [selectedSubject, setSelectedSubject] = useState('')
  const [loading, setLoading] = useState(true)
  const [busyRow, setBusyRow] = useState(null)
  const [error, setError] = useState('')

  const load = useCallback(async () => {
    setLoading(true)
    try {
      const tasks = (await api.getRoadmapTasks()).filter(
        (task) => task.status === 'in_progress' && !task.done && task.child_db_id,
      )
      const [nextPlans, taskRecords] = await Promise.all([
        api.getStudyPlans(todayString()),
        Promise.all(
          tasks.map(async (task) => {
            const [childDb, rows] = await Promise.all([
              api.getTaskChildDb(task.id),
              api.getChildRows(task.child_db_id),
            ])
            return { task, childDb, rows }
          }),
        ),
      ])
      setRecords(taskRecords)
      setPlans(nextPlans)
      setSelectedSubject((current) => {
        const subjects = [...new Set(taskRecords.map(({ task }) => subjectLabel(task)))]
        return subjects.includes(current) ? current : subjects[0] || ''
      })
      setError('')
    } catch (cause) {
      setError(cause.message)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    load()
  }, [load, version])

  const subjects = useMemo(
    () => [...new Set(records.map(({ task }) => subjectLabel(task)))],
    [records],
  )
  const visibleRecords = records.filter(
    ({ task }) => subjectLabel(task) === selectedSubject,
  )
  const plansByRowId = new Map(plans.map((plan) => [plan.child_row_id, plan]))

  const schedule = async (row) => {
    setBusyRow(row.id)
    try {
      await api.createStudyPlan(row.id)
      await load()
      await onChanged()
      notify('오늘 공부 일정에 추가했어요.')
    } catch (cause) {
      setError(cause.message)
      notify(cause.message, 'error')
    } finally {
      setBusyRow(null)
    }
  }

  const cancelPlan = async (plan) => {
    setBusyRow(plan.child_row_id)
    try {
      await api.deleteStudyPlan(plan.id)
      await load()
      await onChanged()
      notify('오늘 공부 예정에서 취소했어요.')
    } catch (cause) {
      setError(cause.message)
      notify(cause.message, 'error')
    } finally {
      setBusyRow(null)
    }
  }

  return (
    <section className="rounded-2xl border border-slate-200 bg-white shadow-sm">
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 p-5">
        <div className="flex items-center gap-2.5">
          <span className="rounded-xl bg-emerald-50 p-2 text-emerald-600">
            <CalendarCheck size={18} />
          </span>
          <div>
            <h2 className="text-lg font-bold text-slate-900">오늘 공부 계획</h2>
            <p className="text-xs text-slate-400">
              진행 중인 로드맵의 연결 DB에서 목차를 골라 오늘 일정으로 지정하세요.
            </p>
          </div>
        </div>
        <button
          type="button"
          onClick={load}
          className="flex items-center gap-1 rounded-lg border border-slate-200 px-2.5 py-1.5 text-xs font-semibold text-slate-600 hover:bg-slate-50"
        >
          <RefreshCw size={12} /> 새로고침
        </button>
      </div>

      <div className="p-5">
        {error && <p className="mb-4 rounded-lg bg-rose-50 px-3 py-2 text-xs text-rose-700">{error}</p>}
        {subjects.length > 0 && (
          <div className="mb-4 flex flex-wrap gap-2">
            {subjects.map((subject) => (
              <button
                type="button"
                key={subject}
                onClick={() => setSelectedSubject(subject)}
                className={`rounded-full px-3 py-1.5 text-xs font-semibold ${
                  selectedSubject === subject
                    ? 'bg-indigo-600 text-white'
                    : 'bg-slate-100 text-slate-600 hover:bg-slate-200'
                }`}
              >
                {subject}
              </button>
            ))}
          </div>
        )}

        {loading ? (
          <p className="py-12 text-center text-sm text-slate-400">진행 중인 로드맵 DB를 불러오는 중...</p>
        ) : visibleRecords.length === 0 ? (
          <p className="rounded-xl border border-dashed border-slate-200 px-4 py-10 text-center text-sm text-slate-400">
            연결된 DB가 있는 진행 중인 로드맵이 없습니다.
          </p>
        ) : (
          <div className="space-y-4">
            {visibleRecords.map(({ task, childDb, rows }) => (
              <section key={task.id} className="overflow-hidden rounded-xl border border-slate-200">
                <div className="flex flex-wrap items-center justify-between gap-2 bg-slate-50 px-4 py-3">
                  <div className="min-w-0">
                    <p className="text-[11px] font-semibold text-indigo-600">{task.tag || task.subject}</p>
                    <p className="truncate text-sm font-bold text-slate-800">{childDb.name}</p>
                    <p className="truncate text-[11px] text-slate-400">{task.title}</p>
                  </div>
                  <span className="flex items-center gap-1 rounded-full bg-white px-2 py-1 text-[11px] text-slate-500">
                    <ListTree size={12} /> {rows.length}개 목차
                  </span>
                </div>

                <ul className="divide-y divide-slate-100">
                  {rows.filter((row) => !row.done && !row.end_time).map((row) => {
                    const plan = plansByRowId.get(row.id)
                    return (
                      <li key={row.id} className="flex flex-wrap items-center gap-3 px-4 py-2.5">
                        <div className="min-w-0 flex-1">
                          <p className="text-xs font-medium text-slate-700">
                            {row.seq ? `${row.seq}. ` : ''}{row.title}
                          </p>
                        </div>
                        {plan ? (
                          <div className="flex items-center gap-2">
                            <span className="flex items-center gap-1 rounded-full bg-emerald-50 px-2.5 py-1 text-[11px] font-semibold text-emerald-700">
                              <Check size={11} /> 예정 완료
                            </span>
                            <button
                              type="button"
                              disabled={busyRow === row.id}
                              onClick={() => cancelPlan(plan)}
                              className="flex items-center gap-1 rounded-lg border border-rose-200 px-2.5 py-1.5 text-[11px] font-semibold text-rose-600 hover:bg-rose-50 disabled:opacity-50"
                            >
                              <Trash2 size={11} /> 예정 취소하기
                            </button>
                          </div>
                        ) : (
                          <button
                            type="button"
                            disabled={busyRow === row.id}
                            onClick={() => schedule(row)}
                            className="flex items-center gap-1 rounded-lg bg-indigo-50 px-2.5 py-1.5 text-[11px] font-semibold text-indigo-700 hover:bg-indigo-100 disabled:opacity-50"
                          >
                            <Plus size={12} /> 예정하기
                          </button>
                        )}
                      </li>
                    )
                  })}
                </ul>
              </section>
            ))}
          </div>
        )}
      </div>
    </section>
  )
}
