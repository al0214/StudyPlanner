import { useState } from 'react'
import { Check, ListTodo, Trash2 } from 'lucide-react'
import { api } from '../api'
import { formatDate } from '../utils'

export default function TodoList({ date, todos, onChange, notify }) {
  const [title, setTitle] = useState('')
  const [adding, setAdding] = useState(false)

  const add = async (event) => {
    event.preventDefault()
    if (!title.trim()) return
    setAdding(true)
    try {
      await api.createTodo({ date, title: title.trim() })
      setTitle('')
      onChange()
      notify('할 일을 추가했어요.')
    } catch (error) {
      notify(error.message, 'error')
    } finally {
      setAdding(false)
    }
  }

  const toggle = async (todo) => {
    try {
      await api.updateTodo(todo.id, { done: !todo.done })
      onChange()
    } catch (error) {
      notify(error.message, 'error')
    }
  }

  const remove = async (todo) => {
    try {
      await api.deleteTodo(todo.id)
      onChange()
      notify('할 일을 삭제했어요.')
    } catch (error) {
      notify(error.message, 'error')
    }
  }

  const doneCount = todos.filter((todo) => todo.done).length
  const progress = todos.length ? Math.round((doneCount / todos.length) * 100) : 0

  return (
    <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
      <div className="mb-4 flex items-center justify-between">
        <div className="flex items-center gap-2">
          <ListTodo size={18} className="text-emerald-600" />
          <h2 className="text-lg font-bold text-slate-900">오늘의 공부 목표</h2>
        </div>
        <span className="rounded-full bg-emerald-50 px-2.5 py-1 text-xs font-semibold text-emerald-700">
          {doneCount}/{todos.length}
        </span>
      </div>
      <p className="mb-4 text-xs text-slate-400">{formatDate(date)}</p>

      <div className="mb-4 h-1.5 overflow-hidden rounded-full bg-slate-100">
        <div
          className="h-full rounded-full bg-emerald-500 transition-all duration-300"
          style={{ width: `${progress}%` }}
        />
      </div>

      <form onSubmit={add} className="mb-4 flex gap-2">
        <input
          type="text"
          maxLength={200}
          value={title}
          onChange={(event) => setTitle(event.target.value)}
          placeholder="예: 수학 오답노트 정리"
          className="min-w-0 flex-1 rounded-xl border border-slate-200 bg-white px-3 py-2.5 text-sm outline-none focus:border-emerald-400 focus:ring-2 focus:ring-emerald-100"
        />
        <button
          type="submit"
          disabled={adding}
          className="rounded-xl bg-emerald-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-emerald-700 disabled:opacity-60"
        >
          추가
        </button>
      </form>

      {todos.length === 0 ? (
        <p className="rounded-xl bg-slate-50 py-8 text-center text-sm text-slate-400">
          아직 목표가 없어요. 하나 추가해 보세요!
        </p>
      ) : (
        <ul className="space-y-2">
          {todos.map((todo) => (
            <li
              key={todo.id}
              className="group flex items-center gap-3 rounded-xl border border-slate-100 px-3 py-2.5 hover:bg-slate-50"
            >
              <button
                type="button"
                onClick={() => toggle(todo)}
                aria-label={todo.done ? '완료 취소' : '완료 처리'}
                className={`flex h-5 w-5 shrink-0 items-center justify-center rounded-md border transition ${
                  todo.done
                    ? 'border-emerald-500 bg-emerald-500 text-white'
                    : 'border-slate-300 text-transparent hover:border-emerald-400'
                }`}
              >
                <Check size={13} strokeWidth={3} />
              </button>
              <span
                className={`min-w-0 flex-1 break-words text-sm ${
                  todo.done ? 'text-slate-400 line-through' : 'text-slate-700'
                }`}
              >
                {todo.title}
              </span>
              <button
                type="button"
                onClick={() => remove(todo)}
                aria-label="삭제"
                className="text-slate-300 opacity-0 transition hover:text-rose-500 group-hover:opacity-100"
              >
                <Trash2 size={15} />
              </button>
            </li>
          ))}
        </ul>
      )}
    </section>
  )
}
