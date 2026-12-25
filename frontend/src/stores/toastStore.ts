import { create } from 'zustand';

export type ToastType = 'success' | 'error' | 'info' | 'warn';

export interface Toast {
  id: string;
  type: ToastType;
  title: string;
  message?: string;
  duration?: number;
}

interface ToastState {
  toasts: Toast[];
  add: (toast: Omit<Toast, 'id'>) => void;
  remove: (id: string) => void;
}

export const useToastStore = create<ToastState>((set) => ({
  toasts: [],
  add: (toast) => {
    const id = Math.random().toString(36).slice(2);
    set((s) => ({ toasts: [...s.toasts, { ...toast, id }] }));
    const duration = toast.duration ?? 4000;
    if (duration > 0) {
      setTimeout(() => {
        set((s) => ({ toasts: s.toasts.filter((t) => t.id !== id) }));
      }, duration);
    }
  },
  remove: (id) => set((s) => ({ toasts: s.toasts.filter((t) => t.id !== id) })),
}));

/** Convenience hook */
export function useToast() {
  const { add } = useToastStore();
  return {
    success: (title: string, message?: string) => add({ type: 'success', title, message }),
    error:   (title: string, message?: string) => add({ type: 'error',   title, message }),
    info:    (title: string, message?: string) => add({ type: 'info',    title, message }),
    warn:    (title: string, message?: string) => add({ type: 'warn',    title, message }),
  };
}
