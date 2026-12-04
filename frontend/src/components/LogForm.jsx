import { useEffect, useState } from 'react'
import { Check, Pencil, Plus, RotateCcw } from 'lucide-react'
import { api } from '../api'
import { durationMinutes, formatTime } from '../utils'

const subjects = ['국어', '수학', '영어', '코딩', '독서']

export default function LogForm({
  date,
  editing,
  onSaved,
  onPlanAdded,
  onCancelEdit,
  notify,
  roadmapVersion = 0,
}) {
  const [form, setForm] = useState({
    date,
    subject: '',
    minutes: '',
    memo: '',
    start_time: '',
    end_time: '',
    roadmap_task_id: '',
    child_row_id: '',
  })
  const [saving, setSaving] = useState(false)
  const [options, setOptions] = useState([])
  const [activeMode, setActiveMode] = useState('study')
  const [problemPlan, setProblemPlan] = useState({ title: '', memo: '' })

  useEffect(() => {
    api
      .getRoadmapOptions()
      .then(setOptions)
      .catch(() => setOptions([]))
  }, [roadmapVersion])

  useEffect(() => {
    if (editing) {
      setActiveMode('study')
      setForm({
        date: editing.date,
        subject: editing.subject,
        minutes: String(editing.minutes),
        memo: editing.memo || '',
        start_time: formatTime(editing.start_time),
        end_time: formatTime(editing.end_time),
        roadmap_task_id: editing.roadmap_task_id ?? '',
        child_row_id: editing.child_row_id ?? '',
      })
    } else {
      setForm({
        date,
        subject: '',
        minutes: '',
        memo: '',
        start_time: '',
        end_time: '',
        roadmap_task_id: '',
        child_row_id: '',
      })
    }
  }, [editing, date])

  const set = (key, value) => setForm((current) => ({ ...current, [key]: value }))
  const setProblemPlanField = (key, value) =>
    setProblemPlan((current) => ({ ...current, [key]: value }))

  const addProblemPlan = async (event) => {
    event.preventDefault()
    if (!problemPlan.title.trim()) {
      notify('문제 풀이 제목을 입력해 주세요.', 'error')
      return
    }
    setSaving(true)
    try {
      await api.createProblemSolvingPlan({
        title: problemPlan.title.trim(),
        memo: problemPlan.memo.trim(),
      })
      setProblemPlan({ title: '', memo: '' })
      setActiveMode('study')
      await (onPlanAdded || onSaved)()
      notify('문제 풀이를 오늘 공부 예정에 추가했어요.')
    } catch (error) {
      notify(error.message, 'error')
    } finally {
      setSaving(false)
    }
  }

  const selectedTask = options.find((task) => task.id === Number(form.roadmap_task_id))
  const childRows = selectedTask?.child_rows ?? []
  const availableTasks = options.filter(
    (task) =>
      (task.status === 'in_progress' && !task.done) ||
      task.id === editing?.roadmap_task_id,
  )

  const selectTask = (value) => {
    const task = options.find((item) => item.id === Number(value))
    setForm((current) => ({
      ...current,
      roadmap_task_id: value,
      child_row_id: '',
      subject: task ? task.title.slice(0, 100) : current.subject,
    }))
  }

  useEffect(() => {
    const minutes = durationMinutes(form.start_time, form.end_time)
    if (minutes > 0 && !form.minutes) set('minutes', String(minutes))
  }, [form.start_time, form.end_time])

  const submit = async (event) => {
    event.preventDefault()
    const payload = {
      date: form.date,
      subject: form.subject.trim(),
      minutes: Number(form.minutes),
      memo: form.memo.trim(),
      start_time: form.start_time || null,
      end_time: form.end_time || null,
      roadmap_task_id: form.roadmap_task_id ? Number(form.roadmap_task_id) : null,
      child_row_id: form.child_row_id ? Number(form.child_row_id) : null,
    }

    if (!payload.subject || !Number.isFinite(payload.minutes) || payload.minutes <= 0) {
      notify('과목과 공부 시간을 입력해 주세요.', 'error')
      return
    }
    if ((!form.start_time) !== (!form.end_time)) {
      notify('시작 시간과 종료 시간을 함께 입력해 주세요.', 'error')
      return
    }
    if (form.start_time && form.end_time <= form.start_time) {
      notify('종료 시간은 시작 시간보다 이후여야 합니다.', 'error')
      return
    }

    setSaving(true)
    try {
      if (editing) await api.updateLog(editing.id, payload)
      else await api.createLog(payload)
      notify(editing ? '기록을 수정했어요.' : '공부 기록을 저장했어요!')
      setForm({
        date: form.date,
        subject: '',
        minutes: '',
        memo: '',
        start_time: '',
        end_time: '',
        roadmap_task_id: '',
        child_row_id: '',
      })
      onSaved()
    } catch (error) {
      notify(error.message, 'error')
    } finally {
      setSaving(false)
    }
  }

  return (
    <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
      <div className="mb-5 grid grid-cols-[minmax(0,1fr)_auto] items-start gap-3">
        <div className="min-w-0">
          <h2 className="text-lg font-bold text-slate-900">
            {editing ? '기록 수정하기' : '공부 기록하기'}
          </h2>
          <p className="mt-1 text-sm text-slate-500">
            {activeMode === 'study' ? '오늘 무엇을 공부했나요?' : '문제 풀이를 오늘 공부 예정에 추가합니다.'}
          </p>
        </div>
        {!editing && (
          <div className="shrink-0 justify-self-end flex rounded-lg bg-slate-100 p-0.5" role="tablist" aria-label="기록 유형">
            {[
              { key: 'study', label: '공부 기록' },
              { key: 'problem', label: '문제 풀이 기록' },
            ].map((mode) => (
              <button
                key={mode.key}
                type="button"
                role="tab"
                aria-selected={activeMode === mode.key}
                onClick={() => setActiveMode(mode.key)}
                className={`rounded-md px-2 py-1.5 text-[10px] font-semibold transition ${
                  activeMode === mode.key
                    ? 'bg-white text-indigo-700 shadow-sm'
                    : 'text-slate-500 hover:text-slate-700'
                }`}
              >
                {mode.label}
              </button>
            ))}
          </div>
        )}
        {editing && (
          <button
            type="button"
            onClick={onCancelEdit}
            className="flex items-center gap-1 rounded-lg px-2.5 py-1.5 text-sm text-slate-500 hover:bg-slate-100"
          >
            <RotateCcw size={14} /> 취소
          </button>
        )}
      </div>

      <form
        onSubmit={activeMode === 'study' ? submit : addProblemPlan}
        className="space-y-4"
      >
        {activeMode === 'study' ? (
          <>
        <div className="grid grid-cols-2 gap-3">
          <label className="block">
            <span className="mb-1.5 block text-xs font-semibold text-slate-600">날짜</span>
            <input
              type="date"
              value={form.date}
              onChange={(event) => set('date', event.target.value)}
              className="w-full rounded-xl border border-slate-200 bg-white px-3 py-2.5 text-sm outline-none focus:border-indigo-400 focus:ring-2 focus:ring-indigo-100"
            />
          </label>
          <label className="block">
            <span className="mb-1.5 block text-xs font-semibold text-slate-600">공부 시간 (분)</span>
            <input
              type="number"
              min="1"
              max="1440"
              placeholder="예: 45"
              value={form.minutes}
              onChange={(event) => set('minutes', event.target.value)}
              className="w-full rounded-xl border border-slate-200 bg-white px-3 py-2.5 text-sm outline-none focus:border-indigo-400 focus:ring-2 focus:ring-indigo-100"
            />
          </label>
        </div>

        <div className="grid grid-cols-2 gap-3">
          <label className="block">
            <span className="mb-1.5 block text-xs font-semibold text-slate-600">시작 시간 (선택)</span>
            <input
              type="time"
              value={form.start_time}
              onChange={(event) => set('start_time', event.target.value)}
              className="w-full rounded-xl border border-slate-200 bg-white px-3 py-2.5 text-sm outline-none focus:border-indigo-400 focus:ring-2 focus:ring-indigo-100"
            />
          </label>
          <label className="block">
            <span className="mb-1.5 block text-xs font-semibold text-slate-600">종료 시간 (선택)</span>
            <input
              type="time"
              value={form.end_time}
              onChange={(event) => set('end_time', event.target.value)}
              className="w-full rounded-xl border border-slate-200 bg-white px-3 py-2.5 text-sm outline-none focus:border-indigo-400 focus:ring-2 focus:ring-indigo-100"
            />
          </label>
        </div>
        <p className="-mt-2 text-xs text-slate-400">
          시간을 입력하면 캘린더에 공부 구간으로 표시되고, 공부 시간은 자동으로 채워집니다.
        </p>

        <div className="rounded-xl border border-slate-200 bg-slate-50/70 p-3">
          <div className="mb-2 flex items-center justify-between">
            <span className="text-xs font-semibold text-slate-600">어디서 공부했나요? (선택)</span>
            {selectedTask && (
              <span className="text-[11px] text-slate-400">
                {selectedTask.tag || '태그 없음'}
              </span>
            )}
          </div>
          <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
            <select
              value={form.roadmap_task_id}
              onChange={(event) => selectTask(event.target.value)}
              className="w-full rounded-lg border border-slate-200 bg-white px-2.5 py-2 text-sm outline-none focus:border-indigo-400"
            >
              <option value="">로드맵 일정 선택 안 함</option>
              {availableTasks.map((task) => (
                <option key={task.id} value={task.id}>
                  {task.tag ? `${task.tag} · ` : ''}
                  {task.title}
                  {task.done ? ' (완료)' : ''}
                </option>
              ))}
            </select>
            <select
              value={form.child_row_id}
              onChange={(event) => set('child_row_id', event.target.value)}
              disabled={!selectedTask || childRows.length === 0}
              className="w-full rounded-lg border border-slate-200 bg-white px-2.5 py-2 text-sm outline-none focus:border-indigo-400 disabled:bg-slate-100 disabled:text-slate-400"
            >
              <option value="">
                {selectedTask
                  ? childRows.length
                    ? '세부 목차 선택 안 함'
                    : '연결된 세부 목차 없음'
                  : '먼저 로드맵 일정을 선택하세요'}
              </option>
              {childRows.map((row) => (
                <option key={row.id} value={row.id}>
                  {row.seq ? `${row.seq}. ` : ''}
                  {row.title}
                  {row.end_time ? ' ✓' : ''}
                </option>
              ))}
            </select>
          </div>
          <p className="mt-2 text-[11px] text-slate-400">
            선택한 위치는 기록에 저장되어 나중에 어느 일정에서 공부했는지 확인할 수 있어요.
          </p>
        </div>

        <div>
          <span className="mb-1.5 block text-xs font-semibold text-slate-600">과목</span>
          <input
            type="text"
            maxLength={100}
            placeholder="과목 또는 주제를 입력하세요"
            value={form.subject}
            onChange={(event) => set('subject', event.target.value)}
            className="w-full rounded-xl border border-slate-200 bg-white px-3 py-2.5 text-sm outline-none focus:border-indigo-400 focus:ring-2 focus:ring-indigo-100"
          />
          <div className="mt-2 flex flex-wrap gap-1.5">
            {subjects.map((subject) => (
              <button
                key={subject}
                type="button"
                onClick={() => set('subject', subject)}
                className={`rounded-full px-2.5 py-1 text-xs font-medium transition ${
                  form.subject === subject
                    ? 'bg-indigo-600 text-white'
                    : 'bg-slate-100 text-slate-600 hover:bg-slate-200'
                }`}
              >
                {subject}
              </button>
            ))}
          </div>
        </div>

        <label className="block">
          <span className="mb-1.5 block text-xs font-semibold text-slate-600">메모</span>
          <textarea
            rows={2}
            maxLength={1000}
            placeholder="공부한 내용을 간단히 적어보세요"
            value={form.memo}
            onChange={(event) => set('memo', event.target.value)}
            className="w-full resize-none rounded-xl border border-slate-200 bg-white px-3 py-2.5 text-sm outline-none focus:border-indigo-400 focus:ring-2 focus:ring-indigo-100"
          />
        </label>
          </>
        ) : (
          <>
            <label className="block">
              <span className="mb-1.5 block text-xs font-semibold text-slate-600">문제 풀이 제목</span>
              <input
                type="text"
                maxLength={200}
                required
                value={problemPlan.title}
                onChange={(event) => setProblemPlanField('title', event.target.value)}
                placeholder="예: 이차함수 문제 1~10번"
                className="w-full rounded-xl border border-slate-200 bg-white px-3 py-2.5 text-sm outline-none focus:border-amber-400 focus:ring-2 focus:ring-amber-100"
              />
            </label>
            <label className="block">
              <span className="mb-1.5 block text-xs font-semibold text-slate-600">메모</span>
              <textarea
                rows={4}
                maxLength={1000}
                value={problemPlan.memo}
                onChange={(event) => setProblemPlanField('memo', event.target.value)}
                placeholder="풀 문제 범위나 참고할 내용을 적어주세요."
                className="w-full resize-y rounded-xl border border-slate-200 bg-white px-3 py-2.5 text-sm outline-none focus:border-amber-400 focus:ring-2 focus:ring-amber-100"
              />
            </label>
          </>
        )}

        <button
          type="submit"
          disabled={saving}
          className="flex w-full items-center justify-center gap-2 rounded-xl bg-indigo-600 px-4 py-3 text-sm font-semibold text-white shadow-sm transition hover:bg-indigo-700 disabled:opacity-60"
        >
          {editing ? <Pencil size={16} /> : <Plus size={16} />}
          {saving
            ? activeMode === 'study' ? '저장 중...' : '추가 중...'
            : editing
              ? '수정 완료'
              : activeMode === 'study'
                ? '기록 추가하기'
                : '문제 풀이 추가하기'}
          {!saving && <Check size={16} className="opacity-60" />}
        </button>
      </form>
    </section>
  )
}
