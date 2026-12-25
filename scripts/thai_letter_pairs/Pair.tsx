import React from "react";
import { AbsoluteFill, Img, OffthreadVideo, Sequence, interpolate, staticFile, useCurrentFrame } from "remotion";
import { Rays, HeroTitle, HeroBrand, Ctx, useP, Z, TH, cl, ez, eio, pop, fitK, scaleOf, tall, cum, upto, Svg, Ink, Pencil, Txt } from "./Film";
import { Girl, Seg, poses, say } from "./Girl";

/** 「每天分清两个泰语字母」：左右两块颜色对着站，中间一道锯齿缝；差别处让一个字母直接变成另一个。 */
type Pt = [number, number];
const Pic: React.FC<any> = ({ id, x, bottom, h, z = 1, r = 0, flip }) => { const { t } = useP(); const b = Math.abs(Math.sin(t * 3.4 + x)); return <Img src={staticFile(`art/${id}.png`)} style={{ position: "absolute", height: h, width: h * 1.15, objectFit: "contain", objectPosition: "50% 100%", left: x, top: bottom - h - b * h * 0.06, transform: `translateX(-50%) scale(${(flip ? -1 : 1) * z},${z * (0.97 + b * 0.04)}) rotate(${r + 3 * Math.sin(t * 3.4)}deg)`, transformOrigin: "50% 100%", filter: "drop-shadow(0 12px 0 rgba(43,29,16,.14))" }} />; };

/** split：缝的位置（540＝对半；0 / 1080＝整屏一个颜色） */
const Split: React.FC<{ x: number }> = ({ x }) => { const { t, L, variant = 0 } = useP(); const s = (t * 40) % 160, sh = (t * 45) % 120;
  const zig = variant === 0 ? Array.from({ length: 27 }, (_, i) => `${x + (i % 2 ? 26 : -26)},${i * 80 - s}`).join(" ") : variant === 1 ? Array.from({ length: 110 }, (_, i) => `${x + 34 * Math.sin((i * 20) / 75 + t * 1.6)},${i * 20 - 60}`).join(" ") : Array.from({ length: 30 }, (_, i) => { const y = i * 160 - s * 2 - 160, d = i % 2 ? 30 : -30; return `${x + d},${y} ${x + d},${y + 160}`; }).join(" ");
  const St = ({ c, d }: any) => variant === 0 ? <g stroke={c} strokeWidth={46}>{Array.from({ length: 27 }, (_, i) => <line key={i} x1={i * 120 - 1100 + d * sh} y1={1980} x2={i * 120 - 100 + d * sh} y2={-60} />)}</g>
    : variant === 1 ? <g fill={c}>{Array.from({ length: 180 }, (_, i) => { const r = Math.floor(i / 10); return <circle key={i} cx={(i % 10) * 120 + (r % 2 ? 60 : 0)} cy={r * 120 - 60 + d * sh} r={26} />; })}</g>
    : <g fill={c}>{Array.from({ length: 180 }, (_, i) => { const r = Math.floor(i / 10); return (r + i) % 2 ? null : <rect key={i} x={(i % 10) * 120 - 60} y={r * 120 - 120 + d * ((t * 45) % 240) - (d < 0 ? 0 : 120)} width={120} height={120} />; })}</g>;
  return <AbsoluteFill style={{ background: L[1].bg }}><Svg><defs><clipPath id="lf"><polygon points={`-60,-200 ${zig} -60,2100`} /></clipPath></defs><St c={L[1].stripe} d={-1} /><g clipPath="url(#lf)"><rect x={-60} y={-60} width={1200} height={2040} fill={L[0].bg} /><St c={L[0].stripe} d={1} /></g><polyline points={zig} fill="none" stroke="#fff" strokeWidth={14} strokeLinejoin="round" /></Svg></AbsoluteFill>; };
const Tile: React.FC<any> = ({ x, y, w, h, c, z = 1, r = 0, children }) => <div style={{ position: "absolute", left: x - w / 2, top: y - h / 2, width: w, height: h, background: "#FFFEFA", borderRadius: 60, border: `10px solid ${c}`, boxSizing: "border-box", boxShadow: `0 18px 0 ${c}33`, transform: `scale(${z}) rotate(${r}deg)` }}><svg viewBox={`${x - w / 2} ${y - h / 2} ${w} ${h}`} width={w} height={h} style={{ position: "absolute", left: -10, top: -10, overflow: "visible" }}>{children}</svg></div>;
/** 两个字母共用比例、底边对齐 */
const useGlyph = () => { const { L, sw } = useP(); return (i: number, cx: number, cy: number, h: number, mw: number) => { const k = Math.min(...L.map((l: any) => scaleOf(l.path, h, mw))), mh = Math.max(...L.map((l: any) => tall(l.path))); return { ss: fitK(L[i].path, cx, cy + (mh * k) / 2, k) as Pt[][], w: k * sw, k }; }; };
const Brand: React.FC = () => { const { pal } = useP(); return <div style={{ position: "absolute", left: 0, right: 0, top: 258, display: "flex", justifyContent: "center" }}><div style={{ display: "flex", alignItems: "center", gap: 16, background: "#FFFEFA", borderRadius: 50, padding: "8px 34px 8px 12px", fontFamily: Z, fontWeight: 700, fontSize: 38, color: pal.ink }}><Img src={staticFile("app_icon.png")} style={{ width: 58, height: 58, borderRadius: 15 }} />学泰语字母</div></div>; };
const Bar: React.FC<{ a: number; b: number; y?: number }> = ({ a, b, y = 1400 }) => { const { t, pal } = useP(); if (t < a || t > b) return null; const g = interpolate(t, [a, b], [1, 0], cl); return <Svg><rect x={240} y={y} width={600} height={34} rx={17} fill="#FFFEFA" /><rect x={247} y={y + 7} width={586 * g} height={20} rx={10} fill={pal.ink} /></Svg>; };

const Two: React.FC<any> = ({ y = 830, w = 400, h = 440, gh = 290, wob = 1, draw }) => { const { t, L } = useP(); const G = useGlyph(); return <>{[0, 1].map((i) => { const x = i ? 795 : 285, g = G(i, x, y, gh, w - 110), p = draw ? draw(i) : 1; return <Tile key={i} x={x} y={y} w={w} h={h} c={L[i].main} r={wob * (i ? 1 : -1) * (2.5 + 1.5 * Math.sin(t * 3 + i))}><Ink ss={g.ss} w={g.w} c={p < 1 ? "#EFE6D6" : L[i].main} />{p < 1 && p > 0 && <Ink ss={upto(g.ss, p).out} w={g.w} c={L[i].main} />}</Tile>; })}</>; };

const Hook: React.FC<{ guess?: boolean }> = ({ guess }) => { const { t, L, poster, rows, variant = 0 } = useP(); const up = variant === 1, ty = up ? 785 : 1135, cy = up ? 1090 : 825; const fs = Math.min(168, 900 / Math.max([...poster.t1].length, [...poster.t2].length)), r = rows.find((q: any) => q.sc === "guess"), nx = rows.find((q: any) => q.sc === "meet"); // 第 0 帧就是封面
  return <><Two y={cy} h={330} gh={235} />
    <div style={{ position: "absolute", left: 60, top: ty - 123, width: 960, height: 246, borderRadius: 56, background: "#2B1D10" }} />
    {guess ? <Txt y={ty} s={150} c="#fff" z={pop(t, r.s - 0.05)}>谁是谁</Txt> : <><Txt y={ty - 59} s={Math.min(fs, 112)} c={L[0].bg}>{poster.t1}</Txt><Txt y={ty + 59} s={Math.min(fs, 112)} c={L[1].bg}>{poster.t2}</Txt></>}
    <Pic id={L[1].id} x={600} bottom={1690} h={270} r={2} /><Pic id={L[0].id} x={430} bottom={1660} h={300} r={-3} />
    <Txt x={165} y={1420} s={150} r={12 + 6 * Math.sin(t * 5)} c="#2B1D10">?</Txt>
    {guess && <Bar a={r.e} b={nx.s - 0.15} y={560} />}</>; };

/** 封面：两个主角在下面对峙，字母牌在上面，标题横在中间 */
const HookHero: React.FC = () => { const { t, L, poster, ars = [1, 1] } = useP(); const push = 26 * Math.max(0, Math.sin(t * 3)); return <><Split x={540} />
  <Two y={560} w={450} h={410} gh={290} wob={1.7} />
  {[0, 1].map((i) => { const h = Math.min(545, 500 * ars[i]); return <Img key={i} src={staticFile(`art/${L[i].id}.png`)} style={{ position: "absolute", height: h, left: i ? 800 - push : 280 + push, top: 1850 - h - Math.abs(Math.sin(t * 3 + i)) * 22, transform: `translateX(-50%) rotate(${(i ? -1 : 1) * (3 + 3 * Math.sin(t * 3))}deg)`, transformOrigin: "50% 100%", filter: "drop-shadow(0 0 5px #fff) drop-shadow(0 0 5px #fff) drop-shadow(0 18px 16px rgba(0,0,0,.25))" }} />; })}
  <HeroTitle a={poster.t1} b={poster.t2} y={800} /><HeroBrand /></>; };

const Meet: React.FC = () => { const { t, L, rows } = useP(); const R = rows.filter((r: any) => r.sc === "meet"), G = useGlyph();
  return <>{[0, 1].map((i) => { const x = i ? 795 : 285, a = R[i * 2], n = R[i * 2 + 1], on = i ? t >= a.s - 0.1 : t < R[2].s - 0.1, g = G(i, x, 680, 300, 300), z = 1 + 0.07 * (i ? eio(t, a.s - 0.1, a.s + 0.2) : 1 - eio(t, R[2].s - 0.2, R[2].s + 0.1)), sing = t > n.s && t < n.e ? 0.05 * Math.sin(t * 16) : 0;
    return <React.Fragment key={i}><Tile x={x} y={680} w={410} h={470} c={L[i].main} z={z + sing} r={(i ? 1 : -1) * 2}><Ink ss={g.ss} w={g.w} c={L[i].main} o={on || t > a.s ? 1 : 0.35} /></Tile>
      {t > a.s && <><Pic id={L[i].id} x={x} bottom={1270} h={300} z={pop(t, a.s + 0.25)} /><Txt x={x} y={1345} s={104} c="#fff" bg={L[i].main} pad="2px 44px" z={pop(t, a.s + 0.35)}>{L[i].zh}</Txt></>}
      {t > n.s - 0.05 && <Txt x={x} y={1500} s={74} f={TH} z={pop(t, n.s - 0.05)}>{L[i].ch}อ {L[i].word}</Txt>}</React.Fragment>; })}</>; };

/** 沿整条笔画等距取点，两个字母逐点插值 */
const even = (s: Pt[], n: number) => { const c = cum(s), T = c[c.length - 1]; let j = 1; return Array.from({ length: n }, (_, i) => { const d = (T * i) / (n - 1); while (j < s.length - 1 && c[j] < d) j++; const f = Math.min(1, Math.max(0, (d - c[j - 1]) / Math.max(1e-6, c[j] - c[j - 1]))); return [s[j - 1][0] + (s[j][0] - s[j - 1][0]) * f, s[j - 1][1] + (s[j][1] - s[j - 1][1]) * f] as Pt; }); };
const morphAt = (t: number, R: any[]) => (t < R[1].s ? 0.5 - 0.5 * Math.cos(Math.max(0, t - R[0].s) * 3.2) : t < R[2].s ? 1 - eio(t, R[1].s - 0.05, R[1].s + 0.3) && 0 : eio(t, R[2].s + 0.1, R[2].s + 0.8));
const Diff: React.FC = () => { const { t, L, rows, part, focus, pal } = useP(); const R = rows.filter((r: any) => r.sc === "diff"), G = useGlyph(), m = morphAt(t, R), A = G(0, 540, 900, 640, 600), B = G(1, 540, 900, 640, 600);
  const n = 260, p = even(A.ss[0], n), q = even(B.ss[0], n), ss: Pt[][] = [p.map(([x, y], i) => [x + (q[i][0] - x) * m, y + (q[i][1] - y) * m] as Pt)];
  if (m > 0.02 && B.ss.length > 1) ss.push(...upto(B.ss.slice(1), m).out); if (m < 0.98 && A.ss.length > 1) ss.push(...upto(A.ss.slice(1), 1 - m).out);
  const mh = Math.max(...L.map((l: any) => tall(l.path))), at = (v: number) => (focus[0][v] + (focus[1][v] - focus[0][v]) * m) * A.k, fx = 540 + at(0), fy = 900 + (mh * A.k) / 2 + at(1), i = m > 0.5 ? 1 : 0, u = (t * 1.2) % 1;
  return <><Tile x={540} y={900} w={800} h={860} c={L[i].main}><Ink ss={i ? A.ss : B.ss} w={A.w} c="#EFE6D6" /><Ink ss={ss} w={A.w} c={L[i].main} />
      <circle cx={fx} cy={fy} r={112 + 8 * Math.sin(t * 6)} fill="none" stroke={pal.ink} strokeWidth={12} strokeDasharray="34 20" strokeDashoffset={-t * 60} /><circle cx={fx} cy={fy} r={112 + 70 * u} fill="none" stroke={pal.ink} strokeWidth={6} opacity={0.5 * (1 - u)} /></Tile>
    {t < R[1].s ? <Txt y={1450} s={104} c="#fff" bg={pal.ink} z={pop(t, R[0].s)}>看{part}</Txt> : <><Txt key={i} x={555} y={1450} s={Math.min(90, 560 / [...(L[i].zh + L[i].tag)].length)} c="#fff" bg={L[i].main} z={pop(t, R[i + 1].s + (i ? 0.45 : 0))}>{L[i].zh} {L[i].tag}</Txt><Pic id={L[i].id} x={125} bottom={1560} h={200} z={pop(t, R[i + 1].s + (i ? 0.45 : 0))} /></>}</>; };

const Write: React.FC = () => { const { t, L, rows, pal } = useP(); const R = rows.filter((r: any) => r.sc === "write"), G = useGlyph(), k = t < R[1].s - 0.1 ? 0 : 1, a = [R[0].s + 0.5, R[1].s], b = [R[0].e + 0.25, R[1].e + 0.45];
  const P = [0, 1].map((i) => eio(t, a[i], b[i])), g = [G(0, 285, 830, 400, 340), G(1, 795, 830, 400, 340)], tip = upto(g[k].ss, Math.max(0.001, P[k])).tip;
  return <>{[0, 1].map((i) => <Tile key={i} x={i ? 795 : 285} y={830} w={450} h={620} c={L[i].main} z={i === k ? 1.02 + 0.01 * Math.sin(t * 5) : 0.95}><Ink ss={g[i].ss} w={g[i].w} c="#EFE6D6" /><Ink ss={g[i].ss} w={4} c="#C9B99A" dash="4 20" />{P[i] > 0 && <Ink ss={upto(g[i].ss, P[i]).out} w={g[i].w} c={L[i].main} />}</Tile>)}
    <Svg><Pencil x={tip[0]} y={tip[1]} t={t} z={0.85} /></Svg><Txt key={k} x={k ? 795 : 285} y={1240} s={88} c="#fff" bg={L[k].main} z={pop(t, a[k])}>{L[k].tag}</Txt>
    <Pic id={L[k].id} x={k ? 795 : 285} bottom={1640} h={290} z={pop(t, a[k])} /></>; };

const Quiz: React.FC = () => { const { t, L, rows, quiz = [1, 0] } = useP(); const R = rows.filter((r: any) => r.sc === "quiz"), k = t < R[2].s - 0.15 ? 0 : 1, i = quiz[k], q = R[k * 2], n = R[k * 2 + 1], ans = t > n.s - 0.1, G = useGlyph(), g = G(i, 540, 760, 420, 400);
  return <><Tile key={k} x={540} y={760} w={600} h={620} c={ans ? L[i].main : "#2B1D10"} z={pop(t, q.s - 0.1)} r={ans ? 0 : 3 * Math.sin(t * 6)}><Ink ss={g.ss} w={g.w} c={ans ? L[i].main : "#2B1D10"} /></Tile>
    {[0, 1].map((j) => <React.Fragment key={j}><Pic id={L[j].id} x={j ? 850 : 230} bottom={1510} h={300} z={ans ? (j === i ? 1.12 : 0.7) : 0.95} /><Txt x={j ? 850 : 230} y={1585} s={Math.min(84, 300 / [...L[j].zh].length)} c="#fff" bg={ans && j !== i ? "#A89B86" : L[j].main} pad="0px 40px">{L[j].zh}</Txt></React.Fragment>)}
    <Bar a={q.e} b={n.s - 0.1} y={1110} /></>; };

const Word: React.FC = () => { const { t, L, rows, word } = useP(); const R = rows.filter((r: any) => r.sc === "word"), i = word.of, ans = t > R[1].s - 0.05, k = word.th.indexOf(word.head), say = t > R[2].s && t < R[2].e ? 0.06 * Math.sin(t * 16) : 0;
  return <><Tile x={540} y={760} w={760} h={560} c={ans ? L[i].main : "#2B1D10"} z={pop(t, R[0].s - 0.1)} /><Txt y={/[\u0E31\u0E34-\u0E37][\u0E48-\u0E4B]/.test(word.th) ? 790 : 735} s={Math.min(/[\u0E31\u0E34-\u0E37][\u0E48-\u0E4B]/.test(word.th) ? 260 : 320, 1050 / [...word.th.replace(/[\u0E31\u0E34-\u0E3A\u0E47-\u0E4E]/g, "")].length)} f={TH} z={pop(t, R[0].s) + say} r={ans ? 0 : 2 * Math.sin(t * 5)}>{word.th.slice(0, k)}<span style={{ color: ans ? L[i].main : undefined }}>{word.head}</span>{word.th.slice(k + word.head.length)}</Txt>
    {ans ? <><Pic id={L[i].id} x={205} bottom={1500} h={310} z={pop(t, R[1].s - 0.05)} /><Txt x={590} y={1280} s={Math.min(110, 340 / [...L[i].zh].length)} c="#fff" bg={L[i].main} z={pop(t, R[1].s)}>{L[i].zh}</Txt></> : [0, 1].map((j) => <Pic key={j} id={L[j].id} x={j ? 850 : 230} bottom={1510} h={300} />)}
    {t > R[3].s - 0.05 && <Txt x={590} y={1440} s={Math.min(90, 430 / [...word.zh].length)} z={pop(t, R[3].s - 0.05)}>{word.zh}</Txt>}<Bar a={R[0].e} b={R[1].s - 0.1} y={1110} /></>; };

const App: React.FC<{ s: number }> = ({ s }) => { const { t, rec, id, L, variant = 0 } = useP(); const W = 580, H = (W * 1920) / 886, i = pop(t, s);
  return <><Txt y={410} s={92} z={pop(t, s + 0.1)}>{["选错了再考一次", "分不清就多练", "选错的再考一遍"][variant]}</Txt><div style={{ position: "absolute", left: (1080 - W) / 2 - 18, top: 500 + (1 - i) * 500, width: W + 36, height: H + 36, overflow: "hidden", borderRadius: 84, background: "#1B1D22", boxShadow: "0 24px 0 rgba(43,29,16,.15)" }}><div style={{ position: "absolute", left: 18, top: 18, width: W, height: H, borderRadius: 66, overflow: "hidden", background: "#fff" }}><Sequence from={Math.round(s * 30)} layout="none"><OffthreadVideo src={staticFile(`quiz/${id}.mp4`)} playbackRate={rec.rate} muted style={{ width: W, height: H }} /></Sequence></div></div>
    <Pic id={L[0].id} x={122} bottom={1390} h={195} z={pop(t, s + 0.4)} /><Pic id={L[1].id} x={122} bottom={1680} h={195} z={pop(t, s + 0.6)} /></>; };

const Outro: React.FC<{ s: number }> = ({ s }) => { const { t, L, outro } = useP(); return <><Tile x={540} y={790} w={880} h={820} c="#2B1D10" z={0.7 + 0.3 * pop(t, s)} />
  <Img src={staticFile("app_icon.png")} style={{ position: "absolute", left: 425, top: 440, width: 230, height: 230, borderRadius: 54, transform: `scale(${pop(t, s) * (1 + 0.02 * Math.sin(t * 3))})` }} />
  <Txt y={760} s={66} w={700} z={pop(t, s + 0.15)}>{outro.line}</Txt><Txt y={900} s={142} c={L[0].main} z={pop(t, s + 0.35)}>{outro.brand}</Txt><Txt y={1040} s={66} w={700} z={pop(t, s + 0.55)}>{outro.tail}</Txt>
  <Pic id={L[0].id} x={205} bottom={1690} h={290} z={pop(t, s + 0.3)} /><Pic id={L[1].id} x={875} bottom={1690} h={290} z={pop(t, s + 0.45)} /></>; };

/** 桌沿：左右两色的台边，女孩站在后面；「揭晓」那段两列排满，她不出来 */
const EDGE = 1690;
const Ledge: React.FC<{ x: number }> = ({ x }) => { const { L } = useP(), c = Math.max(0, Math.min(1080, x)); return <Svg><rect x={0} y={EDGE} width={c} height={240} fill={L[0].stripe} /><rect x={0} y={EDGE} width={c} height={30} fill={L[0].main} /><rect x={c} y={EDGE} width={1080 - c} height={240} fill={L[1].stripe} /><rect x={c} y={EDGE} width={1080 - c} height={30} fill={L[1].main} /></Svg>; };
const cast = ({ scenes, rows }: any): Seg[] => { const S = Object.fromEntries(scenes.map((s: any) => [s.id, s])), R = (k: string) => rows.filter((r: any) => r.sc === k), W = R("write"), Q = R("quiz"), D = R("word"), g = R("guess")[0], mid = { x: 540, v: 430 };
  return [...poses(0, S.guess.e, { x: 905, v: 410 }, "wave", [[1.6, "point"], [g.e, "listen"]]),
    ...poses(S.diff.s, S.diff.e, { x: 955, v: 340 }, "point"),
    ...poses(S.write.s, W[1].s - 0.1, { x: 795, v: 400 }, "point"), ...poses(W[1].s - 0.1, S.write.e, { x: 285, v: 400, flip: true }, "point"),
    ...poses(S.quiz.s, S.quiz.e, mid, "point", [[Q[0].e, "listen"], [Q[1].s - 0.05, "speak"], [Q[1].e + 0.1, "thumbs"], [Q[2].s, "point"], [Q[2].e, "listen"], [Q[3].s - 0.05, "speak"], [Q[3].e + 0.1, "thumbs"]]),
    ...poses(S.word.s, D[1].s - 0.05, mid, "point", [[D[0].e, "listen"]]), ...poses(D[1].s - 0.05, S.word.e, { x: 925, v: 430 }, "thumbs", [[D[2].s - 0.05, "speak"], [D[2].e + 0.1, "point"]]),
    ...poses(S.app.s, S.app.e, { x: 960, v: 420 }, "point", [[S.app.e - 1.3, "thumbs"]]),
    ...poses(S.outro.s, S.outro.e + 9, mid, "point", [[S.outro.s + 1.6, "wai"]])]; };

export const Pair: React.FC<any> = (props) => { const t = useCurrentFrame() / 30; if (!props.scenes) return null; const sc = props.scenes.find((s: any) => t >= s.s && t < s.e) || props.scenes[props.scenes.length - 1];
  const D = props.rows.filter((r: any) => r.sc === "diff"), x = sc.id === "diff" ? 1140 - 1200 * morphAt(t, D) : 540;
  const B: any = { hook: <Hook />, guess: <Hook guess />, meet: <Meet />, diff: <Diff />, write: <Write />, quiz: <Quiz />, word: <Word />, app: <App s={sc.s} />, outro: <Outro s={sc.s} /> };
  if (props.hero && sc.id === "hook") return <Ctx.Provider value={{ ...props, t }}><HookHero /></Ctx.Provider>;
  return <Ctx.Provider value={{ ...props, t }}><Split x={x} /><Girl t={t} segs={cast(props)} edge={EDGE} /><Ledge x={x} />{sc.id !== "outro" && <Brand />}{B[sc.id]}</Ctx.Provider>; };
