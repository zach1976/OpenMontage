import React from "react";
import { AbsoluteFill, Audio, Img, Sequence, staticFile } from "remotion";
import { Ctx, VI, Z, pop, mix, useC } from "./kit";
/** 两条片共用的零件：字号自适应、片尾、音轨 */
export const FPS = 30;
export const fit = (s: string, w: number, max: number, k = 0.6) => Math.min(max, Math.floor(w / ([...s].length * k)));
export const T: React.FC<{ y: number; x?: number; s: number; c?: string; f?: string; w?: number; a?: number; rot?: number; o?: number; children: any }> = ({ y, x = 540, s, c = "#26314A", f = Z, w = 900, a, rot = 0, o = 1, children }) => {
  const { t } = useC(); if (a !== undefined && t < a) return null; const p = a === undefined ? 1 : pop(t, a);
  return <div style={{ position: "absolute", left: x, top: y, transform: `translate(-50%,-50%) rotate(${rot}deg) scale(${p})`, fontFamily: f, fontWeight: w, fontSize: s, lineHeight: 1.35, color: c, whiteSpace: "nowrap", opacity: o, textAlign: "center" }}>{children}</div>; };
export const V = VI;
export const Svg: React.FC<{ children: any; z?: number }> = ({ children }) => <svg width={1080} height={1920} viewBox="0 0 1080 1920" style={{ position: "absolute", left: 0, top: 0, overflow: "hidden" }}>{children}</svg>;
export const Outro: React.FC<{ o: any; ar: Record<string, number>; bg: string; c: string; frames: number; deco: any }> = ({ o, ar, bg, c, frames, deco }) => { const { t } = useC(), k = t < (frames / FPS) * 0.55 ? "point" : "thumbs", h = 400;
  return <AbsoluteFill style={{ background: bg }}>{deco}<Img src={staticFile("app/app_icon.png")} style={{ position: "absolute", left: 395, top: 440, width: 290, height: 290, borderRadius: 66, border: "4px solid #D9A441", transform: `scale(${mix(0.8, 1, pop(t, 0.02))})` }} />
    <T y={860} s={124}>{o.line1}</T><T y={1010} s={62} c={c} w={800}>{o.line2}</T>
    <Img src={staticFile(`mascot/${k}.png`)} style={{ position: "absolute", height: h, width: h * ar[k], left: 540 - (h * ar[k]) / 2, top: 1130 + 8 * Math.sin(t * 4) }} /></AbsoluteFill>; };
/** 垫乐音量：有 bgmGap 时，说话处压到 bgmVol、空档抬到 bgmGap（0.25 秒过渡），末 1.2 秒淡出；没有就一直是 bgmVol */
const bed = (p: any, t: number) => { if (!p.bgmGap) return p.bgmVol; const d = Math.min(...p.speak.map(([a, b]: number[]) => Math.max(0, a - t, t - b)));
  return (p.bgmVol + (p.bgmGap - p.bgmVol) * Math.min(1, d / 0.25)) * Math.max(0, Math.min(1, (p.totalFrames / FPS - t) / 1.2)); };
export const Film: React.FC<{ p: any; draw: (b: any, p: any) => any }> = ({ p, draw }) => <AbsoluteFill>
  {p.blocks.map((b: any) => <Sequence key={b.id} from={b.startFrame} durationInFrames={b.frames}><Clock b={b}>{draw(b, p)}</Clock>
    {b.snd.map((s: any, i: number) => <Sequence key={i} from={Math.round(s.at * FPS)}><Audio src={staticFile(`audio/${s.f}`)} volume={s.v ?? 1} /></Sequence>)}</Sequence>)}
  {Array.from({ length: Math.ceil(p.totalFrames / p.bgmFrames) }, (_, i) => <Sequence key={i} from={i * p.bgmFrames} durationInFrames={p.bgmFrames}><Audio src={staticFile("audio/bgm.mp3")} volume={(f) => bed(p, (f + i * p.bgmFrames) / FPS)} /></Sequence>)}
</AbsoluteFill>;
import { useCurrentFrame } from "remotion";
const Clock: React.FC<{ b: any; children: any }> = ({ b, children }) => <Ctx.Provider value={{ t: useCurrentFrame() / FPS, rows: [], s: 0, e: b.frames / FPS, gpt: [] }}>{children}</Ctx.Provider>;
