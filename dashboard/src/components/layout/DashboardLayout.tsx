import { useEffect, useState } from "react";
import { Outlet, useLocation } from "react-router-dom";
import Header from "./Header";
import Sidebar from "./Sidebar";

export default function DashboardLayout() {
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const { pathname } = useLocation();
  useEffect(() => { setMobileOpen(false); }, [pathname]);
  useEffect(() => {
    if (!mobileOpen) return;
    const close = (e: KeyboardEvent) => { if (e.key === "Escape") setMobileOpen(false); };
    window.addEventListener("keydown", close);
    return () => window.removeEventListener("keydown", close);
  }, [mobileOpen]);
  return <div className={`app-shell ${collapsed ? "nav-collapsed" : ""}`}>
    <Sidebar collapsed={collapsed && !mobileOpen} mobileOpen={mobileOpen} onToggle={() => setCollapsed(v => !v)} onClose={() => setMobileOpen(false)}/>
    <div className="app-content">
      <Header onMenuClick={() => setMobileOpen(true)}/>
      <main className="app-main"><Outlet/></main>
    </div>
  </div>;
}
