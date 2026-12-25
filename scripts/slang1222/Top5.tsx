import React from 'react';
import {AbsoluteFill, Audio, Easing, Img, Sequence, interpolate, spring, staticFile, useCurrentFrame} from 'remotion';

// 前五名短版：一级级往上爬的榜单台阶。讲过的词留在台阶上，还没到的是问号；下半屏一张白色词卡。
type Part = {th: string; xie: string; zh: string; at: number; zhAt: number};
type Block = {id: string; kind: 'cover' | 'word' | 'outro'; startFrame: number; frames: number; index: number; rank: number; th: string; show?: string; xie: string; zh: string; use: string;
  color: string; ink: string; parts: Part[]; hitAt: number; rkAt: number; rkEnd: number; pre: boolean; thAt: number; sayAt: number; againAt: number; gapAt: number};
type P = {totalFrames: number; poster: {t1: string; t2: string}; outro: {line1: string; line2: string}; mascotAr: Record<string, number>; bgmVol: number; bgmFrames: number; blocks: Block[]};
const ZH = 'PingFang SC, sans-serif', TH = 'Sarabun, Thonburi, sans-serif', NUM = 'Helvetica Neue, sans-serif', INK = '#1D1512';
const CL = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;
const base = (t: string) => [...t.replace(/[\u0E31\u0E34-\u0E3A\u0E47-\u0E4E]/g, '')].length;
const fit = (t: string, w: number, max: number) => Math.min(max, Math.floor(w / (base(t) * .6)));
const img = (r: number) => staticFile(`images/r${String(r).padStart(2, '0')}.png`);
const COL: Record<number, string> = {1: '#1FA7E0', 2: '#F6A9B4', 3: '#E5342B', 4: '#FFA800', 5: '#7A4FD0'};
const CONF = ['#FFFFFF', '#FFD23C', '#FF5A7A', '#4BE0C8', '#7E55D9'];

// 台阶：5→1 从左到右一级比一级高
const Steps: React.FC<{cur: number; f: number; hit: number}> = ({cur, f, hit}) => <>{[5, 4, 3, 2, 1].map((r, i) => {
  const now = r === cur, done = r > cur || (now && f >= hit), s = now ? spring({frame: f - hit, fps: 30, config: {damping: 10, stiffness: 200}}) : 1, h = 58 + i * 18;
  return <div key={r} style={{position: 'absolute', left: 70 + i * 190, top: 470 - h, width: 180, height: h, borderRadius: '16px 16px 0 0', background: now ? '#FFF' : 'rgba(255,255,255,.34)'}}>
    <div style={{position: 'absolute', left: 0, right: 0, bottom: 4, textAlign: 'center', fontFamily: NUM, fontWeight: 900, fontSize: 44, color: now ? INK : '#FFF'}}>{r}</div>
    <div style={{position: 'absolute', left: 43, top: -100, width: 94, height: 94, borderRadius: 47, overflow: 'hidden', border: '4px solid #FFF', background: done ? COL[r] : 'rgba(0,0,0,.22)', transform: `scale(${done ? .4 + .6 * s : .84}) translateY(${now ? Math.sin(f / 6) * 3 : 0}px)`, display: 'flex', alignItems: 'center', justifyContent: 'center', color: '#FFF', fontFamily: ZH, fontWeight: 900, fontSize: 52}}>
      {done ? <Img src={img(r)} style={{width: 94, height: 94}}/> : '?'}</div>
  </div>; })}</>;

const Word: React.FC<{b: Block}> = ({b}) => {
  const f = useCurrentFrame(), t = f / 30, hit = Math.round(b.hitAt * 30), k = f - hit, top = b.rank <= 3, on = t >= b.rkEnd, g = f - Math.round(b.rkEnd * 30);
  const pi = b.parts.length && t >= b.parts[0].at && t < b.sayAt ? b.parts.reduce((a, x, n) => t >= x.at ? n : a, 0) : -1, cur = b.parts[pi];
  const big = cur ? cur.th : b.show && (t < b.parts[0].at || t >= b.againAt) ? b.show : b.th;
  const say = interpolate(t, [b.sayAt, b.sayAt + .2], [0, 1], CL), follow = t >= b.gapAt;
  const s = spring({frame: k, fps: 30, config: {damping: top ? 9 : 12, stiffness: 200}}), card = spring({frame: g, fps: 30, config: {damping: 14, stiffness: 170}});
  const pop = cur ? spring({frame: f - Math.round(cur.at * 30), fps: 30, config: {damping: 13, stiffness: 220}}) : 1;
  const shake = top && k >= 0 && k < 12 ? Math.sin(k * 2.6) * (12 - k) * 2 : 0;
  const mask = 'linear-gradient(90deg, transparent, #000 7%, #000 93%, transparent), linear-gradient(transparent, #000 7%, #000 100%)';
  return <AbsoluteFill style={{background: b.color, overflow: 'hidden'}}>
    <div style={{position: 'absolute', left: -660, top: -260, width: 2400, height: 2400, opacity: k < 0 ? .1 + .1 * f / Math.max(1, hit) : on ? .13 : .3, transform: `rotate(${f * .4}deg)`, background: 'repeating-conic-gradient(#FFF 0deg 9deg, transparent 9deg 20deg)', maskImage: 'radial-gradient(closest-side, transparent 6%, #000 24%, #000 55%, transparent)', WebkitMaskImage: 'radial-gradient(closest-side, transparent 6%, #000 24%, #000 55%, transparent)'}}/>
    <div style={{position: 'absolute', left: 70, top: 250, fontFamily: ZH, fontWeight: 800, fontSize: 32, color: '#FFF'}}>泰语千词</div>
    <Steps cur={b.rank} f={f} hit={hit}/>
    {k < 0 && <div style={{position: 'absolute', left: 0, right: 0, top: 800, textAlign: 'center', fontFamily: ZH, fontWeight: 900, fontSize: 190, color: '#FFF', transform: `scale(${.84 + .16 * f / Math.max(1, hit) + (f % 4 < 2 ? .012 : 0)})`}}>{b.rank === 1 ? '最火的词' : b.rank === 3 ? '前三名' : '第二？'}</div>}
    {/* 揭晓：名次先独占画面，词卡升起时缩到图的左上 */}
    {k >= 0 && <div style={{position: 'absolute', left: interpolate(card, [0, 1], [240, 24]) + shake, top: interpolate(card, [0, 1], [610, 500]), width: 600, textAlign: 'center', transformOrigin: '0 0', transform: `scale(${(1.8 - .8 * s) * interpolate(card, [0, 1], [1, .5])})`, color: '#FFF', fontFamily: ZH, fontWeight: 900}}>
      <div style={{fontFamily: NUM, fontSize: 620, lineHeight: .9, textShadow: '0 16px 0 rgba(0,0,0,.16)'}}>{b.rank}</div><div style={{fontSize: 110, opacity: 1 - card}}>第{'零一二三四五'[b.rank]}名</div></div>}
    {on && <Img src={img(b.rank)} style={{position: 'absolute', left: 250, top: 480, width: 700, height: 700, transformOrigin: '50% 95%', opacity: Math.min(1, g / 3), transform: `scale(${(.72 + .28 * card) * (1 + Math.sin(f / 10) * .013)}) rotate(${Math.sin(f / 15) * 1.8}deg)`, maskImage: mask, maskComposite: 'intersect', WebkitMaskImage: mask, WebkitMaskComposite: 'source-in'} as React.CSSProperties}/>}
    {on && <div style={{position: 'absolute', left: 44, right: 44, top: 1090 + (1 - card) * 500, height: 510, borderRadius: 48, background: '#FFF', color: INK, boxShadow: '0 18px 50px rgba(0,0,0,.18)'}}>
      <div style={{position: 'absolute', left: 20, right: 20, top: 22, height: 230, display: 'flex', alignItems: 'center', justifyContent: 'center', fontFamily: TH, fontWeight: 700, fontSize: fit(big, 900, 152), lineHeight: 1.4, whiteSpace: 'nowrap', color: cur ? COL[b.rank === 2 ? 3 : b.rank] : INK, transform: `scale(${.86 + .14 * pop})`}}>{big}</div>
      <div style={{position: 'absolute', left: 0, right: 0, top: 262, textAlign: 'center', fontFamily: ZH, fontWeight: 800, fontSize: 46, letterSpacing: 8, opacity: .62}}>{cur ? cur.xie : b.xie}</div>
      <div style={{position: 'absolute', left: 0, right: 0, top: 338, display: 'flex', justifyContent: 'center', gap: b.parts.length > 3 ? 44 : 64, opacity: 1 - say}}>
        {b.parts.map((x, n) => <div key={n} style={{textAlign: 'center', opacity: interpolate(t, [x.at, x.at + .15], [0, 1], CL) * (n === pi ? 1 : .5)}}><div style={{fontFamily: TH, fontWeight: 700, fontSize: 48, lineHeight: 1.4}}>{x.th}</div><div style={{fontFamily: ZH, fontWeight: 900, fontSize: 46, opacity: interpolate(t, [x.zhAt, x.zhAt + .12], [0, 1], CL)}}>{x.zh}</div></div>)}</div>
      <div style={{position: 'absolute', left: 0, right: 0, top: 326, textAlign: 'center', fontFamily: ZH, opacity: say, transform: `translateY(${(1 - say) * 30}px)`}}><div style={{fontWeight: 900, fontSize: 92, lineHeight: 1.2}}>{b.zh}</div>
        {follow ? <div style={{display: 'inline-block', marginTop: 2, fontWeight: 900, fontSize: 38, padding: '3px 34px', borderRadius: 34, background: COL[b.rank === 2 ? 3 : b.rank], color: '#FFF', transform: `scale(${1 + Math.sin(f / 4) * .03})`}}>跟我读</div> : <div style={{fontWeight: 700, fontSize: 42, opacity: .7}}>{b.use}</div>}</div>
    </div>}
    {top && k >= 0 && k < 42 && Array.from({length: b.rank === 1 ? 70 : 34}, (_, i) => { const a = i * 2.399, v = 8 + (i * 7919 % 97) * .62, q = k / 30; return <div key={i} style={{position: 'absolute', left: 540 + Math.cos(a) * v * k * .9, top: 900 + Math.sin(a) * v * k * .9 + 900 * q * q, width: 20 + i % 3 * 8, height: 30, borderRadius: 5, background: CONF[i % 5], opacity: interpolate(k, [0, 24, 40], [1, 1, 0], CL), transform: `rotate(${k * (9 + i % 7) + i * 40}deg)`}}/>; })}
    {top && k >= 0 && k < 6 && <AbsoluteFill style={{background: '#FFF', opacity: .75 * (1 - k / 6)}}/>}
    {b.pre && <Audio src={staticFile(`audio/${b.id}_pre.mp3`)}/>}
    {top && <Sequence from={0} durationInFrames={Math.max(1, hit)}><Audio src={staticFile(`audio/roll${b.rank}.wav`)} volume={b.pre ? .42 : .8}/></Sequence>}
    <Sequence from={hit}><Audio src={staticFile(`audio/${top ? 'crash' : 'hit'}.wav`)} volume={top ? .6 : .55}/></Sequence>
    <Sequence from={Math.round(b.rkAt * 30)}><Audio src={staticFile(`audio/${b.id}_rk.mp3`)}/></Sequence>
    <Sequence from={Math.round(b.thAt * 30)}><Audio src={staticFile(`audio/${b.id}_th.mp3`)}/></Sequence>
    {b.parts.map((x, n) => <React.Fragment key={n}><Sequence from={Math.round(x.at * 30)}><Audio src={staticFile(`audio/${b.id}p${n + 1}_th.mp3`)}/></Sequence><Sequence from={Math.round(x.zhAt * 30)}><Audio src={staticFile(`audio/${b.id}p${n + 1}_zh.mp3`)}/></Sequence></React.Fragment>)}
    <Sequence from={Math.round(b.sayAt * 30)}><Audio src={staticFile(`audio/${b.id}_zh.mp3`)}/></Sequence>
    <Sequence from={Math.round(b.againAt * 30)}><Audio src={staticFile(`audio/${b.id}_th.mp3`)}/></Sequence>
  </AbsoluteFill>;
};

const Cover: React.FC<{p: P}> = ({p}) => {
  const f = useCurrentFrame();
  return <AbsoluteFill style={{background: '#FFF3D2', overflow: 'hidden'}}>
    <div style={{position: 'absolute', left: 0, right: 0, top: 262, textAlign: 'center', fontFamily: ZH, fontWeight: 800, fontSize: 34, color: '#8A6A3A'}}>泰语千词</div>
    {[5, 3, 4].map((r, i) => { const z = i === 1 ? 380 : 270; return <div key={r} style={{position: 'absolute', left: [60, 350, 750][i], top: [380, 300, 380][i] + Math.sin(f / 7 + i * 2) * 9, width: z, height: z, borderRadius: z, overflow: 'hidden', background: COL[r], border: '8px solid #FFF', boxShadow: '0 12px 30px rgba(90,50,0,.2)'}}><Img src={img(r)} style={{width: '100%', height: '100%', transform: `rotate(${Math.sin(f / 9 + i) * 4}deg)`}}/></div>; })}
    <div style={{position: 'absolute', left: 0, right: 0, top: 700, textAlign: 'center', fontFamily: ZH, fontWeight: 900, fontSize: 176, lineHeight: 1.3, whiteSpace: 'nowrap', color: INK}}><div>{p.poster.t1}</div><div style={{color: '#E5342B'}}>{p.poster.t2}</div></div>
    {[5, 4, 3, 2, 1].map((r, i) => { const h = 380 + i * 82 + Math.sin(f / 8 + i) * 10; return <div key={r} style={{position: 'absolute', left: 40 + i * 202, bottom: 0, width: 190, height: h, borderRadius: '30px 30px 0 0', background: COL[r], color: '#FFF', textAlign: 'center', fontFamily: NUM, fontWeight: 900, fontSize: 150, lineHeight: '190px'}}>{r === 1 ? '?' : r}</div>; })}
    <Audio src={staticFile('audio/intro.mp3')}/>
  </AbsoluteFill>;
};

const Outro: React.FC<{b: Block; p: P}> = ({b, p}) => {
  const f = useCurrentFrame(), r = interpolate(f, [0, 10], [0, 1], CL), pose = f < b.frames * .55 ? 'point' : 'thumbs', h = 400;
  return <AbsoluteFill style={{background: '#FFF3D2', color: INK}}>
    <div style={{position: 'absolute', left: 380, top: 440, width: 320, height: 320, borderRadius: 72, overflow: 'hidden', border: '3px solid #E8C37A', opacity: r}}><Img src={staticFile('app/app_icon.png')} style={{width: '100%', height: '100%'}}/></div>
    <div style={{position: 'absolute', left: 0, right: 0, top: 800, textAlign: 'center', fontFamily: ZH, fontSize: 104, fontWeight: 900, opacity: r}}>{p.outro.line1}</div>
    <div style={{position: 'absolute', left: 0, right: 0, top: 960, textAlign: 'center', fontFamily: ZH, fontSize: 58, fontWeight: 800, color: '#E5342B', opacity: r}}>{p.outro.line2}</div>
    <Img src={staticFile(`mascot/${pose}.png`)} style={{position: 'absolute', height: h, width: h * p.mascotAr[pose], left: 540 - h * p.mascotAr[pose] / 2, top: 1130 + Math.sin(f / 9) * 6}}/>
    <Audio src={staticFile('audio/outro.mp3')}/>
  </AbsoluteFill>;
};

export const Top5: React.FC<P> = (p) => <AbsoluteFill>
  <style>{`@font-face{font-family:Sarabun;src:url("${staticFile('fonts/Sarabun-Bold.ttf')}");font-weight:700;}`}</style>
  {p.blocks.map((b) => <Sequence key={b.id} from={b.startFrame} durationInFrames={b.frames}>{b.kind === 'cover' ? <Cover p={p}/> : b.kind === 'word' ? <Word b={b}/> : <Outro b={b} p={p}/>}</Sequence>)}
  {Array.from({length: Math.ceil(p.totalFrames / p.bgmFrames)}, (_, i) => <Sequence key={i} from={i * p.bgmFrames} durationInFrames={p.bgmFrames}><Audio src={staticFile('audio/bgm.mp3')} volume={p.bgmVol}/></Sequence>)}
</AbsoluteFill>;
