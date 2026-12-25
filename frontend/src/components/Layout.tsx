import { ReactNode } from "react";
import { useLocation } from "react-router-dom";
import Sidebar from "./Sidebar";
import Header from "./Header";
import ToastNotification from "./ToastNotification";

export default function Layout({ children }: { children: ReactNode }) {
  const { pathname } = useLocation();

  return (
    <div style={{
      display: 'flex', height: '100vh', overflow: 'hidden',
      background: 'var(--aura-bg)',
    }}>
      <Sidebar />
      <div style={{ display: 'flex', flex: 1, flexDirection: 'column', overflow: 'hidden' }}>
        <Header />
        <main
          key={pathname}
          className="animate-fade-in"
          style={{
            flex: 1, overflowY: 'auto',
            padding: '14px 16px',
          }}
        >
          {children}
        </main>
      </div>
      <ToastNotification />
    </div>
  );
}
