import { useCallback, useEffect, useRef, useState } from 'react'
import { CalendarCheck, CalendarDays, GraduationCap, Route } from 'lucide-react'
import { api } from './api'
import { todayString } from './utils'
import StatCards from './components/StatCards'
import LogForm from './components/LogForm'
import Timer from './components/Timer'
import TodoList from './components/TodoList'
import Charts from './components/Charts'
import LogList from './components/LogList'
import Calendar from './components/Calendar'
import DbView from './components/DbView'
import RoadmapView from './components/RoadmapView'
import RoadmapSummary from './components/RoadmapSummary'
import StudyPlanningView from './components/StudyPlanningView'
import TodayPlans from './components/TodayPlans'
import Toast from './components/Toast'

const TABS = [
  { key: 'dashboard', label: '대시보드' },
  { key: 'roadmap', label: '로드맵' },
  { key: 'planning', label: '공부 계획' },
  { key: 'calendar', label: '캘린더' },
  { key: 'db', label: 'DB' },
]

const storedTab = () => {
  try {
    const value = window.localStorage.getItem('study-planner-tab')
    return TABS.some((tab) => tab.key === value) ? value : 'dashboard'
  } catch {
    return 'dashboard'
  }
}


const EMPTY_STATS = {
  today_minutes: 0,
  week_minutes: 0,
  total_minutes: 0,
  streak: 0,
  by_subject: [],
  last_7_days: [],
}

export default function App() {
  const [selectedDate, setSelectedDate] = useState(todayString())
  const [logs, setLogs] = useState([])
  const [todos, setTodos] = useState([])
  const [stats, setStats] = useState(EMPTY_STATS)
  const [editing, setEditing] = useState(null)
  const [toast, setToast] = useState(null)
  const [loading, setLoading] = useState(true)
  const [activeTab, setActiveTab] = useState(storedTab)
  const [dataVersion, setDataVersion] = useState(0)
  const [roadmapVersion, setRoadmapVersion] = useState(0)
  const [planVersion, setPlanVersion] = useState(0)
  const [statsPeriod, setStatsPeriod] = useState('total')
  const activeRefresh = useRef(0)

  useEffect(() => {
    try {
      window.localStorage.setItem('study-planner-tab', activeTab)
    } catch {
      // 저장할 수 없는 환경이면 무시한다.
    }
  }, [activeTab])

  const notify = useCallback((message, tone = 'success') => {
    setToast({ message, tone })
  }, [])

  const bumpRoadmap = useCallback(() => {
    setRoadmapVersion((value) => value + 1)
  }, [])

  useEffect(() => {
    if (!toast) return undefined
    const id = setTimeout(() => setToast(null), 3000)
    return () => clearTimeout(id)
  }, [toast])

  const refresh = useCallback(async () => {
    const requestId = ++activeRefresh.current
    try {
      const [logData, todoData, statsData] = await Promise.all([
        api.getLogs({ date: selectedDate }),
        api.getTodos({ date: selectedDate }),
        api.getStats({ period: statsPeriod }),
      ])
      if (requestId !== activeRefresh.current) return
      setLogs(logData)
      setTodos(todoData)
      setStats(statsData)
      setDataVersion((value) => value + 1)
    } catch (error) {
      if (requestId === activeRefresh.current) notify(error.message, 'error')
    } finally {
      if (requestId === activeRefresh.current) setLoading(false)
    }
  }, [selectedDate, statsPeriod, notify])

  useEffect(() => {
    refresh()
    return () => { activeRefresh.current += 1 }
  }, [refresh])

  const plansChanged = useCallback(async () => {
    setPlanVersion((value) => value + 1)
    await refresh()
  }, [refresh])

  const handleTimerComplete = useCallback(
    async ({ date, minutes, subject }) => {
      try {
        await api.createLog({ date, minutes, subject, memo: '타이머 기록' })
        notify(`${minutes}분 기록이 저장되었어요!`)
        await refresh()
      } catch (error) {
        notify(error.message, 'error')
      }
    },
    [refresh, notify],
  )

  const handleDelete = async (log) => {
    if (!window.confirm(`'${log.subject}' 기록을 삭제할까요?`)) return
    try {
      await api.deleteLog(log.id)
      if (editing?.id === log.id) setEditing(null)
      await refresh()
      notify('기록을 삭제했어요.')
    } catch (error) {
      notify(error.message, 'error')
    }
  }

  const changeDate = (value) => {
    if (!value) return
    setSelectedDate(value)
    setEditing(null)
  }

  const editFromCalendar = (log) => {
    setSelectedDate(log.date)
    setEditing(log)
    setActiveTab('dashboard')
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }

  return (
    <div className="min-h-screen bg-slate-50">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-4 px-5 py-5">
          <div className="flex items-center gap-3">
            <div className="rounded-xl bg-indigo-600 p-2.5 text-white">
              <GraduationCap size={22} />
            </div>
            <div>
              <h1 className="text-xl font-bold tracking-tight text-slate-900">스터디 플래너</h1>
              <p className="text-xs text-slate-500">매일의 공부를 기록하고 이어가세요</p>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <CalendarDays size={17} className="text-slate-400" />
            <input
              type="date"
              value={selectedDate}
              onChange={(event) => changeDate(event.target.value)}
              className="rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm font-medium text-slate-700 outline-none focus:border-indigo-400 focus:ring-2 focus:ring-indigo-100"
            />
            <button
              type="button"
              onClick={() => changeDate(todayString())}
              className="rounded-xl bg-slate-900 px-3.5 py-2 text-sm font-semibold text-white hover:bg-slate-700"
            >
              오늘
            </button>
          </div>
        </div>
        <div className="border-t border-slate-100">
          <div className="mx-auto flex max-w-6xl gap-1 px-5">
            {TABS.map((tab) => (
              <button
                key={tab.key}
                type="button"
                onClick={() => setActiveTab(tab.key)}
                className={`flex items-center gap-1.5 border-b-2 px-4 py-3 text-sm font-semibold transition ${
                  activeTab === tab.key
                    ? 'border-indigo-600 text-indigo-600'
                    : 'border-transparent text-slate-400 hover:text-slate-700'
                }`}
              >
                {tab.key === 'roadmap' && <Route size={14} />}
                {tab.key === 'planning' && <CalendarCheck size={14} />}
                {tab.label}
              </button>
            ))}
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-6xl space-y-6 px-5 py-8">
        {loading ? (
          <div className="rounded-2xl bg-white py-20 text-center text-sm text-slate-400 shadow-sm">
            불러오는 중...
          </div>
        ) : (
          <>
            <div className={activeTab === 'dashboard' ? 'space-y-6' : 'hidden'}>
              <StatCards
                stats={stats}
                period={statsPeriod}
                onPeriodChange={setStatsPeriod}
              />

              <RoadmapSummary version={roadmapVersion} onOpen={() => setActiveTab('roadmap')} />
              <TodayPlans
                date={selectedDate}
                version={planVersion}
                onChanged={plansChanged}
              />

              <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
                <div className="grid grid-cols-1 gap-6 md:grid-cols-2 lg:col-span-2">
                  <LogForm
                    date={selectedDate}
                    editing={editing}
                    roadmapVersion={roadmapVersion}
                    onSaved={refresh}
                    onPlanAdded={plansChanged}
                    onCancelEdit={() => setEditing(null)}
                    notify={notify}
                  />
                  <Timer date={selectedDate} onComplete={handleTimerComplete} notify={notify} />
                </div>
                <TodoList date={selectedDate} todos={todos} onChange={refresh} notify={notify} />
              </div>

              <Charts stats={stats} />

              <LogList
                logs={logs}
                date={selectedDate}
                onEdit={setEditing}
                onDelete={handleDelete}
              />

              <p className="pb-4 text-center text-xs text-slate-400">
                모든 기록은 이 컴퓨터의 SQLite 데이터베이스에 저장됩니다.
              </p>
            </div>

            {/* 탭을 바꿔도 각 화면의 입력/선택 상태가 유지되도록 모두 마운트해 둔다. */}
            <div className={activeTab === 'roadmap' ? '' : 'hidden'}>
              <RoadmapView notify={notify} onChanged={bumpRoadmap} />
            </div>
            <div className={activeTab === 'planning' ? '' : 'hidden'}>
              <StudyPlanningView
                version={roadmapVersion + planVersion}
                onChanged={plansChanged}
                notify={notify}
              />
            </div>
            <div className={activeTab === 'calendar' ? '' : 'hidden'}>
              <Calendar version={dataVersion} onEdit={editFromCalendar} />
            </div>
            <div className={activeTab === 'db' ? '' : 'hidden'}>
              <DbView notify={notify} />
            </div>
          </>
        )}
      </main>

      <Toast toast={toast} />
    </div>
  )
}
