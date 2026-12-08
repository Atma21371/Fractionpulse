import { Fragment } from "react";
import { t } from "../i18n.js";

/** A properly stacked fraction: numerator over a bar over denominator. */
export function Fraction({ n, d, lang = "en", className = "" }) {
  return (
    <span className={`frac ${className}`} role="math" aria-label={t(lang, "aria.frac", { n, d })}>
      <span aria-hidden="true">{n}</span>
      <span className="frac-bar" aria-hidden="true" />
      <span aria-hidden="true">{d}</span>
    </span>
  );
}

const FRACTION_RE = /(\d+)\s*\/\s*(\d+)/g;
// A chain like "1/2 + 1/3 = 5/6" is kept on one line.
const EXPR_RE = /\d+\s*\/\s*\d+(?:\s*[+=−\-×>]\s*\d+\s*\/\s*\d+)*/g;

function Expression({ text, lang, fracClassName }) {
  const out = [];
  let last = 0;
  for (const m of text.matchAll(FRACTION_RE)) {
    if (m.index > last) out.push(text.slice(last, m.index));
    out.push(<Fraction key={m.index} n={m[1]} d={m[2]} lang={lang} className={fracClassName} />);
    last = m.index + m[0].length;
  }
  return <span className="whitespace-nowrap">{out}</span>;
}

/** Renders text, turning every "a/b" into a stacked <Fraction>. */
export function MathText({ text = "", lang = "en", fracClassName = "" }) {
  const parts = [];
  let last = 0;
  for (const m of text.matchAll(EXPR_RE)) {
    if (m.index > last) parts.push(text.slice(last, m.index));
    parts.push(<Expression key={m.index} text={m[0]} lang={lang} fracClassName={fracClassName} />);
    last = m.index + m[0].length;
  }
  if (last < text.length) parts.push(text.slice(last));
  return parts.map((p, i) => <Fragment key={i}>{p}</Fragment>);
}
