import React from "react";
import {Img, spring, staticFile, useCurrentFrame} from "remotion";
import type {ThaiLearningCardsProps} from "./ThaiLearningCards";

// ---------------------------------------------------------------------------
// 2026-12-18 用户指令：「新的一批要求所有的视频都要有动画人物的形象」。
// ThaiLearningCards 的吉祥物层（越南语招牌识字起用）。props.mascot = { 姿势名: 宽/高 }，
// props.mascotDir = 姿势图所在 public 子目录；没有 mascot 就什么都不画，老片不受影响。
// 动作照 _shared/accent/Mascot.tsx：换场景从下面弹上来，同场景换姿势压一下，常驻上下浮 + 摆 + 呼吸。
// 姿势跟内容走：封面挥手 → 看整块招牌指着 → 读越南语时侧耳听 → 讲词指着 → 跟读张嘴领读 → 片尾叉手问好。
// 站位：一律在画面最下面那条空白里（y≥1400），拆词格子、说明带、海报框都在 1430 以上，人物碰不到。
// 封面是第一帧：0 秒不做入场，起手就站好。
// ---------------------------------------------------------------------------

type Spot = {cx: number; bottom: number; h: number};
type P = ThaiLearningCardsProps & {mascot?: Record<string, number> | null; mascotDir?: string | null};

const COVER: Spot = {cx: 860, bottom: 1900, h: 500};
const SIDE: Spot = {cx: 870, bottom: 1895, h: 455};
const OUTRO: Spot = {cx: 540, bottom: 1890, h: 680};
const K: Record<string, number> = {chin: 0.8};

const timeline = (p: P): [number, string, Spot][] => {
  const out: [number, string, Spot][] = [[0, "wave", COVER]];
  if (p.overview) out.push([p.overview.start, "point", SIDE]);
  p.items.forEach((it) => {
    out.push([it.start, "listen", SIDE]);
    (it.wordTimings ?? []).forEach((w) => {
      out.push([w.start, "point", SIDE]);
      const d = (w as {drillAt?: number}).drillAt;
      if (d) out.push([d, "speak", SIDE]);
    });
  });
  if (p.posterReview) {
    out.push([p.posterReview.start, "point", SIDE]);
    if (p.posterReview.steps[0]) out.push([p.posterReview.steps[0].start, p.posterReview.follow === false ? "listen" : "speak", SIDE]);
  }
  if (p.recap) out.push([p.recap.start, "thumbs", SIDE]);
  out.push([p.outroStart, "chao", OUTRO]);
  return out.sort((a, b) => a[0] - b[0]);
};

export const LearningMascot: React.FC<{p: P}> = ({p}) => {
  const f = useCurrentFrame(), t = f / 30;
  const ar = p.mascot;
  if (!ar || !Object.keys(ar).length) return null;
  if ((p as any).coverImageSrc && t < p.coverEnd) return null;  // 12-19：照片封面上她会压住照片里孩子的脸 → 照片封面不出
  const tl = timeline(p);
  let i = 0;
  for (let k = 0; k < tl.length; k++) if (t >= tl[k][0]) i = k;
  const [t0, want, s] = tl[i];
  const pose = ar[want] ? want : "chin";
  const sceneStarts = [0, p.coverEnd, p.overview?.start, ...p.items.map((x) => x.start), p.posterReview?.start, p.recap?.start, p.outroStart]
    .filter((x): x is number => typeof x === "number");
  const sceneT0 = Math.max(...sceneStarts.filter((x) => x <= t));
  const inS = sceneT0 === 0 ? 1 : spring({frame: f - Math.round(sceneT0 * 30), fps: 30, config: {damping: 11, stiffness: 120}});
  const sw = f - Math.round(t0 * 30);
  const pop = sw >= 0 && sw < 12 && Math.abs(t0 - sceneT0) > 0.05 ? 1 - Math.sin((sw / 12) * Math.PI) * 0.07 : 1;
  const bob = Math.sin(t * Math.PI * 1.1) * 6, rot = Math.sin(t * Math.PI * 0.9) * (want === "wave" ? 2.4 : 1.4);
  const breathe = 1 + Math.sin(t * Math.PI * 0.8) * 0.012;
  const hh = s.h * (K[pose] ?? 1), w = hh * ar[pose];
  const dir = p.mascotDir ?? "mascot";
  return <div style={{position: "absolute", left: s.cx - w / 2, top: s.bottom - hh, width: w,
    transform: `translateY(${(1 - inS) * 480 + bob}px) rotate(${rot}deg)`, transformOrigin: "50% 100%"}}>
    <div style={{position: "absolute", left: "15%", width: "70%", bottom: -10, height: 30, borderRadius: "50%", background: "rgba(0,0,0,.30)", filter: "blur(10px)"}} />
    <Img src={staticFile(`${dir}/${pose}.png`)} style={{width: "100%", display: "block",
      transform: `scale(${breathe * (2 - pop)}, ${breathe * pop})`, transformOrigin: "50% 100%",
      filter: "drop-shadow(0 10px 22px rgba(0,0,0,.35))"}} />
  </div>;
};
