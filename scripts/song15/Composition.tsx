import React from 'react';
import {AbsoluteFill, Audio, Easing, Img, OffthreadVideo, Sequence, interpolate, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';

// 第 15 首《天灯愿》：歌里说「愿我等的爱随天灯飘去」——所以每个词就是一盏灯。
// 词写在灯纸上，听原唱时灯是暗的，跟读时点着，讲完意思就松手，灯升出画面（放飞）。
// 过渡页九盏灯一起升空。整首歌都铺满屏的放灯画面，不做画中画。
type Chunk = {at: number; text: string; xie?: string};
type Line = {at: number; th: string; zh: string; chunks: Chunk[]};
type Clip = {file: string; dur: number};
type Block = {id: string; kind: 'song_open' | 'intro' | 'word' | 'bridge' | 'song_replay' | 'outro'; startFrame: number; frames: number;
  index?: number; th?: string; zh?: string; xie?: string; source?: Clip; video: string; thaiAt?: number; followAt?: number; zhAt?: number; nar?: Clip; songStart?: number; songEnd?: number};
export type LessonProps = {fps: number; totalFrames: number; totalSeconds: number; lines: Line[]; words: {th: string; zh: string}[]; bed: {startFrame: number; frames: number; gain: number}; blocks: Block[]; review_timeline: unknown[]};

const NIGHT = '#070B1F', INDIGO = '#101A44', FLAME = '#FFB14E', PAPER = '#FFF0D2', EMBER = '#FF7A2E', INK = '#3A1605', CREAM = '#FFF6E6';
const ZH = 'PingFang SC, sans-serif', ZH_T = 'Songti SC, STSong, serif', TH = 'Sarabun, Thonburi, sans-serif';
// 泰文上下标不占宽，按底字数定字号
const fit = (t: string, inner: number, max: number) => Math.min(max, Math.floor(inner / ([...t.replace(/[\u0E31\u0E34-\u0E3A\u0E47-\u0E4E]/g, '')].length * .6)));
const CL = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;
const SH = '0 3px 14px rgba(0,0,0,.95), 0 0 34px rgba(0,0,0,.65)';

const Film: React.FC<{src: string; dim?: number; blur?: number}> = ({src, dim = 0, blur = 0}) => <AbsoluteFill>
  <OffthreadVideo src={staticFile(`video/${src}`)} muted style={{width: '100%', height: '100%', objectFit: 'cover', filter: blur ? `blur(${blur}px)` : undefined, transform: blur ? 'scale(1.06)' : undefined}}/>
  {dim > 0 && <AbsoluteFill style={{background: NIGHT, opacity: dim}}/>}
</AbsoluteFill>;

const Brand: React.FC<{label: string}> = ({label}) => <div style={{position: 'absolute', top: 262, left: 64, right: 64, display: 'flex', justifyContent: 'space-between', alignItems: 'baseline', fontFamily: ZH, textShadow: SH}}>
  <span style={{fontSize: 32, fontWeight: 800, letterSpacing: 3, color: FLAME}}>泰语千词 · 泰语神曲</span>
  <span style={{fontSize: 28, fontWeight: 600, color: CREAM}}>{label}</span>
</div>;

// 泰北天灯（โคมลอย）：圆筒白纸、平顶微鼓、底下一圈火
const Lantern: React.FC<{w: number; lit: number; children?: React.ReactNode; flick?: number}> = ({w, lit, children, flick = 0}) => {
  const h = w * 1.22, id = `l${Math.round(w)}`;
  return <div style={{position: 'relative', width: w, height: h, filter: `drop-shadow(0 0 ${w * .16 * lit}px rgba(255,150,50,${.75 * lit}))`}}>
    <svg width={w} height={h} viewBox="0 0 600 732" style={{position: 'absolute', inset: 0}}>
      <defs>
        <radialGradient id={`${id}a`} cx="50%" cy="92%" r="95%">
          <stop offset="0%" stopColor="#FFF8DF"/><stop offset="30%" stopColor="#FFD27C"/><stop offset="68%" stopColor="#F99A3C"/><stop offset="100%" stopColor="#CC5A1C"/>
        </radialGradient>
        <linearGradient id={`${id}b`} x1="0" x2="1"><stop offset="0" stopColor="#000" stopOpacity=".34"/><stop offset=".2" stopColor="#000" stopOpacity="0"/><stop offset=".8" stopColor="#000" stopOpacity="0"/><stop offset="1" stopColor="#000" stopOpacity=".34"/></linearGradient>
      </defs>
      <path d="M44 120 C44 30 150 8 300 8 C450 8 556 30 556 120 L520 640 C516 676 420 694 300 694 C180 694 84 676 80 640Z" fill="#8E7C6C"/>
      <path d="M44 120 C44 30 150 8 300 8 C450 8 556 30 556 120 L520 640 C516 676 420 694 300 694 C180 694 84 676 80 640Z" fill={`url(#${id}a)`} opacity={lit}/>
      <path d="M44 120 C44 30 150 8 300 8 C450 8 556 30 556 120 L520 640 C516 676 420 694 300 694 C180 694 84 676 80 640Z" fill={`url(#${id}b)`}/>
      <path d="M170 14 L196 690 M430 14 L404 690" stroke="#7A3A10" strokeOpacity=".16" strokeWidth="3"/>
      <ellipse cx="300" cy="650" rx="212" ry="34" fill="#4A2008" opacity=".5"/>
      <g opacity={lit} transform={`translate(300 660) scale(${1 + flick * .06} ${1 + flick * .14}) translate(-300 -660)`}>
        <path d="M300 588 C330 624 340 642 326 664 C316 680 284 680 274 664 C260 642 272 624 300 588Z" fill="#FFF6D0"/>
      </g>
    </svg>
    <div style={{position: 'absolute', left: w * .09, right: w * .09, top: h * .2, height: h * .58, display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center'}}>{children}</div>
  </div>;
};

const GOLD = 'linear-gradient(177deg,#FFE9B0 0%,#FFD97E 32%,#F0A72B 54%,#FFD97E 64%,#FFF2CE 100%)';
const Gold: React.FC<{text: string; size: number}> = ({text, size}) => {
  const c: React.CSSProperties = {position: 'absolute', left: 0, top: 0, width: '100%', textAlign: 'center', fontFamily: ZH_T, fontWeight: 900, fontSize: size, lineHeight: 1.24, letterSpacing: 2, whiteSpace: 'nowrap'};
  return <div style={{position: 'relative', width: '100%', height: size * 1.24}}>
    <div style={{...c, color: '#FF9A3C', filter: 'blur(30px)', opacity: .7}}>{text}</div>
    <div style={{...c, color: '#5A2410', WebkitTextStroke: `${Math.round(size * .07)}px #5A2410`}}>{text}</div>
    <div style={{...c, backgroundImage: GOLD, WebkitBackgroundClip: 'text', backgroundClip: 'text', color: 'transparent', filter: 'drop-shadow(0 6px 14px rgba(60,20,6,.7))'}}>{text}</div>
  </div>;
};

const Song: React.FC<{block: Block; lines: Line[]}> = ({block, lines}) => {
  const f = useCurrentFrame(), {fps} = useVideoConfig();
  const replay = block.kind === 'song_replay', abs = block.songStart! + f / fps;
  const line = lines[Math.max(0, lines.reduce((a, l, k) => abs >= l.at - .2 ? k : a, 0))];
  const ci = line.chunks.reduce((a, c, k) => abs >= c.at ? k : a, -1);
  // 封面即第一帧：起手就是成品，1.3 秒后淡出交回满屏画面
  const cover = replay ? 0 : interpolate(f, [0, 34, 52], [1, 1, 0], CL);
  const fade = interpolate(f, [block.frames - 10, block.frames], [1, 0], CL);
  return <AbsoluteFill>
    <Film src={block.video}/>
    <AbsoluteFill style={{opacity: 1 - cover, background: 'linear-gradient(180deg, rgba(7,11,31,.62) 0%, rgba(7,11,31,.08) 22%, rgba(7,11,31,0) 42%, rgba(7,11,31,.60) 55%, rgba(7,11,31,.62) 72%, rgba(7,11,31,.10) 84%, rgba(7,11,31,0) 100%)'}}/>
    <div style={{opacity: 1 - cover}}>
      <Brand label={replay ? '跟着天灯唱' : '先听原唱'}/>
      <div style={{position: 'absolute', left: 56, right: 56, top: 1000}}>
        <div style={{display: 'flex', flexWrap: 'wrap', justifyContent: 'center', columnGap: 20, rowGap: 8}}>
          {line.chunks.map((c, k) => <div key={k} style={{display: 'flex', flexDirection: 'column', alignItems: 'center'}}>
            <span style={{fontFamily: TH, fontWeight: 700, fontSize: 66, lineHeight: 1.45, textShadow: k === ci ? `0 0 26px ${EMBER}, ${SH}` : SH, color: k === ci ? FLAME : k < ci ? CREAM : 'rgba(255,246,230,.62)'}}>{c.text}</span>
            <span style={{fontFamily: ZH, fontWeight: 700, fontSize: 33, letterSpacing: 2, marginTop: -6, textShadow: SH, color: k === ci ? FLAME : 'rgba(255,240,210,.72)'}}>{c.xie}</span>
          </div>)}
        </div>
        <div style={{textAlign: 'center', fontFamily: ZH, fontWeight: 800, fontSize: 48, lineHeight: 1.4, color: CREAM, marginTop: 26, textShadow: SH}}>{line.zh}</div>
      </div>
    </div>
    <Audio src={staticFile('audio/original.mp3')} trimBefore={Math.round(block.songStart! * fps)} trimAfter={Math.round(block.songEnd! * fps)} volume={.62 * fade}/>
    {cover > 0 && <AbsoluteFill style={{opacity: cover}}>
      <Img src={staticFile('images/cover.jpg')} style={{width: '100%', height: '100%', objectFit: 'cover'}}/>
      <AbsoluteFill style={{background: 'radial-gradient(ellipse 88% 24% at 50% 50%, rgba(7,11,31,.66), rgba(7,11,31,0) 100%)'}}/>
      <div style={{position: 'absolute', top: 296, left: 0, right: 0, textAlign: 'center', fontFamily: ZH, fontSize: 34, fontWeight: 800, letterSpacing: 4, color: FLAME, textShadow: SH}}>泰语千词 · 泰语神曲</div>
      <div style={{position: 'absolute', left: 40, right: 40, top: 758}}><Gold text="泰国万人天灯" size={152}/><div style={{height: 16}}/><Gold text="听懂这首歌" size={152}/></div>
    </AbsoluteFill>}
  </AbsoluteFill>;
};

const Intro: React.FC<{block: Block}> = ({block}) => {
  const f = useCurrentFrame();
  const r = (a: number) => interpolate(f, [a, a + 16], [0, 1], CL);
  return <AbsoluteFill>
    <Film src={block.video} dim={.34}/>
    <Brand label="这首歌讲什么"/>
    <div style={{position: 'absolute', left: 64, right: 64, top: 680, textAlign: 'center', textShadow: SH}}>
      <div style={{fontFamily: TH, fontWeight: 700, fontSize: 108, lineHeight: 1.4, color: FLAME, opacity: r(2)}}>ยี่เป็ง</div>
      <div style={{fontFamily: ZH, fontWeight: 800, fontSize: 48, color: CREAM, opacity: r(8), letterSpacing: 4}}>清迈天灯节</div>
      <div style={{fontFamily: ZH_T, fontWeight: 900, fontSize: 88, lineHeight: 1.35, color: PAPER, marginTop: 56, opacity: r(70)}}>不敢说的喜欢<br/><span style={{color: FLAME}}>交给天灯</span></div>
      <div style={{fontFamily: ZH, fontWeight: 600, fontSize: 36, color: CREAM, marginTop: 44, opacity: r(20)}}>《天灯愿》 BNK48 × TSH48</div>
    </div>
    <Audio src={staticFile(`audio/${block.nar!.file}`)}/>
  </AbsoluteFill>;
};

const Word: React.FC<{block: Block; total: number}> = ({block, total}) => {
  const f = useCurrentFrame(), {fps} = useVideoConfig(), t = f / fps;
  const phase = t < block.thaiAt! ? 0 : t < block.followAt! ? 1 : t < block.zhAt! ? 2 : 3;
  const lit = interpolate(t, [0, block.thaiAt!, block.thaiAt! + .3], [.28, .42, 1], CL);
  const enter = interpolate(f, [0, 12], [60, 0], {...CL, easing: Easing.out(Easing.cubic)});
  // 松手：最后 0.5 秒灯升出画面
  const go = interpolate(f, [block.frames - 27, block.frames], [0, 1], {...CL, easing: Easing.in(Easing.cubic)});
  const sway = Math.sin(f / 17) * 7;
  return <AbsoluteFill>
    <Film src={block.video} dim={.52} blur={7}/>
    <Brand label={`${(block.index! + 1)} / ${total}`}/>
    <div style={{position: 'absolute', left: 240, top: 390, transform: `translate(${sway}px, ${enter - go * 1250}px) rotate(${Math.sin(f / 23) * 1.1}deg)`}}>
      <Lantern w={600} lit={lit} flick={Math.sin(f / 3.1)}>
        <div style={{fontFamily: TH, fontWeight: 700, fontSize: fit(block.th!, 440, 126), lineHeight: 1.45, color: lit > .7 ? INK : CREAM, whiteSpace: 'nowrap', textShadow: lit > .7 ? 'none' : SH}}>{block.th}</div>
        <div style={{fontFamily: ZH, fontWeight: 800, fontSize: 50, letterSpacing: 6, marginTop: 14, color: lit > .7 ? '#7A2E08' : CREAM, textShadow: lit > .7 ? 'none' : SH}}>{block.xie}</div>
      </Lantern>
    </div>
    <div style={{position: 'absolute', left: 60, right: 60, top: 1160, textAlign: 'center', fontFamily: ZH, fontSize: 92, fontWeight: 850, color: FLAME, textShadow: SH, opacity: interpolate(t, [block.zhAt!, block.zhAt! + .2], [0, 1], CL)}}>{block.zh}</div>
    <div style={{position: 'absolute', left: 130, right: 130, top: 1326, display: 'flex', justifyContent: 'space-between'}}>
      {['原唱', '示范', '跟读', '意思'].map((x, i) => <div key={x} style={{display: 'flex', alignItems: 'center', gap: 12, fontFamily: ZH, fontSize: 34, fontWeight: 800, color: phase === i ? FLAME : 'rgba(255,246,230,.6)', textShadow: SH}}>
        <div style={{width: 18, height: 18, borderRadius: 9, background: phase === i ? FLAME : 'transparent', border: `2px solid ${phase === i ? FLAME : 'rgba(255,246,230,.6)'}`, boxShadow: phase === i ? `0 0 18px ${EMBER}` : 'none'}}/>{x}
      </div>)}
    </div>
    <Audio src={staticFile(`audio/${block.source!.file}`)} volume={.55}/>
    <Sequence from={Math.round(block.thaiAt! * fps)}><Audio src={staticFile(`audio/${block.id}_th.mp3`)}/></Sequence>
    <Sequence from={Math.round(block.zhAt! * fps)}><Audio src={staticFile(`audio/${block.id}_zh.mp3`)}/></Sequence>
  </AbsoluteFill>;
};

// 九盏词灯一起升空
const Bridge: React.FC<{block: Block; words: {th: string; zh: string}[]}> = ({block, words}) => {
  const f = useCurrentFrame();
  return <AbsoluteFill>
    <Film src={block.video} dim={.46} blur={4}/>
    <Brand label="九盏灯 一起放"/>
    {words.map((w, i) => {
      const col = i % 3, row = Math.floor(i / 3);
      const p = interpolate(f, [i * 2, block.frames], [0, 1], CL);
      // 错落开、快慢不一，别排成货架
      const J = [[-14, 40, 1.05], [18, -70, .92], [-6, 70, 1], [26, 10, .95], [-20, 60, 1.06], [0, -30, .9], [-10, -10, .96], [30, 80, 1.02], [-22, 20, .94]][i];
      const y = 920 + row * 318 + J[1] - p * 620 * J[2], x = 62 + col * 330 + J[0] + Math.sin(f / 19 + i * 1.7) * 12;
      return <div key={i} style={{position: 'absolute', left: x, top: y - 120, opacity: interpolate(f, [i * 2, i * 2 + 10], [0, 1], CL)}}>
        <Lantern w={Math.round(268 * J[2])} lit={1} flick={Math.sin(f / 3 + i)}>
          <div style={{fontFamily: TH, fontWeight: 700, fontSize: fit(w.th, 205, 54), lineHeight: 1.45, color: INK, whiteSpace: 'nowrap'}}>{w.th}</div>
          <div style={{fontFamily: ZH, fontWeight: 800, fontSize: 34, color: '#7A2E08'}}>{w.zh}</div>
        </Lantern>
      </div>;
    })}
    <Audio src={staticFile(`audio/${block.nar!.file}`)}/>
  </AbsoluteFill>;
};

const Outro: React.FC<{block: Block}> = ({block}) => {
  const r = interpolate(useCurrentFrame(), [0, 12], [0, 1], CL);
  return <AbsoluteFill>
    <Film src={block.video} dim={.5} blur={9}/>
    <div style={{position: 'absolute', left: 370, top: 520, width: 340, height: 340, borderRadius: 76, overflow: 'hidden', border: `3px solid ${FLAME}`, boxShadow: '0 0 90px rgba(255,140,50,.55)', opacity: r, transform: `scale(${.92 + .08 * r})`}}><Img src={staticFile('app/app_icon.png')} style={{width: '100%', height: '100%'}}/></div>
    <div style={{position: 'absolute', left: 60, right: 60, top: 920, textAlign: 'center', fontFamily: ZH, fontSize: 100, fontWeight: 850, color: CREAM, opacity: r, textShadow: SH}}>泰语千词</div>
    <div style={{position: 'absolute', left: 60, right: 60, top: 1090, textAlign: 'center', fontFamily: ZH, fontSize: 56, fontWeight: 800, color: FLAME, opacity: r, textShadow: SH}}>在泰国生活够用了</div>
    <Audio src={staticFile(`audio/${block.nar!.file}`)}/>
  </AbsoluteFill>;
};

export const SkyLanternLesson: React.FC<LessonProps> = (p) => <AbsoluteFill style={{background: INDIGO}}>
  <style>{`@font-face{font-family:Sarabun;src:url("${staticFile('fonts/Sarabun-Bold.ttf')}");font-weight:700;}`}</style>
  {p.blocks.map((b) => <Sequence key={b.id} from={b.startFrame} durationInFrames={b.frames}>
    {b.kind === 'song_open' || b.kind === 'song_replay' ? <Song block={b} lines={p.lines}/> : b.kind === 'intro' ? <Intro block={b}/>
      : b.kind === 'word' ? <Word block={b} total={p.words.length}/> : b.kind === 'bridge' ? <Bridge block={b} words={p.words}/> : <Outro block={b}/>}
  </Sequence>)}
  <Sequence from={p.bed.startFrame} durationInFrames={p.bed.frames}><Audio src={staticFile('audio/bed.mp3')} volume={(f) => p.bed.gain * interpolate(f, [0, 20, p.bed.frames - 20, p.bed.frames], [0, 1, 1, 0], CL)}/></Sequence>
</AbsoluteFill>;
