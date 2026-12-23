import React from 'react';
import {AbsoluteFill, Audio, Img, Sequence, interpolate, spring, staticFile, useCurrentFrame} from 'remotion';

// 聊天窗口：朋友发一句，我用一个流行语 + 贴纸回他。下面升起来的不是键盘，是这个词的拆解板。
type Part = {th: string; xie: string; zh: string; at: number; zhAt: number};
type Block = {id: string; kind: 'cover' | 'word' | 'outro'; startFrame: number; frames: number; index: number; q: string; qzh: string; th: string; xie: string; zh: string; st: number; tip?: string;
  parts: Part[]; qAt: number; thAt: number; sayAt: number; againAt: number; gapAt: number};
type P = {totalFrames: number; poster: {t1: string; t2: string}; outro: {line1: string; line2: string}; mascotAr: Record<string, number>; bgmVol: number; bgmFrames: number; blocks: Block[]};
const WALL = '#BFD8EE', INK = '#16202B', ME = '#7BE36B', TRAY = '#FFFFFF', BLUE = '#1B62D6', MUTE = '#6A7886';
const ZH = 'PingFang SC, sans-serif', TH = 'Sarabun, Thonburi, sans-serif';
const CL = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;
const base = (t: string) => [...t.replace(/[\u0E31\u0E34-\u0E3A\u0E47-\u0E4E]/g, '')].length;
const fit = (t: string, w: number, max: number) => Math.min(max, Math.floor(w / (base(t) * .6)));
const pop = (f: number, at: number) => spring({frame: f - Math.round(at * 30), fps: 30, config: {damping: 13, stiffness: 210}});

const Top: React.FC = () => <div style={{position: 'absolute', left: 0, right: 0, top: 0, height: 336, background: '#F7FAFC'}}>
  <div style={{position: 'absolute', left: 54, bottom: 26, display: 'flex', alignItems: 'center', gap: 22}}>
    <svg width={34} height={54}><path d="M28 6 L8 27 L28 48" fill="none" stroke={BLUE} strokeWidth={7} strokeLinecap="round" strokeLinejoin="round"/></svg>
    <span style={{fontFamily: ZH, fontWeight: 800, fontSize: 42, color: INK}}>泰语千词</span></div>
</div>;
const Cat: React.FC<{size: number}> = ({size}) => <svg width={size} height={size} viewBox="0 0 100 100"><circle cx={50} cy={50} r={50} fill="#F39A3B"/><path d="M22 40 L24 14 L44 28 Z M78 40 L76 14 L56 28 Z" fill="#D97B1E"/><circle cx={50} cy={56} r={32} fill="#FFC47A"/><circle cx={38} cy={52} r={5} fill="#2A1A0C"/><circle cx={62} cy={52} r={5} fill="#2A1A0C"/><path d="M44 65 Q50 71 56 65" stroke="#2A1A0C" strokeWidth={4} fill="none" strokeLinecap="round"/></svg>;
const Typing: React.FC<{f: number}> = ({f}) => <div style={{display: 'flex', gap: 12, padding: '30px 34px', background: '#FFF', borderRadius: 40, width: 'fit-content'}}>{[0, 1, 2].map((i) => <div key={i} style={{width: 18, height: 18, borderRadius: 9, background: '#9AA8B5', transform: `translateY(${Math.sin(f / 3 - i) * 6}px)`}}/>)}</div>;

const Word: React.FC<{b: Block}> = ({b}) => {
  const f = useCurrentFrame(), t = f / 30, q = pop(f, b.qAt), a = pop(f, b.thAt), st = pop(f, b.thAt + .14), tray = pop(f, b.thAt + .1);
  const pi = b.parts.length && t >= b.parts[0].at && t < b.sayAt ? b.parts.reduce((s, x, k) => t >= x.at ? k : s, 0) : -1, cur = b.parts[pi];
  const big = cur ? cur.th : b.th, say = interpolate(t, [b.sayAt, b.sayAt + .2], [0, 1], CL), follow = t >= b.gapAt;
  return <AbsoluteFill style={{background: WALL, overflow: 'hidden'}}>
    <div style={{position: 'absolute', left: 44, top: 386, display: 'flex', gap: 20, alignItems: 'flex-start'}}>
      <Cat size={92}/>
      {t < b.qAt ? <Typing f={f}/> : <div style={{background: '#FFF', borderRadius: '10px 40px 40px 40px', padding: '20px 36px 24px', transformOrigin: '0 0', transform: `scale(${q})`}}>
        <div style={{fontFamily: TH, fontWeight: 700, fontSize: fit(b.q, 780, 60), lineHeight: 1.45, whiteSpace: 'nowrap', color: INK}}>{b.q}</div>
        <div style={{fontFamily: ZH, fontWeight: 600, fontSize: 40, color: MUTE}}>{b.qzh}</div></div>}
    </div>
    <div style={{position: 'absolute', right: 52, top: 628, background: ME, borderRadius: '40px 10px 40px 40px', padding: '14px 44px 18px', transformOrigin: '100% 0', transform: `scale(${t < b.thAt ? 0 : a})`}}>
      <div style={{fontFamily: TH, fontWeight: 700, fontSize: fit(b.th, 470, 92), lineHeight: 1.45, whiteSpace: 'nowrap', color: INK}}>{b.th}</div></div>
    <Img src={staticFile(`images/st${b.st}.png`)} style={{position: 'absolute', left: 44, top: 640, height: 418, width: 418, objectFit: 'contain', transformOrigin: '50% 100%', transform: `scale(${t < b.thAt + .14 ? 0 : st}) rotate(${Math.sin(f / 7) * 2.2}deg)`}}/>
    <div style={{position: 'absolute', left: 560, right: 52, top: 830, textAlign: 'right', fontFamily: ZH, fontWeight: 900, fontSize: 92, lineHeight: 1.2, color: INK, opacity: say, transform: `translateY(${(1 - say) * 30}px)`}}>{b.zh}</div>
    <div style={{position: 'absolute', left: 0, right: 0, top: 1070, height: 1100, background: TRAY, borderRadius: '56px 56px 0 0', transform: `translateY(${(1 - (t < b.thAt + .1 ? 0 : tray)) * 860}px)`}}>
      <div style={{position: 'absolute', left: 40, right: 40, top: 12, height: 236, display: 'flex', alignItems: 'center', justifyContent: 'center', fontFamily: TH, fontWeight: 700, fontSize: fit(big, 920, 190), lineHeight: 1.4, whiteSpace: 'nowrap', color: cur ? BLUE : INK}}>{big}</div>
      <div style={{position: 'absolute', left: 0, right: 0, top: 298, textAlign: 'center', fontFamily: ZH, fontWeight: 800, fontSize: 54, letterSpacing: 8, color: BLUE}}>{cur ? cur.xie : b.xie}</div>
      <div style={{position: 'absolute', left: 0, right: 0, top: 392, display: 'flex', justifyContent: 'center', gap: 60}}>
        {b.parts.map((x, k) => <div key={k} style={{textAlign: 'center', color: k === pi ? BLUE : INK, opacity: interpolate(t, [x.at, x.at + .15], [0, 1], CL)}}>
          <div style={{fontFamily: TH, fontWeight: 700, fontSize: 54, lineHeight: 1.4}}>{x.th}</div><div style={{fontFamily: ZH, fontWeight: 900, fontSize: 46, opacity: interpolate(t, [x.zhAt, x.zhAt + .12], [0, 1], CL)}}>{x.zh}</div></div>)}
        {b.tip && <div style={{fontFamily: `${TH.split(',')[0]}, ${ZH}`, fontWeight: 700, fontSize: 62, lineHeight: 1.5, color: INK, opacity: say}}>{b.tip}</div>}
      </div>
    </div>
    <Top/>
    <div style={{position: 'absolute', right: 56, top: 262, fontFamily: ZH, fontWeight: 900, fontSize: 38, color: follow ? '#FFF' : MUTE, background: follow ? BLUE : 'transparent', padding: '6px 28px', borderRadius: 30}}>{follow ? '跟我读' : '网络流行语'}</div>
    <Sequence from={Math.round(b.qAt * 30)}><Audio src={staticFile(`audio/${b.id}_q.mp3`)}/></Sequence>
    <Sequence from={Math.round(b.thAt * 30)}><Audio src={staticFile(`audio/${b.id}_th.mp3`)}/></Sequence>
    {b.parts.map((x, k) => <React.Fragment key={k}><Sequence from={Math.round(x.at * 30)}><Audio src={staticFile(`audio/${b.id}p${k + 1}_th.mp3`)}/></Sequence><Sequence from={Math.round(x.zhAt * 30)}><Audio src={staticFile(`audio/${b.id}p${k + 1}_zh.mp3`)}/></Sequence></React.Fragment>)}
    <Sequence from={Math.round(b.sayAt * 30)}><Audio src={staticFile(`audio/${b.id}_zh.mp3`)}/></Sequence>
    <Sequence from={Math.round(b.againAt * 30)}><Audio src={staticFile(`audio/${b.id}_th.mp3`)}/></Sequence>
  </AbsoluteFill>;
};

const Cover: React.FC<{p: P}> = ({p}) => {
  const f = useCurrentFrame(), ws = p.blocks.filter((x) => x.kind === 'word'), y = -f * 2.6;
  return <AbsoluteFill style={{background: WALL, overflow: 'hidden'}}>
    {[...ws, ...ws].map((w, i) => { const r = i % 2; return <div key={i} style={{position: 'absolute', top: 40 + i * 236 + y, [r ? 'right' : 'left']: 46, background: r ? ME : '#FFF', borderRadius: r ? '40px 10px 40px 40px' : '10px 40px 40px 40px', padding: '14px 44px 18px', fontFamily: TH, fontWeight: 700, fontSize: 92, lineHeight: 1.45, color: INK}}>{w.th}</div>; })}
    <div style={{position: 'absolute', left: 0, right: 0, top: 676, height: 520, background: BLUE}}/>
    <div style={{position: 'absolute', left: 0, right: 0, top: 704, textAlign: 'center', fontFamily: ZH, fontWeight: 900, fontSize: 172, lineHeight: 1.32, whiteSpace: 'nowrap', color: '#FFF'}}><div>{p.poster.t1}</div><div style={{color: '#FFE45C'}}>{p.poster.t2}</div></div>
    <Img src={staticFile('images/st5.png')} style={{position: 'absolute', left: 300, top: 1180, width: 480, height: 480, objectFit: 'contain', transform: `rotate(${Math.sin(f / 4) * 3}deg)`}}/>
    <div style={{position: 'absolute', left: 0, right: 0, top: 612, textAlign: 'center'}}><span style={{fontFamily: ZH, fontWeight: 800, fontSize: 36, color: INK, background: '#FFF', padding: '8px 32px', borderRadius: 30}}>泰语千词</span></div>
    <Audio src={staticFile('audio/intro.mp3')}/>
  </AbsoluteFill>;
};

const Outro: React.FC<{b: Block; p: P}> = ({b, p}) => {
  const f = useCurrentFrame(), r = interpolate(f, [0, 10], [0, 1], CL), pose = f < b.frames * .55 ? 'point' : 'thumbs', h = 400;
  return <AbsoluteFill style={{background: WALL, color: INK}}>
    <div style={{position: 'absolute', left: 380, top: 440, width: 320, height: 320, borderRadius: 72, overflow: 'hidden', border: '3px solid #E8C37A', opacity: r}}><Img src={staticFile('app/app_icon.png')} style={{width: '100%', height: '100%'}}/></div>
    <div style={{position: 'absolute', left: 0, right: 0, top: 800, textAlign: 'center', fontFamily: ZH, fontSize: 104, fontWeight: 900, opacity: r}}>{p.outro.line1}</div>
    <div style={{position: 'absolute', left: 0, right: 0, top: 960, textAlign: 'center', fontFamily: ZH, fontSize: 58, fontWeight: 800, color: BLUE, opacity: r}}>{p.outro.line2}</div>
    <Img src={staticFile(`mascot/${pose}.png`)} style={{position: 'absolute', height: h, width: h * p.mascotAr[pose], left: 540 - h * p.mascotAr[pose] / 2, top: 1150 + Math.sin(f / 9) * 4}}/>
    <Audio src={staticFile('audio/outro.mp3')}/>
  </AbsoluteFill>;
};

export const SlangChat: React.FC<P> = (p) => <AbsoluteFill>
  <style>{`@font-face{font-family:Sarabun;src:url("${staticFile('fonts/Sarabun-Bold.ttf')}");font-weight:700;}`}</style>
  {p.blocks.map((b) => <Sequence key={b.id} from={b.startFrame} durationInFrames={b.frames}>{b.kind === 'cover' ? <Cover p={p}/> : b.kind === 'word' ? <Word b={b}/> : <Outro b={b} p={p}/>}</Sequence>)}
  {Array.from({length: Math.ceil(p.totalFrames / p.bgmFrames)}, (_, i) => <Sequence key={i} from={i * p.bgmFrames} durationInFrames={p.bgmFrames}><Audio src={staticFile('audio/bgm.mp3')} volume={p.bgmVol}/></Sequence>)}
</AbsoluteFill>;
