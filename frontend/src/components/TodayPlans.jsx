import { useEffect, useState } from 'react'
import { CalendarCheck, Check, CirclePlay, Pencil, Trash2 } from 'lucide-react'
import { api } from '../api'
import { formatDate, formatMinutes, todayString } from '../utils'

const clockTime = (value) => (value ? String(value).split('T')[1]?.slice(0, 5) || '—' : '—')
const inputDateTime = (value) => (value ? String(value).replace(' ', 'T') : '')

const durationLabel = (plan, now) => {
  if (!plan.actual_start) return '—'
  const start = new Date(plan.actual_start).getTime()
  const end = plan.actual_end ? new Date(plan.actual_end).getTime() : now
  return formatMinutes(Math.max(plan.actual_end ? 1 : 0, Math.round((end - start) / 60000)))
}

const groupName = (plan) => {
  if (plan.kind === 'problem_solving') return '문제 풀이'
  return plan.subject === 'ML' ? '머신러닝' : plan.subject || '기타'
}

export default function TodayPlans({ date, version, onChanged }) {
  const [plans, setPlans] = useState([])
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(null)
  const [now, setNow] = useState(Date.now())
  const [editingPlan, setEditingPlan] = useState(null)
  const [editStart, setEditStart] = useState('')
  const [editEnd, setEditEnd] = useState('')

  useEffect(() => {
    let active = true
    api
      .getStudyPlans(date)
      .then((rows) => {
        if (active) {
          setPlans(rows)
          setError('')
        }
      })
      .catch((cause) => {
        if (active) setError(cause.message)
      })
    return () => {
      active = false
    }
  }, [date, version])

  useEffect(() => {
    if (!plans.some((plan) => plan.actual_start && !plan.actual_end)) return undefined
    const timer = window.setInterval(() => setNow(Date.now()), 30_000)
    return () => window.clearInterval(timer)
  }, [plans])

  const groups = plans.reduce((result, plan) => {
    const name = groupName(plan)
    if (!result[name]) result[name] = []
    result[name].push(plan)
    return result
  }, Object.create(null))
  const groupOrder = ['수학', '머신러닝', '인프라', '프로젝트', '문제 풀이']
  const orderedGroups = Object.entries(groups).sort(([a], [b]) => {
    if (a === '문제 풀이') return 1
    if (b === '문제 풀이') return -1
    const aIndex = groupOrder.indexOf(a)
    const bIndex = groupOrder.indexOf(b)
    if (aIndex < 0 && bIndex < 0) return a.localeCompare(b, 'ko')
    if (aIndex < 0) return 1
    if (bIndex < 0) return -1
    return aIndex - bIndex
  })

  const openTimeEditor = (plan) => {
    setEditingPlan(`${plan.kind}-${plan.id}`)
    setEditStart(inputDateTime(plan.actual_start))
    setEditEnd(inputDateTime(plan.actual_end))
    setError('')
  }

  const saveTimes = async (plan) => {
    setBusy(plan.id)
    try {
      const payload = {
        actual_start: editStart || null,
        actual_end: editEnd || null,
      }
      if (plan.kind === 'problem_solving') {
        await api.updateProblemSolvingPlanTimes(plan.id, payload)
      } else {
        await api.updateStudyPlanTimes(plan.id, payload)
      }
      setEditingPlan(null)
      await onChanged()
    } catch (cause) {
      setError(cause.message)
    } finally {
      setBusy(null)
    }
  }

  const run = async (plan, action) => {
    setBusy(plan.id)
    try {
      if (plan.kind === 'problem_solving') {
        if (action === 'start') await api.startProblemSolvingPlan(plan.id)
        else if (action === 'finish') await api.finishProblemSolvingPlan(plan.id)
        else await api.deleteProblemSolvingPlan(plan.id)
      } else if (action === 'start') await api.startStudyPlan(plan.id)
      else if (action === 'finish') await api.finishStudyPlan(plan.id)
      else await api.deleteStudyPlan(plan.id)
      await onChanged()
    } catch (cause) {
      setError(cause.message)
    } finally {
      setBusy(null)
    }
  }

  return (
    <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
      <div className="mb-4 flex items-center gap-2.5">
        <span className="rounded-xl bg-emerald-50 p-2 text-emerald-600">
          <CalendarCheck size={18} />
        </span>
        <div>
          <h2 className="text-sm font-bold text-slate-900">
            {date === todayString() ? '오늘 예정된 공부' : `${formatDate(date)} 예정된 공부`}
          </h2>
          <p className="text-[11px] text-slate-400">
            {plans.length}개 항목 · 시작/종료 버튼을 누른 시각이 실제 시간으로 저장됩니다
          </p>
        </div>
      </div>

      {error && <p className="mb-3 rounded-lg bg-rose-50 px-3 py-2 text-xs text-rose-700">{error}</p>}
      {plans.length === 0 ? (
        <p className="rounded-xl border border-dashed border-slate-200 px-3 py-6 text-center text-xs text-slate-400">
          예정된 공부가 없습니다. 공부 계획 탭이나 문제 풀이 추가하기에서 일정을 추가하세요.
        </p>
      ) : (
        <div className="grid w-full grid-cols-1 gap-3">
          {orderedGroups.map(([name, groupPlans]) => (
            <section
              key={name}
              className="min-w-0 rounded-xl border border-slate-200 bg-slate-50/70 p-3"
            >
              <div className="mb-1 flex items-center justify-between">
                <h3 className="text-xs font-bold text-slate-700">{name}</h3>
                <span className="rounded-full bg-white px-2 py-0.5 text-[10px] font-semibold text-slate-500">
                  {groupPlans.length}개
                </span>
              </div>
              <ul className="divide-y divide-slate-200/70">
                {groupPlans.map((plan) => {
                  const finished = Boolean(plan.actual_end)
                  const started = Boolean(plan.actual_start)
                  return (
                    <li key={`${plan.kind}-${plan.id}`} className="py-3">
                      <div className="flex items-start justify-between gap-2">
                        <div className="min-w-0">
                          <p className="truncate text-sm font-semibold text-slate-800">
                            {plan.kind !== 'problem_solving' && plan.seq ? `${plan.seq}. ` : ''}
                            {plan.child_title}
                          </p>
                          <p className="mt-0.5 truncate text-[10px] text-slate-500">
                            {plan.kind === 'problem_solving'
                              ? '문제 풀이 기록'
                              : `${plan.child_db_name} · ${plan.roadmap_title}`}
                          </p>
                        </div>
                        <div className="flex shrink-0 items-center gap-1">
                          {!started && !finished && date === todayString() && (
                            <button
                              type="button"
                              disabled={busy === plan.id}
                              onClick={() => run(plan, 'start')}
                              className="flex items-center gap-1 rounded-lg bg-indigo-50 px-2 py-1.5 text-[11px] font-semibold text-indigo-700 disabled:opacity-50"
                            >
                              <CirclePlay size={13} /> 시작
                            </button>
                          )}
                          {started && !finished && date === todayString() && (
                            <button
                              type="button"
                              disabled={busy === plan.id}
                              onClick={() => run(plan, 'finish')}
                              className="flex items-center gap-1 rounded-lg bg-emerald-50 px-2 py-1.5 text-[11px] font-semibold text-emerald-700 disabled:opacity-50"
                            >
                              <Check size={13} /> 종료
                            </button>
                          )}
                          {started && (
                            <button
                              type="button"
                              title="시작·종료 시각 수정"
                              disabled={busy === plan.id}
                              onClick={() => openTimeEditor(plan)}
                              className="rounded-lg p-1.5 text-slate-400 hover:bg-indigo-50 hover:text-indigo-600 disabled:opacity-50"
                            >
                              <Pencil size={13} />
                            </button>
                          )}
                          {finished && (
                            <span className="rounded-full bg-emerald-50 px-2 py-1 text-[10px] font-semibold text-emerald-700">
                              완료
                            </span>
                          )}
                          {!started && !finished && (
                            <button
                              type="button"
                              title="예정 취소"
                              disabled={busy === plan.id}
                              onClick={() => run(plan, 'delete')}
                              className="rounded-lg p-1.5 text-slate-300 hover:bg-rose-50 hover:text-rose-600 disabled:opacity-50"
                            >
                              <Trash2 size={13} />
                            </button>
                          )}
                        </div>
                      </div>
                      {plan.memo && (
                        <p className="mt-1 whitespace-pre-wrap text-xs text-slate-500">{plan.memo}</p>
                      )}
                      <div className="mt-2 grid grid-cols-3 gap-1 rounded-lg bg-white px-2 py-1.5 text-[10px]">
                        <div>
                          <p className="text-slate-400">시작</p>
                          <p className="font-semibold tabular-nums text-slate-700">
                            {clockTime(plan.actual_start)}
                          </p>
                        </div>
                        <div>
                          <p className="text-slate-400">종료</p>
                          <p className="font-semibold tabular-nums text-slate-700">
                            {clockTime(plan.actual_end)}
                          </p>
                        </div>
                        <div>
                          <p className="text-slate-400">공부 시간</p>
                          <p className="font-semibold tabular-nums text-indigo-700">
                            {durationLabel(plan, now)}
                          </p>
                        </div>
                      </div>
                      {editingPlan === `${plan.kind}-${plan.id}` && (
                        <div className="mt-2 rounded-lg border border-indigo-100 bg-white p-2.5">
                          <p className="mb-2 text-[11px] font-semibold text-slate-700">실제 시간 수정</p>
                          <div className="grid grid-cols-2 gap-2">
                            <label className="min-w-0 text-[10px] text-slate-500">
                              시작
                              <input
                                type="datetime-local"
                                step="any"
                                value={editStart}
                                onChange={(event) => setEditStart(event.target.value)}
                                className="mt-1 w-full rounded-md border border-slate-200 px-1.5 py-1 text-[11px] text-slate-700"
                              />
                            </label>
                            <label className="min-w-0 text-[10px] text-slate-500">
                              종료
                              <input
                                type="datetime-local"
                                step="any"
                                value={editEnd}
                                onChange={(event) => setEditEnd(event.target.value)}
                                className="mt-1 w-full rounded-md border border-slate-200 px-1.5 py-1 text-[11px] text-slate-700"
                              />
                            </label>
                          </div>
                          <p className="mt-1 text-[10px] text-slate-400">
                            초기화 후 저장하면 시작·종료 기록이 모두 지워집니다.
                          </p>
                          <div className="mt-2 flex justify-end gap-1.5">
                            <button
                              type="button"
                              onClick={() => {
                                setEditStart('')
                                setEditEnd('')
                              }}
                              className="mr-auto rounded-md px-2 py-1 text-[11px] font-medium text-rose-600 hover:bg-rose-50"
                            >
                              초기화
                            </button>
                            <button
                              type="button"
                              onClick={() => setEditingPlan(null)}
                              className="rounded-md px-2 py-1 text-[11px] font-medium text-slate-500 hover:bg-slate-100"
                            >
                              취소
                            </button>
                            <button
                              type="button"
                              disabled={busy === plan.id}
                              onClick={() => saveTimes(plan)}
                              className="rounded-md bg-indigo-600 px-2.5 py-1 text-[11px] font-semibold text-white disabled:opacity-50"
                            >
                              {busy === plan.id ? '저장 중…' : '저장'}
                            </button>
                          </div>
                        </div>
                      )}
                    </li>
                  )
                })}
              </ul>
            </section>
          ))}
        </div>
      )}
    </section>
  )
}
