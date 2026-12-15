import fs from "fs";
import path from "path";

const css = fs.readFileSync(path.join(__dirname, "../styles/tokens.css"), "utf8");
const token = (name) => css.match(new RegExp(`--color-${name}:\\s*(#[0-9A-Fa-f]{6})`))[1];

const lum = (hex) => {
  const [r, g, b] = [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16) / 255);
  const f = (c) => (c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4);
  return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b);
};
const ratio = (a, b) => {
  const [hi, lo] = [lum(a), lum(b)].sort((x, y) => y - x);
  return (hi + 0.05) / (lo + 0.05);
};

// [text, background, minimum] — 4.5 normal text, 3.0 large text (18px+) only.
const PAIRS = [
  ["ink", "white", 4.5],
  ["ink", "peach", 4.5],
  ["ink", "mint", 4.5],
  ["ink", "lavender", 4.5],
  ["ink", "sky", 4.5],
  ["ink", "brand-backdrop", 4.5],
  ["ink", "line", 4.5],
  ["white", "ink", 4.5],
  ["muted-strong", "white", 4.5],
  ["muted-strong", "brand-backdrop", 4.5],
  ["muted-strong", "line", 4.5],
  ["muted", "white", 3.0],
];

test("contrast ratios of text/fill pairs", () => {
  const rows = PAIRS.map(([fg, bg, min]) => {
    const r = ratio(token(fg), token(bg));
    return { pair: `${fg} on ${bg}`, ratio: r.toFixed(2), min, pass: r >= min };
  });
  const normalMuted = ratio(token("muted"), token("white"));
  rows.push({ pair: "muted on white (normal text, NOT used)", ratio: normalMuted.toFixed(2), min: 4.5, pass: normalMuted >= 4.5 });
  console.log(JSON.stringify(rows, null, 1));
  rows.filter((r) => !r.pair.includes("NOT used")).forEach((r) => expect(r.pass).toBe(true));
});
