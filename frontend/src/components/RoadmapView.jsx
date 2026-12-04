import { useCallback, useEffect, useState } from 'react'
import {
  AlertTriangle,
  Check,
  ChevronDown,
  ChevronRight,
  CirclePlay,
  Flag,
  ListTree,
  Plus,
  Route,
  Trash2,
  X,
} from 'lucide-react'
import { api } from '../api'

const statusMeta = {
  done: { label: '완료', className: 'bg-emerald-50 text-emerald-700' },
  in_progress: { label: '진행 중', className: 'bg-indigo-50 text-indigo-700' },
  not_started: { label: '예정', className: 'bg-slate-100 text-slate-500' },
}

const interleaveRoadmapTasks = (tasks) => {
  const buckets = {
    math: [],
    ml: [],
    infrastructure: [],
  }

  for (const task of tasks) {
    const subject = (task.subject || '').trim().toLowerCase()
    if (subject === '수학') buckets.math.push(task)
    else if (subject === 'ml') buckets.ml.push(task)
    else if (subject === '인프라') buckets.infrastructure.push(task)
  }

  const order = ['math', 'ml', 'infrastructure']
  const interleaved = []
  while (order.some((key) => buckets[key].length > 0)) {
    for (const key of order) {
      const task = buckets[key].shift()
      if (task) interleaved.push(task)
    }
  }

  let next = 0
  return tasks.map((task) => {
    const subject = (task.subject || '').trim().toLowerCase()
    const isTarget = subject === '수학' || subject === 'ml' || subject === '인프라'
    return isTarget ? interleaved[next++] : task
  })
}

const formatDate = (value) => (value ? String(value).slice(0, 10) : '')
const formatDateTime = (value) => (value ? String(value).replace(' ', 'T').slice(0, 16) : '')
const formatDisplayedDateTime = (value) =>
  value ? String(value).replace('T', ' ').slice(0, 16) : ''

const period = (start, end) => {
  if (!start && !end) return '일정 미정'
  return `${formatDate(start) || '?'} → ${formatDate(end) || '?'}`
}

function TaskForm({ onCancel, onSubmit }) {
  const [form, setForm] = useState({
    tag: '',
    subject: '',
    title: '',
    scheduled_start: '',
    scheduled_end: '',
  })
  const set = (key, value) => setForm((current) => ({ ...current, [key]: value }))

  const submit = (event) => {
    event.preventDefault()
    if (!form.title.trim()) return
    onSubmit({
      tag: form.tag.trim() || null,
      subject: form.subject.trim() || null,
      title: form.title.trim(),
      scheduled_start: form.scheduled_start || null,
      scheduled_end: form.scheduled_end || null,
    })
  }

  return (
    <form onSubmit={submit} className="mb-4 rounded-xl border border-indigo-200 bg-indigo-50/40 p-3">
      <div className="mb-2 flex items-center justify-between">
        <p className="text-sm font-semibold text-indigo-700">로드맵 일정 추가</p>
        <button type="button" onClick={onCancel} className="rounded p-1 text-slate-400 hover:bg-white">
          <X size={14} />
        </button>
      </div>
      <div className="grid grid-cols-1 gap-2 sm:grid-cols-2 lg:grid-cols-4">
        <label className="block">
          <span className="mb-1 block text-[11px] font-semibold text-slate-600">태그</span>
          <input
            value={form.tag}
            onChange={(event) => set('tag', event.target.value)}
            placeholder="예: 🔢 수학"
            className="w-full rounded-lg border border-slate-200 bg-white px-2 py-1.5 text-sm outline-none focus:border-indigo-400"
          />
        </label>
        <label className="block">
          <span className="mb-1 block text-[11px] font-semibold text-slate-600">과목</span>
          <input
            value={form.subject}
            onChange={(event) => set('subject', event.target.value)}
            placeholder="예: 수학"
            className="w-full rounded-lg border border-slate-200 bg-white px-2 py-1.5 text-sm outline-none focus:border-indigo-400"
          />
        </label>
        <label className="block lg:col-span-2">
          <span className="mb-1 block text-[11px] font-semibold text-slate-600">제목</span>
          <input
            value={form.title}
            onChange={(event) => set('title', event.target.value)}
            placeholder="공부할 목표/교재"
            className="w-full rounded-lg border border-slate-200 bg-white px-2 py-1.5 text-sm outline-none focus:border-indigo-400"
          />
        </label>
        <label className="block">
          <span className="mb-1 block text-[11px] font-semibold text-slate-600">예정 시작</span>
          <input
            type="date"
            value={form.scheduled_start}
            onChange={(event) => set('scheduled_start', event.target.value)}
            className="w-full rounded-lg border border-slate-200 bg-white px-2 py-1.5 text-sm outline-none focus:border-indigo-400"
          />
        </label>
        <label className="block">
          <span className="mb-1 block text-[11px] font-semibold text-slate-600">예정 종료</span>
          <input
            type="date"
            value={form.scheduled_end}
            onChange={(event) => set('scheduled_end', event.target.value)}
            className="w-full rounded-lg border border-slate-200 bg-white px-2 py-1.5 text-sm outline-none focus:border-indigo-400"
          />
        </label>
      </div>
      <div className="mt-3 flex justify-end gap-2">
        <button
          type="button"
          onClick={onCancel}
          className="rounded-lg px-3 py-1.5 text-xs font-semibold text-slate-500 hover:bg-white"
        >
          취소
        </button>
        <button
          type="submit"
          className="flex items-center gap-1 rounded-lg bg-indigo-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-indigo-700"
        >
          <Check size={13} /> 추가
        </button>
      </div>
    </form>
  )
}

function ChildRowForm({ onSubmit, onCancel }) {
  const [form, setForm] = useState({ seq: '', title: '', start_time: '', end_time: '' })
  const set = (key, value) => setForm((current) => ({ ...current, [key]: value }))

  const submit = (event) => {
    event.preventDefault()
    if (!form.title.trim()) return
    onSubmit({
      seq: form.seq === '' ? null : Number(form.seq),
      title: form.title.trim(),
      start_time: form.start_time || null,
      end_time: form.end_time || null,
    })
  }

  return (
    <form onSubmit={submit} className="mt-2 rounded-lg border border-dashed border-indigo-200 bg-white p-2.5">
      <div className="grid grid-cols-1 gap-2 sm:grid-cols-4">
        <input
          type="number"
          value={form.seq}
          onChange={(event) => set('seq', event.target.value)}
          placeholder="순서"
          className="rounded-lg border border-slate-200 px-2 py-1.5 text-xs outline-none focus:border-indigo-400"
        />
        <input
          value={form.title}
          onChange={(event) => set('title', event.target.value)}
          placeholder="강의/목차 제목"
          className="rounded-lg border border-slate-200 px-2 py-1.5 text-xs outline-none focus:border-indigo-400 sm:col-span-3"
        />
        <label className="block text-[11px] text-slate-500">
          시작
          <input
            type="datetime-local"
            value={form.start_time}
            onChange={(event) => set('start_time', event.target.value)}
            className="mt-1 w-full rounded-lg border border-slate-200 px-2 py-1.5 text-xs outline-none focus:border-indigo-400"
          />
        </label>
        <label className="block text-[11px] text-slate-500">
          종료
          <input
            type="datetime-local"
            value={form.end_time}
            onChange={(event) => set('end_time', event.target.value)}
            className="mt-1 w-full rounded-lg border border-slate-200 px-2 py-1.5 text-xs outline-none focus:border-indigo-400"
          />
        </label>
        <div className="flex items-end gap-2 sm:col-span-2">
          <button
            type="submit"
            className="flex items-center gap-1 rounded-lg bg-indigo-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-indigo-700"
          >
            <Plus size={12} /> 목차 추가
          </button>
          <button
            type="button"
            onClick={onCancel}
            className="rounded-lg px-2 py-1.5 text-xs text-slate-500 hover:bg-slate-100"
          >
            취소
          </button>
        </div>
      </div>
    </form>
  )
}

function ChildPanel({ task, notify, onChanged }) {
  const [rows, setRows] = useState([])
  const [status, setStatus] = useState(null)
  const [adding, setAdding] = useState(false)
  const [error, setError] = useState('')

  const childDbId = task.child_db_id

  const load = useCallback(async () => {
    if (!childDbId) return
    try {
      const [nextRows, nextStatus] = await Promise.all([
        api.getChildRows(childDbId),
        api.getChildDbStatus(childDbId),
      ])
      setRows(nextRows)
      setStatus(nextStatus)
      setError('')
    } catch (err) {
      setError(err.message)
      notify(err.message, 'error')
    }
  }, [childDbId, notify])

  useEffect(() => {
    load()
  }, [load])

  const createDb = async () => {
    try {
      await api.createTaskChildDb(task.id, {})
      await onChanged()
    } catch (err) {
      notify(err.message, 'error')
    }
  }

  if (!childDbId) {
    return (
      <div className="mt-2 rounded-xl border border-dashed border-slate-300 bg-slate-50 p-3">
        <p className="mb-2 flex items-center gap-1.5 text-xs text-slate-500">
          <ListTree size={14} /> 연결된 강의/목차 DB가 없습니다.
        </p>
        <button
          type="button"
          onClick={createDb}
          className="flex items-center gap-1 rounded-lg bg-slate-900 px-3 py-1.5 text-xs font-semibold text-white hover:bg-slate-700"
        >
          <Plus size={12} /> 자식 DB 만들기
        </button>
      </div>
    )
  }

  const commit = async (rowId, payload) => {
    try {
      await api.updateChildRow(childDbId, rowId, payload)
      await load()
      await onChanged()
    } catch (err) {
      setError(err.message)
      notify(err.message, 'error')
    }
  }

  const addRow = async (payload) => {
    try {
      await api.createChildRow(childDbId, payload)
      setAdding(false)
      await load()
      await onChanged()
    } catch (err) {
      setError(err.message)
      notify(err.message, 'error')
    }
  }

  const removeRow = async (rowId) => {
    if (!window.confirm('이 목차 행을 삭제할까요?')) return
    try {
      await api.deleteChildRow(childDbId, rowId)
      await load()
      await onChanged()
    } catch (err) {
      setError(err.message)
      notify(err.message, 'error')
    }
  }

  return (
    <div className="mt-2 rounded-xl border border-slate-200 bg-slate-50/70 p-3">
      <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <ListTree size={15} className="text-indigo-600" />
          <span className="text-xs font-semibold text-slate-700">연결된 강의 목차</span>
          {status && (
            <span className="rounded-full bg-white px-2 py-0.5 text-[11px] text-slate-500">
              종료 입력 {status.filled_end}/{status.total}
            </span>
          )}
        </div>
        <button
          type="button"
          onClick={() => setAdding((value) => !value)}
          className="flex items-center gap-1 rounded-lg border border-slate-200 bg-white px-2.5 py-1 text-xs font-semibold text-slate-600 hover:border-indigo-300"
        >
          <Plus size={12} /> 목차 추가
        </button>
      </div>

      {error && (
        <div className="mb-2 flex items-start gap-2 rounded-lg border border-rose-200 bg-rose-50 px-2.5 py-2 text-xs text-rose-700">
          <AlertTriangle size={13} className="mt-0.5 shrink-0" />
          <span className="flex-1">{error}</span>
        </div>
      )}

      {rows.filter((row) => !row.done && !row.end_time).length === 0 ? (
        <p className="py-3 text-xs text-slate-400">
          {rows.length > 0 ? '모든 목차가 완료되었습니다.' : '목차를 추가하면 여기에 표시됩니다.'}
        </p>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full border-collapse text-xs">
            <thead>
              <tr className="border-b border-slate-200 text-left text-slate-400">
                <th className="px-2 py-1.5 font-semibold">순서</th>
                <th className="px-2 py-1.5 font-semibold">목차</th>
                <th className="px-2 py-1.5 font-semibold">시작</th>
                <th className="px-2 py-1.5 font-semibold">종료</th>
                <th className="px-2 py-1.5 font-semibold">완료</th>
                <th className="px-2 py-1.5" />
              </tr>
            </thead>
            <tbody>
              {rows.filter((row) => !row.done && !row.end_time).map((row) => (
                <tr key={row.id} className="border-b border-slate-100 bg-white/60">
                  <td className="px-2 py-1.5 text-slate-400">{row.seq ?? '-'}</td>
                  <td className="px-2 py-1.5 text-slate-700">{row.title}</td>
                  <td className="px-2 py-1.5">
                    <input
                      type="datetime-local"
                      defaultValue={formatDateTime(row.start_time)}
                      key={`s:${row.id}:${row.start_time}`}
                      onBlur={(event) =>
                        commit(row.id, { start_time: event.target.value || null })
                      }
                      className="rounded border border-transparent px-1 py-0.5 text-xs outline-none hover:border-slate-200 focus:border-indigo-400"
                    />
                  </td>
                  <td className="px-2 py-1.5">
                    <input
                      type="datetime-local"
                      defaultValue={formatDateTime(row.end_time)}
                      key={`e:${row.id}:${row.end_time}`}
                      onBlur={(event) =>
                        commit(row.id, { end_time: event.target.value || null })
                      }
                      className="rounded border border-transparent px-1 py-0.5 text-xs outline-none hover:border-slate-200 focus:border-indigo-400"
                    />
                  </td>
                  <td className="px-2 py-1.5">
                    <input
                      type="checkbox"
                      checked={Boolean(row.done)}
                      onChange={(event) => commit(row.id, { done: event.target.checked })}
                      className="h-3.5 w-3.5 accent-indigo-600"
                    />
                  </td>
                  <td className="px-2 py-1.5">
                    <button
                      type="button"
                      onClick={() => removeRow(row.id)}
                      className="rounded p-1 text-slate-300 hover:bg-rose-50 hover:text-rose-600"
                    >
                      <Trash2 size={12} />
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {adding && <ChildRowForm onSubmit={addRow} onCancel={() => setAdding(false)} />}

      <p className="mt-2 text-[11px] text-slate-400">
        모든 행의 종료 시간이 채워지면 메인 일정이 완료되고, 같은 태그의 다음 일정이 자동으로 시작됩니다.
      </p>
    </div>
  )
}

export default function RoadmapView({ notify, onChanged }) {
  const [tasks, setTasks] = useState([])
  const [error, setError] = useState('')
  const [adding, setAdding] = useState(false)
  const [expanded, setExpanded] = useState(null)
  const [loading, setLoading] = useState(true)

  const load = useCallback(async () => {
    try {
      setTasks(await api.getRoadmapTasks())
      setError('')
    } catch (err) {
      setError(err.message)
      notify(err.message, 'error')
    } finally {
      setLoading(false)
    }
  }, [notify])

  const reload = useCallback(async () => {
    await load()
    onChanged?.()
  }, [load, onChanged])

  useEffect(() => {
    load()
  }, [load])

  const createTask = async (payload) => {
    try {
      await api.createRoadmapTask(payload)
      setAdding(false)
      await reload()
      notify('로드맵 일정을 추가했어요.')
    } catch (err) {
      setError(err.message)
      notify(err.message, 'error')
    }
  }

  const action = async (fn, message) => {
    try {
      await fn()
      await reload()
      if (message) notify(message)
    } catch (err) {
      setError(err.message)
      notify(err.message, 'error')
    }
  }

  const removeTask = async (task) => {
    if (!window.confirm(`'${task.title}' 일정을 삭제할까요?`)) return
    await action(() => api.deleteRoadmapTask(task.id), '일정을 삭제했어요.')
  }

  const visibleTasks = interleaveRoadmapTasks(
    tasks.filter((task) => !task.done && task.status !== 'done'),
  )

  return (
    <section className="rounded-2xl border border-slate-200 bg-white shadow-sm">
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 p-5">
        <div className="flex items-center gap-2">
          <Route size={19} className="text-indigo-600" />
          <div>
            <h2 className="text-lg font-bold text-slate-900">메인 로드맵</h2>
            <p className="text-xs text-slate-400">
              진행 중·예정 일정 {visibleTasks.length}개 · 완료된 일정은 숨김
            </p>
          </div>
        </div>
        <button
          type="button"
          onClick={() => setAdding((value) => !value)}
          className="flex items-center gap-1.5 rounded-lg bg-slate-900 px-3 py-2 text-xs font-semibold text-white hover:bg-slate-700"
        >
          <Plus size={14} /> 일정 추가
        </button>
      </div>

      <div className="p-4">
        {error && (
          <div className="mb-3 flex items-start gap-2 rounded-xl border border-rose-200 bg-rose-50 px-3 py-2.5 text-sm text-rose-700">
            <AlertTriangle size={16} className="mt-0.5 shrink-0" />
            <span className="flex-1 text-xs">{error}</span>
            <button type="button" onClick={() => setError('')} className="rounded p-1 hover:bg-rose-100">
              <X size={14} />
            </button>
          </div>
        )}

        {adding && <TaskForm onSubmit={createTask} onCancel={() => setAdding(false)} />}

        {loading ? (
          <p className="py-12 text-center text-sm text-slate-400">불러오는 중...</p>
        ) : visibleTasks.length === 0 ? (
          <p className="py-12 text-center text-sm text-slate-400">
            표시할 미완료 로드맵 일정이 없습니다. 새 일정을 추가해 보세요.
          </p>
        ) : (
          <ul className="space-y-2">
            {visibleTasks.map((task, index) => {
              const meta = statusMeta[task.status] || statusMeta.not_started
              const isOpen = expanded === task.id
              return (
                <li key={task.id} className="rounded-xl border border-slate-200">
                  <div className="flex flex-wrap items-start gap-2 p-3">
                    <button
                      type="button"
                      onClick={() => setExpanded(isOpen ? null : task.id)}
                      className="mt-0.5 rounded p-0.5 text-slate-400 hover:bg-slate-100"
                    >
                      {isOpen ? <ChevronDown size={16} /> : <ChevronRight size={16} />}
                    </button>

                    <div className="min-w-0 flex-1">
                      <div className="flex flex-wrap items-center gap-1.5">
                        <span className="rounded-full bg-indigo-600 px-2 py-0.5 text-[11px] font-bold text-white">
                          {index + 1}
                        </span>
                        {task.tag && (
                          <span className="rounded-full bg-slate-100 px-2 py-0.5 text-[11px] font-semibold text-slate-600">
                            {task.tag}
                          </span>
                        )}
                        <span className={`rounded-full px-2 py-0.5 text-[11px] font-semibold ${meta.className}`}>
                          {meta.label}
                        </span>
                        {task.child_db_id && (
                          <span className="flex items-center gap-0.5 rounded-full bg-indigo-50 px-2 py-0.5 text-[11px] text-indigo-600">
                            <ListTree size={10} /> 목차 DB
                          </span>
                        )}
                      </div>
                      <p className={`mt-1 text-sm font-semibold ${task.done ? 'text-slate-400 line-through' : 'text-slate-800'}`}>
                        {task.title}
                      </p>
                      <div className="mt-0.5 space-y-0.5 text-[11px] text-slate-400">
                        <p>예정 {period(task.scheduled_start, task.scheduled_end)}</p>
                        {(task.actual_start || task.actual_end) && (
                          <p>실제 기간 {period(task.actual_start, task.actual_end)}</p>
                        )}
                        {task.child_last_end_time && (
                          <p className="font-medium text-indigo-600">
                            목차 마지막 종료 {formatDisplayedDateTime(task.child_last_end_time)}
                          </p>
                        )}
                      </div>
                    </div>

                    <div className="flex flex-wrap items-center gap-1">
                      {!task.actual_start && !task.done && (
                        <button
                          type="button"
                          onClick={() => action(() => api.startRoadmapTask(task.id), '일정을 시작했어요.')}
                          className="flex items-center gap-1 rounded-lg bg-indigo-50 px-2.5 py-1.5 text-[11px] font-semibold text-indigo-700 hover:bg-indigo-100"
                        >
                          <CirclePlay size={12} /> 시작
                        </button>
                      )}
                      {!task.done && (
                        <button
                          type="button"
                          onClick={() => action(() => api.finishRoadmapTask(task.id), '일정을 완료했어요.')}
                          className="flex items-center gap-1 rounded-lg bg-emerald-50 px-2.5 py-1.5 text-[11px] font-semibold text-emerald-700 hover:bg-emerald-100"
                        >
                          <Flag size={12} /> 완료
                        </button>
                      )}
                      <button
                        type="button"
                        onClick={() => removeTask(task)}
                        className="rounded-lg p-1.5 text-slate-300 hover:bg-rose-50 hover:text-rose-600"
                      >
                        <Trash2 size={13} />
                      </button>
                    </div>
                  </div>

                  {isOpen && <div className="px-3 pb-3"><ChildPanel task={task} notify={notify} onChanged={reload} /></div>}
                </li>
              )
            })}
          </ul>
        )}
      </div>
    </section>
  )
}
