export default function HelixArtwork() {
  const count = 24;
  const point = (i: number, phase: number) => {
    const x = 20 + i * 12.5;
    const y = 110 + 48 * Math.sin(i * 0.30 + phase);
    return [x, y] as const;
  };
  const path = (phase: number) => Array.from({length: count + 1}, (_, i) => {
    const [x,y] = point(i, phase);
    return `${i === 0 ? "M" : "L"}${x.toFixed(2)} ${y.toFixed(2)}`;
  }).join(" ");
  return <svg className="helix-art" viewBox="0 0 360 220" fill="none" aria-hidden="true">
    <defs>
      <linearGradient id="helix-stroke" x1="0" x2="1" y1="0" y2="1">
        <stop stopColor="#5eead4"/><stop offset="1" stopColor="#60a5fa"/>
      </linearGradient>
      <radialGradient id="helix-glow"><stop stopColor="#2dd4bf" stopOpacity=".22"/><stop offset="1" stopColor="#2dd4bf" stopOpacity="0"/></radialGradient>
    </defs>
    <ellipse cx="180" cy="110" rx="180" ry="105" fill="url(#helix-glow)"/>
    <g transform="rotate(-24 180 110)">
      {Array.from({length:count+1},(_,i) => {
        const [x,y1]=point(i,0), [,y2]=point(i,Math.PI);
        return <g key={i}><line x1={x} y1={y1} x2={x} y2={y2} stroke="#8ae9df" strokeOpacity=".38" strokeWidth="1.5"/>
          {i % 2 === 0 && <><circle cx={x} cy={y1} r="3" fill="#5eead4"/><circle cx={x} cy={y2} r="2.5" fill="#93c5fd"/></>}</g>;
      })}
      <path d={path(0)} stroke="url(#helix-stroke)" strokeWidth="3" strokeLinejoin="round"/>
      <path d={path(Math.PI)} stroke="#7ab8fa" strokeWidth="2.5" strokeOpacity=".9" strokeLinejoin="round"/>
    </g>
    <circle cx="42" cy="45" r="2" fill="#99f6e4" opacity=".7"/>
    <circle cx="310" cy="174" r="2.5" fill="#93c5fd" opacity=".7"/>
  </svg>;
}
