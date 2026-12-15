export default function BrandMark({ className = "" }: { className?: string }) {
  return <span className={`brand-mark ${className}`} aria-hidden="true">
    <svg viewBox="0 0 40 40" fill="none">
      <path d="M7 29V11l13 13 13-13v18" stroke="currentColor" strokeWidth="3.2" strokeLinecap="round" strokeLinejoin="round"/>
      <path d="M12 30V20l8 8 8-8v10" stroke="currentColor" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round" opacity=".72"/>
      <circle cx="7" cy="10" r="2.4" fill="currentColor"/><circle cx="33" cy="10" r="2.4" fill="currentColor"/>
    </svg>
  </span>;
}
