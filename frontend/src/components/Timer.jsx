import { useEffect, useRef, useState } from 'react'
import { Pause, Play, RotateCcw, Timer as TimerIcon } from 'lucide-react'

const MODES = [
  { label: '집중 25분', minutes: 25 },
  { label: '집중 50분', minutes: 50 },
  { label: '휴식 5분', minutes: 5 },
]

export default function Timer({ date, onComplete, notify }) {
  const [minutes, setMinutes] = useState(25)
  const [remaining, setRemaining] = useState(25 * 60)
  const [running, setRunning] = useState(false)
  const [subject, setSubject] = useState('집중')
  const fired = useRef(false)
  const deadline = useRef(0)
  const onCompleteRef = useRef(onComplete)
  const notifyRef = useRef(notify)

  useEffect(() => {
    onCompleteRef.current = onComplete
    notifyRef.current = notify
  }, [onComplete, notify])

  useEffect(() => {
    if (!running) return undefined
    const id = setInterval(() => {
      setRemaining(Math.max(0, Math.ceil((deadline.current - Date.now()) / 1000)))
    }, 1000)
    return () => clearInterval(id)
  }, [running])

  useEffect(() => {
    if (remaining === 0 && running && !fired.current) {
      fired.current = true
      setRunning(false)
      if (minutes !== 5) {
        onCompleteRef.current({ date, minutes, subject: subject.trim() || '집중' })
      } else {
        notifyRef.current('휴식 시간이 끝났어요. 다시 집중해 볼까요?')
      }
    }
  }, [remaining, running, minutes, subject, date])

  const changeMode = (value) => {
    setMinutes(value)
    setRemaining(value * 60)
    setRunning(false)
    fired.current = false
  }

  const reset = () => {
    setRunning(false)
    setRemaining(minutes * 60)
    fired.current = false
  }

  const time = `${String(Math.floor(remaining / 60)).padStart(2, '0')}:${String(remaining % 60).padStart(2, '0')}`
  const progress = (minutes * 60 - remaining) / (minutes * 60)
  const circumference = 2 * Math.PI * 54

  return (
    <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
      <div className="mb-4 flex items-center gap-2">
        <TimerIcon size={18} className="text-indigo-600" />
        <h2 className="text-lg font-bold text-slate-900">집중 타이머</h2>
      </div>

      <div className="flex flex-wrap gap-1.5">
        {MODES.map((mode) => (
          <button
            key={mode.minutes}
            type="button"
            onClick={() => changeMode(mode.minutes)}
            className={`rounded-lg px-3 py-1.5 text-xs font-semibold transition ${
              minutes === mode.minutes
                ? 'bg-indigo-600 text-white'
                : 'bg-slate-100 text-slate-600 hover:bg-slate-200'
            }`}
          >
            {mode.label}
          </button>
        ))}
      </div>

      <div className="my-5 flex justify-center">
        <div className="relative h-40 w-40">
          <svg className="h-full w-full -rotate-90" viewBox="0 0 120 120">
            <circle cx="60" cy="60" r="54" fill="none" stroke="#e2e8f0" strokeWidth="9" />
            <circle
              cx="60"
              cy="60"
              r="54"
              fill="none"
              stroke="#4f46e5"
              strokeWidth="9"
              strokeLinecap="round"
              strokeDasharray={circumference}
              strokeDashoffset={circumference * (1 - progress)}
              className="transition-[stroke-dashoffset] duration-500"
            />
          </svg>
          <div className="absolute inset-0 flex flex-col items-center justify-center">
            <span className="text-3xl font-bold tabular-nums tracking-tight text-slate-900">{time}</span>
            <span className="mt-1 text-xs text-slate-400">{running ? '집중 중...' : '준비됐어요'}</span>
          </div>
        </div>
      </div>

      <div className="flex gap-2">
        <button
          type="button"
          onClick={() => {
            if (running) {
              const seconds = Math.max(0, Math.ceil((deadline.current - Date.now()) / 1000))
              setRemaining(seconds)
              if (seconds > 0) setRunning(false)
              return
            }
            const seconds = remaining || minutes * 60
            deadline.current = Date.now() + seconds * 1000
            setRemaining(seconds)
            fired.current = false
            setRunning(true)
          }}
          className="flex flex-1 items-center justify-center gap-2 rounded-xl bg-indigo-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-indigo-700"
        >
          {running ? <Pause size={16} /> : <Play size={16} />}
          {running ? '일시정지' : remaining === minutes * 60 ? '시작' : '이어서'}
        </button>
        <button
          type="button"
          onClick={reset}
          title="초기화"
          className="rounded-xl border border-slate-200 p-2.5 text-slate-500 hover:bg-slate-50"
        >
          <RotateCcw size={16} />
        </button>
      </div>

      <label className="mt-4 block">
        <span className="mb-1.5 block text-xs font-semibold text-slate-600">타이머 과목</span>
        <input
          type="text"
          maxLength={100}
          value={subject}
          onChange={(event) => setSubject(event.target.value)}
          placeholder="완료 시 기록할 과목"
          className="w-full rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm outline-none focus:border-indigo-400 focus:ring-2 focus:ring-indigo-100"
        />
      </label>
      <p className="mt-2 text-xs leading-relaxed text-slate-400">
        집중 타이머가 끝나면 선택한 날짜에 공부 기록이 자동 저장됩니다.
      </p>
    </section>
  )
}
