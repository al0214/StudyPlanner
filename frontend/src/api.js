const request = async (path, options = {}) => {
  const response = await fetch(`/api${path}`, {
    ...options,
    headers: {
      'Content-Type': 'application/json',
      ...options.headers,
    },
  })

  if (!response.ok) {
    let message = `요청이 실패했습니다 (${response.status})`
    try {
      const body = await response.json()
      if (body.detail) {
        message = typeof body.detail === 'string' ? body.detail : JSON.stringify(body.detail)
      }
    } catch {
      // 응답 본문이 없는 경우 기본 메시지를 사용한다.
    }
    throw new Error(message)
  }

  return response.status === 204 ? null : response.json()
}

const query = (params) => {
  const search = new URLSearchParams()
  Object.entries(params).forEach(([key, value]) => {
    if (value !== undefined && value !== null && value !== '') search.set(key, value)
  })
  const string = search.toString()
  return string ? `?${string}` : ''
}

export const api = {
  getLogs: (params = {}) => request(`/logs${query(params)}`),
  createLog: (data) => request('/logs', { method: 'POST', body: JSON.stringify(data) }),
  updateLog: (id, data) => request(`/logs/${id}`, { method: 'PUT', body: JSON.stringify(data) }),
  deleteLog: (id) => request(`/logs/${id}`, { method: 'DELETE' }),

  getTodos: (params = {}) => request(`/todos${query(params)}`),
  createTodo: (data) => request('/todos', { method: 'POST', body: JSON.stringify(data) }),
  updateTodo: (id, data) => request(`/todos/${id}`, { method: 'PATCH', body: JSON.stringify(data) }),
  deleteTodo: (id) => request(`/todos/${id}`, { method: 'DELETE' }),

  getStats: (params = {}) => request(`/stats${query(params)}`),

  // 실제 SQLite 시스템 테이블 조회/편집
  getSystemTables: () => request('/db/system/tables'),
  getSystemTable: (name) => request(`/db/system/tables/${encodeURIComponent(name)}`),
  addSystemRow: (name, values) =>
    request(`/db/system/tables/${encodeURIComponent(name)}/rows`, {
      method: 'POST',
      body: JSON.stringify({ values }),
    }),
  updateSystemCell: (name, rowid, column, value) =>
    request(`/db/system/tables/${encodeURIComponent(name)}/rows/${rowid}`, {
      method: 'PATCH',
      body: JSON.stringify({ column, value }),
    }),
  deleteSystemRow: (name, rowid) =>
    request(`/db/system/tables/${encodeURIComponent(name)}/rows/${rowid}`, { method: 'DELETE' }),

  // 메인 로드맵
  getRoadmapTasks: (params = {}) => request(`/roadmap/tasks${query(params)}`),
  createRoadmapTask: (data) => request('/roadmap/tasks', { method: 'POST', body: JSON.stringify(data) }),
  updateRoadmapTask: (id, data) => request(`/roadmap/tasks/${id}`, { method: 'PATCH', body: JSON.stringify(data) }),
  deleteRoadmapTask: (id) => request(`/roadmap/tasks/${id}`, { method: 'DELETE' }),
  startRoadmapTask: (id) => request(`/roadmap/tasks/${id}/start`, { method: 'POST' }),
  finishRoadmapTask: (id) => request(`/roadmap/tasks/${id}/finish`, { method: 'POST' }),
  getRoadmapOptions: () => request('/roadmap/options'),
  getRoadmapCalendar: (params) => request(`/roadmap/calendar${query(params)}`),
  getStudyPlans: (scheduled_date) =>
    request(`/roadmap/plans${query({ scheduled_date })}`),
  createStudyPlan: (child_row_id) =>
    request('/roadmap/plans', {
      method: 'POST',
      body: JSON.stringify({ child_row_id }),
    }),
  createProblemSolvingPlan: (data) =>
    request('/roadmap/plans/problem-solving', {
      method: 'POST',
      body: JSON.stringify(data),
    }),
  startProblemSolvingPlan: (planId) =>
    request(`/roadmap/plans/problem-solving/${planId}/start`, { method: 'POST' }),
  finishProblemSolvingPlan: (planId) =>
    request(`/roadmap/plans/problem-solving/${planId}/finish`, { method: 'POST' }),
  updateProblemSolvingPlanTimes: (planId, data) =>
    request(`/roadmap/plans/problem-solving/${planId}/times`, {
      method: 'PUT',
      body: JSON.stringify(data),
    }),
  deleteProblemSolvingPlan: (planId) =>
    request(`/roadmap/plans/problem-solving/${planId}`, { method: 'DELETE' }),
  startStudyPlan: (planId) => request(`/roadmap/plans/${planId}/start`, { method: 'POST' }),
  finishStudyPlan: (planId) => request(`/roadmap/plans/${planId}/finish`, { method: 'POST' }),
  updateStudyPlanTimes: (planId, data) =>
    request(`/roadmap/plans/${planId}/times`, {
      method: 'PUT',
      body: JSON.stringify(data),
    }),
  deleteStudyPlan: (planId) => request(`/roadmap/plans/${planId}`, { method: 'DELETE' }),

  // 자식 DB(강의 목차)
  getTaskChildDb: (taskId) => request(`/roadmap/tasks/${taskId}/child-db`),
  createTaskChildDb: (taskId, data = {}) =>
    request(`/roadmap/tasks/${taskId}/child-db`, { method: 'POST', body: JSON.stringify(data) }),
  getChildRows: (childDbId) => request(`/child-dbs/${childDbId}/rows`),
  createChildRow: (childDbId, data) =>
    request(`/child-dbs/${childDbId}/rows`, { method: 'POST', body: JSON.stringify(data) }),
  updateChildRow: (childDbId, rowId, data) =>
    request(`/child-dbs/${childDbId}/rows/${rowId}`, { method: 'PATCH', body: JSON.stringify(data) }),
  deleteChildRow: (childDbId, rowId) =>
    request(`/child-dbs/${childDbId}/rows/${rowId}`, { method: 'DELETE' }),
  getChildDbStatus: (childDbId) => request(`/child-dbs/${childDbId}/status`),
  recomputeChildDb: (childDbId) => request(`/child-dbs/${childDbId}/recompute`, { method: 'POST' }),
}
