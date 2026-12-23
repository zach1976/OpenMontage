import React from 'react';
import {
  AbsoluteFill,
  Audio,
  Img,
  Sequence,
  interpolate,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from 'remotion';

const FONT_STACK = '"PingFang SC", "Hiragino Sans GB", "Noto Sans SC", "Thonburi", "Noto Sans Thai", system-ui, sans-serif';

const SCENES = [
  { id: 's1', from: 0, dur: 176, text: '去泰国住酒店，不管多贵，一定要带这个比手机还小的过滤花洒！' },
  { id: 's2', from: 176, dur: 188, text: '泰国不少老酒店水管老化、水质偏硬，洗完澡身上又干又痒。' },
  { id: 's3', from: 364, dur: 190, text: '它自带过滤芯，能滤掉泥沙铁锈和余氯，洗出来的水清澈又放心。' },
  { id: 's4', from: 554, dur: 205, text: '别看它小，还带增压三档可调，通用接口拧上就用，还送一个防水收纳包！' },
  { id: 's5', from: 759, dur: 232, text: '顺手教一句去泰国酒店能救命的泰语：水太小了，叫 น้ำเบา' },
  { id: 's6', from: 991, dur: 244, text: '才 15.9，带它不是矫情，是为自己的皮肤负责。需要的点左下角小黄车！' },
];

const WaterDrops: React.FC<{ warm?: boolean }> = ({ warm = false }) => {
  const frame = useCurrentFrame();
  const drops = [
    { x: 90, size: 120, speed: 0.4, phase: 0 },
    { x: 930, size: 160, speed: 0.3, phase: 2.1 },
    { x: 240, size: 70, speed: 0.55, phase: 4.0 },
    { x: 820, size: 90, speed: 0.45, phase: 1.3 },
    { x: 520, size: 140, speed: 0.25, phase: 3.4 },
    { x: 140, size: 55, speed: 0.65, phase: 5.2 },
  ];
  return (
    <AbsoluteFill style={{ pointerEvents: 'none', overflow: 'hidden' }}>
      {drops.map((d, idx) => {
        const y = ((frame * d.speed * 1.4 + d.phase * 380) % 2100) - 180;
        const drift = Math.sin(frame / 45 + d.phase) * 18;
        return (
          <div
            key={idx}
            style={{
              position: 'absolute',
              left: d.x + drift,
              top: 1920 - y,
              width: d.size,
              height: d.size,
              borderRadius: '50%',
              background: warm
                ? 'radial-gradient(circle at 30% 30%, rgba(251,191,36,0.22), rgba(245,158,11,0.04))'
                : 'radial-gradient(circle at 30% 30%, rgba(255,255,255,0.65), rgba(14,116,144,0.08))',
              border: warm ? '1.5px solid rgba(217,119,6,0.12)' : '1.5px solid rgba(14,116,144,0.12)',
            }}
          />
        );
      })}
    </AbsoluteFill>
  );
};

const TopBrandBar: React.FC = () => (
  <div
    style={{
      position: 'absolute',
      top: 72,
      left: 56,
      right: 56,
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'space-between',
      zIndex: 20,
    }}
  >
    <div
      style={{
        display: 'flex',
        alignItems: 'center',
        gap: 12,
        background: 'rgba(255,255,255,0.88)',
        backdropFilter: 'blur(12px)',
        padding: '10px 24px',
        borderRadius: 999,
        boxShadow: '0 6px 20px rgba(14,116,144,0.12)',
        border: '1.5px solid rgba(14,116,144,0.16)',
      }}
    >
      <div
        style={{
          width: 14,
          height: 14,
          borderRadius: '50%',
          background: '#0E7490',
        }}
      />
      <span style={{ fontSize: 30, fontWeight: 700, color: '#0C4A6E', letterSpacing: 1 }}>
        泰语千词 · 泰国旅行好物
      </span>
    </div>
  </div>
);

const SubtitlePill: React.FC<{ text: string }> = ({ text }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const enter = spring({ frame, fps, config: { damping: 18, stiffness: 180 } });
  return (
    <div
      style={{
        position: 'absolute',
        bottom: 180,
        left: 54,
        right: 54,
        display: 'flex',
        justifyContent: 'center',
        zIndex: 30,
        opacity: enter,
        transform: `translateY(${interpolate(enter, [0, 1], [18, 0])}px)`,
      }}
    >
      <div
        style={{
          background: 'rgba(12, 42, 62, 0.86)',
          color: '#FFFFFF',
          fontSize: 38,
          fontWeight: 600,
          lineHeight: 1.45,
          padding: '20px 34px',
          borderRadius: 24,
          textAlign: 'center',
          maxWidth: 960,
          boxShadow: '0 10px 30px rgba(0,0,0,0.22)',
        }}
      >
        {text}
      </div>
    </div>
  );
};

const SceneHook: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  // Frame 0 must be crisp & cover-ready (no fade-in blank frame)
  const ken = interpolate(frame, [0, 176], [1, 1.07]);
  return (
    <AbsoluteFill style={{ background: 'linear-gradient(175deg, #ECFAFF 0%, #CFEBF6 55%, #B6E1F2 100%)' }}>
      <WaterDrops />
      <TopBrandBar />
      <div
        style={{
          position: 'absolute',
          top: 175,
          left: 56,
          right: 56,
          textAlign: 'center',
        }}
      >
        <div style={{ fontSize: 64, fontWeight: 900, color: '#0C4A6E', lineHeight: 1.2 }}>
          去泰国住酒店
        </div>
        <div
          style={{
            display: 'inline-block',
            marginTop: 14,
            fontSize: 58,
            fontWeight: 900,
            color: '#FFFFFF',
            background: 'linear-gradient(90deg, #0E7490, #0284C7)',
            padding: '10px 36px',
            borderRadius: 22,
            boxShadow: '0 12px 28px rgba(14,116,144,0.28)',
          }}
        >
          一定要带这个小花洒
        </div>
      </div>
      <div
        style={{
          position: 'absolute',
          top: 440,
          left: 70,
          right: 70,
          height: 940,
          borderRadius: 44,
          overflow: 'hidden',
          background: '#FFFFFF',
          boxShadow: '0 28px 65px rgba(12,74,110,0.22)',
          border: '6px solid rgba(255,255,255,0.9)',
        }}
      >
        <Img
          src={staticFile('thai_shop_01/prod_01.png')}
          style={{
            width: '100%',
            height: '100%',
            objectFit: 'contain',
            transform: `scale(${ken})`,
          }}
        />
      </div>
      <div
        style={{
          position: 'absolute',
          top: 1350,
          left: 0,
          right: 0,
          display: 'flex',
          justifyContent: 'center',
          gap: 18,
          opacity: frame === 0 ? 1 : spring({ frame, fps }),
        }}
      >
        {['比手机还小', '自带过滤芯', '送防水收纳包'].map((chip) => (
          <div
            key={chip}
            style={{
              background: '#FFFFFF',
              color: '#0E7490',
              fontSize: 32,
              fontWeight: 800,
              padding: '14px 28px',
              borderRadius: 999,
              boxShadow: '0 10px 26px rgba(14,116,144,0.18)',
            }}
          >
            {chip}
          </div>
        ))}
      </div>
      <SubtitlePill text={SCENES[0].text} />
    </AbsoluteFill>
  );
};

const ScenePain: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const headIn = spring({ frame, fps, config: { damping: 14 } });
  const imgIn = spring({ frame: frame - 6, fps, config: { damping: 15 } });
  const tags = ['水管老化发黄', '水质偏硬有水垢', '洗完身上又干又痒'];
  return (
    <AbsoluteFill style={{ background: 'linear-gradient(175deg, #FFF9EC 0%, #FDECC8 55%, #FBDFA4 100%)' }}>
      <WaterDrops warm />
      <TopBrandBar />
      <div
        style={{
          position: 'absolute',
          top: 175,
          left: 56,
          right: 56,
          textAlign: 'center',
          opacity: headIn,
          transform: `translateY(${interpolate(headIn, [0, 1], [-20, 0])}px)`,
        }}
      >
        <div style={{ fontSize: 58, fontWeight: 900, color: '#92400E' }}>
          老酒店水质踩雷？
        </div>
        <div style={{ fontSize: 38, fontWeight: 700, color: '#B45309', marginTop: 10 }}>
          看不见的余氯和铁锈最伤皮肤
        </div>
      </div>
      <div
        style={{
          position: 'absolute',
          top: 370,
          left: 110,
          right: 110,
          height: 860,
          borderRadius: 40,
          overflow: 'hidden',
          background: '#FFFFFF',
          boxShadow: '0 24px 55px rgba(146,64,14,0.18)',
          border: '6px solid #FFFFFF',
          opacity: imgIn,
          transform: `scale(${interpolate(imgIn, [0, 1], [0.94, 1])})`,
        }}
      >
        <Img src={staticFile('thai_shop_01/prod_02.jpg')} style={{ width: '100%', height: '100%', objectFit: 'contain' }} />
      </div>
      <div
        style={{
          position: 'absolute',
          top: 1255,
          left: 70,
          right: 70,
          display: 'flex',
          flexDirection: 'column',
          gap: 18,
          alignItems: 'center',
        }}
      >
        {tags.map((tag, i) => {
          const s = spring({ frame: frame - 18 - i * 14, fps, config: { damping: 14, stiffness: 170 } });
          return (
            <div
              key={tag}
              style={{
                opacity: s,
                transform: `translateX(${interpolate(s, [0, 1], [-40, 0])}px)`,
                background: '#FFFFFF',
                borderLeft: '10px solid #D97706',
                color: '#78350F',
                fontSize: 38,
                fontWeight: 800,
                padding: '16px 42px',
                borderRadius: 18,
                width: 680,
                textAlign: 'center',
                boxShadow: '0 10px 24px rgba(146,64,14,0.12)',
              }}
            >
              {tag}
            </div>
          );
        })}
      </div>
      <SubtitlePill text={SCENES[1].text} />
    </AbsoluteFill>
  );
};

const SceneFilter: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const enter = spring({ frame, fps, config: { damping: 15 } });
  const ken = interpolate(frame, [0, 173], [1, 1.06]);
  return (
    <AbsoluteFill style={{ background: 'linear-gradient(175deg, #ECFEFF 0%, #CFFAFE 55%, #A5F3FC 100%)' }}>
      <WaterDrops />
      <TopBrandBar />
      <div
        style={{
          position: 'absolute',
          top: 175,
          left: 56,
          right: 56,
          textAlign: 'center',
          opacity: enter,
        }}
      >
        <div style={{ fontSize: 60, fontWeight: 900, color: '#155E75' }}>
          自带过滤芯 · 一眼可见
        </div>
        <div style={{ fontSize: 36, fontWeight: 700, color: '#0E7490', marginTop: 8 }}>
          有效过滤泥沙 · 铁锈 · 余氯
        </div>
      </div>
      <div
        style={{
          position: 'absolute',
          top: 390,
          left: 64,
          right: 64,
          height: 940,
          borderRadius: 42,
          overflow: 'hidden',
          background: '#FFFFFF',
          boxShadow: '0 26px 60px rgba(21,94,117,0.22)',
          border: '6px solid #FFFFFF',
          opacity: enter,
        }}
      >
        <Img
          src={staticFile('thai_shop_01/prod_04.jpg')}
          style={{ width: '100%', height: '100%', objectFit: 'cover', transform: `scale(${ken})` }}
        />
      </div>
      <div
        style={{
          position: 'absolute',
          top: 1365,
          left: 70,
          right: 70,
          display: 'flex',
          justifyContent: 'space-around',
        }}
      >
        {[
          { label: '滤泥沙', color: '#0E7490' },
          { label: '滤铁锈', color: '#0284C7' },
          { label: '去余氯', color: '#0D9488' },
        ].map((item, i) => {
          const s = spring({ frame: frame - 16 - i * 10, fps });
          return (
            <div
              key={item.label}
              style={{
                opacity: s,
                transform: `scale(${interpolate(s, [0, 1], [0.75, 1])})`,
                background: item.color,
                color: '#FFFFFF',
                fontSize: 38,
                fontWeight: 900,
                padding: '18px 40px',
                borderRadius: 24,
                boxShadow: '0 12px 26px rgba(14,116,144,0.25)',
              }}
            >
              ✓ {item.label}
            </div>
          );
        })}
      </div>
      <SubtitlePill text={SCENES[2].text} />
    </AbsoluteFill>
  );
};

const SceneFeatures: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const imgIn = spring({ frame, fps, config: { damping: 16 } });
  const ken = interpolate(frame, [0, 199], [1, 1.07]);
  const feats = [
    { num: '01', title: '增压三档可调', sub: '出水绵密又舒服' },
    { num: '02', title: '通用接口拧上即用', sub: '适配绝大多数酒店' },
    { num: '03', title: '送防水收纳包', sub: '装进包包不占地方' },
  ];
  return (
    <AbsoluteFill style={{ background: 'linear-gradient(175deg, #F0F9FF 0%, #E0F2FE 55%, #BAE6FD 100%)' }}>
      <WaterDrops />
      <TopBrandBar />
      <div
        style={{
          position: 'absolute',
          top: 168,
          left: 118,
          right: 118,
          height: 844,
          borderRadius: 42,
          overflow: 'hidden',
          background: '#FFFFFF',
          boxShadow: '0 26px 58px rgba(12,74,110,0.2)',
          border: '6px solid #FFFFFF',
          opacity: imgIn,
        }}
      >
        <Img
          src={staticFile('thai_shop_01/prod_05.jpg')}
          style={{ width: '100%', height: '100%', objectFit: 'contain', transform: `scale(${ken})` }}
        />
      </div>
      <div
        style={{
          position: 'absolute',
          top: 1035,
          left: 64,
          right: 64,
          display: 'flex',
          flexDirection: 'column',
          gap: 20,
        }}
      >
        {feats.map((ft, i) => {
          const s = spring({ frame: frame - 12 - i * 16, fps, config: { damping: 15 } });
          return (
            <div
              key={ft.num}
              style={{
                opacity: s,
                transform: `translateY(${interpolate(s, [0, 1], [30, 0])}px)`,
                background: '#FFFFFF',
                borderRadius: 26,
                padding: '22px 34px',
                display: 'flex',
                alignItems: 'center',
                gap: 26,
                boxShadow: '0 12px 30px rgba(14,116,144,0.12)',
              }}
            >
              <div
                style={{
                  background: '#0E7490',
                  color: '#FFFFFF',
                  fontSize: 34,
                  fontWeight: 900,
                  width: 78,
                  height: 78,
                  borderRadius: 22,
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  flexShrink: 0,
                }}
              >
                {ft.num}
              </div>
              <div>
                <div style={{ fontSize: 40, fontWeight: 900, color: '#0C4A6E' }}>{ft.title}</div>
                <div style={{ fontSize: 29, fontWeight: 600, color: '#0369A1', marginTop: 4 }}>{ft.sub}</div>
              </div>
            </div>
          );
        })}
      </div>
      <SubtitlePill text={SCENES[3].text} />
    </AbsoluteFill>
  );
};

const SceneThai: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const cardIn = spring({ frame, fps, config: { damping: 14, stiffness: 150 } });
  const thaiPop = spring({ frame: frame - 166, fps, config: { damping: 12, stiffness: 180 } });
  return (
    <AbsoluteFill style={{ background: 'linear-gradient(175deg, #0E7490 0%, #0C4A6E 55%, #082F49 100%)' }}>
      <WaterDrops />
      <TopBrandBar />
      <div
        style={{
          position: 'absolute',
          top: 230,
          left: 60,
          right: 60,
          textAlign: 'center',
          opacity: cardIn,
        }}
      >
        <div
          style={{
            display: 'inline-block',
            background: 'rgba(255,255,255,0.18)',
            color: '#E0F2FE',
            fontSize: 34,
            fontWeight: 700,
            padding: '12px 32px',
            borderRadius: 999,
          }}
        >
          顺手学一句 · 酒店救命泰语
        </div>
      </div>
      <div
        style={{
          position: 'absolute',
          top: 430,
          left: 72,
          right: 72,
          background: '#FFFFFF',
          borderRadius: 48,
          padding: '88px 54px',
          textAlign: 'center',
          boxShadow: '0 32px 80px rgba(0,0,0,0.35)',
          opacity: cardIn,
          transform: `scale(${interpolate(cardIn, [0, 1], [0.9, 1])})`,
        }}
      >
        <div style={{ fontSize: 42, fontWeight: 700, color: '#64748B', marginBottom: 42 }}>
          水太小了，泰语这样说
        </div>
        <div
          style={{
            fontSize: 138,
            fontWeight: 900,
            color: '#0C4A6E',
            lineHeight: 1.65,
            transform: `scale(${interpolate(thaiPop, [0, 1], [1, 1.08])})`,
          }}
        >
          น้ำเบา
        </div>
        <div
          style={{
            fontSize: 48,
            fontWeight: 700,
            color: '#0E7490',
            marginTop: 10,
            letterSpacing: 2,
          }}
        >
          nám bao
        </div>
        <div
          style={{
            marginTop: 42,
            display: 'inline-block',
            background: '#E0F2FE',
            color: '#0369A1',
            fontSize: 38,
            fontWeight: 800,
            padding: '16px 40px',
            borderRadius: 24,
          }}
        >
          น้ำ (水) + เบา (轻/小)
        </div>
      </div>
      <SubtitlePill text={SCENES[4].text} />
    </AbsoluteFill>
  );
};

const SceneCTA: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const enter = spring({ frame, fps, config: { damping: 14 } });
  const bounce = Math.sin(frame / 6) * 10;
  return (
    <AbsoluteFill style={{ background: 'linear-gradient(175deg, #ECFAFF 0%, #D2EFF9 60%, #BAE6FD 100%)' }}>
      <WaterDrops />
      <TopBrandBar />
      <div
        style={{
          position: 'absolute',
          top: 185,
          left: 140,
          right: 140,
          height: 800,
          borderRadius: 42,
          overflow: 'hidden',
          background: '#FFFFFF',
          boxShadow: '0 26px 60px rgba(12,74,110,0.2)',
          border: '6px solid #FFFFFF',
          opacity: enter,
        }}
      >
        <Img src={staticFile('thai_shop_01/prod_01.png')} style={{ width: '100%', height: '100%', objectFit: 'contain' }} />
      </div>
      <div
        style={{
          position: 'absolute',
          top: 995,
          left: 56,
          right: 56,
          textAlign: 'center',
          opacity: enter,
        }}
      >
        <div
          style={{
            display: 'inline-flex',
            alignItems: 'baseline',
            gap: 10,
            background: 'linear-gradient(90deg, #EA580C, #F97316)',
            color: '#FFFFFF',
            padding: '16px 48px',
            borderRadius: 999,
            boxShadow: '0 14px 32px rgba(234,88,12,0.34)',
          }}
        >
          <span style={{ fontSize: 44, fontWeight: 800 }}>到手价</span>
          <span style={{ fontSize: 82, fontWeight: 900 }}>¥15.9</span>
        </div>
        <div style={{ fontSize: 34, fontWeight: 700, color: '#0C4A6E', marginTop: 22 }}>
          包邮 · 运费险 · 3万+人已购 · 95.7%好评
        </div>
        <div
          style={{
            marginTop: 26,
            display: 'inline-flex',
            alignItems: 'center',
            gap: 18,
            background: 'rgba(255,255,255,0.9)',
            padding: '14px 32px',
            borderRadius: 28,
            boxShadow: '0 10px 26px rgba(14,116,144,0.14)',
          }}
        >
          <Img
            src={staticFile('thai_shop_01/app_icon.png')}
            style={{ width: 68, height: 68, borderRadius: 16 }}
          />
          <div style={{ textAlign: 'left' }}>
            <div style={{ fontSize: 38, fontWeight: 900, color: '#0C4A6E', lineHeight: 1.15 }}>
              泰语千词
            </div>
            <div style={{ fontSize: 24, fontWeight: 700, color: '#0E7490', marginTop: 2 }}>
              在泰国生活够用了
            </div>
          </div>
        </div>
      </div>
      <div
        style={{
          position: 'absolute',
          bottom: 340 + bounce,
          left: 64,
          background: '#FACC15',
          color: '#713F12',
          fontSize: 36,
          fontWeight: 900,
          padding: '14px 30px',
          borderRadius: 20,
          boxShadow: '0 12px 26px rgba(113,63,18,0.22)',
          zIndex: 35,
        }}
      >
        ↙ 点左下角小黄车
      </div>
      <SubtitlePill text={SCENES[5].text} />
    </AbsoluteFill>
  );
};

export const ThaiShopShower: React.FC = () => {
  return (
    <AbsoluteFill style={{ fontFamily: FONT_STACK, background: '#ECFAFF' }}>
      <Audio src={staticFile('thai_shop_01/voiceover_v3.mp3')} />
      <Sequence from={SCENES[0].from} durationInFrames={SCENES[0].dur}>
        <SceneHook />
      </Sequence>
      <Sequence from={SCENES[1].from} durationInFrames={SCENES[1].dur}>
        <ScenePain />
      </Sequence>
      <Sequence from={SCENES[2].from} durationInFrames={SCENES[2].dur}>
        <SceneFilter />
      </Sequence>
      <Sequence from={SCENES[3].from} durationInFrames={SCENES[3].dur}>
        <SceneFeatures />
      </Sequence>
      <Sequence from={SCENES[4].from} durationInFrames={SCENES[4].dur}>
        <SceneThai />
      </Sequence>
      <Sequence from={SCENES[5].from} durationInFrames={SCENES[5].dur}>
        <SceneCTA />
      </Sequence>
    </AbsoluteFill>
  );
};
