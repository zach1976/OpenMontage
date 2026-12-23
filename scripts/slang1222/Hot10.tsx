import React from 'react';
import {AbsoluteFill, Audio, Easing, Img, Sequence, interpolate, spring, staticFile, useCurrentFrame} from 'remotion';

// 年度热词榜：十名到一名，整屏换色。左边的名次巨大，热度条一名比一名长——榜单自己在往上冲。
type Part = {th: string; xie: string; zh: string; at: number; zhAt: number};
type Block = {id: string; kind: 'cover' | 'word' | 'outro'; startFrame: number; frames: number; index: number; rank: number; eng: number; th: string; show?: string; xie: string; zh: string; use: string;
  color: string; ink: string; parts: Part[]; hitAt: number; rkAt: number; rkEnd: number; pre: boolean; thAt: number; sayAt: number; againAt: number; gapAt: number};
type P = {totalFrames: number; poster: {t1: string; t2: string}; outro: {line1: string; line2: string}; mascotAr: Record<string, number>; bgmVol: number; bgmFrames: number; blocks: Block[]};
const ZH = 'PingFang SC, sans-serif', TH = 'Sarabun, Thonburi, sans-serif';
const CL = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;
const base = (t: string) => [...t.replace(/[\u0E31\u0E34-\u0E3A\u0E47-\u0E4E]/g, '')].length;
const fit = (t: string, w: number, max: number) => Math.min(max, Math.floor(w / (base(t) * .6)));
const img = (r: number) => staticFile(`images/r${String(r).padStart(2, '0')}.png`);

const Pic: React.FC<{b: Block; f: number; size: number; top: number; left: number}> = ({b, f, size, top, left}) => {
  const e = spring({frame: f, fps: 30, config: {damping: 11, stiffness: 150}});
  return <Img src={img(b.rank)} style={{position: 'absolute', left, top, width: size, height: size, transformOrigin: '50% 90%', transform: `scale(${(.7 + .3 * e) * (1 + Math.sin(f / 11) * .012)}) rotate(${Math.sin(f / 17) * 1.6}deg)`, opacity: Math.min(1, f / 3),
    ...(b.rank <= 3 ? {maskImage: 'linear-gradient(90deg, transparent, #000 9%, #000 91%, transparent), linear-gradient(transparent, #000 9%, #000 93%, transparent)', maskComposite: 'intersect', WebkitMaskComposite: 'source-in'} as React.CSSProperties : {})}}/>;
};

// 前三名的放射光：揭晓时最亮，讲词时退到很淡，一直慢慢转
const Rays: React.FC<{f: number; color: string; op: number}> = ({f, color, op}) => <div style={{position: 'absolute', left: -660, top: -400, width: 2400, height: 2400, opacity: op, transform: `rotate(${f * .35}deg)`,
  background: `repeating-conic-gradient(${color} 0deg 9deg, transparent 9deg 20deg)`, maskImage: 'radial-gradient(closest-side, transparent 8%, #000 22%, #000 60%, transparent 100%)', WebkitMaskImage: 'radial-gradient(closest-side, transparent 8%, #000 22%, #000 60%, transparent 100%)'}}/>;
const Crown: React.FC<{size: number; color: string}> = ({size, color}) => <svg width={size} height={size * .7} viewBox="0 0 100 70"><path d="M8 62 L2 16 L28 36 L50 4 L72 36 L98 16 L92 62 Z" fill={color} stroke={color} strokeWidth={4} strokeLinejoin="round"/></svg>;
const CONF = ['#FFFFFF', '#FFD23C', '#FF5A7A', '#4BE0C8', '#7E55D9'];

const Reveal: React.FC<{b: Block; f: number}> = ({b, f}) => {
  const t = f / 30, top = b.rank <= 3, hf = Math.round(b.hitAt * 30), k = f - hf;
  if (t >= b.rkEnd + .02) return null;
  const s = spring({frame: k, fps: 30, config: {damping: top ? 9 : 13, stiffness: 210}}), out = interpolate(t, [b.rkEnd - .24, b.rkEnd], [0, 1], {...CL, easing: Easing.in(Easing.cubic)});
  const shake = top && k >= 0 && k < 12 ? Math.sin(k * 2.6) * (12 - k) * 2.2 : 0;
  return <AbsoluteFill>
    {k < 0 && <div style={{position: 'absolute', left: 0, right: 0, top: 760, textAlign: 'center', fontFamily: ZH, fontWeight: 900, fontSize: 176, lineHeight: 1.2, transform: `scale(${.82 + .18 * (f / Math.max(1, hf)) + (f % 4 < 2 ? .012 : 0)})`}}>{b.rank === 3 ? '前三名' : b.rank === 1 ? '最火的词' : '？'}</div>}
    {k >= 0 && <div style={{position: 'absolute', left: 0, right: 0, top: top ? 560 : 660, display: 'flex', flexDirection: 'column', alignItems: 'center', opacity: 1 - out * .9,
      transform: `translate(${shake - 390 * out}px, ${-370 * out}px) scale(${(2.3 - 1.3 * s) * (1 - .62 * out)})`}}>
      {top && <Crown size={b.rank === 1 ? 300 : 220} color={b.rank === 3 ? '#FFD23C' : b.rank === 1 ? '#FFE45C' : b.ink}/>}
      <div style={{display: 'flex', alignItems: 'center', gap: 26, fontFamily: ZH, fontWeight: 900, fontSize: top ? 170 : 130}}><span>第</span><span style={{fontFamily: 'Helvetica Neue, sans-serif', fontSize: b.rank === 1 ? 640 : top ? 560 : 430, lineHeight: 1, letterSpacing: b.rank === 10 ? -20 : 0}}>{b.rank}</span><span>名</span></div>
    </div>}
    {top && k >= 0 && Array.from({length: b.rank === 1 ? 70 : 36}, (_, i) => { const a = i * 2.399, v = 8 + (i * 7919 % 97) * .62, q = k / 30; return <div key={i} style={{position: 'absolute', left: 540 + Math.cos(a) * v * k * .9, top: 860 + Math.sin(a) * v * k * .9 + 900 * q * q, width: 20 + i % 3 * 8, height: 30, borderRadius: 5, background: CONF[i % 5], opacity: interpolate(k, [0, 24, 40], [1, 1, 0], CL), transform: `rotate(${k * (9 + i % 7) + i * 40}deg)`}}/>; })}
    {top && k >= 0 && k < 6 && <AbsoluteFill style={{background: '#FFF', opacity: .75 * (1 - k / 6)}}/>}
  </AbsoluteFill>;
};

const Word: React.FC<{b: Block}> = ({b}) => {
  const f0 = useCurrentFrame(), t = f0 / 30, f = f0 - Math.round(b.rkEnd * 30), on = f >= 0, top = b.rank <= 3;
  const pi = b.parts.length && t >= b.parts[0].at && t < b.sayAt ? b.parts.reduce((a, x, k) => t >= x.at ? k : a, 0) : -1, cur = b.parts[pi];
  const big = cur ? cur.th : (b.show && t < b.parts[0].at ? b.show : b.show && t >= b.againAt ? b.show : b.th);
  const say = interpolate(t, [b.sayAt, b.sayAt + .2], [0, 1], CL), follow = t >= b.gapAt;
  const bar = interpolate(f, [4, 26], [0, .12 + .88 * (b.eng / 4431)], {...CL, easing: Easing.out(Easing.cubic)});
  const rk = spring({frame: f, fps: 30, config: {damping: 12, stiffness: 190}}), pop = cur ? spring({frame: f0 - Math.round(cur.at * 30), fps: 30, config: {damping: 13, stiffness: 220}}) : 1;
  const inkSoft = b.ink === '#FFF8E6' || b.ink.startsWith('#FFF') ? 'rgba(255,255,255,.24)' : 'rgba(0,0,0,.13)';
  return <AbsoluteFill style={{background: b.color, color: b.ink}}>
    {top && <Rays f={f0} color={b.ink === '#FFF8E6' || b.rank === 1 ? '#FFF' : b.ink} op={on ? .1 : f0 < b.hitAt * 30 ? .08 + .1 * (f0 / (b.hitAt * 30)) : .34}/>}
    {on && <Pic b={b} f={f} size={780} top={286} left={276}/>}
    <div style={{position: 'absolute', left: 60, top: 250, right: 60, display: 'flex', justifyContent: 'space-between', fontFamily: ZH, fontWeight: 800, fontSize: 34}}><span>泰语千词 · 2026 热词榜</span></div>
    <Reveal b={b} f={f0}/>
    {on && <>
    {top && <div style={{position: 'absolute', left: 70, top: 296}}><Crown size={86} color={b.rank === 2 ? b.ink : '#FFE45C'}/></div>}
    <div style={{position: 'absolute', left: 54, top: top ? 340 : 320, fontFamily: 'Helvetica Neue, sans-serif', fontWeight: 900, fontSize: b.rank === 10 ? 270 : 330, lineHeight: 1, letterSpacing: -14, transform: `scale(${.8 + .2 * rk})`, transformOrigin: '0 50%'}}>{b.rank}</div>
    <div style={{position: 'absolute', left: 62, top: 662, fontFamily: ZH, fontWeight: 800, fontSize: 32, opacity: rk}}>互动 {b.eng} 万</div>
    <div style={{position: 'absolute', left: 62, top: 716, width: 26, height: 300, borderRadius: 13, background: inkSoft}}><div style={{position: 'absolute', left: 0, bottom: 0, width: 26, height: 300 * bar, borderRadius: 13, background: b.ink}}/></div>
    <div style={{position: 'absolute', left: 40, right: 40, top: 1032, height: 236, display: 'flex', alignItems: 'center', justifyContent: 'center', fontFamily: TH, fontWeight: 700, fontSize: fit(big, 940, 210), lineHeight: 1.4, whiteSpace: 'nowrap', transform: `scale(${.86 + .14 * pop})`}}>{big}</div>
    <div style={{position: 'absolute', left: 0, right: 0, top: 1330, textAlign: 'center', fontFamily: ZH, fontWeight: 800, fontSize: 52, letterSpacing: 8, opacity: .82}}>{cur ? cur.xie : b.xie}</div>
    {/* 拆词 → 整词意思：同一块位置换内容 */}
    <div style={{position: 'absolute', left: 0, right: 0, top: 1420, display: 'flex', justifyContent: 'center', gap: b.parts.length > 3 ? 34 : 54, opacity: 1 - say}}>
      {b.parts.map((x, k) => <div key={k} style={{textAlign: 'center', opacity: interpolate(t, [x.at, x.at + .15], [0, 1], CL) * (k === pi ? 1 : .6)}}>
        <div style={{fontFamily: TH, fontWeight: 700, fontSize: 56, lineHeight: 1.4}}>{x.th}</div>
        <div style={{fontFamily: ZH, fontWeight: 900, fontSize: 48, opacity: interpolate(t, [x.zhAt, x.zhAt + .12], [0, 1], CL)}}>{x.zh}</div></div>)}
    </div>
    <div style={{position: 'absolute', left: 0, right: 0, top: 1408, textAlign: 'center', fontFamily: ZH, opacity: say, transform: `translateY(${(1 - say) * 40}px)`}}>
      <div style={{fontWeight: 900, fontSize: 112, lineHeight: 1.2}}>{b.zh}</div>
      <div style={{fontWeight: 700, fontSize: 46, marginTop: 14, opacity: follow ? 0 : .85}}>{b.use}</div>
    </div>
    {follow && <div style={{position: 'absolute', left: 0, right: 0, top: 1552, display: 'flex', justifyContent: 'center'}}><div style={{fontFamily: ZH, fontWeight: 900, fontSize: 44, padding: '10px 40px', borderRadius: 40, background: b.ink, color: b.color}}>跟我读</div></div>}
    </>}
    {b.pre && <Sequence from={2}><Audio src={staticFile(`audio/${b.id}_pre.mp3`)}/></Sequence>}
    {top && <Sequence from={0} durationInFrames={Math.round(b.hitAt * 30)}><Audio src={staticFile(`audio/roll${b.rank}.wav`)} volume={b.pre ? .42 : .8}/></Sequence>}
    <Sequence from={Math.round(b.hitAt * 30)}><Audio src={staticFile(`audio/${top ? 'crash' : 'hit'}.wav`)} volume={top ? .6 : .55}/></Sequence>
    <Sequence from={Math.round(b.rkAt * 30)}><Audio src={staticFile(`audio/${b.id}_rk.mp3`)}/></Sequence>
    <Sequence from={Math.round(b.thAt * 30)}><Audio src={staticFile(`audio/${b.id}_th.mp3`)}/></Sequence>
    {b.parts.map((x, k) => <React.Fragment key={k}><Sequence from={Math.round(x.at * 30)}><Audio src={staticFile(`audio/${b.id}p${k + 1}_th.mp3`)}/></Sequence><Sequence from={Math.round(x.zhAt * 30)}><Audio src={staticFile(`audio/${b.id}p${k + 1}_zh.mp3`)}/></Sequence></React.Fragment>)}
    <Sequence from={Math.round(b.sayAt * 30)}><Audio src={staticFile(`audio/${b.id}_zh.mp3`)}/></Sequence>
    <Sequence from={Math.round(b.againAt * 30)}><Audio src={staticFile(`audio/${b.id}_th.mp3`)}/></Sequence>
  </AbsoluteFill>;
};

const Cover: React.FC<{b: Block; p: P}> = ({p}) => {
  const f = useCurrentFrame(), ws = p.blocks.filter((x) => x.kind === 'word');
  const cell = 372, off = (f * 3.2) % cell;
  // 十张梗图排成两条缓缓滑动的带子，标题压在中间
  const Row: React.FC<{top: number; dir: 1 | -1; list: Block[]}> = ({top, dir, list}) => <div style={{position: 'absolute', top, left: dir > 0 ? -cell + off : -off, display: 'flex'}}>
    {[...list, ...list].map((x, i) => <div key={i} style={{width: cell, height: 400, background: x.color, overflow: 'hidden'}}><Img src={img(x.rank)} style={{width: cell, height: cell, marginTop: 14, transform: `rotate(${Math.sin(f / 9 + i) * 3}deg)`}}/></div>)}</div>;
  return <AbsoluteFill style={{background: '#14110F', overflow: 'hidden'}}>
    <Row top={250} dir={-1} list={[...ws].reverse().slice(0, 5)}/><Row top={1272} dir={1} list={ws.slice(0, 5)}/>
    <div style={{position: 'absolute', left: 0, right: 0, top: 690, textAlign: 'center', fontFamily: ZH, fontWeight: 900, fontSize: 156, lineHeight: 1.36, whiteSpace: 'nowrap'}}><div style={{color: '#FFF8EA'}}>{p.poster.t1}</div><div style={{color: '#FFD23C'}}>{p.poster.t2}</div></div>
    <div style={{position: 'absolute', left: 0, right: 0, top: 1160, textAlign: 'center', fontFamily: ZH, fontWeight: 700, fontSize: 34, color: '#C9BFB2'}}>泰语千词 · 数据 Wisesight 2026</div>
    <Audio src={staticFile('audio/intro.mp3')}/>
  </AbsoluteFill>;
};

const Outro: React.FC<{b: Block; p: P}> = ({b, p}) => {
  const f = useCurrentFrame(), r = interpolate(f, [0, 10], [0, 1], CL), pose = f < b.frames * .55 ? 'point' : 'thumbs', h = 400;
  return <AbsoluteFill style={{background: '#1FA7E0', color: '#03202E'}}>
    <div style={{position: 'absolute', left: 380, top: 440, width: 320, height: 320, borderRadius: 72, overflow: 'hidden', border: '3px solid #E8C37A', opacity: r}}><Img src={staticFile('app/app_icon.png')} style={{width: '100%', height: '100%'}}/></div>
    <div style={{position: 'absolute', left: 0, right: 0, top: 800, textAlign: 'center', fontFamily: ZH, fontSize: 104, fontWeight: 900, opacity: r}}>{p.outro.line1}</div>
    <div style={{position: 'absolute', left: 0, right: 0, top: 960, textAlign: 'center', fontFamily: ZH, fontSize: 58, fontWeight: 800, color: '#FFF8EA', opacity: r}}>{p.outro.line2}</div>
    <Img src={staticFile(`mascot/${pose}.png`)} style={{position: 'absolute', height: h, width: h * p.mascotAr[pose], left: 540 - h * p.mascotAr[pose] / 2, top: 1150 + Math.sin(f / 9) * 4}}/>
    <Audio src={staticFile('audio/outro.mp3')}/>
  </AbsoluteFill>;
};

export const Hot10: React.FC<P> = (p) => <AbsoluteFill>
  <style>{`@font-face{font-family:Sarabun;src:url("${staticFile('fonts/Sarabun-Bold.ttf')}");font-weight:700;}`}</style>
  {p.blocks.map((b) => <Sequence key={b.id} from={b.startFrame} durationInFrames={b.frames}>{b.kind === 'cover' ? <Cover b={b} p={p}/> : b.kind === 'word' ? <Word b={b}/> : <Outro b={b} p={p}/>}</Sequence>)}
  {Array.from({length: Math.ceil(p.totalFrames / p.bgmFrames)}, (_, i) => <Sequence key={i} from={i * p.bgmFrames} durationInFrames={p.bgmFrames}><Audio src={staticFile('audio/bgm.mp3')} volume={p.bgmVol}/></Sequence>)}
</AbsoluteFill>;
