import React from 'react';
import {
  AbsoluteFill, Audio, Img, OffthreadVideo, Sequence, continueRender, delayRender,
  staticFile, useCurrentFrame,
} from 'remotion';

type AudioClip = {file: string; at: number; seconds: number};
type Caption = {from: number; until: number; th: string[]; zh: string[]};
type BlockBase = {id: string; startFrame: number; frames: number; audio: AudioClip[]};
type WordBlock = BlockBase & {
  kind: 'word'; video: string; tokens: string[]; xie: string[]; zh: string; followFrame: number;
};
type DrillTerm = {from: number; until: number; th: string; xie: string; zh: string} & (
  {repeat: true} | {repeat: false; follow: number; meaning: number}
);
type DrillBlock = BlockBase & {kind: 'drill'; video: string; terms: DrillTerm[]; rowEnds: number[]};
type Block = WordBlock
  | DrillBlock
  | (BlockBase & {kind: 'intro'; video: string})
  | (BlockBase & {kind: 'speech'; video: string; captions?: Caption[]; label?: string})
  | (BlockBase & {kind: 'summary'; rows: {zh: string; th: string}[]})
  | (BlockBase & {kind: 'outro'});
type Poster = {t1: string; t2: string};
type Brand = {name: string; line: string};
export type LessonProps = {
  fps: number; totalFrames: number; hook: {poster: Poster; sub?: string};
  captions: Caption[]; blocks: Block[]; brand: Brand; overlayOnly?: boolean; closeup?: boolean;
  phraseLesson?: boolean;
};

const navy = '#09172d';
const gold = '#f4ca79';
const pearl = '#fff7e8';
const sans = 'PingFang SC, sans-serif';
const serif = 'LessonSerif, Songti SC, serif';
const thai = 'LessonThai, Thonburi, sans-serif';

const typography = `
  @font-face {font-family: LessonThai; src: url("${staticFile('fonts/Sarabun-Bold.ttf')}"); font-weight: 700;}
  @font-face {font-family: LessonSerif; src: url("${staticFile('fonts/NotoSerifSC-Bold.otf')}"); font-weight: 700;}
`;
const FontSetup: React.FC<{poster: Poster}> = ({poster}) => {
  const [handle] = React.useState(() => delayRender('Thai and Chinese lesson fonts'));
  React.useEffect(() => {
    Promise.all([
      document.fonts.load('700 56px LessonThai', 'อย่ามอง'),
      document.fonts.load('700 104px LessonSerif', poster.t1 + poster.t2),
    ]).then(() => continueRender(handle));
  }, [handle, poster]);
  return <style>{typography}</style>;
};

const Plate: React.FC<{video: string; teaching?: boolean; overlayOnly: boolean}> = ({video, teaching = false, overlayOnly}) => (
  <AbsoluteFill>
    {!overlayOnly && <OffthreadVideo src={staticFile(`video/${video}`)} muted style={{width: '100%', height: '100%'}}/>}
    <AbsoluteFill style={{
      background: teaching
        ? 'linear-gradient(180deg, #09172da8 0%, #09172d25 39%, #09172d16 55%, #09172dec 83%, #09172d 100%)'
        : 'linear-gradient(180deg, #09172d99 0%, #09172d12 30%, transparent 48%, #09172d30 62%, #09172deb 82%, #09172d 100%)',
    }}/>
  </AbsoluteFill>
);

const Masthead: React.FC<{name: string; label: string; top?: number}> = ({name, label, top = 284}) => (
  <div style={{
    position: 'absolute', top, left: 82, right: 82, display: 'flex',
    alignItems: 'center', gap: 24, color: pearl, textShadow: '0 3px 14px #09172d',
    fontFamily: sans, fontSize: 31, fontWeight: 600, letterSpacing: 3,
  }}>
    <span>{name}</span>
    <span style={{height: 1, backgroundColor: '#f4ca7999', flex: 1}}/>
    <span style={{color: gold}}>{label}</span>
  </div>
);

const CoverTitle: React.FC<{poster: Poster; sub?: string; closeup?: boolean}> = ({poster, sub, closeup}) => (
  <>
  {closeup && <AbsoluteFill style={{
    background: 'linear-gradient(180deg, transparent 46%, #09172db8 51%, #09172de8 62%, #09172d66 69%, transparent 78%)',
  }}/>}
  <div style={{
    position: 'absolute', top: closeup ? 924 : sub ? 857 : 912, left: 67, right: 67, textAlign: 'center',
    fontFamily: serif, fontSize: closeup
      ? Math.min(112, Math.floor(946 / Math.max(...[poster.t1, poster.t2].map((line) => Array.from(line).length))) - 3)
      : sub ? 115 : 104,
    fontWeight: 700, lineHeight: closeup ? 1.10 : 1.15, whiteSpace: 'nowrap',
    letterSpacing: 3, textShadow: '0 4px 3px #302014, 0 6px 30px #09172d, 0 0 12px #09172d',
  }}>
    <div style={{color: pearl}}>{poster.t1}</div>
    <div style={{color: gold}}>{poster.t2}</div>
    {sub && <div style={{
      color: pearl, marginTop: closeup ? 13 : 23, fontSize: 37, lineHeight: 1.2, letterSpacing: 4,
      fontFamily: sans, fontWeight: 600,
    }}>{sub}</div>}
  </div>
  </>
);

const Captions: React.FC<{caption: Caption; withTitle: boolean; closeup?: boolean; phraseLesson?: boolean}> =
({caption, withTitle, closeup, phraseLesson}) => (
  <div style={{
    position: 'absolute', top: closeup ? 1252 : withTitle ? 1172 : 1193, left: 76, right: 76,
    padding: '11px 24px 13px', borderTop: '2px solid #f4ca79b3',
    background: 'linear-gradient(180deg, #09172deb, #09172dbd)',
    textAlign: 'center', borderRadius: '0 0 14px 14px', color: pearl,
  }}>
    <div lang="th" style={{
      fontFamily: thai, fontSize: phraseLesson ? 60 : 42, fontWeight: 700,
      lineHeight: phraseLesson ? 1.40 : 1.30, whiteSpace: 'nowrap',
    }}>
      {caption.th.map((part) => <div key={part}>{part}</div>)}
    </div>
    <div style={{
      marginTop: 6, color: gold, fontFamily: sans, fontSize: phraseLesson ? 52 : 32, lineHeight: 1.16, fontWeight: 600,
    }}>
      {caption.zh.map((part) => <div key={part}>{part}</div>)}
    </div>
  </div>
);

const Speech: React.FC<{
  block: Extract<Block, {kind: 'speech'}>; captions: Caption[]; poster: Poster; name: string; fps: number;
  overlayOnly: boolean; closeup?: boolean; phraseLesson?: boolean;
}> = ({block, captions, poster, name, fps, overlayOnly, closeup, phraseLesson}) => {
  const local = useCurrentFrame();
  const titled = block.id === 'open' && local < Math.round(2.6 * fps);
  const caption = (block.captions ?? captions).find(({from, until}) => local >= from && local < until);
  return (
    <AbsoluteFill>
      <Plate video={block.video} overlayOnly={overlayOnly}/>
      <Masthead name={name} top={closeup ? 167 : undefined}
        label={block.label ?? (block.id === 'open' ? '校长致辞' : '再听两句')}/>
      {titled && <CoverTitle poster={poster}/>}
      {caption && <Captions caption={caption} withTitle={titled} closeup={closeup} phraseLesson={phraseLesson}/>}
    </AbsoluteFill>
  );
};

const Word: React.FC<{block: WordBlock; name: string; overlayOnly: boolean}> = ({block, name, overlayOnly}) => {
  const local = useCurrentFrame();
  const [, demo, meaning] = block.audio;
  const follow = local >= block.followFrame && local < meaning.at;
  const stage = local < demo.at ? 0 : local < block.followFrame ? 1 : follow ? 2 : 3;
  const progress = follow ? (local - block.followFrame + 1) / (meaning.at - block.followFrame) : 0;
  const key = ['听原句', '听示范', '跟读', '看词义'];
  const long = block.tokens.join('').length > 13;
  return (
    <AbsoluteFill>
      <Plate video={block.video} teaching overlayOnly={overlayOnly}/>
      <Masthead name={name} label="逐词跟读"/>
      <div style={{
        position: 'absolute', left: 78, right: 78, top: 966,
        borderTop: `2px solid ${gold}`, borderBottom: '1px solid #f4ca7977',
        background: 'linear-gradient(170deg, #101e35f5, #09172def)',
        borderRadius: '0 0 18px 18px', padding: '28px 25px 26px',
      }}>
        <div style={{display: 'flex', justifyContent: 'center', gap: long ? 36 : 51}}>
          {block.tokens.map((token, index) => (
            <div key={index} style={{textAlign: 'center'}}>
              <div lang="th" style={{
                fontFamily: thai, fontWeight: 700, fontSize: long ? 77 : 90, lineHeight: 1.32,
                color: pearl,
              }}>{token}</div>
              <div style={{fontFamily: sans, fontSize: 35, letterSpacing: 4, color: gold}}>
                {block.xie[index]}
              </div>
            </div>
          ))}
        </div>
        <div style={{
          textAlign: 'center', height: 77, paddingTop: 14, color: gold, fontFamily: sans,
          fontSize: 54, fontWeight: 700, opacity: stage === 3 ? 1 : 0,
        }}>{block.zh}</div>
        <div style={{
          display: 'flex', alignItems: 'center', justifyContent: 'center',
          fontFamily: sans, fontSize: 25, letterSpacing: 2, gap: 34,
        }}>
          {key.map((label, index) => (
            <span key={label} style={{color: index === stage ? gold : '#b1bdcb',
              fontWeight: index === stage ? 700 : 400}}>{label}</span>
          ))}
        </div>
        <div style={{height: 3, background: '#f4ca7930', margin: '21px 38px 0'}}>
          <div style={{height: '100%', width: `${progress * 100}%`, background: gold}}/>
        </div>
      </div>
    </AbsoluteFill>
  );
};

const Summary: React.FC<{rows: {zh: string; th: string}[]; name: string}> = ({rows, name}) => (
  <AbsoluteFill style={{
    background: 'radial-gradient(ellipse at 50% 50%, #26334e 0%, #101d34 49%, #09172d 78%)',
    alignItems: 'center', justifyContent: 'center',
  }}>
    <Masthead name={name} label="两句回顾" top={167}/>
    <div style={{width: 916, textAlign: 'center', borderTop: '2px solid #f4ca79b3'}}>
      {rows.map(({zh, th}) => (
        <div key={zh} style={{padding: '37px 24px', borderBottom: '1px solid #f4ca7970'}}>
          <div style={{fontFamily: serif, color: gold, fontSize: 75, lineHeight: 1.24,
            fontWeight: 700, whiteSpace: 'nowrap'}}>{zh}</div>
          <div lang="th" style={{marginTop: 18, fontFamily: thai, color: pearl, fontSize: 38,
            fontWeight: 700, lineHeight: 1.4}}>{th}</div>
        </div>
      ))}
    </div>
  </AbsoluteFill>
);

const Outro: React.FC<{brand: Brand}> = ({brand}) => (
  <AbsoluteFill style={{
    background: 'radial-gradient(ellipse at 50% 52%, #26334e 0%, #101d34 49%, #09172d 78%)',
    display: 'flex', flexDirection: 'column', alignItems: 'center', paddingTop: 666,
  }}>
    <Img src={staticFile('app/app_icon.png')} style={{
      width: 242, height: 242, borderRadius: 54, border: `2px solid ${gold}`,
      boxShadow: '0 10px 38px #050e1d8c',
    }}/>
    <div style={{fontFamily: serif, fontSize: 91, fontWeight: 700, color: gold, marginTop: 36}}>
      {brand.name}
    </div>
    <div style={{fontFamily: sans, fontSize: 45, fontWeight: 500, color: pearl, marginTop: 10}}>
      {brand.line}
    </div>
  </AbsoluteFill>
);

const Drill: React.FC<{
  block: DrillBlock; name: string; overlayOnly: boolean; closeup?: boolean; phraseLesson?: boolean;
}> = ({block, name, overlayOnly, closeup, phraseLesson}) => {
  const local = useCurrentFrame();
  const current = block.terms.findIndex(({from, until}) => local >= from && local < until);
  const term = block.terms[current];
  const following = term && !term.repeat && local >= term.follow && local < term.meaning;
  const progress = following
    ? Math.floor((local - term.follow) / 4) * 4 / (term.meaning - term.follow)
    : 0;
  return (
    <AbsoluteFill>
      <Plate video={block.video} teaching overlayOnly={overlayOnly}/>
      <Masthead name={name} label="逐词跟读" top={closeup ? 167 : undefined}/>
      {term && !term.repeat && <div style={{
        position: 'absolute', top: closeup ? 1246 : 935, left: 78, right: 78,
        padding: closeup ? '5px 36px 13px' : '10px 36px 19px',
        textAlign: 'center', borderTop: `2px solid ${gold}`,
        background: 'linear-gradient(170deg, #101e35f5, #09172def)', borderRadius: '0 0 20px 20px',
      }}>
        <div lang="th" style={{
          fontFamily: thai, fontWeight: 700, fontSize: phraseLesson ? 112 : closeup ? 86 : 105,
          lineHeight: phraseLesson ? 1.35 : closeup ? 1.16 : 1.24, color: pearl,
        }}>
          {term.th}
        </div>
        <div style={phraseLesson ? {display: 'flex', alignItems: 'baseline', justifyContent: 'center', gap: 32} : {}}>
          <div style={{
            fontFamily: sans, fontSize: phraseLesson ? 43 : closeup ? 33 : 38,
            color: gold, letterSpacing: 4, lineHeight: 1.25,
          }}>{term.xie}</div>
          <div style={{
            fontFamily: sans, fontSize: phraseLesson ? 55 : closeup ? 42 : 49, fontWeight: 700,
            color: pearl, lineHeight: closeup ? 1.18 : 1.28,
          }}>{term.zh}</div>
        </div>
        <div style={{
          marginTop: closeup ? 6 : 12, fontFamily: sans, fontSize: closeup ? 25 : 27, color: gold, letterSpacing: 3,
        }}>
          {local < term.follow ? '听示范' : following ? '跟读' : '听词义'}
        </div>
        <div style={{height: 3, background: '#f4ca7930', margin: closeup ? '7px 38px 0' : '11px 38px 0'}}>
          <div style={{height: '100%', width: `${progress * 100}%`, background: gold}}/>
        </div>
      </div>}
      <div lang="th" style={{
        position: 'absolute', top: phraseLesson ? 1552 : closeup ? 1518 : 1320, left: 64, right: 64,
        padding: closeup ? '10px 15px' : '18px 15px',
        display: 'flex', flexDirection: 'column', gap: closeup ? 7 : 12, borderTop: '1px solid #f4ca7977',
        background: 'linear-gradient(180deg, #09172def, #09172d96)', borderRadius: '0 0 20px 20px',
        fontFamily: thai, fontSize: phraseLesson ? 60 : closeup ? 46 : 49,
        fontWeight: 700, lineHeight: phraseLesson ? 1.40 : 1.29,
      }}>
        {block.rowEnds.map((end, row) => {
          const start = block.rowEnds[row - 1] ?? 0;
          return <div key={start} style={{display: 'flex', justifyContent: 'center', gap: 12}}>
            {block.terms.slice(start, end).map(({th}, position) => {
              const index = start + position;
              const active = index === current;
              return <span key={index} style={{
                padding: '6px 13px', whiteSpace: 'nowrap', borderRadius: 12,
                background: active ? gold : '#20304a',
                color: active ? navy : index < current ? '#8a9aaf' : pearl,
              }}>{th}</span>;
            })}
          </div>;
        })}
      </div>
    </AbsoluteFill>
  );
};

export const Lesson: React.FC<LessonProps> = ({
  fps, blocks, captions, brand, hook, overlayOnly = false, closeup, phraseLesson,
}) => (
  <AbsoluteFill style={{background: overlayOnly ? 'transparent' : navy}}>
    <FontSetup poster={hook.poster}/>
    {blocks.map((block) => (
      <Sequence key={block.id} from={block.startFrame} durationInFrames={block.frames}>
        {block.kind === 'intro' && <>
          <Plate video={block.video} overlayOnly={overlayOnly}/>
          <Masthead name={brand.name} label="校长致辞"/>
          <CoverTitle poster={hook.poster} sub={hook.sub} closeup={closeup}/>
        </>}
        {block.kind === 'speech' && <Speech block={block} captions={captions} poster={hook.poster}
          name={brand.name} fps={fps} overlayOnly={overlayOnly} closeup={closeup} phraseLesson={phraseLesson}/>}
        {block.kind === 'word' && <Word block={block} name={brand.name} overlayOnly={overlayOnly}/>}
        {block.kind === 'drill' && <Drill block={block} name={brand.name} overlayOnly={overlayOnly}
          closeup={closeup} phraseLesson={phraseLesson}/>}
        {block.kind === 'summary' && <Summary rows={block.rows} name={brand.name}/>}
        {block.kind === 'outro' && <Outro brand={brand}/>}
        {!overlayOnly && block.audio.map(({file, at}) => (
          <Sequence key={file} from={at} layout="none">
            <Audio src={staticFile(`audio/${file}`)}/>
          </Sequence>
        ))}
      </Sequence>
    ))}
  </AbsoluteFill>
);
