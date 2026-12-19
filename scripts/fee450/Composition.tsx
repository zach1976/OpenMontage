import React, {useEffect, useLayoutEffect, useRef, useState} from 'react';
import {
  AbsoluteFill, Audio, Img, OffthreadVideo, Sequence, cancelRender, continueRender,
  delayRender, interpolate, staticFile, useCurrentFrame,
} from 'remotion';

type Phrase = {th: string; zh: string};
type Word = Phrase & {xie: string};
type Caption = Phrase & {from: number; until: number; kw: string[]};
type Popover = {from: number; until: number; words: Word[]};
type AudioClip = {file: string; at: number; seconds: number};
type Block = {id: string; startFrame: number; frames: number; audio: AudioClip[]} & (
  | {kind: 'intro' | 'transition' | 'outro'}
  | {kind: 'speech'; captions: Caption[]; popovers: Popover[]}
  | {kind: 'drill'; word: Word; quote: Phrase; follow: number; meaning: number; number: number; count: number}
);
type Poster = {t1: string; t2: string; sub: string; foot: string};
export type LessonProps = {
  fps: number;
  totalFrames: number;
  draft: boolean;
  overlayOnly?: boolean;
  hook: {poster: Poster};
  blocks: Block[];
  brand: {name: string; line: string};
  series: string;
};

const navy = '#0b1730';
const blue = '#122951';
const red = '#bb2847';
const white = '#f8faff';
const gold = '#f5ca6d';
const thai = 'LessonThai, sans-serif';
const chinese = 'PingFang SC, Microsoft YaHei, LessonChinese, sans-serif';
const face = `
  @font-face {font-family: LessonThai; src: url("${staticFile('fonts/Sarabun-Bold.ttf')}"); font-weight: 700;}
  @font-face {font-family: LessonChinese; src: url("${staticFile('fonts/NotoSerifSC-Bold.otf')}"); font-weight: 700;}
`;

const Flag: React.FC<{width?: number; height?: number}> = ({width = 68, height = 32}) => (
  <div style={{
    width, height, flexShrink: 0,
    background: 'linear-gradient(#bd2342 16.67%, #f5f5f5 16.67% 33.33%, #2a3268 33.33% 66.67%, #f5f5f5 66.67% 83.33%, #bd2342 83.33%)',
  }}/>
);

const Masthead: React.FC<{brand: string; label: string}> = ({brand, label}) => (
  <div style={{position: 'absolute', left: 64, right: 64, top: 252, height: 80, display: 'flex',
    alignItems: 'center', padding: '0 26px', gap: 20, borderLeft: `8px solid ${red}`,
    background: navy, borderBottom: '2px solid #516a93', color: white}}>
    <Flag/>
    <span style={{fontSize: 35}}>{brand}</span>
    <span style={{marginLeft: 'auto', color: '#d0dcf0', fontSize: 29}}>{label}</span>
  </div>
);

// Thai has combining marks and contextual shaping. Fit the rendered line, preserving every character.
const Line: React.FC<{
  children: React.ReactNode; width: number; size: number; language?: 'th' | 'zh'; color?: string;
}> = ({children, width, size, language = 'zh', color = white}) => {
  const ref = useRef<HTMLSpanElement>(null);
  const [scale, setScale] = useState(1);
  useLayoutEffect(() => {
    const textWidth = ref.current?.offsetWidth || 1;
    setScale(Math.min(1, width / textWidth));
  }, [children, width, size]);
  return (
    <div lang={language} style={{width, textAlign: 'center', whiteSpace: 'pre',
      fontFamily: language === 'th' ? thai : chinese, fontSize: size, lineHeight: language === 'th' ? 1.4 : 1.25,
      color, display: 'flex', justifyContent: 'center'}}>
      <span ref={ref} style={{display: 'block', flexShrink: 0,
        transform: `scale(${scale}, ${Math.sqrt(scale)})`}}>{children}</span>
    </div>
  );
};

function highlighted(text: string, keywords: string[]) {
  const pieces: React.ReactNode[] = [];
  let cursor = 0;
  while (cursor < text.length) {
    const hit = keywords.map((word) => ({word, at: text.indexOf(word, cursor)}))
      .filter(({at}) => at >= 0).sort((a, b) => a.at - b.at || b.word.length - a.word.length)[0];
    if (!hit) {
      pieces.push(text.slice(cursor));
      break;
    }
    pieces.push(text.slice(cursor, hit.at), <span key={hit.at} style={{color: gold}}>{hit.word}</span>);
    cursor = hit.at + hit.word.length;
  }
  return pieces;
}

const Cover: React.FC<{poster: Poster; overlayOnly: boolean}> = ({poster, overlayOnly}) => (
  <>
    {!overlayOnly && <Img src={staticFile('video/cover-plate.jpg')} style={{width: '100%', height: '100%'}}/>}
    <div style={{position: 'absolute', left: 64, right: 64, top: 879,
      background: 'linear-gradient(112deg, #0b1730 24%, #1a3156)', borderTop: '4px solid #f1f5fb',
      borderLeft: `12px solid ${red}`, padding: '10px 24px 14px'}}>
      <Line size={94} width={888}>{poster.t1}</Line>
      <Line size={94} width={888}>{poster.t2}</Line>
      <div style={{marginTop: 10, display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 18}}>
        <Flag width={52} height={24}/>
        <span style={{fontSize: 40, color: '#f6f8ff'}}>{poster.sub}</span>
      </div>
    </div>
    <div style={{position: 'absolute', left: 64, right: 64, top: 1212, textAlign: 'center',
      padding: '6px 4px', color: '#d9e5f9', background: navy, fontSize: 32}}>
      {poster.foot}
    </div>
  </>
);

const Speech: React.FC<{captions: Caption[]; popovers: Popover[]; overlayOnly: boolean}> = ({
  captions, popovers, overlayOnly,
}) => {
  const frame = useCurrentFrame();
  const caption = captions.find(({from, until}) => frame >= from && frame < until);
  const popover = popovers.find(({from, until}) => frame >= from && frame < until);
  const slide = popover ? interpolate(frame - popover.from, [0, 6], [10, 0],
    {extrapolateRight: 'clamp'}) : 0;
  return (
    <>
      {!overlayOnly && <OffthreadVideo muted src={staticFile('video/speech.mp4')}
        style={{width: '100%', height: '100%'}}/>}
      {popover && <div style={{position: 'absolute', bottom: 714, left: 64, right: 64,
        display: 'flex', gap: 12, transform: `translateY(${slide}px)`}}>
        {popover.words.map((word) => {
          const span = (952 - (popover.words.length - 1) * 12) / popover.words.length;
          return <div key={word.th} style={{width: span, padding: '5px 8px 11px', boxSizing: 'border-box',
            borderTop: `6px solid ${red}`, borderBottom: '2px solid #6884b3', background: blue}}>
            <Line width={span - 16} size={popover.words.length > 1 ? 52 : 66} language="th">{word.th}</Line>
            <Line width={span - 16} size={32} color="#c5d5ee">{word.xie}</Line>
            <Line width={span - 16} size={38}>{word.zh}</Line>
          </div>;
        })}
      </div>}
      {caption && <div style={{position: 'absolute', top: 1218, left: 64, right: 64, padding: '5px 20px 10px',
        background: navy, borderTop: '2px solid #637da7'}}>
        <Line width={912} size={60} language="th">{highlighted(caption.th, caption.kw)}</Line>
        <Line width={912} size={52} color="#e0e8f5">{caption.zh}</Line>
      </div>}
    </>
  );
};

const Drill: React.FC<{block: Extract<Block, {kind: 'drill'}>}> = ({block}) => {
  const frame = useCurrentFrame();
  const stage = frame < block.follow ? 0 : frame < block.meaning ? 1 : 2;
  return (
    <>
      <div style={{position: 'absolute', left: 64, right: 64, top: 452, background: blue,
        borderTop: `9px solid ${red}`, borderBottom: '2px solid #7a93b7', padding: '28px 36px 44px'}}>
        <div style={{display: 'flex', justifyContent: 'space-between', color: '#d2e0f7', fontSize: 31}}>
          <span>{['听示范', '跟读', '中文义'][stage]}</span>
          <span>{block.number} / {block.count}</span>
        </div>
        <div style={{display: 'flex', gap: 8, margin: '20px 0 56px'}}>
          {[0, 1, 2].map((part) => <div key={part} style={{
            flex: 1, height: 6, background: part === stage ? '#ef526d' : '#587199',
          }}/>)}
        </div>
        <Line width={880} size={108} language="th">{block.word.th}</Line>
        <Line width={880} size={50} color="#c5d5ee">{block.word.xie}</Line>
        <div style={{marginTop: 23}}><Line width={880} size={72}>{block.word.zh}</Line></div>
      </div>
      <div style={{position: 'absolute', left: 64, right: 64, top: 1090, background: '#101f3b',
        borderLeft: '6px solid #7996c3', padding: '16px 29px 25px'}}>
        <div style={{fontSize: 29, color: '#c5d5ee'}}>原话</div>
        <Line width={888} size={38} language="th">{highlighted(block.quote.th, [block.word.th])}</Line>
        <Line width={888} size={34} color="#dee8f9">{block.quote.zh}</Line>
      </div>
    </>
  );
};

const Outro: React.FC<{brand: LessonProps['brand']}> = ({brand}) => (
  <div style={{position: 'absolute', top: 638, left: 64, right: 64, display: 'flex', alignItems: 'center',
    flexDirection: 'column', color: white}}>
    <Img src={staticFile('app/app_icon.png')} style={{
      width: 226, height: 226, borderRadius: 52, border: `3px solid ${gold}`, marginBottom: 48,
    }}/>
    <Line width={952} size={104}>{brand.name}</Line>
    <Line width={952} size={54} color="#d9e6f8">{brand.line}</Line>
  </div>
);

export const Lesson: React.FC<LessonProps> = ({blocks, hook, brand, series, overlayOnly = false}) => {
  const frame = useCurrentFrame();
  const current = blocks.find((block) => frame >= block.startFrame && frame < block.startFrame + block.frames);
  const transparent = overlayOnly && (current?.kind === 'intro' || current?.kind === 'speech');
  const [ready, setReady] = useState(false);
  const [handle] = useState(() => delayRender('加载本地字体'));
  useEffect(() => {
    Promise.all([document.fonts.load('700 60px LessonThai'), document.fonts.load('700 52px LessonChinese')])
      .then(() => setReady(true), (error: Error) => cancelRender(error));
  }, []);
  useLayoutEffect(() => {
    if (ready) continueRender(handle);
  }, [ready, handle]);
  return (
    <AbsoluteFill style={{background: transparent ? 'transparent' : navy, fontFamily: chinese, fontWeight: 700}}>
      <style>{face}</style>
      {ready && blocks.map((block) => (
        <Sequence key={block.id} from={block.startFrame} durationInFrames={block.frames}>
          {block.kind === 'intro' && <Cover poster={hook.poster} overlayOnly={overlayOnly}/>}
          {block.kind === 'speech' && <Speech captions={block.captions} popovers={block.popovers}
            overlayOnly={overlayOnly}/>}
          {block.kind === 'transition' && <div style={{position: 'absolute', left: 64, top: 800,
            width: 952, padding: '36px 0', borderLeft: `10px solid ${red}`, background: blue}}>
            <Line width={932} size={100}>关键词复习</Line>
          </div>}
          {block.kind === 'drill' && <Drill block={block}/>}
          {block.kind === 'outro' && <Outro brand={brand}/>}
          {block.kind !== 'outro' && <Masthead brand={brand.name} label={block.kind === 'speech'
            ? '泰国政府发布会' : series}/>}
          {!overlayOnly && block.audio.map(({file, at}) => (
            <Sequence key={file} from={at} layout="none">
              <Audio src={staticFile(`audio/${file}`)}/>
            </Sequence>
          ))}
        </Sequence>
      ))}
    </AbsoluteFill>
  );
};
