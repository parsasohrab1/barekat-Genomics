import { useLocation } from "react-router-dom";
import { Globe2, LogOut, Menu, UserRound } from "lucide-react";
import { useAuth, ROLE_LABELS } from "../../context/AuthContext";
import { useLocale, type MessageKey } from "../../context/LocaleContext";

const titles: Record<string, MessageKey> = {
  "/":"dashboard", "/demo-studio":"studio", "/patients":"patients", "/samples":"samples",
  "/pipeline":"pipeline", "/reports":"reports", "/review":"review", "/variants":"variants",
  "/billing":"subscription", "/compliance":"compliance", "/audit":"audit", "/settings":"settings",
};
export default function Header({onMenuClick}: {onMenuClick: () => void}) {
  const {pathname} = useLocation();
  const {user, logout} = useAuth();
  const {t, toggle} = useLocale();
  const title = titles[pathname] || (pathname.startsWith("/reports/") ? "reports" : "dashboard");
  return <header className="app-header">
    <div className="header-location">
      <button className="menu-toggle" onClick={onMenuClick} aria-label={t("menu")}><Menu size={21}/></button>
      <div><span className="header-kicker" dir="ltr">MYGEN / PLATFORM</span><strong>{t(title)}</strong></div>
    </div>
    <div className="header-actions">
      <button className="language-toggle" onClick={toggle} aria-label={t("language")}><Globe2 size={17}/><span>{t("language")}</span></button>
      <div className="account-chip">
        <span className="account-icon"><UserRound size={18}/></span>
        <span className="account-name"><strong>{user?.full_name || t("account")}</strong><small>{user ? ROLE_LABELS[user.role] || user.role : ""}</small></span>
        <button onClick={logout} title={t("logout")} aria-label={t("logout")}><LogOut size={17}/></button>
      </div>
    </div>
  </header>;
}
