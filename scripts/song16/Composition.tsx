import React from 'react';
import {AbsoluteFill, Audio, Easing, Img, OffthreadVideo, Sequence, interpolate, spring, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';

// 第 16 首《ถ้าบอกว่าฉันไม่ใช่คนไทย》：MV 从曼谷 BTS 站台拍起，他拿着泰语课本坐车去见她。
// 这一集的画面就是坐一趟车：八个词 = 八站、八张车票。听懂意思时闸机「咔」一下检票，
// 线路图走到下一站。八站坐完，直接再听一遍原唱。
type Chunk = {at: number; text: string; xie: string};
type Line = {at: number; zh: string; chunks: Chunk[]};
type Clip = {file: string; dur: number};
type W = {th: string; zh: string; xie: string; tip?: string};
type Part = W & {at: number; zhAt: number};
type Block = W & {parts: Part[]; id: string; kind: 'song_open' | 'intro' | 'word' | 'replay_cue' | 'song_replay' | 'outro'; startFrame: number; frames: number;
  index: number; source: Clip; zhAt: number; againAt: number; gapAt: number; nar: Clip; songStart: number; songEnd: number};
export type LessonProps = {fps: number; totalFrames: number; totalSeconds: number; poster: {t1: string; t2: string}; outro: {line1: string; line2: string}; introText: {l1: string; l2: string; credit: string; song: string; gain: number};
  mascotAr: Record<string, number>; lines: Line[]; words: W[]; blocks: Block[]; review_timeline: unknown[]};

const DARK = '#121B18', DEEP = '#0C1311', GREEN = '#27B46A', PAPER = '#F7ECD6', INK = '#2A1C14', BRICK = '#C24A2C', CREAM = '#FFF8EA', MUTE = '#9DB0A6';
const ZH = 'PingFang SC, sans-serif', TH = 'Sarabun, Thonburi, sans-serif';
const CL = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;
const base = (t: string) => [...t.replace(/[\u0E31\u0E34-\u0E3A\u0E47-\u0E4E]/g, '')].length;
const fit = (t: string, inner: number, max: number) => Math.min(max, Math.floor(inner / (base(t) * .6)));

const Brand: React.FC<{label: string}> = ({label}) => <div style={{position: 'absolute', top: 254, left: 60, right: 60, display: 'flex', justifyContent: 'space-between', alignItems: 'center', fontFamily: ZH}}>
  <span style={{fontSize: 34, fontWeight: 800, letterSpacing: 2, color: CREAM}}>泰语千词 · 泰语神曲</span>
  <span style={{fontSize: 30, fontWeight: 700, color: GREEN}}>{label}</span>
</div>;

// 线路图：pos = 列车位置（0–7，可为小数）
const Route: React.FC<{top: number; pos: number; n: number}> = ({top, pos, n}) => {
  const x = (i: number) => 90 + i * (900 / (n - 1));
  return <svg width={1080} height={70} style={{position: 'absolute', left: 0, top}}>
    <line x1={x(0)} x2={x(n - 1)} y1={35} y2={35} stroke="#3A4B44" strokeWidth={8} strokeLinecap="round"/>
    <line x1={x(0)} x2={x(Math.max(0, pos))} y1={35} y2={35} stroke={GREEN} strokeWidth={8} strokeLinecap="round"/>
    {Array.from({length: n}, (_, i) => <circle key={i} cx={x(i)} cy={35} r={12} fill={i <= pos + .01 ? GREEN : DARK} stroke={i <= pos + .01 ? GREEN : '#5B6E66'} strokeWidth={4}/>)}
    <g transform={`translate(${x(pos) - 34} 10)`}><rect width={68} height={50} rx={12} fill={CREAM}/><rect x={9} y={9} width={50} height={18} rx={4} fill="#22506E"/><rect x={0} y={33} width={68} height={7} fill={BRICK}/></g>
  </svg>;
};

const Mascot: React.FC<{pose: string; ar: Record<string, number>; cx: number; bottom: number; h: number; since: number; enter?: boolean}> = ({pose, ar, cx, bottom, h, since, enter}) => {
  const f = useCurrentFrame(), {fps} = useVideoConfig();
  const k = ({point: 1.14, listen: 1.12, speak: .9} as Record<string, number>)[pose] ?? 1, hh = h * k, w = hh * ar[pose];
  const e = enter ? spring({frame: f, fps, config: {damping: 12, stiffness: 120}}) : 1;
  const s = f - since, pop = s >= 0 && s < 12 ? Math.sin(s / 12 * Math.PI) * .06 : 0;
  return <Img src={staticFile(`mascot/${pose}.png`)} style={{position: 'absolute', left: cx - w / 2, top: bottom - hh, width: w, height: hh, transformOrigin: '50% 100%', filter: 'drop-shadow(0 12px 20px rgba(0,0,0,.4))',
    transform: `translateY(${(1 - e) * 380 + Math.sin(f / 9) * 4}px) rotate(${Math.sin(f / 21) * 1.4}deg) scale(${1 + pop}, ${1 - pop})`}}/>;
};

const Bg: React.FC<{still?: string}> = ({still}) => <AbsoluteFill style={{background: `linear-gradient(180deg, ${DARK}, ${DEEP})`}}>
  {still && <Img src={staticFile(`images/${still}`)} style={{position: 'absolute', width: '100%', height: '100%', objectFit: 'cover', filter: 'blur(16px)', transform: 'scale(1.08)', opacity: .34}}/>}
</AbsoluteFill>;

const Song: React.FC<{block: Block; p: LessonProps}> = ({block, p}) => {
  const f = useCurrentFrame(), {fps} = useVideoConfig(), replay = block.kind === 'song_replay', abs = block.songStart + f / fps;
  const li = Math.max(0, p.lines.reduce((a, l, k) => abs >= l.at - .12 ? k : a, 0)), line = p.lines[li];
  const ci = line.chunks.reduce((a, c, k) => abs >= c.at - .04 ? k : a, -1);
  const pos = li === 0 ? 0 : li - 1 + interpolate(abs, [line.at - .12, line.at + .35], [0, 1], {...CL, easing: Easing.inOut(Easing.cubic)});
  const cover = replay ? 0 : interpolate(f, [0, 48, 55], [1, 1, 0], CL);
  const vol = interpolate(f, [0, 3, block.frames - 14, block.frames], [0, 1, 1, 0], CL);
  return <AbsoluteFill>
    <Bg/>
    <Brand label={replay ? '再听一遍' : `先听${p.introText.song}`}/>
    <div style={{position: 'absolute', left: 0, right: 0, top: 326, height: 720, overflow: 'hidden'}}><OffthreadVideo src={staticFile('video/mv.mp4')} muted style={{width: '100%', height: '100%', objectFit: 'cover'}}/></div>
    <Route top={1062} pos={pos} n={p.lines.length}/>
    <div style={{position: 'absolute', left: 40, right: 40, top: 1150}}>
      <div style={{display: 'flex', justifyContent: 'center', columnGap: 20}}>
        {line.chunks.map((c, k) => <div key={k} style={{display: 'flex', flexDirection: 'column', alignItems: 'center'}}>
          <span style={{fontFamily: TH, fontWeight: 700, fontSize: Math.min(82, fit(line.chunks.map((x) => x.text).join(''), 860, 82)), lineHeight: 1.45, whiteSpace: 'nowrap', color: k === ci ? GREEN : k < ci ? CREAM : 'rgba(255,248,234,.5)'}}>{c.text}</span>
          <span style={{fontFamily: ZH, fontWeight: 700, fontSize: 36, letterSpacing: 2, color: k === ci ? GREEN : MUTE}}>{c.xie}</span>
        </div>)}
      </div>
      <div style={{textAlign: 'center', fontFamily: ZH, fontWeight: 800, fontSize: 54, lineHeight: 1.4, color: CREAM, marginTop: 26}}>{line.zh}</div>
    </div>
    <Audio src={staticFile('audio/original.mp3')} trimBefore={Math.round(block.songStart * fps)} trimAfter={Math.round(block.songEnd * fps)} volume={.36 * p.introText.gain * vol}/>
    {cover > 0 && <AbsoluteFill style={{opacity: cover, background: DARK}}>
      <OffthreadVideo src={staticFile('video/cover.mp4')} muted style={{width: '100%', height: '100%', objectFit: 'cover'}}/>
      <AbsoluteFill style={{background: 'linear-gradient(180deg, rgba(12,19,17,.18) 0%, rgba(12,19,17,0) 22%, rgba(12,19,17,0) 34%, rgba(12,19,17,.62) 46%, rgba(12,19,17,.66) 64%, rgba(12,19,17,.3) 100%)'}}/>
      <div style={{position: 'absolute', top: 262, left: 0, right: 0, textAlign: 'center', fontFamily: ZH, fontSize: 36, fontWeight: 800, letterSpacing: 4, color: CREAM, textShadow: '0 3px 12px rgba(0,0,0,.8)'}}>泰语千词 · 泰语神曲</div>
      <div style={{position: 'absolute', left: 0, right: 0, top: 830, textAlign: 'center', fontFamily: ZH, fontWeight: 900, fontSize: 158, lineHeight: 1.26, whiteSpace: 'nowrap', textShadow: '0 8px 26px rgba(0,0,0,.65)'}}>
        <div style={{color: CREAM}}>{p.poster.t1}</div><div style={{color: '#FFC93C'}}>{p.poster.t2}</div>
      </div>
    </AbsoluteFill>}
  </AbsoluteFill>;
};

const Intro: React.FC<{block: Block; p: LessonProps}> = ({block, p}) => {
  const f = useCurrentFrame(), y = interpolate(f, [0, 16], [30, 0], CL);
  return <AbsoluteFill>
    <Bg/><Brand label="这首歌讲什么"/>
    <div style={{position: 'absolute', left: 0, right: 0, top: 326, height: 720, overflow: 'hidden'}}><OffthreadVideo src={staticFile('video/intro.mp4')} muted style={{width: '100%', height: '100%', objectFit: 'cover'}}/></div>
    <div style={{position: 'absolute', left: 60, top: 1110, width: 660, transform: `translateY(${y}px)`, fontFamily: ZH, fontWeight: 900, fontSize: 88, lineHeight: 1.35, color: CREAM}}>{p.introText.l1}<br/><span style={{color: GREEN}}>{p.introText.l2}</span></div>
    <div style={{position: 'absolute', left: 62, top: 1376, fontFamily: ZH, fontWeight: 600, fontSize: 34, color: MUTE}}>{p.introText.credit}</div>
    <Mascot pose="point" ar={p.mascotAr} cx={880} bottom={1540} h={400} since={-99} enter/>
    <Audio src={staticFile(`audio/${block.nar.file}`)}/>
  </AbsoluteFill>;
};

// 回听前的一句引导：画面继续放 MV（不用静止画面，也不放回顾卡片）
const ReplayCue: React.FC<{block: Block; p: LessonProps}> = ({block, p}) => {
  const f = useCurrentFrame(), {fps} = useVideoConfig(), y = interpolate(f, [0, 12], [30, 0], CL);
  return <AbsoluteFill>
    <Bg/><Brand label="再听一遍"/>
    <div style={{position: 'absolute', left: 0, right: 0, top: 326, height: 720, overflow: 'hidden'}}><OffthreadVideo src={staticFile('video/intro.mp4')} trimBefore={Math.round(7.5 * fps)} muted style={{width: '100%', height: '100%', objectFit: 'cover'}}/></div>
    <div style={{position: 'absolute', left: 60, top: 1110, width: 660, transform: `translateY(${y}px)`, fontFamily: ZH, fontWeight: 900, fontSize: 88, lineHeight: 1.35, color: CREAM}}>完整听一遍<br/><span style={{color: GREEN}}>能听懂多少</span></div>
    <Mascot pose="listen" ar={p.mascotAr} cx={890} bottom={1530} h={390} since={-99}/>
    <Audio src={staticFile(`audio/${block.nar.file}`)}/>
  </AbsoluteFill>;
};

const Ticket: React.FC<{w: W; no: number; width: number; punched: number; meaning: number}> = ({w, no, width, punched, meaning}) => {
  const k = width / 920;
  return <div style={{position: 'relative', width: 920, height: 660, zoom: k} as React.CSSProperties}>
    <svg width={920} height={660} style={{position: 'absolute', inset: 0, filter: 'drop-shadow(0 22px 40px rgba(0,0,0,.45))'}}>
      <defs><mask id={`m${no}`}><rect width={920} height={660} rx={34} fill="#fff"/><circle cx={0} cy={430} r={30} fill="#000"/><circle cx={920} cy={430} r={30} fill="#000"/><circle cx={828} cy={560} r={34 * punched} fill="#000"/></mask></defs>
      <g mask={`url(#m${no})`}><rect width={920} height={660} fill={PAPER}/><rect width={920} height={84} fill={GREEN}/></g>
      <line x1={48} x2={872} y1={430} y2={430} stroke="#BFAE90" strokeWidth={4} strokeDasharray="14 14"/>
    </svg>
    <div style={{position: 'absolute', left: 44, right: 44, top: 17, display: 'flex', justifyContent: 'space-between', fontFamily: ZH, fontWeight: 800, fontSize: 36, color: CREAM}}><span>第 {no} 站</span><span>单程票</span></div>
    <div style={{position: 'absolute', left: 30, right: 30, top: 104, height: 210, display: 'flex', alignItems: 'center', justifyContent: 'center', fontFamily: TH, fontWeight: 700, fontSize: fit(w.th, 800, 160), lineHeight: 1.4, whiteSpace: 'nowrap', color: INK}}>{w.th}</div>
    <div style={{position: 'absolute', left: 0, right: 0, top: 320, textAlign: 'center', fontFamily: ZH, fontWeight: 800, fontSize: 56, letterSpacing: 8, color: BRICK}}>{w.xie}</div>
    <div style={{position: 'absolute', left: 60, right: 150, top: 478, height: 150, display: 'flex', alignItems: 'center', fontFamily: ZH, fontWeight: 900, fontSize: Math.min(98, Math.floor(700 / w.zh.length)), whiteSpace: 'nowrap', color: INK, opacity: meaning}}>{w.zh}</div>
  </div>;
};

const Word: React.FC<{block: Block; p: LessonProps}> = ({block: b, p}) => {
  const f = useCurrentFrame(), {fps} = useVideoConfig(), t = f / fps;
  const ph = t < b.zhAt ? 0 : t < b.parts[0].at ? 1 : t < b.againAt ? 2 : 3;
  const pi = ph === 2 ? b.parts.reduce((a, x, k) => t >= x.at ? k : a, 0) : -1, cur = b.parts[pi];
  const inn = interpolate(f, [0, 13], [1, 0], {...CL, easing: Easing.out(Easing.cubic)});
  // 拆到哪个词，票面就换成哪个词（讲单个词时词要大）；整句回来时一起换回
  const shown: W = cur ? {th: cur.th, xie: cur.xie, zh: cur.zh} : b;
  const m = cur ? interpolate(t, [cur.zhAt, cur.zhAt + .12], [0, 1], CL) : interpolate(t, [b.zhAt, b.zhAt + .18], [0, 1], CL);
  const punch = spring({frame: f - Math.round((b.zhAt + .1) * fps), fps, config: {damping: 13, stiffness: 220}});
  const kick = t > b.zhAt + .1 && t < b.zhAt + .3 ? Math.sin((t - b.zhAt - .1) / .2 * Math.PI) * 14 : 0;
  const pos = b.index === 0 ? 0 : b.index - interpolate(f, [0, 16], [1, 0], {...CL, easing: Easing.inOut(Easing.cubic)});
  const pose = ph === 0 ? 'listen' : ph === 1 ? 'point' : ph === 2 ? (t < cur!.zhAt ? 'speak' : 'point') : t < b.gapAt ? 'speak' : 'listen';
  const since = ph === 0 ? 0 : ph === 1 ? b.zhAt : ph === 2 ? (t < cur!.zhAt ? cur!.at : cur!.zhAt) : t < b.gapAt ? b.againAt : b.gapAt;
  const tipAt = b.index === 6 ? b.zhAt + 2.2 : b.parts[b.parts.length - 1].zhAt + .5;
  return <AbsoluteFill>
    <Bg still={`w${String(b.index + 1).padStart(2, '0')}.jpg`}/>
    <Brand label={`${b.index + 1} / ${p.words.length}`}/>
    <Route top={330} pos={pos} n={p.words.length}/>
    <div style={{position: 'absolute', left: 80, top: 420, transform: `translateX(${inn * 1000}px) translateY(${kick}px) rotate(${inn * 5}deg)`}}><Ticket w={shown} no={b.index + 1} width={920} punched={punch} meaning={m}/></div>
    <div style={{position: 'absolute', left: 80, width: 620, top: 1108, display: 'flex', justifyContent: 'space-between'}}>
      {[p.introText.song, '意思', '逐词', '跟读'].map((x, i) => <div key={x} style={{padding: '8px 24px', borderRadius: 14, fontFamily: ZH, fontSize: 36, fontWeight: 800, color: ph === i ? DARK : MUTE, background: ph === i ? GREEN : 'rgba(255,255,255,.07)'}}>{x}</div>)}
    </div>
    {/* 拆过的词留在下面，泰语在上、中文在下，横着拼回整句 */}
    <div style={{position: 'absolute', left: 80, width: 650, top: 1196}}>
      <div style={{display: 'flex', flexWrap: 'wrap', columnGap: 30, rowGap: 6}}>
        {b.parts.map((x, k) => {
          const s = interpolate(t, [x.at, x.at + .2], [0, 1], CL), on = k === pi;
          return <div key={k} style={{display: 'flex', flexDirection: 'column', alignItems: 'center', opacity: s, transform: `translateY(${(1 - s) * 24}px)`, color: on ? GREEN : CREAM}}>
            <span style={{fontFamily: TH, fontWeight: 700, fontSize: 56, lineHeight: 1.4, whiteSpace: 'nowrap'}}>{x.th}</span>
            <span style={{fontFamily: ZH, fontWeight: 800, fontSize: 38, lineHeight: 1.3, whiteSpace: 'nowrap', opacity: interpolate(t, [x.zhAt, x.zhAt + .12], [0, 1], CL)}}>{x.zh}</span>
          </div>;
        })}
      </div>
      {b.tip && <div style={{marginTop: 16, fontFamily: ZH, fontWeight: 800, fontSize: 42, lineHeight: 1.4, color: '#FFC93C', opacity: interpolate(t, [tipAt, tipAt + .2], [0, 1], CL)}}>{b.tip}</div>}
    </div>
    <Mascot pose={pose} ar={p.mascotAr} cx={890} bottom={1530} h={390} since={Math.round(since * fps)} enter={b.index === 0}/>
    <Audio src={staticFile(`audio/${b.source.file}`)} volume={.4 * p.introText.gain}/>
    <Sequence from={Math.round(b.zhAt * fps)}><Audio src={staticFile(`audio/${b.id}_zh.mp3`)}/></Sequence>
    {b.parts.map((x, k) => <React.Fragment key={k}>
      <Sequence from={Math.round(x.at * fps)}><Audio src={staticFile(`audio/${b.id}p${k + 1}_th.mp3`)}/></Sequence>
      <Sequence from={Math.round(x.zhAt * fps)}><Audio src={staticFile(`audio/${b.id}p${k + 1}_zh.mp3`)}/></Sequence>
    </React.Fragment>)}
    <Sequence from={Math.round(b.againAt * fps)}><Audio src={staticFile(`audio/${b.id}_th.mp3`)}/></Sequence>
  </AbsoluteFill>;
};

const Outro: React.FC<{block: Block; p: LessonProps}> = ({block, p}) => {
  const f = useCurrentFrame(), r = interpolate(f, [0, 12], [0, 1], CL), sw = Math.round(block.frames * .55);
  return <AbsoluteFill>
    <Bg/>
    <div style={{position: 'absolute', left: 380, top: 440, width: 320, height: 320, borderRadius: 72, overflow: 'hidden', border: '3px solid #E8C37A', opacity: r, transform: `scale(${.92 + .08 * r})`}}><Img src={staticFile('app/app_icon.png')} style={{width: '100%', height: '100%'}}/></div>
    <div style={{position: 'absolute', left: 0, right: 0, top: 800, textAlign: 'center', fontFamily: ZH, fontSize: 104, fontWeight: 900, color: CREAM, opacity: r}}>{p.outro.line1}</div>
    <div style={{position: 'absolute', left: 0, right: 0, top: 960, textAlign: 'center', fontFamily: ZH, fontSize: 58, fontWeight: 800, color: GREEN, opacity: r}}>{p.outro.line2}</div>
    <Mascot pose={f < sw ? 'point' : 'thumbs'} ar={p.mascotAr} cx={540} bottom={1540} h={400} since={sw} enter/>
    <Audio src={staticFile(`audio/${block.nar.file}`)}/>
  </AbsoluteFill>;
};

export const NotThaiLesson: React.FC<LessonProps> = (p) => <AbsoluteFill style={{background: DARK}}>
  <style>{`@font-face{font-family:Sarabun;src:url("${staticFile('fonts/Sarabun-Bold.ttf')}");font-weight:700;}`}</style>
  {p.blocks.map((b) => <Sequence key={b.id} from={b.startFrame} durationInFrames={b.frames}>
    {b.kind === 'song_open' || b.kind === 'song_replay' ? <Song block={b} p={p}/> : b.kind === 'intro' ? <Intro block={b} p={p}/>
      : b.kind === 'word' ? <Word block={b} p={p}/> : b.kind === 'replay_cue' ? <ReplayCue block={b} p={p}/> : <Outro block={b} p={p}/>}
  </Sequence>)}
</AbsoluteFill>;
