import { useCallback, useEffect, useMemo, useState } from 'react'
import {
  AlertTriangle,
  Check,
  ChevronDown,
  ChevronRight,
  Database,
  LayoutGrid,
  Plus,
  ShieldCheck,
  Table2,
  Trash2,
  X,
} from 'lucide-react'
import { api } from '../api'

const isBoolean = (type) => /BOOL/i.test(type)
const isInteger = (type) => /INT/i.test(type) && !/BOOL/i.test(type)
const isReal = (type) => /REAL|FLOAT|DOUBLE|NUMERIC|DECIMAL/i.test(type)
const isDate = (type) => /^DATE$/i.test(type)
const isTime = (type) => /^TIME$/i.test(type)
const isDateTime = (type) => /DATETIME|TIMESTAMP/i.test(type)

const shortType = (type) => {
  if (isBoolean(type)) return '체크'
  if (isInteger(type)) return '정수'
  if (isReal(type)) return '숫자'
  if (isDateTime(type)) return '날짜+시간'
  if (isDate(type)) return '날짜'
  if (isTime(type)) return '시간'
  return '텍스트'
}

const toInputValue = (type, value) => {
  if (value === null || value === undefined) return ''
  if (isTime(type)) return String(value).slice(0, 5)
  if (isDateTime(type)) return String(value).replace(' ', 'T').slice(0, 16)
  return String(value)
}

function CellEditor({ column, value, onCommit }) {
  const type = column.type || ''
  const common =
    'w-full min-w-[7rem] rounded border border-transparent px-1.5 py-1 text-sm outline-none hover:border-slate-200 focus:border-indigo-400 focus:bg-white'

  if (isBoolean(type)) {
    return (
      <input
        type="checkbox"
        checked={Boolean(value)}
        onChange={(event) => onCommit(event.target.checked ? 1 : 0)}
        className="h-4 w-4 accent-indigo-600"
      />
    )
  }

  // 로드맵 상태는 자유 입력이 아니라 고정된 선택지로 편집한다.
  // 기존 데이터에 다른 상태값이 있으면 선택지에 포함해 값이 사라지지 않게 한다.
  if (column.name === 'status') {
    const options = [
      ['not_started', '예정'],
      ['in_progress', '진행 중'],
      ['done', '완료'],
    ]
    const current = value == null ? '' : String(value)
    if (current && !options.some(([option]) => option === current)) {
      options.unshift([current, current])
    }
    return (
      <select
        value={current}
        onChange={(event) => onCommit(event.target.value || null)}
        className="w-full min-w-[7rem] rounded border border-slate-200 bg-white px-2 py-1.5 text-sm outline-none focus:border-indigo-400"
        aria-label="상태 선택"
      >
        <option value="">상태 선택</option>
        {options.map(([option, label]) => (
          <option key={option} value={option}>{label}</option>
        ))}
      </select>
    )
  }

  const inputType = isInteger(type) || isReal(type)
    ? 'number'
    : isDate(type)
      ? 'date'
      : isTime(type)
        ? 'time'
        : isDateTime(type)
          ? 'datetime-local'
          : 'text'

  return (
    <input
      type={inputType}
      step={isReal(type) ? 'any' : undefined}
      defaultValue={toInputValue(type, value)}
      key={`${column.name}:${value ?? ''}`}
      onBlur={(event) => {
        const next = event.target.value
        const current = toInputValue(type, value)
        if (next !== current) onCommit(next === '' ? null : next)
      }}
      onKeyDown={(event) => {
        if (event.key === 'Enter') event.currentTarget.blur()
      }}
      className={common}
    />
  )
}

function NewRowForm({ columns, onSubmit, onCancel }) {
  const editable = useMemo(
    () => columns.filter((column) => !(column.primary_key && isInteger(column.type))),
    [columns],
  )
  const [values, setValues] = useState({})

  const set = (name, value) => setValues((current) => ({ ...current, [name]: value }))

  const submit = (event) => {
    event.preventDefault()
    const payload = {}
    editable.forEach((column) => {
      const value = values[column.name]
      if (value === undefined || value === '') return
      payload[column.name] = value
    })
    onSubmit(payload)
  }

  return (
    <form onSubmit={submit} className="mb-3 rounded-xl border border-indigo-200 bg-indigo-50/40 p-3">
      <div className="mb-2 flex items-center justify-between">
        <p className="text-sm font-semibold text-indigo-700">새 행 추가</p>
        <button type="button" onClick={onCancel} className="rounded p-1 text-slate-400 hover:bg-white">
          <X size={14} />
        </button>
      </div>
      <div className="grid grid-cols-1 gap-2 sm:grid-cols-2 lg:grid-cols-3">
        {editable.map((column) => (
          <label key={column.name} className="block">
            <span className="mb-1 block text-[11px] font-semibold text-slate-600">
              {column.name}
              <span className="ml-1 font-normal text-slate-400">{shortType(column.type)}</span>
            </span>
            {isBoolean(column.type) ? (
              <input
                type="checkbox"
                checked={Boolean(values[column.name])}
                onChange={(event) => set(column.name, event.target.checked ? 1 : 0)}
                className="h-4 w-4 accent-indigo-600"
              />
            ) : (
              <input
                type={
                  isInteger(column.type) || isReal(column.type)
                    ? 'number'
                    : isDate(column.type)
                      ? 'date'
                      : isTime(column.type)
                        ? 'time'
                        : isDateTime(column.type)
                          ? 'datetime-local'
                          : 'text'
                }
                step={isReal(column.type) ? 'any' : undefined}
                value={values[column.name] ?? ''}
                onChange={(event) => set(column.name, event.target.value)}
                className="w-full rounded-lg border border-slate-200 bg-white px-2 py-1.5 text-sm outline-none focus:border-indigo-400"
              />
            )}
          </label>
        ))}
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

const LEGACY_TABLES = new Set(['db_tables', 'db_columns', 'db_rows'])
const ROADMAP_CARD_FIELDS = [
  'tag',
  'subject',
  'title',
  'scheduled_start',
  'scheduled_end',
  'actual_start',
  'actual_end',
  'done',
  'status',
]
const COMMON_CARD_FIELDS = [
  'title',
  'name',
  'subject',
  'tag',
  'date',
  'scheduled_date',
  'start_time',
  'actual_start',
  'end_time',
  'actual_end',
  'minutes',
  'done',
  'status',
  'memo',
  'content',
  'task',
]

function RoadmapTaskCards({ columns, rows, onCommit }) {
  const [collapsed, setCollapsed] = useState({})
  const mainColumns = ROADMAP_CARD_FIELDS
    .map((name) => columns.find((column) => column.name === name))
    .filter(Boolean)
  const otherColumns = columns.filter(
    (column) => !ROADMAP_CARD_FIELDS.includes(column.name) && !column.primary_key,
  )

  return (
    <div className="space-y-3">
      {rows.map((row) => {
        const isCollapsed = collapsed[row._rowid] !== false
        return (
        <article key={row._rowid} className="overflow-hidden rounded-xl border border-slate-200 bg-white">
          <div className="flex flex-wrap items-start justify-between gap-3 border-b border-slate-100 bg-slate-50/70 px-4 py-3">
            <button
              type="button"
              aria-expanded={!isCollapsed}
              onClick={() => setCollapsed((current) => ({
                ...current,
                [row._rowid]: current[row._rowid] === false,
              }))}
              className="flex min-w-0 flex-1 items-start gap-3 text-left"
              title={isCollapsed ? '카드 펼치기' : '카드 접기'}
            >
              {isCollapsed
                ? <ChevronRight size={16} className="mt-1 shrink-0 text-slate-400" />
                : <ChevronDown size={16} className="mt-1 shrink-0 text-slate-400" />}
              <span className="mt-0.5 rounded-lg bg-indigo-600 px-2 py-1 text-xs font-bold text-white">
                #{row.id ?? row._rowid}
              </span>
              <div className="min-w-0 flex-1">
                {row.tag && (
                  <span className="mb-1 inline-block rounded-full bg-white px-2 py-0.5 text-[11px] font-semibold text-slate-600">
                    {row.tag}
                  </span>
                )}
                <p className="break-words text-sm font-bold text-slate-800">
                  {row.title || '(제목 없음)'}
                </p>
              </div>
            </button>
            <span className={`rounded-full px-2.5 py-1 text-[11px] font-semibold ${
              row.done || row.status === 'done'
                ? 'bg-emerald-50 text-emerald-700'
                : row.status === 'in_progress'
                  ? 'bg-indigo-50 text-indigo-700'
                  : 'bg-slate-100 text-slate-500'
            }`}>
              {row.done || row.status === 'done'
              ? '완료'
                  : row.status === 'in_progress'
                    ? '진행 중'
                    : '예정'}
            </span>
          </div>

          {!isCollapsed && <>
          <div className="grid grid-cols-1 gap-x-5 gap-y-3 p-4 sm:grid-cols-2 lg:grid-cols-3">
            {mainColumns.map((column) => (
              <label key={column.name} className={column.name === 'title' ? 'sm:col-span-2 lg:col-span-3' : ''}>
                <span className="mb-1 block text-[11px] font-semibold text-slate-500">
                  {column.name === 'scheduled_start' ? '예정 시작'
                    : column.name === 'scheduled_end' ? '예정 종료'
                      : column.name === 'actual_start' ? '실제 시작'
                        : column.name === 'actual_end' ? '실제 종료'
                          : column.name === 'done' ? '완료 여부'
                            : column.name}
                  {column.nullable ? '' : <span className="ml-1 text-rose-400">필수</span>}
                </span>
                <CellEditor
                  column={column}
                  value={row[column.name]}
                  onCommit={(value) => onCommit(row._rowid, column.name, value)}
                />
              </label>
            ))}
          </div>

          {otherColumns.length > 0 && (
            <details className="border-t border-slate-100 px-4 py-3">
              <summary className="cursor-pointer text-xs font-semibold text-slate-500">
                기타 DB 항목 {otherColumns.length}개 수정
              </summary>
              <div className="mt-3 grid grid-cols-1 gap-x-5 gap-y-3 sm:grid-cols-2 lg:grid-cols-3">
                {otherColumns.map((column) => (
                  <label key={column.name} className="min-w-0">
                    <span className="mb-1 block truncate text-[11px] font-semibold text-slate-500">
                      {column.name}
                    </span>
                    <CellEditor
                      column={column}
                      value={row[column.name]}
                      onCommit={(value) => onCommit(row._rowid, column.name, value)}
                    />
                  </label>
                ))}
              </div>
            </details>
          )}
          </>}
        </article>
        )
      })}
    </div>
  )
}

function GenericRowCards({ tableName, columns, rows, onCommit }) {
  const [collapsed, setCollapsed] = useState({})
  const editableColumns = columns.filter((column) => !column.primary_key)
  const mainColumns = COMMON_CARD_FIELDS
    .map((name) => editableColumns.find((column) => column.name === name))
    .filter((column, index, list) => column && list.indexOf(column) === index)
  const otherColumns = editableColumns.filter(
    (column) => !mainColumns.some((main) => main.name === column.name),
  )

  return (
    <div className="space-y-3">
      {rows.map((row) => {
        const isCollapsed = collapsed[row._rowid] !== false
        const rowTitle =
          row.title || row.name || row.subject || row.task || row.memo || `${tableName} 행`
        const rowSubtitle = row.date || row.scheduled_date || row.tag || ''
        return (
          <article key={row._rowid} className="overflow-hidden rounded-xl border border-slate-200 bg-white">
            <div className="flex items-start justify-between gap-3 border-b border-slate-100 bg-slate-50/70 px-4 py-3">
              <button
                type="button"
                aria-expanded={!isCollapsed}
                onClick={() => setCollapsed((current) => ({
                  ...current,
                  [row._rowid]: current[row._rowid] === false,
                }))}
                className="flex min-w-0 flex-1 items-start gap-3 text-left"
              >
                {isCollapsed
                  ? <ChevronRight size={16} className="mt-1 shrink-0 text-slate-400" />
                  : <ChevronDown size={16} className="mt-1 shrink-0 text-slate-400" />}
                <span className="mt-0.5 rounded-lg bg-indigo-600 px-2 py-1 text-xs font-bold text-white">
                  #{row.id ?? row._rowid}
                </span>
                <span className="min-w-0">
                  <span className="block break-words text-sm font-bold text-slate-800">{rowTitle}</span>
                  {rowSubtitle && <span className="mt-0.5 block text-[11px] text-slate-400">{rowSubtitle}</span>}
                </span>
              </button>
              <span className="shrink-0 rounded-full bg-indigo-50 px-2.5 py-1 text-[11px] font-semibold text-indigo-700">
                {tableName}
              </span>
            </div>

            {!isCollapsed && <>
              {mainColumns.length > 0 && (
                <div className="grid grid-cols-1 gap-x-5 gap-y-3 p-4 sm:grid-cols-2 lg:grid-cols-3">
                  {mainColumns.map((column) => (
                    <label key={column.name} className="min-w-0">
                      <span className="mb-1 block text-[11px] font-semibold text-slate-500">
                        {column.name}
                        {!column.nullable && <span className="ml-1 text-rose-400">필수</span>}
                      </span>
                      <CellEditor
                        column={column}
                        value={row[column.name]}
                        onCommit={(value) => onCommit(row._rowid, column.name, value)}
                      />
                    </label>
                  ))}
                </div>
              )}

              {otherColumns.length > 0 && (
                <details className="border-t border-slate-100 px-4 py-3">
                  <summary className="cursor-pointer text-xs font-semibold text-slate-500">
                    기타 DB 항목 {otherColumns.length}개 수정
                  </summary>
                  <div className="mt-3 grid grid-cols-1 gap-x-5 gap-y-3 sm:grid-cols-2 lg:grid-cols-3">
                    {otherColumns.map((column) => (
                      <label key={column.name} className="min-w-0">
                        <span className="mb-1 block truncate text-[11px] font-semibold text-slate-500">
                          {column.name}
                        </span>
                        <CellEditor
                          column={column}
                          value={row[column.name]}
                          onCommit={(value) => onCommit(row._rowid, column.name, value)}
                        />
                      </label>
                    ))}
                  </div>
                </details>
              )}
              {mainColumns.length === 0 && otherColumns.length === 0 && (
                <p className="p-4 text-xs text-slate-400">수정할 수 있는 항목이 없습니다.</p>
              )}
            </>}
          </article>
        )
      })}
    </div>
  )
}

export default function DbView({ notify }) {
  const [tables, setTables] = useState([])
  const [selected, setSelected] = useState(null)
  const [data, setData] = useState(null)
  const [error, setError] = useState('')
  const [adding, setAdding] = useState(false)
  const [cardView, setCardView] = useState(true)

  const loadTables = useCallback(async () => {
    try {
      const rows = (await api.getSystemTables()).filter((table) => !LEGACY_TABLES.has(table.name))
      setTables(rows)
      setSelected(
        (current) =>
          current ??
          rows.find((table) => table.name === 'roadmap_tasks')?.name ??
          rows.find((table) => table.name === 'study_logs')?.name ??
          rows[0]?.name ??
          null,
      )
    } catch (err) {
      setError(err.message)
      notify(err.message, 'error')
    }
  }, [notify])

  const loadTable = useCallback(
    async (name) => {
      if (!name) return
      try {
        setData(await api.getSystemTable(name))
        setError('')
      } catch (err) {
        setData(null)
        setError(err.message)
        notify(err.message, 'error')
      }
    },
    [notify],
  )

  useEffect(() => {
    loadTables()
  }, [loadTables])

  useEffect(() => {
    if (selected) loadTable(selected)
  }, [selected, loadTable])

  const refresh = () => loadTable(selected)

  const commitCell = async (rowid, column, value) => {
    try {
      await api.updateSystemCell(selected, rowid, column, value)
      await refresh()
      notify(`${column} 값을 수정했어요.`)
    } catch (err) {
      setError(err.message)
      notify(err.message, 'error')
    }
  }

  const addRow = async (values) => {
    try {
      await api.addSystemRow(selected, values)
      setAdding(false)
      await refresh()
      notify('행을 추가했어요.')
    } catch (err) {
      setError(err.message)
      notify(err.message, 'error')
    }
  }

  const removeRow = async (rowid) => {
    if (!window.confirm('이 행을 삭제할까요? 되돌릴 수 없습니다.')) return
    try {
      await api.deleteSystemRow(selected, rowid)
      await refresh()
      notify('행을 삭제했어요.')
    } catch (err) {
      setError(err.message)
      notify(err.message, 'error')
    }
  }

  const columns = data?.columns ?? []
  const rows = data?.rows ?? []

  return (
    <section className="rounded-2xl border border-slate-200 bg-white shadow-sm">
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 p-5">
        <div className="flex items-center gap-2">
          <Database size={19} className="text-indigo-600" />
          <div>
            <h2 className="text-lg font-bold text-slate-900">데이터베이스</h2>
            <p className="text-xs text-slate-400">로드맵은 카드형으로, 다른 테이블은 표로 보고 API를 통해 수정합니다.</p>
          </div>
        </div>
        <span className="rounded-full bg-emerald-50 px-3 py-1 text-xs font-semibold text-emerald-700">
          로컬 SQLite
        </span>
      </div>

      {error && (
        <div className="mx-4 mt-4 flex items-start gap-2 rounded-xl border border-rose-200 bg-rose-50 px-3 py-2.5 text-sm text-rose-700">
          <AlertTriangle size={16} className="mt-0.5 shrink-0" />
          <div className="flex-1">
            <p className="font-semibold">API 오류</p>
            <p className="text-xs">{error}</p>
          </div>
          <button type="button" onClick={() => setError('')} className="rounded p-1 hover:bg-rose-100">
            <X size={14} />
          </button>
        </div>
      )}

      <div className="grid grid-cols-1 md:grid-cols-[220px_1fr]">
        <aside className="border-b border-slate-100 p-4 md:border-b-0 md:border-r">
          <p className="mb-2 px-1 text-[11px] font-semibold uppercase tracking-wide text-slate-400">테이블</p>
          <ul className="space-y-1">
            {tables.map((table) => (
              <li key={table.name}>
                <button
                  type="button"
                  onClick={() => {
                    setSelected(table.name)
                    setAdding(false)
                  }}
                  className={`flex w-full items-center gap-2 rounded-lg px-2.5 py-2 text-left text-sm transition ${
                    table.name === selected
                      ? 'bg-indigo-50 font-semibold text-indigo-700'
                      : 'text-slate-600 hover:bg-slate-50'
                  }`}
                >
                  <Table2 size={14} />
                  <span className="truncate">{table.name}</span>
                </button>
              </li>
            ))}
          </ul>
        </aside>

        <div className="min-w-0 p-4">
          {!data ? (
            <p className="py-12 text-center text-sm text-slate-400">테이블을 선택하면 데이터를 볼 수 있어요.</p>
          ) : (
            <>
              <div className="mb-3 flex flex-wrap items-end justify-between gap-2">
                <div>
                  <h3 className="text-base font-bold text-slate-900">{data.name}</h3>
                  <p className="text-xs text-slate-400">
                    {columns.length}개 컬럼 · {rows.length}개 행
                  </p>
                </div>
                <button
                  type="button"
                  onClick={() => setAdding((value) => !value)}
                  className="flex items-center gap-1.5 rounded-lg bg-slate-900 px-3 py-2 text-xs font-semibold text-white hover:bg-slate-700"
                >
                  <Plus size={14} /> 행 추가
                </button>
                <button
                  type="button"
                  onClick={() => setCardView((value) => !value)}
                  className="flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-2 text-xs font-semibold text-slate-600 hover:bg-slate-50"
                >
                  <LayoutGrid size={14} />
                  {cardView ? '표로 보기' : '카드로 보기'}
                </button>
              </div>

              <div className="mb-3 flex flex-wrap gap-1.5">
                {columns.map((column) => (
                  <span key={column.name} className="rounded-lg bg-slate-50 px-2 py-1 text-[11px] text-slate-600">
                    {column.name}
                    <span className="ml-1 text-slate-400">{shortType(column.type)}</span>
                    {column.primary_key ? <span className="ml-1 text-indigo-500">PK</span> : null}
                    {column.nullable ? null : <span className="ml-1 text-rose-400">필수</span>}
                  </span>
                ))}
              </div>

              {adding && (
                <NewRowForm columns={columns} onSubmit={addRow} onCancel={() => setAdding(false)} />
              )}

              {cardView ? (
                data.name === 'roadmap_tasks'
                  ? <RoadmapTaskCards columns={columns} rows={rows} onCommit={commitCell} />
                  : <GenericRowCards
                      tableName={data.name}
                      columns={columns}
                      rows={rows}
                      onCommit={commitCell}
                    />
              ) : (
              <div className="overflow-x-auto">
                <table className="w-full border-collapse text-sm">
                  <thead>
                    <tr className="border-b border-slate-200 bg-slate-50/60 text-left text-xs text-slate-400">
                      <th className="whitespace-nowrap px-2 py-2 font-semibold">#</th>
                      {columns.map((column) => (
                        <th key={column.name} className="whitespace-nowrap px-2 py-2 font-semibold">
                          {column.name}
                        </th>
                      ))}
                      <th className="px-2 py-2 font-semibold">작업</th>
                    </tr>
                  </thead>
                  <tbody>
                    {rows.map((row) => (
                      <tr key={row._rowid} className="border-b border-slate-100 hover:bg-slate-50/60">
                        <td className="px-2 py-1.5 text-xs text-slate-300">{row._rowid}</td>
                        {columns.map((column) => (
                          <td key={column.name} className="px-2 py-1.5 align-middle">
                            <CellEditor
                              column={column}
                              value={row[column.name]}
                              onCommit={(value) => commitCell(row._rowid, column.name, value)}
                            />
                          </td>
                        ))}
                        <td className="px-2 py-1.5">
                          <button
                            type="button"
                            onClick={() => removeRow(row._rowid)}
                            className="rounded p-1 text-slate-300 hover:bg-rose-50 hover:text-rose-600"
                          >
                            <Trash2 size={13} />
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              )}
              {rows.length === 0 && (
                <p className="py-8 text-center text-sm text-slate-400">데이터가 없습니다. 행을 추가해 보세요.</p>
              )}
            </>
          )}
        </div>
      </div>

      <div className="border-t border-slate-100 bg-slate-50/60 p-5">
        <div className="mb-2 flex items-center gap-2">
          <ShieldCheck size={16} className="text-emerald-600" />
          <h3 className="text-sm font-bold text-slate-800">안전한 편집 가이드라인</h3>
        </div>
        <ul className="grid grid-cols-1 gap-1.5 text-xs text-slate-500 md:grid-cols-2">
          <li>• 셀을 클릭해 수정하고, 다른 곳을 누르면 자동 저장됩니다. Enter로도 저장됩니다.</li>
          <li>• `id` 같은 PK는 직접 수정하지 말고 새 행 추가를 사용하세요.</li>
          <li>• 필수 컬럼(빨간 `필수`)을 비우면 API가 400 오류를 돌려주고 저장되지 않습니다.</li>
          <li>• 시간은 `HH:MM`, 날짜는 `YYYY-MM-DD` 형식으로 입력합니다.</li>
          <li>• 행 삭제는 되돌릴 수 없습니다. 필요하면 먼저 DB 백업을 만드세요.</li>
          <li>• `child_rows`의 종료 시간을 바꾸면 메인 로드맵 완료 규칙이 자동 재계산됩니다.</li>
        </ul>
        <p className="mt-2 text-[11px] text-slate-400">
          백업: <code className="rounded bg-white px-1 py-0.5">poetry run python -m backend.scripts.backup_db</code>
        </p>
      </div>
    </section>
  )
}
