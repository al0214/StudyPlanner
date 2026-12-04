export const todayString = () => {
  const now = new Date()
  const month = String(now.getMonth() + 1).padStart(2, '0')
  const day = String(now.getDate()).padStart(2, '0')
  return `${now.getFullYear()}-${month}-${day}`
}

export const formatMinutes = (minutes) => {
  const value = Number(minutes) || 0
  const hours = Math.floor(value / 60)
  const rest = value % 60
  if (hours === 0) return `${rest}분`
  if (rest === 0) return `${hours}시간`
  return `${hours}시간 ${rest}분`
}

export const formatDate = (value) => {
  const [year, month, day] = value.split('-').map(Number)
  const weekday = ['일', '월', '화', '수', '목', '금', '토'][new Date(year, month - 1, day).getDay()]
  return `${month}월 ${day}일 (${weekday})`
}

export const localISO = (value) => {
  const month = String(value.getMonth() + 1).padStart(2, '0')
  const day = String(value.getDate()).padStart(2, '0')
  return `${value.getFullYear()}-${month}-${day}`
}

export const addDays = (value, amount) => {
  const [year, month, day] = value.split('-').map(Number)
  return localISO(new Date(year, month - 1, day + amount))
}

export const weekdays = ['월', '화', '수', '목', '금', '토', '일']

export const startOfWeek = (value) => {
  const [year, month, day] = value.split('-').map(Number)
  const index = (new Date(year, month - 1, day).getDay() + 6) % 7
  return addDays(value, -index)
}

export const startOfMonth = (value) => `${value.slice(0, 7)}-01`

export const timeToMinutes = (value) => {
  if (!value) return null
  const [hours, minutes] = value.split(':').map(Number)
  return hours * 60 + minutes
}

export const formatTime = (value) => (value ? value.slice(0, 5) : '')

export const durationMinutes = (start, end) => {
  const from = timeToMinutes(start)
  const to = timeToMinutes(end)
  if (from === null || to === null || to <= from) return 0
  return to - from
}

const blockPalette = [
  { bar: 'bg-indigo-500', chip: 'bg-indigo-50 text-indigo-700' },
  { bar: 'bg-emerald-500', chip: 'bg-emerald-50 text-emerald-700' },
  { bar: 'bg-amber-500', chip: 'bg-amber-50 text-amber-700' },
  { bar: 'bg-rose-500', chip: 'bg-rose-50 text-rose-700' },
  { bar: 'bg-sky-500', chip: 'bg-sky-50 text-sky-700' },
  { bar: 'bg-violet-500', chip: 'bg-violet-50 text-violet-700' },
]

export const paletteForSubject = (subject) => {
  let hash = 0
  for (let i = 0; i < subject.length; i += 1) hash = subject.charCodeAt(i) + ((hash << 5) - hash)
  return blockPalette[Math.abs(hash) % blockPalette.length]
}

export const subjectColors = [
  'bg-indigo-100 text-indigo-700',
  'bg-emerald-100 text-emerald-700',
  'bg-amber-100 text-amber-700',
  'bg-rose-100 text-rose-700',
  'bg-sky-100 text-sky-700',
  'bg-violet-100 text-violet-700',
]

export const colorForSubject = (subject) => {
  let hash = 0
  for (let i = 0; i < subject.length; i += 1) hash = subject.charCodeAt(i) + ((hash << 5) - hash)
  return subjectColors[Math.abs(hash) % subjectColors.length]
}
