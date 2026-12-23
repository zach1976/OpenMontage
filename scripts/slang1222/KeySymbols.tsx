import React from 'react';
import {AbsoluteFill, Audio, Img, Sequence, interpolate, spring, staticFile, useCurrentFrame} from 'remotion';

// 一块真键盘（泰文 Kedmanee 排列，数字和泰文字母印在同一个键上）：每个符号都是「敲」出来的 ——
// 5 和 ถ 同一个键、4/6 就在 5 旁边，按键本身就是解释。
type Part = {txt: string; zh: string; at: number};
type Block = {id: string; kind: 'cover' | 'word' | 'outro'; startFrame: number; frames: number; index: number; show: string; xie: string; zh: string; use: string; img: string; zoom: boolean;
  shift: Record<string, string>; keys: number[]; ats: number[]; thAt: number; sayAt: number; againAt: number; gapAt: number; parts: Part[]};
type P = {totalFrames: number; poster: {t1: string; t2: string}; outro: {line1: string; line2: string}; mascotAr: Record<string, number>; bgmVol: number; bgmFrames: number; rows: [string, string][][]; blocks: Block[]};
const BG = '#FFD94A', INK = '#23180A', RED = '#F0442E', KEY = '#FFFFFF', DESK = '#F4A63A', MUTE = '#7A5A14';
const ZH = 'PingFang SC, sans-serif', TH = 'Sarabun, Thonburi, sans-serif', MIX = `Sarabun, ${ZH}`;
const CL = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;
const base = (t: string) => [...t.replace(/[\u0E31\u0E34-\u0E3A\u0E47-\u0E4E]/g, '')].length;
const fit = (t: string, w: number, max: number) => Math.min(max, Math.floor(w / (base(t) * .6)));
const pop = (f: number, at: number) => f < at * 30 ? 0 : spring({frame: f - Math.round(at * 30), fps: 30, config: {damping: 12, stiffness: 210}});
const KW = 86, KH = 112, OFF = [0, 40, 58, 84];
const pos = (k: number) => { const r = Math.floor(k / 100), c = k % 100; return [OFF[r] + c * KW, r * KH]; };

const Board: React.FC<{rows: P['rows']; hot: Record<number, number>; shift?: Record<string, string>; zoom: number; cx: number; cy: number; w: number; h: number}> = ({rows, hot, shift = {}, zoom, cx, cy, w, h}) =>
  <div style={{position: 'absolute', left: w / 2 - cx * zoom, top: h / 2 - cy * zoom, transformOrigin: '0 0', transform: `scale(${zoom})`}}>
    {rows.map((r, i) => r.map(([a, b], c) => { const id = i * 100 + c, [x, y] = pos(id), p = hot[id] || 0; return <div key={id} style={{position: 'absolute', left: x, top: y + p * 7, width: KW - 10, height: KH - 16, borderRadius: 16, background: p > .02 ? RED : KEY, boxShadow: `0 ${9 - p * 7}px 0 ${p > .02 ? '#A82414' : '#C98A2B'}`}}>
      <span style={{position: 'absolute', left: 11, top: 5, fontFamily: TH, fontWeight: 700, fontSize: i ? 26 : 42, lineHeight: 1.2, color: p > .02 ? '#FFF' : i ? '#A08A5A' : INK}}>{a}</span>
      <span style={{position: 'absolute', right: 10, bottom: 7, fontFamily: TH, fontWeight: 700, fontSize: 40, lineHeight: 1.35, color: p > .02 ? '#FFF' : INK}}>{shift[id] || b}</span></div>; }))}
  </div>;

const Brand: React.FC<{right?: string; on?: boolean}> = ({right, on}) => <>
  <div style={{position: 'absolute', left: 56, top: 268, fontFamily: ZH, fontWeight: 800, fontSize: 42, color: INK}}>泰语千词</div>
  {right && <div style={{position: 'absolute', right: 56, top: 262, fontFamily: ZH, fontWeight: 900, fontSize: 40, padding: '6px 30px', borderRadius: 32, color: on ? '#FFF' : MUTE, background: on ? RED : 'transparent'}}>{right}</div>}
</>;

const Word: React.FC<{b: Block; p: P}> = ({b, p}) => {
  const f = useCurrentFrame(), t = f / 30, n = b.ats.filter((a) => t >= a).length, chars = [...b.show];
  const done = n >= b.ats.length, pi = b.parts.reduce((s, x, k) => t >= x.at ? k : s, -1), part = b.parts[pi];
  // 第二遍跟着读音再敲一次；跟读空档里键盘继续轻轻敲
  const again = t >= b.againAt ? b.ats.map((a) => b.againAt + (a - b.ats[0]) * .8) : [], hot: Record<number, number> = {};
  [...b.ats, ...again].forEach((a, i) => { const v = interpolate(t, [a, a + .05, a + .2, a + .34], [0, 1, 1, 0], CL), k = b.keys[i % b.keys.length]; hot[k] = Math.max(hot[k] || 0, v); });
  if (done && t < b.againAt) b.keys.forEach((k, i) => { hot[k] = Math.max(hot[k] || 0, .5 + .5 * Math.sin(f / 5 - i)); });
  const txt = part && t < b.againAt ? part.txt : done ? b.show : chars.slice(0, Math.round(chars.length * n / b.ats.length)).join('');
  const bump = part ? pop(f, part.at) : 1, shake = b.id === 'w03' && done ? Math.sin(f * 1.9) * 7 : 0, say = pop(f, b.parts.length ? b.parts[0].at : b.sayAt);
  const xs = b.keys.map((k) => pos(k)), cx = b.zoom ? pos(4)[0] + KW / 2 - 5 : 540 - 14, cy = b.zoom ? 100 : 214;
  const zin = b.zoom ? 2.35 + .1 * Math.sin(f / 26) : 1 + .012 * Math.sin(f / 22), follow = t >= b.gapAt;
  return <AbsoluteFill style={{background: BG, overflow: 'hidden'}}>
    <div style={{position: 'absolute', left: 44, right: 44, top: 372, height: 296, borderRadius: 56, background: '#FFF', display: 'flex', alignItems: 'center', justifyContent: 'center'}}>
      <span style={{fontFamily: TH, fontWeight: 700, fontSize: fit(part && t < b.againAt ? part.txt : b.show, 900, /ๆ/.test(b.show) ? 176 : /\u0E34/.test(b.show) ? 206 : 236), lineHeight: 1.35, whiteSpace: 'nowrap', color: part && t < b.againAt ? RED : INK, transform: `translateX(${shake}px) scale(${.7 + .3 * bump})`}}>{txt}</span>
      {!done && <span style={{width: 10, height: 150, marginLeft: 12, background: RED, opacity: f % 16 < 9 ? 1 : 0}}/>}
    </div>
    <Img src={staticFile(`images/${b.img}.png`)} style={{position: 'absolute', left: 40, top: 690, width: 420, height: 430, objectFit: 'contain', objectPosition: '50% 100%', transformOrigin: '50% 100%', transform: `scale(${pop(f, b.thAt)}) translateY(${Math.abs(Math.sin(f / 6)) * -10}px) rotate(${Math.sin(f / 7) * 2.4}deg)`}}/>
    <div style={{position: 'absolute', left: 470, right: 44, top: 716, textAlign: 'center'}}>
      <div style={{fontFamily: ZH, fontWeight: 800, fontSize: 58, letterSpacing: 6, color: RED, opacity: interpolate(t, [b.thAt, b.thAt + .15], [0, 1], CL)}}>{b.xie}</div>
      <div style={{fontFamily: ZH, fontWeight: 900, fontSize: Math.min(136, Math.floor(560 / [...(part && t < b.againAt ? part.zh : b.zh)].length)), lineHeight: 1.3, whiteSpace: 'nowrap', color: INK, transform: `scale(${say})`}}>{part && t < b.againAt ? part.zh : b.zh}</div>
      <div style={{fontFamily: MIX, fontWeight: 700, fontSize: 46, lineHeight: 1.5, color: MUTE, whiteSpace: 'nowrap', opacity: say}}>{b.use}</div>
    </div>
    <div style={{position: 'absolute', left: 0, right: 0, top: 1130, height: 500, background: DESK, overflow: 'hidden'}}><Board rows={p.rows} hot={hot} shift={b.shift} zoom={zin} cx={cx} cy={cy} w={1080} h={500}/></div>
    <div style={{position: 'absolute', left: 0, right: 0, top: 1630, bottom: 0, background: '#E8912A'}}/>
    <Brand right={follow ? '跟我读' : '聊天符号'} on={follow}/>
    {b.ats.map((a, i) => <Sequence key={i} from={Math.round(a * 30)} durationInFrames={8}><Audio src={staticFile('audio/key.wav')} volume={.5}/></Sequence>)}
    <Sequence from={Math.round(b.thAt * 30)}><Audio src={staticFile(`audio/${b.id}_th.mp3`)}/></Sequence>
    {b.parts.map((x, k) => <Sequence key={k} from={Math.round(x.at * 30)}><Audio src={staticFile(`audio/${b.id}p${k + 1}_zh.mp3`)}/></Sequence>)}
    {!b.parts.length && <Sequence from={Math.round(b.sayAt * 30)}><Audio src={staticFile(`audio/${b.id}_zh.mp3`)}/></Sequence>}
    <Sequence from={Math.round(b.againAt * 30)}><Audio src={staticFile(`audio/${b.id}_th.mp3`)}/></Sequence>
  </AbsoluteFill>;
};

const Cover: React.FC<{p: P}> = ({p}) => {
  const f = useCurrentFrame(), seq = [3, 5, 4, 3, 4, 3, 2, 4, 4, 4], hot = {[seq[Math.floor(f / 4) % 10]]: 1 - (f % 4) * .12};
  return <AbsoluteFill style={{background: BG, overflow: 'hidden'}}>
    <div style={{position: 'absolute', left: 44, right: 44, top: 380, height: 236, borderRadius: 56, background: '#FFF', display: 'flex', alignItems: 'center', justifyContent: 'center', fontFamily: TH, fontWeight: 700, fontSize: 140, color: RED, transform: `translateX(${Math.sin(f * 1.7) * 5}px)`}}>64545435555</div>
    <div style={{position: 'absolute', left: 0, right: 0, top: 672, textAlign: 'center', fontFamily: ZH, fontWeight: 900, fontSize: 196, lineHeight: 1.36, whiteSpace: 'nowrap', color: INK}}><div>{p.poster.t1}</div><div style={{color: RED}}>{p.poster.t2}</div></div>
    <div style={{position: 'absolute', left: 0, right: 0, top: 1290, height: 340, background: DESK, overflow: 'hidden'}}><Board rows={p.rows} hot={hot} zoom={2.35} cx={pos(4)[0] + KW / 2 - 5} cy={84} w={1080} h={340}/></div>
    <div style={{position: 'absolute', left: 0, right: 0, top: 1630, bottom: 0, background: '#E8912A'}}/>
    <Brand/>
    <Audio src={staticFile('audio/intro.mp3')}/>
  </AbsoluteFill>;
};

const Outro: React.FC<{b: Block; p: P}> = ({b, p}) => {
  const f = useCurrentFrame(), r = interpolate(f, [0, 10], [0, 1], CL), pose = f < b.frames * .55 ? 'point' : 'thumbs', h = 400;
  return <AbsoluteFill style={{background: BG, color: INK}}>
    <div style={{position: 'absolute', left: 380, top: 440, width: 320, height: 320, borderRadius: 72, overflow: 'hidden', border: '3px solid #E8C37A', opacity: r}}><Img src={staticFile('app/app_icon.png')} style={{width: '100%', height: '100%'}}/></div>
    <div style={{position: 'absolute', left: 0, right: 0, top: 800, textAlign: 'center', fontFamily: ZH, fontSize: 104, fontWeight: 900, opacity: r}}>{p.outro.line1}</div>
    <div style={{position: 'absolute', left: 0, right: 0, top: 960, textAlign: 'center', fontFamily: ZH, fontSize: 58, fontWeight: 800, color: RED, opacity: r}}>{p.outro.line2}</div>
    <Img src={staticFile(`mascot/${pose}.png`)} style={{position: 'absolute', height: h, width: h * p.mascotAr[pose], left: 540 - h * p.mascotAr[pose] / 2, top: 1150 + Math.sin(f / 9) * 4}}/>
    <Audio src={staticFile('audio/outro.mp3')}/>
  </AbsoluteFill>;
};

export const KeySymbols: React.FC<P> = (p) => <AbsoluteFill>
  <style>{`@font-face{font-family:Sarabun;src:url("${staticFile('fonts/Sarabun-Bold.ttf')}");font-weight:700;}`}</style>
  {p.blocks.map((b) => <Sequence key={b.id} from={b.startFrame} durationInFrames={b.frames}>{b.kind === 'cover' ? <Cover p={p}/> : b.kind === 'word' ? <Word b={b} p={p}/> : <Outro b={b} p={p}/>}</Sequence>)}
  {Array.from({length: Math.ceil(p.totalFrames / p.bgmFrames)}, (_, i) => <Sequence key={i} from={i * p.bgmFrames} durationInFrames={p.bgmFrames}><Audio src={staticFile('audio/bgm.mp3')} volume={p.bgmVol}/></Sequence>)}
</AbsoluteFill>;
