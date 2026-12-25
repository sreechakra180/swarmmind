import { useToastStore } from '@/stores/toastStore';
import { CheckCircle, XCircle, Info, AlertTriangle, X } from 'lucide-react';

const ICON_MAP = {
  success: { Icon: CheckCircle, color: '#10B981' },
  error:   { Icon: XCircle,     color: '#F43F5E' },
  info:    { Icon: Info,        color: '#C4B5FD' },
  warn:    { Icon: AlertTriangle,color: '#F59E0B' },
};

export default function ToastNotification() {
  const { toasts, remove } = useToastStore();

  if (toasts.length === 0) return null;

  return (
    <div style={{
      position: 'fixed',
      bottom: '24px',
      right: '24px',
      zIndex: 9999,
      display: 'flex',
      flexDirection: 'column',
      gap: '8px',
      alignItems: 'flex-end',
      pointerEvents: 'none',
    }}>
      {toasts.map((toast) => {
        const { Icon, color } = ICON_MAP[toast.type];
        return (
          <div key={toast.id} className={`toast toast-${toast.type}`}>
            <Icon style={{ width: 15, height: 15, color, flexShrink: 0, marginTop: 1 }} />
            <div style={{ flex: 1 }}>
              <p style={{ fontWeight: 400, fontSize: '12px', color: 'var(--aura-text-primary)', margin: 0 }}>
                {toast.title}
              </p>
              {toast.message && (
                <p style={{ fontSize: '11px', color: 'var(--aura-text-secondary)', marginTop: 2, margin: '2px 0 0' }}>
                  {toast.message}
                </p>
              )}
            </div>
            <button
              onClick={() => remove(toast.id)}
              style={{
                background: 'none', border: 'none', cursor: 'pointer',
                color: 'var(--aura-text-secondary)', padding: 0,
                display: 'flex', alignItems: 'center', flexShrink: 0,
                pointerEvents: 'all',
              }}
            >
              <X style={{ width: 13, height: 13 }} />
            </button>
          </div>
        );
      })}
    </div>
  );
}
