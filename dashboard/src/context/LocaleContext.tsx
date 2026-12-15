import { createContext, useContext, useEffect, useState, type ReactNode } from "react";

const fa = {
  dashboard: "داشبورد", studio: "استودیوی دمو", patients: "بیماران", samples: "نمونه‌ها",
  pipeline: "پردازش‌ها", reports: "گزارش‌ها", review: "در انتظار تأیید", variants: "واریانت‌ها",
  subscription: "اشتراک", compliance: "انطباق", audit: "رویدادها", settings: "تنظیمات",
  platform: "پلتفرم ژنومیکس", overview: "نمای کلی", analytics: "تحلیل فعالیت",
  heroTitle: "نمای کلی ژنومیکس", heroSubtitle: "وضعیت نمونه‌ها، پردازش‌ها و گزارش‌ها را در یک نگاه دنبال کنید.",
  period: "بازه زمانی", days7: "۷ روز", days30: "۳۰ روز", days90: "۹۰ روز",
  refresh: "به‌روزرسانی", auto: "تازه‌سازی خودکار", active: "پردازش فعال",
  completed: "گزارش تکمیل‌شده", recommendations: "پیشنهاد دارویی", activity: "فعالیت روزانه",
  activityDesc: "تعداد نمونه‌ها، گزارش‌ها و پردازش‌ها در هر روز به وقت UTC",
  jobs: "پردازش‌ها", status: "وضعیت پردازش", statusDesc: "توزیع وضعیت در بازه انتخابی",
  recent: "رویدادهای اخیر", search: "جست‌وجوی عنوان یا وضعیت", noData: "داده‌ای در این بازه وجود ندارد.",
  loading: "در حال دریافت داده…", loadError: "دریافت آمار ممکن نشد. دوباره تلاش کنید.",
  logout: "خروج", menu: "فهرست", collapse: "جمع کردن فهرست", expand: "باز کردن فهرست",
  account: "حساب کاربری", signIn: "ورود", signingIn: "در حال ورود…", email: "ایمیل", password: "رمز عبور",
  demoData: "محیط دمو", loginTitle: "ورود به MYGEN", loginDesc: "دسترسی به داشبورد ژنومیکس", demoLogin: "حساب عمومی دمو",
  completedStatus: "تکمیل‌شده", pendingStatus: "در انتظار", runningStatus: "در حال اجرا", failedStatus: "ناموفق",
  language: "English", selected: "بازه انتخابی", total: "مجموع پردازش‌ها", view: "مشاهده",
};
const en: typeof fa = {
  dashboard: "Dashboard", studio: "Demo Studio", patients: "Patients", samples: "Samples",
  pipeline: "Pipelines", reports: "Reports", review: "Pending approval", variants: "Variants",
  subscription: "Subscription", compliance: "Compliance", audit: "Audit log", settings: "Settings",
  platform: "Genomics platform", overview: "Overview", analytics: "Activity analytics",
  heroTitle: "Genomics overview", heroSubtitle: "Track samples, pipelines and reports in one place.",
  period: "Time range", days7: "7 days", days30: "30 days", days90: "90 days",
  refresh: "Refresh", auto: "Auto refresh", active: "Active pipelines",
  completed: "Completed reports", recommendations: "Drug recommendations", activity: "Daily activity",
  activityDesc: "Samples, reports and pipelines per day in UTC",
  jobs: "Pipelines", status: "Pipeline status", statusDesc: "Distribution for the selected period",
  recent: "Recent activity", search: "Search title or status", noData: "No data in this period.",
  loading: "Loading data…", loadError: "Unable to load analytics. Please retry.",
  logout: "Log out", menu: "Menu", collapse: "Collapse navigation", expand: "Expand navigation",
  account: "Account", signIn: "Sign in", signingIn: "Signing in…", email: "Email", password: "Password",
  demoData: "Demo environment", loginTitle: "Sign in to MYGEN", loginDesc: "Access the genomics dashboard", demoLogin: "Public demo account",
  completedStatus: "Completed", pendingStatus: "Pending", runningStatus: "Running", failedStatus: "Failed",
  language: "فارسی", selected: "Selected period", total: "Total pipelines", view: "View",
};
export type MessageKey = keyof typeof fa;
export type Locale = "fa" | "en";
const Context = createContext<{ locale: Locale; toggle: () => void; t: (key: MessageKey) => string } | null>(null);
export function LocaleProvider({ children }: { children: ReactNode }) {
  const [locale, setLocale] = useState<Locale>(() => {
    try { return localStorage.getItem("mygen_locale") === "en" ? "en" : "fa"; } catch { return "fa"; }
  });
  useEffect(() => {
    document.documentElement.lang = locale;
    document.documentElement.dir = locale === "fa" ? "rtl" : "ltr";
    try { localStorage.setItem("mygen_locale", locale); } catch { /* storage unavailable */ }
  }, [locale]);
  const t = (key: MessageKey) => (locale === "fa" ? fa : en)[key];
  return <Context.Provider value={{ locale, toggle: () => setLocale(v => v === "fa" ? "en" : "fa"), t }}>{children}</Context.Provider>;
}
export function useLocale() {
  const value = useContext(Context);
  if (!value) throw Error("LocaleProvider is required");
  return value;
}
