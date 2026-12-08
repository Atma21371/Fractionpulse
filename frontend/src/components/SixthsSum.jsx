import { Fraction } from "./Fraction.jsx";

/** 1/2 + 1/3 = 5/6, drawn in sixths. Fills once on load. */
export default function SixthsSum({ lang }) {
  const rows = [
    { n: 1, d: 2, fill: 3, offset: 0, op: null },
    { n: 1, d: 3, fill: 2, offset: 3, op: "+" },
    { n: 5, d: 6, fill: 5, offset: 0, op: "=" },
  ];
  const pw = 52;
  return (
    <div className="space-y-4" aria-hidden="true">
      {rows.map((r, i) => (
        <div key={i} className="flex items-center gap-4">
          <span className="w-5 text-2xl font-bold text-slate text-center">{r.op}</span>
          <Fraction n={r.n} d={r.d} lang={lang} className="text-3xl w-10" />
          <svg viewBox={`0 0 ${pw * 6 + 4} 44`} className="flex-1 max-w-[320px] h-auto">
            <g
              className="fp-fill"
              style={{ transformBox: "view-box", transformOrigin: `${2 + r.offset * pw}px 50%`, animationDelay: `${250 + i * 420}ms` }}
            >
              {Array.from({ length: r.fill }, (_, k) => (
                <rect key={k} x={2 + (r.offset + k) * pw} y={2} width={pw} height={40} fill={i === 2 ? "var(--color-marigold)" : "var(--color-ink-soft)"} />
              ))}
            </g>
            {Array.from({ length: 6 }, (_, k) => (
              <rect key={k} x={2 + k * pw} y={2} width={pw} height={40} fill="none" stroke="var(--color-ink)" strokeWidth="2" />
            ))}
          </svg>
        </div>
      ))}
    </div>
  );
}
