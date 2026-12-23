import React, { createContext, useContext } from "react";
import { AbsoluteFill, Easing, Img, continueRender, delayRender, interpolate, staticFile } from "remotion";
import { VIET } from "./fontdata";
import { LAND, RIVERS } from "./mapdata";

/** 白天纸本配色：ivory 是正文墨色（名字沿用），paper 才是米白 */
export const K = { ink: "#16324F", deep: "#E4F1F6", ivory: "#17324D", paper: "#FFFDF6", red: "#D9472B", gold: "#B86A00", blue: "#1F5FA8", green: "#1F7A58", purple: "#7A4A9E", dim: "#4F6072" };
const light = (c: string) => /^#[0-9a-f]{6}$/i.test(c) ? parseInt(c.slice(1, 3), 16) * 0.3 + parseInt(c.slice(3, 5), 16) * 0.59 + parseInt(c.slice(5, 7), 16) * 0.11 > 170 : c === "#fff";
export const Z = '"PingFang SC",sans-serif', S = '"PingFang SC",sans-serif', VI = "BeViet,Helvetica,sans-serif", KH = '"Khmer Sangam MN",sans-serif';
if (typeof document !== "undefined") {
  const h = delayRender("font", { timeoutInMilliseconds: 110000, retries: 2 });
  const f = new FontFace("BeViet", `url(${VIET})`);
  f.load().then((x) => { (document as any).fonts.add(x); continueRender(h); }).catch(() => continueRender(h));
}
export type Row = { s: number; e: number; l: string; x: string };
export const Ctx = createContext<{ t: number; rows: Row[]; s: number; e: number; gpt: string[] }>({} as any);
export const useC = () => {
  const c = useContext(Ctx);
  const row = (p: string, n = 0) => { const r = c.rows.filter((r) => r.x.startsWith(p))[n]; if (!r) throw new Error("找不到旁白：" + p); return r; };
  return { ...c, row, at: (p: string, n = 0) => row(p, n).s };
};
export const cl = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;
export const ez = (t: number, a: number, d = 0.5) => interpolate(t, [a, a + d], [0, 1], { ...cl, easing: Easing.out(Easing.cubic) });
export const eio = (t: number, a: number, d = 1) => interpolate(t, [a, a + d], [0, 1], { ...cl, easing: Easing.inOut(Easing.cubic) });
export const pop = (t: number, a: number) => { const u = t - a; return u <= 0 ? 0 : 1 - Math.exp(-u * 11) * Math.cos(u * 15); };
export const mix = (a: number, b: number, p: number) => a + (b - a) * p;

export const Txt: React.FC<{ x?: number; y: number; size: number; c?: string; f?: string; w?: number; o?: number; sc?: number; rot?: number; sh?: boolean; ls?: number; children: any }> =
  ({ x = 540, y, size, c = K.ivory, f = Z, w = 900, o = 1, sc = 1, rot = 0, sh = true, ls = 0, children }) => { const T = useContext(Ctx).t || 0, fl = size >= 60 && sh ? 1 : 0; return (
    <div style={{ position: "absolute", left: x, top: y, transform: `translate(-50%,-50%) translateY(${fl * 6 * Math.sin(T * 2.1 + x * 0.006 + y * 0.004)}px) scale(${sc}) rotate(${rot + fl * 0.5 * Math.sin(T * 1.7 + y * 0.01)}deg)`, whiteSpace: "nowrap", fontFamily: f, fontWeight: w, fontSize: size, lineHeight: 1.4, color: c, opacity: o, letterSpacing: ls,
      textShadow: !sh ? "none" : light(c) ? "0 4px 14px rgba(40,20,10,.55), 0 2px 3px rgba(40,20,10,.5)" : "0 0 5px #FFF9EA, 0 0 12px #FFF9EA, 0 0 26px rgba(255,249,234,.95)" }}>{children}</div>
  ); };
export const Pop: React.FC<any> = ({ a, ...p }) => { const { t } = useC(); return t < a ? null : <Txt {...p} sc={(p.sc ?? 1) * pop(t, a)} />; };
export const Tag: React.FC<{ a: number; n: string; name: string }> = ({ a, n, name }) => {
  const { t } = useC(); if (t < a) return null; const p = ez(t, a, 0.25);
  return <div style={{ position: "absolute", left: 90, top: 350, transform: `scale(${mix(1.7, 1, p)}) rotate(-4deg)`, opacity: p, transformOrigin: "left center", border: `7px solid ${K.red}`, borderRadius: 12, padding: "2px 26px", fontFamily: Z, fontWeight: 900, fontSize: 62, lineHeight: 1.4, color: K.paper, background: "rgba(190,62,42,.95)" }}>{n}<span style={{ marginLeft: 24 }}>{name}</span></div>;
};
export const Stamp: React.FC<{ a: number; x: number; y: number; size?: number; rot?: number; c?: string; bg?: string; children: any }> = ({ a, x, y, size = 80, rot = -8, c = K.red, bg = "rgba(255,249,234,.94)", children }) => {
  const { t } = useC(); if (t < a) return null; const p = ez(t, a, 0.2);
  return <div style={{ position: "absolute", left: x, top: y, transform: `translate(-50%,-50%) rotate(${rot}deg) scale(${mix(2.2, 1, p)})`, opacity: p, border: `9px solid ${c}`, color: c, background: bg, borderRadius: 16, padding: "4px 34px", fontFamily: Z, fontWeight: 900, fontSize: size, lineHeight: 1.4, whiteSpace: "nowrap" }}>{children}</div>;
};
export const Note: React.FC<{ y?: number; o?: number; children: any }> = ({ y = 1330, o = 1, children }) => <Txt y={y} size={28} f={S} w={500} c="#4A5570" o={o}>{children}</Txt>;

/** 空气层：剪纸云慢慢飘、花瓣斜落，让每个画面都有东西在动 */
const PET = ["#7FB2DE", "#A9D3E6", "#F7B733", "#F2946F"];
export const Air: React.FC<{ n?: number; cloud?: number; seed?: number }> = ({ n = 16, cloud = 1, seed = 0 }) => { const { t } = useC(); return <svg viewBox="0 0 1080 1920" width={1080} height={1920} style={{ position: "absolute", left: 0, top: 0 }}>
  {cloud > 0 && [[165, 1, 30, 0], [1700, 1.15, -34, 300], [1830, 0.8, 26, 900]].map(([y, z, v, o], i) => <g key={i} transform={`translate(${((((t + seed) * v + o) % 1500) + 1500) % 1500 - 210} ${y + 8 * Math.sin(t * 1.3 + i)}) scale(${z}) rotate(${5 * Math.sin(t * 0.9 + i)})`} opacity={cloud}><path d="M0 0L150-34A155 62 0 1 1 118-46Z" fill="#7DB97A" stroke="#2F5B3A" strokeWidth={6} strokeLinejoin="round" />{[-140, -80, 60, 115].map((x) => <path key={x} d={`M0 0L${x} ${x < 0 ? 26 : 34}`} stroke="#2F5B3A" strokeWidth={4} />)}{i === 1 && <g transform="translate(-60 -40)">{[-50, -25, 0, 25, 50].map((r) => <path key={r} d="M0 10C-26-20-18-62 0-86C18-62 26-20 0 10Z" fill={r ? "#F6A9AE" : "#EE7F8B"} stroke="#8E2E3E" strokeWidth={5} transform={`rotate(${r})`} />)}</g>}</g>)}
  {Array.from({ length: n }, (_, i) => { const r = (q: number) => { const v = Math.sin((i + 1) * q + seed) * 43758.5; return v - Math.floor(v); }; const sp = 70 + 70 * r(3.1), y = ((r(7.7) * 2050 + t * sp) % 2050) - 60, x = ((r(12.9) * 1250 - t * sp * 0.45 + 60 * Math.sin(t * 1.1 + i)) % 1250 + 1250) % 1250 - 80, z = 0.8 + r(5.3) * 0.9; return <path key={i} d="M0-20C16-12 18 8 0 22C-16 8-14-10 0-20Z" fill={PET[i % 4]} opacity={0.85} transform={`translate(${x} ${y}) rotate(${t * 60 * (i % 2 ? 1 : -1) + i * 40}) scale(${z} ${z * (0.45 + 0.55 * Math.abs(Math.sin(t * 1.6 + i)))})`} />; })}</svg>; };
/** 自绘插画登记处（Draw.tsx 填） */
export const DRAW: Record<string, React.FC<any>> = {};
/** 插画底：推近＋轻摇；dim>=.4 时铺一层纸色，给密集文字让位 */
export const Art: React.FC<{ n: string; from?: number; to?: number; dx?: number; dy?: number; dim?: number; top?: number; mood?: string; children?: any }> = ({ mood = "", n, from = 1.04, to = 1.16, dx = 0, dy = 0, dim = 0.18, top = 0, children }) => {
  const { t, s, e, gpt } = useC(); const p = (t - s) / Math.max(1, e - s), lite = true, wash = Math.max(0, Math.min(0.8, (dim - 0.2) * (lite ? 1.05 : 1.75)));
  return <AbsoluteFill style={{ background: `radial-gradient(circle at 50% 38%, #FFF9EA, ${K.deep} 80%)`, overflow: "hidden" }}>
    {DRAW[n] ? <div style={{ position: "absolute", left: 0, top: 0, width: 1080, height: 1920, transform: `scale(${mix(from, to, p) + 0.02}) translate(${dx * p + 8 * Math.sin(t * 0.75)}px,${dy * p + 6 * Math.sin(t * 0.55)}px)`, transformOrigin: "50% 52%" }}><svg viewBox="0 0 1080 1920" width={1080} height={1920} style={{ position: "absolute", overflow: "visible" }}>{React.createElement(DRAW[n], { mood })}</svg><Img src={staticFile("tex/grain.png")} style={{ position: "absolute", left: -60, top: -60, width: 1200, height: 2040, mixBlendMode: "multiply", opacity: 0.28 }} /></div> : (gpt || []).includes(n) && <Img src={staticFile(`gpt/${n}.jpg`)} style={{ position: "absolute", width: 1280, height: 1920, left: -100, top, objectFit: "cover", ...(top ? { WebkitMaskImage: "linear-gradient(180deg, transparent 1%, #000 14%)", maskImage: "linear-gradient(180deg, transparent 1%, #000 14%)" } : {}), transform: `scale(${mix(from, to, p) + 0.035}) translate(${dx * p + 16 * Math.sin(t * 0.75)}px,${dy * p + 9 * Math.sin(t * 0.55)}px)` }} />}
    <AbsoluteFill style={{ background: `rgba(255,248,230,${wash})` }} /><AbsoluteFill style={{ opacity: lite ? 0.3 : 1, background: "linear-gradient(180deg, transparent 62%, rgba(255,248,230,.72) 76%, rgba(255,246,224,.82))" }} /><Air cloud={0} n={14} />{children}</AbsoluteFill>;
};
/** 纸底：按原色相换成浅色，底部两层剪纸远山缓移 */
const TINT: Record<string, [string, string, string]> = { green: ["#FBFAE6", "#D6E7BE", "#8FBF85"], pink: ["#FFF8F0", "#F8D3CC", "#EE9C98"], rice: ["#FFFBE9", "#F8E2A0", "#EBBE55"], water: ["#F5FBF3", "#C4E3DE", "#7FBDB8"] };
const ridge = (y: number, a: number, o: number) => "M-200 1920" + Array.from({ length: 38 }, (_, i) => `L${i * 40 - 200} ${y + a * Math.sin(i * 0.42 + o) + a * 0.5 * Math.sin(i * 0.97 + o * 2)}`).join("") + "L1320 1920Z";
export const Ground: React.FC<{ a?: string; b?: string; children?: any }> = ({ a = "rice", children }) => { const { t } = useC(), [x, y, z] = TINT[a] || TINT.rice;
  return <AbsoluteFill style={{ background: `radial-gradient(circle at 50% 38%, ${x}, ${y} 95%)`, overflow: "hidden" }}><Svg><path d={ridge(1640, 46, t * 0.16)} fill={z} opacity={0.42} /><path d={ridge(1745, 40, 2 - t * 0.22)} fill={z} opacity={0.7} /></Svg><Air />{children}</AbsoluteFill>; };
export const Vig = () => null;

/** 地图：lon/lat → 1080×1920；cam 以经纬度为中心缩放 */
export const xy = (lon: number, lat: number): [number, number] => [(lon - 91) * 47, 300 + (30 - lat) * 48.5];
export const MapView: React.FC<{ lon?: number; lat?: number; z?: number; warm?: number; children?: any }> = ({ lon = 102.5, lat = 16.3, z = 1, warm = 0, children }) => {
  const { t } = useC(); const [cx0, cy0] = xy(lon, lat), cx = cx0 + 9 * Math.sin(t * 0.6), cy = cy0 + 6 * Math.sin(t * 0.45);
  return <AbsoluteFill style={{ background: warm ? "#CDE9E4" : "#B5DDE4" }}><svg viewBox="0 0 1080 1920" width={1080} height={1920}>
    <defs><linearGradient id="lg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor={warm ? "#FFF0CF" : "#FFF8E3"} /><stop offset="1" stopColor={warm ? "#F9CF95" : "#EED9A4"} /></linearGradient>
      <filter id="gl" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="14" /></filter></defs>
    <g transform={`translate(540 860) scale(${z}) translate(${-cx} ${-cy})`}>
      <path d={LAND} fill="none" stroke="#FFFFFF" strokeWidth={18} opacity={0.35} /><path d={LAND} fill="none" stroke="#FFFFFF" strokeWidth={7} opacity={0.6} />
      <path d={LAND} fill="url(#lg)" stroke="#A98F56" strokeWidth={1.8} /><path d={RIVERS} fill="none" stroke="#6DB3CC" strokeWidth={3.2} opacity={0.9} strokeLinejoin="round" /><path d={RIVERS} fill="none" stroke="#FFFFFF" strokeWidth={2} strokeDasharray="7 26" strokeDashoffset={-t * 30} opacity={0.95} />
      {children}</g></svg><Air n={12} /></AbsoluteFill>;
};
export const Lamp: React.FC<{ a: number; lon: number; lat: number; label: string; side?: 1 | -1; z?: number }> = ({ a, lon, lat, label, side = 1, z = 1 }) => {
  const { t } = useC(); if (t < a) return null; const p = pop(t, a), [x, y] = xy(lon, lat), b = 1 + 0.08 * Math.sin(t * 5 + lon);
  return <g transform={`translate(${x} ${y}) scale(${p / z})`}><circle r={70 * b} fill="#F7A43A" opacity={0.6} filter="url(#gl)" /><circle r={20 + 34 * ((t * 0.7 + lon) % 1)} fill="none" stroke={K.red} strokeWidth={4} opacity={1 - ((t * 0.7 + lon) % 1)} /><circle r={17} fill={K.red} /><circle r={7} fill="#FFF6DC" />
    <text x={side * 34} y={17} fontSize={48} fontFamily={S} fontWeight={600} fill={K.ivory} textAnchor={side > 0 ? "start" : "end"} stroke="#FFF9EA" strokeWidth={11} paintOrder="stroke">{label}</text></g>;
};
/** 六调走向（河内音，示意）：0..1 → 高度 0..1 */
export const TONES: Record<string, [number, number][]> = { ngang: [[0, .62], [.5, .62], [1, .6]], huyen: [[0, .42], [.5, .3], [1, .16]], hoi: [[0, .46], [.5, .14], [.7, .16], [1, .44]], nga: [[0, .5], [.42, .42], [.55, .3], [1, .95]], sac: [[0, .5], [.45, .56], [1, .95]], nang: [[0, .42], [.4, .34], [.62, .1], [.66, .06]] };
export const Curve: React.FC<{ tone: string; x: number; y: number; w: number; h: number; p: number; c: string; sw?: number }> = ({ tone, x, y, w, h, p, c, sw = 13 }) => {
  const { t } = useC();
  const k = TONES[tone], v = (u: number) => { let i = 0; const E = k[k.length - 1][0]; if (u > E) u = E; while (i < k.length - 2 && u > k[i + 1][0]) i++; const f = (u - k[i][0]) / (k[i + 1][0] - k[i][0]), g = f * f * (3 - 2 * f); return mix(k[i][1], k[i + 1][1], g); };
  if (p <= 0) return null; const N = 48, q = Array.from({ length: Math.max(2, Math.ceil(N * p) + 1) }, (_, i) => Math.min(p, i / N)).map((u) => [x + u * w, y + h * (1 - v(u))]); const l = q[q.length - 1];
  return <g><polyline points={q.map((a) => a.join(",")).join(" ")} fill="none" stroke={c} strokeWidth={sw} strokeLinecap="round" strokeLinejoin="round" />{p < 1 ? <circle cx={l[0]} cy={l[1]} r={sw * 1.15} fill={c} /> : (() => { const u = (t * 0.55 + y * 0.0013) % 1; return <><circle cx={x + u * w} cy={y + h * (1 - v(u))} r={sw * 1.7} fill="#FFF9EA" stroke={c} strokeWidth={7} /></>; })()}</g>;
};
export const Svg: React.FC<{ children: any }> = ({ children }) => <svg viewBox="0 0 1080 1920" width={1080} height={1920} style={{ position: "absolute", left: 0, top: 0 }}>{children}</svg>;
/** 吉祥物：站在字幕上方 */
export const Buddy: React.FC<{ a?: number; pose: string; x: number; h?: number; bottom?: number; flip?: boolean }> = ({ a = -1, pose, x, h = 330, bottom = 1355, flip }) => {
  const { t, s } = useC(); const b = a < 0 ? s + 0.2 : a; if (t < b) return null; const p = pop(t, b);
  return <Img src={staticFile(`mascot/${pose}.png`)} style={{ position: "absolute", height: h, left: x, top: bottom - h - Math.abs(Math.sin(t * 2.6)) * 16, transform: `translateX(-50%) scale(${(flip ? -1 : 1) * p},${p}) rotate(${Math.sin(t * 2.6) * 3}deg)`, transformOrigin: "50% 100%", filter: "drop-shadow(0 8px 12px rgba(90,60,20,.3))" }} />;
};
const chunks = (x: string) => { if (x.replace(/[^\u4e00-\u9fff]/g, "").length <= 26) return [x]; const p = x.match(/[^，。？！]+[，。？！]?/g) || [x]; const o: string[] = [""]; for (const q of p) { if ((o[o.length - 1] + q).length > 26 && o[o.length - 1]) o.push(q); else o[o.length - 1] += q; } return o; };
export const Caption = () => {
  const { t, rows } = useC(); const r = [...rows].reverse().find((r) => t >= r.s - 0.04); if (!r || t > r.e + 0.3) return null;
  const cs = chunks(r.x), n = cs.reduce((a, c) => a + c.length, 0); let acc = 0, cur = cs[0]; for (const c of cs) { if (t >= r.s + ((r.e - r.s) * acc) / n - 0.02) cur = c; acc += c.length; }
  const th = r.l !== "zh", txt = cur.replace(/[，。]$/, ""); let html: any = txt;
  if (!th && txt.length > 15) { const m = txt.length / 2; const cut = [...txt].map((c, i) => ("，？！、".includes(c) ? i + 1 : -1)).filter((i) => i > 4 && i < txt.length - 3).sort((a, b) => Math.abs(a - m) - Math.abs(b - m))[0]; const seg = [...new (Intl as any).Segmenter("zh", { granularity: "word" }).segment(txt)].map((g: any) => g.index).filter((i: number) => i > 2 && !"，？！、。”".includes(txt[i])).sort((a: number, b: number) => Math.abs(a - m) - Math.abs(b - m))[0]; const k = cut && Math.max(cut, txt.length - cut) <= 18 ? cut : seg || Math.ceil(m); html = <>{txt.slice(0, k)}<br />{txt.slice(k)}</>; }
  const pad = <div style={{ position: "absolute", left: 0, right: 0, top: 1335, height: 236, background: "linear-gradient(180deg, rgba(255,249,234,0), rgba(255,249,234,.74) 26%, rgba(255,249,234,.74) 74%, rgba(255,249,234,0))" }} />;
  return <>{pad}<div style={{ position: "absolute", left: 40, right: 40, top: 1378, height: 150, display: "flex", alignItems: "center", justifyContent: "center", textAlign: "center", fontFamily: r.l === "km" ? KH : th ? VI : S, fontWeight: 600, fontSize: th ? 60 : 50, lineHeight: 1.38, color: th ? K.red : K.ink, WebkitTextStroke: "14px rgba(255,250,236,.96)", paintOrder: "stroke fill" } as any}><div style={{ textShadow: "0 2px 14px rgba(255,250,236,.9)" }}><span style={{ position: "relative" }}><span aria-hidden>{html}</span></span></div>
    <div style={{ position: "absolute", inset: 0, display: "flex", alignItems: "center", justifyContent: "center", WebkitTextStroke: "0" } as any}><div>{html}</div></div></div></>;
};

/** 插画上的字底：上下羽化的一条暗带，保证大字读得清 */
export const Band: React.FC<{ a: number; y: number; h?: number; o?: number }> = ({ a, y, h = 240, o = 1 }) => {
  const { t } = useC(); return <div style={{ position: "absolute", left: 0, right: 0, top: y - h * 0.72, height: h * 1.44, opacity: ez(t, a - 0.15, 0.3) * o, background: "linear-gradient(180deg, rgba(255,249,234,0), rgba(255,249,234,.82) 28%, rgba(255,249,234,.82) 72%, rgba(255,249,234,0))" }} />;
};
