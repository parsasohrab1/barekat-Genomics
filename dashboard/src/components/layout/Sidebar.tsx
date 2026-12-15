import { NavLink } from "react-router-dom";
import { LayoutDashboard, Users, FlaskConical, GitBranch, FileText, Dna, Settings,
  PanelRightClose, PanelRightOpen, Activity, ScrollText, ClipboardCheck, Presentation, X } from "lucide-react";
import { useAuth } from "../../context/AuthContext";
import { useLocale, type MessageKey } from "../../context/LocaleContext";
import BrandMark from "../BrandMark";

const all = ["physician", "clinician", "analyst", "geneticist", "lab_tech", "admin"];
const navItems = [
  { to: "/", icon: LayoutDashboard, label: "dashboard", roles: all },
  { to: "/demo-studio", icon: Presentation, label: "studio", roles: ["admin"] },
  { to: "/patients", icon: Users, label: "patients", roles: all },
  { to: "/samples", icon: FlaskConical, label: "samples", roles: ["lab_tech", "admin"] },
  { to: "/pipeline", icon: GitBranch, label: "pipeline", roles: ["lab_tech", "admin"] },
  { to: "/reports", icon: FileText, label: "reports", roles: ["physician", "clinician", "analyst", "geneticist", "admin"] },
  { to: "/review", icon: ClipboardCheck, label: "review", roles: ["analyst", "geneticist", "admin"] },
  { to: "/variants", icon: Dna, label: "variants", roles: ["physician", "clinician", "analyst", "geneticist", "admin"] },
  { to: "/billing", icon: Activity, label: "subscription", roles: ["admin"] },
  { to: "/compliance", icon: ScrollText, label: "compliance", roles: ["admin", "analyst", "geneticist"] },
  { to: "/audit", icon: ScrollText, label: "audit", roles: ["admin"] },
  { to: "/settings", icon: Settings, label: "settings", roles: ["admin"] },
] as const;
interface SidebarProps {
  collapsed: boolean; mobileOpen: boolean; onToggle: () => void; onClose: () => void;
}
export default function Sidebar({ collapsed, mobileOpen, onToggle, onClose }: SidebarProps) {
  const { user } = useAuth();
  const { t } = useLocale();
  return <>
    {mobileOpen && <button className="nav-scrim" aria-label={t("menu")} onClick={onClose}/>}
    <aside className={`app-sidebar ${collapsed ? "is-collapsed" : ""} ${mobileOpen ? "is-open" : ""}`}>
      <div className="sidebar-brand">
        <BrandMark/>
        <div className="brand-word"><strong dir="ltr">MYGEN</strong><span>{t("platform")}</span></div>
        <button className="mobile-close" onClick={onClose} aria-label={t("menu")}><X size={20}/></button>
      </div>
      <nav className="sidebar-nav" aria-label={t("menu")}>
        {navItems.filter(item => user && (item.roles as readonly string[]).includes(user.role)).map(({to,icon: Icon,label}) =>
          <NavLink key={to} to={to} end={to === "/"} onClick={onClose} title={t(label as MessageKey)}
            className={({isActive}) => `sidebar-link ${isActive ? "is-active" : ""}`}>
            <Icon size={20} strokeWidth={1.8} aria-hidden="true"/><span>{t(label as MessageKey)}</span>
          </NavLink>)}
      </nav>
      <div className="sidebar-footer">
        <button onClick={onToggle} aria-label={t(collapsed ? "expand" : "collapse")} title={t(collapsed ? "expand" : "collapse")}>
          {collapsed ? <PanelRightOpen size={19}/> : <PanelRightClose size={19}/>}
          <span>{t(collapsed ? "expand" : "collapse")}</span>
        </button>
      </div>
    </aside>
  </>;
}
