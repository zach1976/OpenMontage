import React, { createContext, useContext } from "react";
import { AbsoluteFill, Easing, Img, OffthreadVideo, Sequence, continueRender, delayRender, interpolate, staticFile, useCurrentFrame } from "remotion";
import { SARABUN } from "./fontdata";
import { Girl, Seg, poses, say } from "./Girl";

/** 「每天写会一个泰语字母」：描红练字本。配色跟着字母名字里的那个东西走（props.pal）。 */
const Z = '"PingFang SC",sans-serif', TH = "SarabunB,Thonburi,sans-serif";
if (typeof document !== "undefined") {
  const h = delayRender("font", { timeoutInMilliseconds: 110000 });
  new FontFace("SarabunB", `url(${SARABUN})`).load().then((x) => { (document as any).fonts.add(x); continueRender(h); }).catch(() => continueRender(h));
}
type Pt = [number, number];
const Ctx = createContext<any>({});
const useP = () => useContext(Ctx);
const cl = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;
const ez = (t: number, a: number, d = 0.45) => interpolate(t, [a, a + d], [0, 1], { ...cl, easing: Easing.out(Easing.cubic) });
const eio = (t: number, a: number, b: number) => interpolate(t, [a, Math.max(a + 0.01, b)], [0, 1], { ...cl, easing: Easing.inOut(Easing.quad) });
const pop = (t: number, a: number) => { const u = t - a; return u <= 0 ? 0 : 1 - Math.exp(-u * 10) * Math.cos(u * 13); };

/** 归一化笔画 → 以 (cx,cy) 为中心、不超过 h 高 mw 宽的像素点；k 是缩放（笔画粗细按它算） */
const scaleOf = (paths: Pt[][], h: number, mw: number) => { const a = paths.flat(), xs = a.map((p) => p[0]), ys = a.map((p) => p[1]); return Math.min(h / (Math.max(...ys) - Math.min(...ys)), mw / (Math.max(...xs) - Math.min(...xs))); };
const fit = (paths: Pt[][], cx: number, cy: number, h: number, mw = h * 0.86) => {
  const a = paths.flat(), xs = a.map((p) => p[0]), ys = a.map((p) => p[1]), mx = (Math.min(...xs) + Math.max(...xs)) / 2, my = (Math.min(...ys) + Math.max(...ys)) / 2, k = scaleOf(paths, h, mw);
  return paths.map((s) => s.map(([x, y]) => [cx + (x - mx) * k, cy + (y - my) * k] as Pt));
};
/** 对比用：几个字母共用一个比例、底边对齐，高矮长短才看得出来 */
const fitK = (paths: Pt[][], cx: number, bottom: number, k: number) => { const a = paths.flat(), xs = a.map((p) => p[0]), mx = (Math.min(...xs) + Math.max(...xs)) / 2, by = Math.max(...a.map((p) => p[1])); return paths.map((q) => q.map(([x, y]) => [cx + (x - mx) * k, bottom + (y - by) * k] as Pt)); };
const tall = (paths: Pt[][]) => { const ys = paths.flat().map((p) => p[1]); return Math.max(...ys) - Math.min(...ys); };
const cum = (s: Pt[]) => { const c = [0]; for (let i = 1; i < s.length; i++) c.push(c[i - 1] + Math.hypot(s[i][0] - s[i - 1][0], s[i][1] - s[i - 1][1])); return c; };
/** 取整组笔画走到比例 p 时的点列与笔尖 */
const upto = (ss: Pt[][], p: number) => {
  const cs = ss.map(cum), tot = cs.reduce((a, c) => a + c[c.length - 1], 0); let d = tot * p; const out: Pt[][] = []; let tip: Pt = ss[0][0];
  for (let k = 0; k < ss.length && d > 0; k++) {
    const s = ss[k], c = cs[k], L = c[c.length - 1], q: Pt[] = [s[0]]; let i = 1;
    while (i < s.length && c[i] <= d) q.push(s[i++]);
    if (i < s.length) { const f = (d - c[i - 1]) / Math.max(1e-6, c[i] - c[i - 1]); q.push([s[i - 1][0] + (s[i][0] - s[i - 1][0]) * f, s[i - 1][1] + (s[i][1] - s[i - 1][1]) * f]); }
    out.push(q); tip = q[q.length - 1]; d -= L;
  }
  return { out, tip };
};
const D = (s: Pt[]) => "M" + s.map((p) => p.map((v) => v.toFixed(1)).join(" ")).join("L");
const Svg: React.FC<any> = ({ children }) => <svg viewBox="0 0 1080 1920" width={1080} height={1920} style={{ position: "absolute", left: 0, top: 0, overflow: "visible" }}>{children}</svg>;
const Ink: React.FC<{ ss: Pt[][]; w: number; c: string; o?: number; dash?: string; off?: number }> = ({ ss, w, c, o = 1, dash, off }) => <>{ss.map((s, i) => <path key={i} d={D(s)} fill="none" stroke={c} strokeWidth={w} strokeLinecap="round" strokeLinejoin="round" opacity={o} strokeDasharray={dash} strokeDashoffset={off} />)}</>;
const Pencil: React.FC<{ x: number; y: number; t: number; z?: number }> = ({ x, y, t, z = 1 }) => { const { pal } = useP(); return (
  <g transform={`translate(${x} ${y}) rotate(${32 + 4 * Math.sin(t * 9)}) scale(${z})`}>
    <path d="M0 0L-26-70L26-70Z" fill="#F7D9A8" /><path d="M0 0L-9-25L9-25Z" fill={pal.ink} /><rect x={-26} y={-330} width={52} height={262} fill={pal.second} /><rect x={-9} y={-330} width={18} height={262} fill="#fff" opacity={0.25} /><rect x={-26} y={-362} width={52} height={34} fill="#C9CED6" /><rect x={-26} y={-410} width={52} height={50} rx={14} fill="#F2919B" />
  </g>); };
const Txt: React.FC<any> = ({ x = 540, y, s, c, f = Z, w = 900, o = 1, z = 1, r = 0, children, bg, pad = "6px 34px" }) => { const { pal } = useP(); return (
  <div style={{ position: "absolute", left: x, top: y, transform: `translate(-50%,-50%) scale(${z}) rotate(${r}deg)`, whiteSpace: "nowrap", fontFamily: f, fontWeight: w, fontSize: s, lineHeight: 1.4, color: c || pal.ink, opacity: o, ...(bg ? { background: bg, borderRadius: 24, padding: pad } : {}) }}>{children}</div>); };
const Art: React.FC<{ x: number; bottom: number; h: number; z?: number; flip?: boolean; lean?: number; mw?: number }> = ({ x, bottom, h, z = 1, flip, lean = 0, mw }) => { const { t, id } = useP(); const b = Math.abs(Math.sin(t * 3.4)); return (
  <Img src={staticFile(`art/${id}.png`)} style={{ position: "absolute", height: h, width: mw || h * 1.15, objectFit: "contain", objectPosition: "50% 100%", left: x, top: bottom - h - b * h * 0.05, transform: `translateX(-50%) scale(${(flip ? -1 : 1) * z}, ${z * (0.97 + b * 0.04)}) rotate(${lean + 3 * Math.sin(t * 3.4)}deg)`, transformOrigin: "50% 100%", filter: "drop-shadow(0 14px 14px rgba(80,50,10,.22))" }} />); };

/** 练字本底：格线缓慢上移＋四周飘着淡淡的同一个字母 */
const Paper: React.FC = () => { const { t, pal, letter, variant = 0 } = useP(); const sh = (t * 22) % 120; return (
  <AbsoluteFill style={{ background: pal.bg }}>
    <Svg>{Array.from({ length: 18 }, (_, i) => <line key={i} x1={0} x2={1080} y1={i * 120 - sh} y2={i * 120 - sh} stroke={pal.grid} strokeWidth={3} opacity={0.55} strokeDasharray={i % 2 ? "16 14" : undefined} />)}</Svg>
    {variant === 1 && <Svg>{Array.from({ length: 10 }, (_, i) => <line key={i} y1={0} y2={1920} x1={i * 120} x2={i * 120} stroke={pal.grid} strokeWidth={3} opacity={0.45} />)}</Svg>}
    {variant === 2 && <Svg><circle cx={540} cy={860} r={620 + 20 * Math.sin(t)} fill={pal.pale} opacity={0.5} /><circle cx={540} cy={860} r={430 + 16 * Math.sin(t + 1)} fill={pal.bg} opacity={0.8} /></Svg>}
    {Array.from({ length: 9 }, (_, i) => { const y = 1980 - ((t * (34 + (i % 4) * 12) + i * 233) % 2100), x = (i * 397 + 70) % 1080; return <div key={i} style={{ position: "absolute", left: x + 24 * Math.sin(t + i), top: y, transform: `rotate(${18 * Math.sin(t * 0.8 + i * 2)}deg)`, fontFamily: TH, fontSize: 70 + (i % 3) * 34, lineHeight: 1.4, color: pal.grid, opacity: 0.75 }}>{letter}</div>; })}
  </AbsoluteFill>); };
const Card: React.FC<{ x: number; y: number; w: number; h: number; z?: number; bd?: string }> = ({ x, y, w, h, z = 1, bd }) => { const { pal } = useP(); return (
  <div style={{ position: "absolute", left: x, top: y, width: w, height: h, transform: `scale(${z})`, background: "#FFFEFA", borderRadius: 44, border: `6px solid ${bd || pal.grid}`, boxSizing: "border-box", boxShadow: "0 18px 40px rgba(120,80,20,.16)", overflow: "hidden" }}>
    <svg width={w} height={h} style={{ position: "absolute", left: -6, top: -6 }}><line x1={w / 2} x2={w / 2} y1={0} y2={h} stroke={pal.grid} strokeWidth={3} strokeDasharray="14 14" /><line x1={0} x2={w} y1={h / 2} y2={h / 2} stroke={pal.grid} strokeWidth={3} strokeDasharray="14 14" /></svg></div>); };
const Brand: React.FC = () => { const { pal } = useP(); return (
  <div style={{ position: "absolute", left: 0, right: 0, top: 262, display: "flex", justifyContent: "center", alignItems: "center", gap: 18, fontFamily: Z, fontWeight: 700, fontSize: 40, color: pal.ink }}><Img src={staticFile("app_icon.png")} style={{ width: 60, height: 60, borderRadius: 15 }} />学泰语字母</div>); };

const Hook: React.FC = () => { const { t, pal, path, poster, sw, variant = 0 } = useP(); // 第 0 帧就是封面：全部到位，只留循环动作
  const c = [{ lx: 275, ly: 955, tx: 765, t1: 820, t2: 1005, ax: 770, ab: 690, ah: 320 }, { lx: 805, ly: 955, tx: 315, t1: 820, t2: 1005, ax: 310, ab: 690, ah: 320 }, { lx: 300, ly: 1325, tx: 540, t1: 725, t2: 900, ax: 690, ab: 1610, ah: 380 }][variant];
  const H = 400, W = 310, big = fit(path, c.lx, c.ly, H, W), k = scaleOf(path, H, W) * sw, p = Math.min(1, 0.55 + t * 0.28), tip = upto(big, p).tip, sz = (x: string) => Math.min(variant === 2 ? 150 : 124, (variant === 2 ? 900 : 500) / [...x].length);
  const fs = Math.min(sz(poster.t1), sz(poster.t2)), row = (variant === 2 ? [0, 1, 2, 3] : [0, 1, 2]).map((i) => fit(path, variant === 2 ? 210 + i * 220 : (variant ? 480 : 160) + i * 210, variant === 2 ? 480 : 1420, 170, 160)), rk = scaleOf(path, 170, 160) * sw;
  return <><Card x={c.lx - 205} y={c.ly - 295} w={410} h={590} />
    <Svg><Ink ss={big} w={k} c={pal.pale} /><Ink ss={upto(big, p).out} w={k} c={pal.main} /></Svg>
    <Art x={c.ax} bottom={c.ab} h={c.ah} mw={variant === 2 ? 330 : 440} />
    <Svg>{row.map((r, i) => <Ink key={i} ss={r} w={rk} c={i ? pal.pale : pal.main} o={i ? 0.95 - i * 0.12 : 1} />)}<Pencil x={tip[0]} y={tip[1]} t={t} z={0.8} /></Svg>
    <Txt x={c.tx} y={c.t1} s={fs}>{poster.t1}</Txt><Txt x={c.tx} y={c.t2} s={fs} c={pal.main}>{poster.t2}</Txt></>; };

/** 整幅插画封面（props.hero＝public 里的图）。第 0 帧全部到位；3 秒里镜头推近、字母一直在动。标题必须落在 y 660–1260。 */
const Rays: React.FC<{ c: string; hi?: string; cx?: number; cy?: number; o?: number }> = ({ c, hi = "#fff", cx = 540, cy = 900, o = 0.2 }) => { const { t } = useP(); return <AbsoluteFill style={{ background: `radial-gradient(circle at ${cx}px ${cy}px, ${hi}66, ${c} 62%)`, backgroundColor: c }}><Svg><g transform={`rotate(${t * 9} ${cx} ${cy})`} opacity={o}>{Array.from({ length: 14 }, (_, i) => { const u = (i / 14) * Math.PI * 2, v = u + Math.PI / 14; return <polygon key={i} fill="#fff" points={`${cx},${cy} ${cx + 1900 * Math.cos(u)},${cy + 1900 * Math.sin(u)} ${cx + 1900 * Math.cos(v)},${cy + 1900 * Math.sin(v)}`} />; })}</g></Svg></AbsoluteFill>; };
const HeroTitle: React.FC<{ a: string; b: string; y: number; cb?: string; ink?: string }> = ({ a, b, y, cb = "#FFE14A", ink = "#2B160A" }) => { const { t } = useP(); const n = Math.max([...a].length, [...b].length), s = Math.min(210, 960 / n), st = (w: number) => ({ WebkitTextStroke: `${w}px ${ink}` }); return <>{[a, b].map((x, i) => <div key={i} style={{ position: "absolute", left: 0, right: 0, top: y + i * s * 1.2, height: s * 1.2, transform: `rotate(-2deg) scale(${i ? 1 + 0.018 * Math.sin(t * 5) : 1})` }}>{[1, 0].map((q) => <div key={q} style={{ position: "absolute", left: 0, right: 0, top: q ? 7 : 0, textAlign: "center", whiteSpace: "nowrap", fontFamily: Z, fontWeight: 900, fontSize: s, lineHeight: 1.2, color: q ? ink : i ? cb : "#fff", ...(q ? st(s * 0.17) : {}) }}>{x}</div>)}</div>)}</>; };
const HeroBrand: React.FC = () => <div style={{ position: "absolute", left: 0, right: 0, top: 262, display: "flex", justifyContent: "center" }}><div style={{ display: "flex", alignItems: "center", gap: 16, background: "rgba(255,254,250,.94)", borderRadius: 50, padding: "8px 34px 8px 12px", fontFamily: Z, fontWeight: 700, fontSize: 38, color: "#2B160A" }}><Img src={staticFile("app_icon.png")} style={{ width: 58, height: 58, borderRadius: 15 }} />学泰语字母</div></div>;
/** 高个的角色站在标题后面露出头；横长的东西（船、鱼、乌龟…）放到标题下面，字帖居中放大 */
const HookHero: React.FC = () => { const { t, pal, path, poster, sw, id, ar = 1 } = useP(); const up = ar >= 1.25, lx = up ? 250 : 540, ly = up ? 560 : 545, H = up ? 300 : 320, W = up ? 290 : 420, big = fit(path, lx, ly, H, W), k = scaleOf(path, H, W) * sw, p = Math.min(1, 0.5 + t * 0.3), tip = upto(big, p).tip, cw = up ? 390 : 520;
  const h = up ? Math.min(1240, 900 * ar) : Math.min(550, 900 * ar), b = Math.abs(Math.sin(t * 3)), z = 1 + t * 0.02;
  const art = <Img src={staticFile(`art/${id}.png`)} style={{ position: "absolute", height: h, left: up ? 700 : 430, top: (up ? Math.max(330, 1560 - h) : 1830 - h) - b * 26, transform: `translateX(-50%) scale(${z}) rotate(${(up ? 2.2 : 3) * Math.sin(t * 3)}deg)`, transformOrigin: "50% 100%", filter: "drop-shadow(0 0 5px #fff) drop-shadow(0 0 5px #fff) drop-shadow(0 22px 20px rgba(0,0,0,.28))" }} />;
  return <><Rays c={pal.second} cx={up ? 700 : 540} cy={up ? 620 : 1500} />{art}
    <div style={{ transform: `rotate(${-4 + Math.sin(t * 2)}deg)`, transformOrigin: `${lx}px ${ly}px`, position: "absolute", inset: 0 }}><Card x={lx - cw / 2} y={ly - 205} w={cw} h={410} bd={pal.main} /><Svg><Ink ss={big} w={k} c={pal.pale} /><Ink ss={upto(big, p).out} w={k} c={pal.main} /><Pencil x={tip[0]} y={tip[1]} t={t} z={0.6} /></Svg></div>
    <HeroTitle a={poster.t1} b={poster.t2} y={800} /><HeroBrand /></>; };

const Name: React.FC = () => { const { t, pal, path, rows, word, zh, sw, letter } = useP(); const R = rows.filter((r: any) => r.sc === "name"), nm = R.find((r: any) => r.l === "name"), wd = R.find((r: any) => r.l === "word"), s = R[0].s;
  const L = fit(path, 300, 760, 400, 310), k = scaleOf(path, 400, 310) * sw, hit = (r: any) => 1 + 0.12 * Math.sin(Math.PI * interpolate(t, [r.s, r.e], [0, 1], cl));
  return <><Card x={90} y={490} w={420} h={540} z={ez(t, s - 0.2)} /><Svg><g opacity={ez(t, s)}><Ink ss={L} w={k} c={pal.main} /></g></Svg>
    <Art x={780} bottom={1030} h={520} mw={500} z={pop(t, wd.s - 0.1) * 0.35 + 0.65 * pop(t, s)} />
    {t > nm.s - 0.05 && <Txt y={1170} s={150} f={TH} z={pop(t, nm.s - 0.05) * hit(nm)}>{letter}อ <span style={{ color: pal.main }}>{word}</span></Txt>}
    {t > wd.s - 0.05 && <Txt y={1370} s={100} c="#fff" bg={pal.second} pad="8px 60px" z={pop(t, wd.e - 0.1)}>{zh}</Txt>}</>; };

const Write: React.FC = () => { const { t, pal, path, rows, segs, marks, sw, variant = 0 } = useP(); const R = rows.filter((r: any) => r.sc === "write"), s = R[0].s;
  const p = R.reduce((a: number, r: any, i: number) => { const b0 = i ? segs[i - 1] : 0; return t < r.s ? a : b0 + (segs[i] - b0) * eio(t, r.s + (i ? 0.1 : 0.9), r.e + 0.1); }, 0);
  const L = fit(path, 540, 880, 640, 600), q = scaleOf(path, 640, 600) * sw, u = upto(L, p), k = R.reduce((a: number, r: any, i: number) => (t >= r.s - 0.1 ? i : a), 0), z = 1 + 0.02 * Math.sin(t * 1.4);
  return <><Card x={150} y={450} w={780} h={860} z={ez(t, s - 0.25)} />
    <Svg><g style={{ transform: `scale(${z})`, transformOrigin: "540px 880px" }}><Ink ss={L} w={q} c={pal.pale} /><Ink ss={L} w={6} c="#fff" dash="4 26" off={-t * 60} /><Ink ss={u.out} w={q} c={pal.main} />
      <circle cx={L[0][0][0]} cy={L[0][0][1]} r={26 + 12 * ((t * 1.5) % 1)} fill="none" stroke={pal.second} strokeWidth={8} opacity={p < 0.05 ? 1 - ((t * 1.5) % 1) : 0} /><circle cx={L[0][0][0]} cy={L[0][0][1]} r={18} fill={pal.second} /><Pencil x={u.tip[0]} y={u.tip[1]} t={p < 1 ? t : 0} /></g></Svg>
    <Txt key={k} x={variant === 1 ? 440 : 640} y={1420} s={Math.min(84, 530 / [...marks[k]].length)} c="#fff" bg={pal.second} z={pop(t, R[k].s - 0.08)}>{marks[k]}</Txt>
    <Art x={variant === 1 ? 118 : 962} flip={variant === 1} bottom={1690} h={230} mw={230} z={pop(t, s)} lean={-4} /></>; };

const Wrong: React.FC = () => { const { t, pal, path, rows, wrongs, sw } = useP(); const R = rows.filter((r: any) => r.sc === "wrong"), s = R[0].s, all = [path, ...wrongs.map((w: any) => w.paths)], K = Math.min(...all.map((q: any) => scaleOf(q, 310, 310))), G = K * 0.77, mh = Math.max(...all.map(tall)), good = fitK(path, 540, 1250 + (mh * G) / 2, G), gk = G * sw, one = wrongs.length < 2, miss = wrongs[0].kind;
  return <><Txt y={420} s={84} z={pop(t, s - 0.1)}>{miss === "part" ? "这一笔别漏" : miss === "mirror" ? "方向别写反" : one ? "别和它写混" : wrongs[0].kind === "own" ? "两个地方别写错" : "别和它们写混"}</Txt>
    {wrongs.map((w: any, i: number) => { const cx = one ? 540 : i ? 800 : 280, r = R[i], L = fitK(w.paths, cx, 740 + (mh * K) / 2, K), wk = K * w.sw, a = i ? r.s : r.s + 1.1, p = eio(t, a, r.e - 0.6), x = t - (r.e - 0.55);
      return <React.Fragment key={i}><Card x={cx - 215} y={520} w={430} h={440} z={ez(t, s - 0.2 + i * 0.15)} bd={x > 0 ? "#D93A2B" : undefined} />
        <Svg><Ink ss={L} w={wk} c={pal.pale} o={ez(t, a - 0.3)} />{p > 0 && <Ink ss={upto(L, p).out} w={wk} c={pal.ink} />}
          {x > 0 && <g transform={`translate(${cx + 212} 524) scale(${pop(t, r.e - 0.55)})`}><circle r={52} fill="#D93A2B" /><path d="M-20-20L20 20M20-20L-20 20" stroke="#fff" strokeWidth={14} strokeLinecap="round" /></g>}</Svg>
        {t > a && <Txt x={cx} y={1015} s={58} z={pop(t, a)}>{w.label}</Txt>}</React.Fragment>; })}
    <Card x={350} y={1080} w={380} h={350} z={ez(t, s + 0.1)} bd="#1E8E4E" /><Svg><Ink ss={good} w={gk} c={pal.main} o={0.25} /><Ink ss={upto(good, (((t - s) * 0.45) % 1.35)).out.length ? upto(good, Math.min(1, ((t - s) * 0.45) % 1.35)).out : [good[0].slice(0, 1).concat(good[0].slice(0, 1))]} w={gk} c={pal.main} />
      <g transform={`translate(728 1086) scale(${pop(t, s + 0.4)})`}><circle r={46} fill="#1E8E4E" /><path d="M-20 2L-5 18L22-16" fill="none" stroke="#fff" strokeWidth={13} strokeLinecap="round" strokeLinejoin="round" /></g></Svg></>; };

const App: React.FC<{ s: number }> = ({ s }) => { const { t, pal, rec, id } = useP(); const W = 640, H = (W * 1920) / 886, f = Math.round(s * 30), i = pop(t, s), zoom = 1 + 0.05 * eio(t, s + 1, rec.scoreAt);
  return <><Txt y={400} s={92} z={pop(t, s + 0.1)}>写完就打分</Txt>
    <div style={{ position: "absolute", left: (1080 - W) / 2 - 18, top: 500 + (1 - i) * 500, width: W + 36, height: H + 36, overflow: "hidden", borderRadius: 84, background: "#1B1D22", transform: `scale(${zoom})`, transformOrigin: "50% 60%", boxShadow: "0 30px 70px rgba(80,50,10,.35)" }}>
      <div style={{ position: "absolute", left: 18, top: 18, width: W, height: H, borderRadius: 66, overflow: "hidden", background: "#fff" }}><Sequence from={f} layout="none"><OffthreadVideo src={staticFile(`rec/${id}.mp4`)} startFrom={Math.round(rec.from_ * 30)} playbackRate={rec.rate} muted style={{ position: "absolute", left: 0, top: 0, width: W, height: H }} /></Sequence></div></div>
    {t > rec.scoreAt && <Txt x={850} y={640} s={130} c="#fff" bg={pal.second} pad="4px 40px" r={-7} z={pop(t, rec.scoreAt)}>{rec.score}</Txt>}
    <Art x={150} bottom={1640} h={330} flip z={pop(t, s + 0.4)} /></>; };

const Recall: React.FC = () => { const { t, pal, path, rows, word, zh, sw, letter } = useP(); const R = rows.filter((r: any) => r.sc === "recall"), N = R.filter((r: any) => r.l === "name"), g = interpolate(t, [N[0].e, N[1].s], [0, 1], cl), L = fit(path, 540, 740, 440, 420), k = scaleOf(path, 440, 420) * sw, talk = N.some((r: any) => t > r.s && t < r.e), sz = 1 + (talk ? 0.06 * Math.sin(t * 16) : 0), gap = t > N[0].e && t < N[1].s;
  return <><Card x={260} y={440} w={560} h={600} /><Svg><g style={{ transform: `scale(${sz})`, transformOrigin: "540px 740px" }}><Ink ss={L} w={k} c={pal.pale} /><Ink ss={upto(L, Math.max(0.01, Math.min(1, (t - R[0].s) * 0.5))).out} w={k} c={pal.main} /></g></Svg>
    <Txt y={1160} s={150} f={TH}>{letter}อ <span style={{ color: pal.main }}>{word}</span></Txt><Txt y={/[\u0E38\u0E39]/.test(word) ? 1322 : 1300} s={62} w={700}>{zh}</Txt>
    <Art x={890} bottom={1080} h={330} z={pop(t, R[0].s)} />
    {gap && <><Txt y={1420} s={72} c="#fff" bg={pal.main} z={pop(t, N[0].e + 0.02)}>到你了</Txt><Svg><rect x={290} y={1488} width={500} height={16} rx={8} fill={pal.pale} /><rect x={290} y={1488} width={500 * (1 - g)} height={16} rx={8} fill={pal.main} /></Svg></>}</>; };

const Outro: React.FC<{ s: number }> = ({ s }) => { const { t, pal, outro } = useP(); return <>
  <Img src={staticFile("app_icon.png")} style={{ position: "absolute", left: 415, top: 470, width: 250, height: 250, borderRadius: 58, transform: `scale(${pop(t, s) * (1 + 0.02 * Math.sin(t * 3))})`, boxShadow: "0 18px 40px rgba(20,40,120,.3)" }} />
  <Txt y={810} s={70} w={700} z={pop(t, s + 0.15)}>{outro.line}</Txt><Txt y={950} s={148} c={pal.main} z={pop(t, s + 0.35)}>{outro.brand}</Txt><Txt y={1090} s={70} w={700} z={pop(t, s + 0.55)}>{outro.tail}</Txt>
  <Art x={340} bottom={1690} h={370} z={pop(t, s + 0.3)} /></>; };

/** 桌沿：一把横放的尺子，女孩站在它后面 */
const EDGE = 1690;
const Ruler: React.FC = () => { const { pal } = useP(); return <Svg><rect x={-10} y={EDGE} width={1100} height={240} fill={pal.pale} /><rect x={-10} y={EDGE} width={1100} height={62} fill={pal.second} /><rect x={-10} y={EDGE} width={1100} height={8} fill="#fff" opacity={0.35} />{Array.from({ length: 37 }, (_, i) => <line key={i} x1={i * 30} x2={i * 30} y1={EDGE + 8} y2={EDGE + (i % 5 ? 24 : 40)} stroke="#fff" strokeWidth={4} opacity={0.75} />)}</Svg>; };
const cast = ({ scenes, rows, variant = 0, rec }: any): Seg[] => { const S = Object.fromEntries(scenes.map((s: any) => [s.id, s])), R = (k: string, l?: string) => rows.filter((r: any) => r.sc === k && (!l || r.l === l)), L = { x: 165, flip: true }, N = R("recall", "name");
  return [...poses(0, S.hook.e, variant === 1 ? { ...L, x: 190, v: 500 } : { x: variant ? 940 : 900, v: variant ? 430 : 500 }, "wave", [[1.6, "point"]]),
    ...poses(S.name.s, S.name.e, { x: 905, v: 420 }, "point", say(rows.filter((r: any) => r.sc === "name" && r.l !== "zh"), "point")),
    ...poses(S.write.s, S.write.e, variant === 1 ? { x: 915, v: 370 } : { ...L, v: 370 }, "point", [[S.write.e - 1, "thumbs"]]),
    ...poses(S.wrong.s, S.wrong.e, { x: 905, v: 480 }, "point"),
    ...poses(S.app.s, S.app.e, { x: 960, v: 430 }, "point", [[rec.scoreAt, "thumbs"]]),
    ...poses(S.recall.s, S.recall.e, { ...L, v: 430 }, "point", [[N[0].s - 0.05, "speak"], [N[0].e + 0.05, "listen"], [N[1].s - 0.05, "speak"], [N[1].e + 0.1, "thumbs"]]),
    ...poses(S.outro.s, S.outro.e + 9, { x: 730, v: 480 }, "point", [[S.outro.s + 1.6, "wai"]])]; };

export const Film: React.FC<any> = (props) => { const t = useCurrentFrame() / 30; if (!props.scenes) return null; const sc = props.scenes.find((s: any) => t >= s.s && t < s.e) || props.scenes[props.scenes.length - 1];
  const B: any = { hook: <Hook />, name: <Name />, write: <Write />, wrong: <Wrong />, app: <App s={sc.s} />, recall: <Recall />, outro: <Outro s={sc.s} /> };
  if (props.hero && sc.id === "hook") return <Ctx.Provider value={{ ...props, t }}><HookHero /><Girl t={t} segs={[(props.ar ?? 1) >= 1.25 ? { s: 0, e: 99, x: 190, v: 540, flip: true, pose: t < 1.6 ? "wave" : "point" } : { s: 0, e: 99, x: 930, v: 470, pose: t < 1.6 ? "wave" : "point" }]} edge={1920} /></Ctx.Provider>;
  return <Ctx.Provider value={{ ...props, t }}><Paper /><Girl t={t} segs={cast(props)} edge={EDGE} /><Ruler />{sc.id !== "outro" && <Brand />}{B[sc.id]}</Ctx.Provider>; };

export { Rays, HeroTitle, HeroBrand, Ctx, useP, Z, TH, cl, ez, eio, pop, fit, fitK, scaleOf, tall, cum, upto, Svg, Ink, Pencil, Txt }; // 「分清两个」系列复用
