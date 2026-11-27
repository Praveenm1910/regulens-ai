import { createContext, useCallback, useContext, useMemo, useState, type ReactNode } from 'react';
import { AlertCircle, CheckCircle2, Info, X } from 'lucide-react';
import { cn } from '@/lib/utils';

type ToastTone = 'success' | 'error' | 'info';
interface Toast {
  id: number;
  message: string;
  tone: ToastTone;
}

interface ToastContextValue {
  notify: (message: string, tone?: ToastTone) => void;
}

const ToastContext = createContext<ToastContextValue | null>(null);
let nextId = 1;

export function ToastProvider({ children }: { children: ReactNode }) {
  const [toasts, setToasts] = useState<Toast[]>([]);

  const notify = useCallback((message: string, tone: ToastTone = 'info') => {
    const id = nextId++;
    setToasts((current) => [...current, { id, message, tone }]);
    window.setTimeout(() => setToasts((current) => current.filter((toast) => toast.id !== id)), 5000);
  }, []);

  const value = useMemo(() => ({ notify }), [notify]);

  return (
    <ToastContext.Provider value={value}>
      {children}
      <div className="fixed bottom-4 right-4 z-[100] flex w-80 flex-col gap-2" aria-live="polite">
        {toasts.map((toast) => (
          <div
            key={toast.id}
            className={cn(
              'flex items-start gap-2 rounded-lg border bg-white p-3 text-sm shadow-lg dark:bg-slate-900',
              toast.tone === 'success' && 'border-emerald-300 dark:border-emerald-800',
              toast.tone === 'error' && 'border-red-300 dark:border-red-800',
              toast.tone === 'info' && 'border-slate-300 dark:border-slate-700',
            )}
          >
            {toast.tone === 'success' && <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-600" />}
            {toast.tone === 'error' && <AlertCircle className="h-4 w-4 shrink-0 text-red-600" />}
            {toast.tone === 'info' && <Info className="h-4 w-4 shrink-0 text-brand-600" />}
            <span className="flex-1 text-slate-700 dark:text-slate-200">{toast.message}</span>
            <button
              type="button"
              aria-label="Dismiss notification"
              className="text-slate-400 hover:text-slate-700"
              onClick={() => setToasts((current) => current.filter((item) => item.id !== toast.id))}
            >
              <X className="h-3.5 w-3.5" />
            </button>
          </div>
        ))}
      </div>
    </ToastContext.Provider>
  );
}

export function useToast(): ToastContextValue {
  const context = useContext(ToastContext);
  if (!context) throw new Error('useToast must be used inside ToastProvider');
  return context;
}
