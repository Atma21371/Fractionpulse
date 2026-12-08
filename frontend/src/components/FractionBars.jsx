import { Fraction } from "./Fraction.jsx";
import { pick, t } from "../i18n.js";

const W = 560;
const H = 40;

const TONES = {
  correct: { fill: "var(--color-marigold)", text: "text-leaf" },
  selected: { fill: "var(--color-sindoor)", text: "text-sindoor" },
};

/** One bar: `d` equal parts per whole, `n` parts filled, drawn on a shared scale. */
function Bar({ n, d, scale, tone, wholeLabel }) {
  const wholeW = W / scale;
  const partW = wholeW / d;
  const count = Math.max(n, d);
  const fill = TONES[tone].fill;
  return (
    <svg viewBox={`0 0 ${W} ${H + 18}`} className="w-full h-auto block" aria-hidden="true">
      <g className="fp-fill" style={{ transformBox: "view-box", transformOrigin: "0 50%" }}>
        {Array.from({ length: n }, (_, i) => (
          <rect key={`f${i}`} x={i * partW} y={0} width={partW} height={H} fill={fill} opacity={tone === "selected" ? 0.85 : 1} />
        ))}
      </g>
      {Array.from({ length: count }, (_, i) => (
        <rect
          key={`o${i}`}
          x={i * partW + 0.75}
          y={0.75}
          width={partW - 1.5}
          height={H - 1.5}
          fill="none"
          stroke="var(--color-ink)"
          strokeWidth="1.5"
          rx="2"
        />
      ))}
      {scale > 1 && (
        <g>
          <line x1={wholeW} x2={wholeW} y1={-2} y2={H + 6} stroke="var(--color-ink)" strokeWidth="2" strokeDasharray="4 3" />
          <text x={wholeW - 4} y={H + 16} textAnchor="end" fontSize="12" fill="var(--color-slate)">
            {wholeLabel}
          </text>
        </g>
      )}
    </svg>
  );
}

export default function FractionBars({ hint, lang, title }) {
  const bars = hint?.bars ?? [];
  if (!bars.length) return null;
  const scale = Math.max(1, ...bars.map((b) => b.numerator / b.denominator));
  return (
    <figure className="mt-5">
      {title && <figcaption className="text-sm font-semibold text-slate mb-3">{title}</figcaption>}
      <div className="space-y-3">
        {bars.map((b) => (
          <div key={b.role} className="grid grid-cols-1 sm:grid-cols-[9.5rem_1fr] items-center gap-x-3 gap-y-1">
            <div className={`flex items-center gap-2 text-sm font-semibold ${TONES[b.role].text}`}>
              <span className="leading-tight">{pick(b, "label", lang)}</span>
              <Fraction n={b.numerator} d={b.denominator} lang={lang} className="text-ink text-lg" />
            </div>
            <Bar n={b.numerator} d={b.denominator} scale={scale} tone={b.role} wholeLabel={t(lang, "fb.whole")} />
          </div>
        ))}
      </div>
    </figure>
  );
}
