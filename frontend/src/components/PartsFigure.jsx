import { t } from "../i18n.js";

/** The picture for part-to-whole questions: a bar of equal parts, some shaded. */
export default function PartsFigure({ parts, shaded, lang }) {
  const W = 500;
  const H = 72;
  const pw = W / parts;
  return (
    <svg
      viewBox={`-2 -2 ${W + 4} ${H + 4}`}
      className="w-full max-w-md h-auto my-5"
      role="img"
      aria-label={t(lang, "aria.figure", { parts, shaded })}
    >
      {Array.from({ length: parts }, (_, i) => (
        <rect
          key={i}
          x={i * pw}
          y={0}
          width={pw}
          height={H}
          fill={i < shaded ? "var(--color-marigold)" : "var(--color-sheet)"}
          stroke="var(--color-ink)"
          strokeWidth="2.5"
        />
      ))}
    </svg>
  );
}
