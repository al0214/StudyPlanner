import { AlertCircle, CheckCircle2 } from 'lucide-react'

export default function Toast({ toast }) {
  if (!toast) return null
  const isError = toast.tone === 'error'

  return (
    <div className="pointer-events-none fixed inset-x-0 bottom-6 z-50 flex justify-center px-4">
      <div
        className={`flex items-center gap-2 rounded-xl px-4 py-3 text-sm font-medium text-white shadow-lg ${
          isError ? 'bg-rose-600' : 'bg-slate-900'
        }`}
      >
        {isError ? <AlertCircle size={16} /> : <CheckCircle2 size={16} />}
        {toast.message}
      </div>
    </div>
  )
}
