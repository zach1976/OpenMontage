import React from "react";
import { Img, staticFile } from "remotion";

/** 三个字母系列共用的泰国女孩（shared_image/characters/thai/poses）。她永远站在一道「桌沿」后面：
 *  speak / thumbs / wave / wai 四张图只画到膝盖，裁口必须被桌沿挡住。
 *  segs：按时间排好的站位；x 中心、v 桌沿以上露出的高度、flip 朝右、pose 动作。没有覆盖到的时间她不出现。 */
export type Seg = { s: number; e: number; x: number; v: number; flip?: boolean; pose: string };
const AR: Record<string, number> = { point: 508 / 900, speak: 428 / 900, listen: 405 / 900, thumbs: 375 / 900, wave: 407 / 900, wai: 367 / 900 };
const CUT: Record<string, number> = { point: 0.14, listen: 0.14, speak: 0.03, thumbs: 0.08, wave: 0.08, wai: 0.08 };
export const Girl: React.FC<{ t: number; segs: Seg[]; edge: number }> = ({ t, segs, edge }) => {
  const i = segs.findIndex((q) => t >= q.s && t < q.e); if (i < 0) return null;
  const q = segs[i], same = (a?: Seg) => !!a && a.x === q.x && !!a.flip === !!q.flip && a.v === q.v;
  let j = i; while (j > 0 && same(segs[j - 1]) && Math.abs(segs[j - 1].e - segs[j].s) < 0.05) j--;
  let k = i; while (k < segs.length - 1 && same(segs[k + 1]) && Math.abs(segs[k + 1].s - segs[k].e) < 0.05) k++;
  const u = t - segs[j].s, up = segs[j].s <= 0 ? 1 : 1 - Math.exp(-u * 9) * Math.cos(u * 9), left = segs[k].e - t, out = k === segs.length - 1 ? 1 : Math.min(1, left / 0.18);
  const w = t - q.s, sq = i > j && w < 0.36 ? 1 - 0.07 * Math.sin((w / 0.36) * Math.PI) : 1, talk = q.pose === "speak" ? 0.012 * Math.sin(t * 15) : 0;
  const h = q.v / (1 - CUT[q.pose]), W = h * AR[q.pose], drop = (1 - Math.min(up, 1.06) * out) * q.v;
  return <div style={{ position: "absolute", left: 0, top: 0, width: 1080, height: edge, overflow: "hidden" }}>
    <Img src={staticFile(`girl/${q.pose}.png`)} style={{ position: "absolute", width: W, height: h, left: q.x - W / 2, top: edge - q.v + drop + 4 + 4 * Math.sin(t * 3.4), transformOrigin: "50% 100%",
      transform: `rotate(${1.5 * Math.sin(t * 2.6)}deg) scale(${(q.flip ? -1 : 1) * (2 - sq)},${sq + talk + 0.01 * Math.sin(t * 2.5)})`, filter: "drop-shadow(0 10px 12px rgba(80,50,10,.2))" }} /></div>; };
/** 把一段时间按几个「从此刻起换动作」的标记切成连续的段 */
export const poses = (s: number, e: number, at: { x: number; v: number; flip?: boolean }, first: string, marks: [number, string][] = []): Seg[] => {
  const m = [[s, first] as [number, string], ...marks.filter(([a]) => a > s && a < e).sort((a, b) => a[0] - b[0])]; return m.map(([a, pose], i) => ({ ...at, s: a, e: m[i + 1] ? m[i + 1][0] : e, pose })); };
/** 某句外语：念的时候 speak，念完回到 back */
export const say = (rs: any[], back = "point"): [number, string][] => rs.flatMap((r) => [[r.s - 0.05, "speak"], [r.e + 0.1, back]] as [number, string][]);
