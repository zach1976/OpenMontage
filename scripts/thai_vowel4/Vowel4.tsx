import React from "react";
import { AbsoluteFill, Img, interpolate, staticFile, useCurrentFrame } from "remotion";
import { Ctx, useP, Z, TH, cl, eio, pop, Rays, HeroTitle, HeroBrand, Txt, Svg } from "./Film";
import { Mouth, Pic as DrawPic } from "./Blend";
import { Girl, poses, Seg } from "./Girl";

/** 「一个元音四个词」：元音牌钉在顶上不动，四个词换着蹦出来，每个词一整屏颜色。 */
const P4: React.FC<{ p: string; x: number; bottom: number; h: number; z?: number; r?: number }> = ({ p, x, bottom, h, z = 1, r = 0 }) => { const { t } = useP(); const b = Math.abs(Math.sin(t * 4)); if (z <= 0) return null;
  if (p.startsWith("draw:")) return <DrawPic p={p} x={x} bottom={bottom} h={h * 0.82} z={z} />;
  return <Img src={staticFile(p)} style={{ position: "absolute", left: x, top: bottom - h - b * h * 0.06, height: h, width: h * 1.35, objectFit: "contain", objectPosition: "50% 100%", transform: `translateX(-50%) scale(${z}, ${z * (0.97 + 0.04 * b)}) rotate(${r + 4 * Math.sin(t * 4)}deg)`, transformOrigin: "50% 100%", filter: "drop-shadow(0 0 5px #fff) drop-shadow(0 18px 14px rgba(0,0,0,.25))" }} />; };
/** 元音牌：虚线圈代表任意字母（อ 本身就是占位字母，直接写 อี 的样子） */
const Tile: React.FC<{ x: number; y: number; s: number; on?: number; r?: number }> = ({ x, y, s, on = 0, r = 0 }) => { const { ch, pal } = useP(); return <div style={{ position: "absolute", left: x - s / 2, top: y - s / 2, width: s, height: s, borderRadius: s * 0.22, background: "#FFFEFA", boxShadow: `0 ${s * 0.05}px 0 rgba(0,0,0,.22), 0 0 0 ${s * 0.05 * on}px #FFE14A`, transform: `rotate(${r}deg) scale(${1 + 0.1 * on})`, textAlign: "center", fontFamily: TH, fontSize: s * 0.56, lineHeight: `${s * (ch === "อู" ? 0.84 : 1.02)}px`, color: pal.main }}>{ch}</div>; };
const sing = (t: number, r: any) => (r && t > r.s && t < r.e ? Math.sin((Math.PI * (t - r.s)) / (r.e - r.s)) : 0);

const Hook: React.FC = () => { const { t, words, cover } = useP(); return <><Rays c={words[0].col} cy={1450} />
  <Tile x={540} y={575} s={330} on={0.5 + 0.5 * Math.sin(t * 5)} r={5 * Math.sin(t * 2.4)} />
  {[0, 1, 2].map((i) => <P4 key={i} p={words[i].pic} x={[195, 540, 885][i]} bottom={i === 1 ? 1800 : 1700} h={i === 1 ? 400 : 330} r={(i - 1) * 6} />)}
  <HeroTitle a={cover[0]} b={cover[1]} y={800} /><HeroBrand /></>; };
const Vowel: React.FC = () => { const { t, T, tipS, atS, mouth, words } = useP(); const c = words[3].col, tip = t > T.tip.s - 0.1, at = t > T.at.s - 0.1, k = eio(t, T.tip.s - 0.2, T.tip.s + 0.2) * (1 - eio(t, T.at.s - 0.2, T.at.s + 0.2)); return <><Rays c={c} cy={840} hi="#fff" />
  <Tile x={540 - 230 * k} y={810} s={480 - 100 * k} on={sing(t, T.v1) + sing(t, T.v2)} />
  {tip && !at && <div style={{ position: "absolute", left: 610, top: 610, width: 400, height: 400, borderRadius: 88, background: "#FFFEFA", transform: `scale(${pop(t, T.tip.s - 0.1)})` }}><div style={{ position: "absolute", left: 200, top: 200, transform: "scale(1.45)" }}><div style={{ position: "absolute", left: -540, top: -540 }}><Mouth k={mouth} x={540} y={540} /></div></div></div>}
  {at && <Arrow />}
  {tip && <Txt y={1230} s={96} c="#2B160A" bg="#FFE14A" z={pop(t, (at ? T.at.s : T.tip.s) - 0.05)}>{at ? atS : tipS}</Txt>}</>; };
/** 指向元音所在的位置 */
const Arrow: React.FC = () => { const { t, ch, T } = useP(); const [x, y, a] = ch === "อี" ? [540, 470, 90] : ch === "อู" ? [540, 1115, -90] : [195, 810, 0], d = 16 * Math.sin(t * 9); return <Svg><g transform={`translate(${x} ${y}) rotate(${a}) translate(${d} 0) scale(${pop(t, T.at.s)})`}><path d="M-90-26H10V-66L90 0L10 66V26H-90Z" fill="#FFE14A" stroke="#2B160A" strokeWidth={10} strokeLinejoin="round" /></g></Svg>; };
const Word: React.FC<{ i: number }> = ({ i }) => { const { t, T, words, sc } = useP(); const w = words[i], a = T[`a${i}`], b = T[`b${i}`], g = sing(t, a) + sing(t, b), n = [...w.th.replace(/[\u0E31\u0E34-\u0E3A\u0E47-\u0E4E]/g, "")].length, gap = t > b.e && t < sc.e; return <><Rays c={w.col} cy={700} />
  <P4 p={w.pic} x={540} bottom={900} h={520} z={pop(t, sc.s)} />
  <Txt y={/ู/.test(w.th) ? 1035 : 1070} s={Math.min(/ู/.test(w.th) ? 250 : 280, 760 / (n * 0.62))} f={TH} c="#fff" z={pop(t, a.s - 0.1) * (1 + 0.12 * g)}>{w.th}</Txt>
  <Txt y={/ู/.test(w.th) ? 1385 : 1355} s={120} c="#2B160A" bg="#FFE14A" z={pop(t, sc.s + 0.1)}>{w.zh}</Txt>
  <Tile x={170} y={1590} s={200} on={g} r={-6} />{gap && <Txt x={520} y={1590} s={64} c={w.col} bg="#fff" z={pop(t, b.e + 0.02)}>跟读</Txt>}</>; };
const Recap: React.FC = () => { const { t, T, words, sc } = useP(); const you = t > T.you.s - 0.1, g = interpolate(t, [T.you.e, sc.e - 0.1], [1, 0], cl), cur = you ? Math.floor((t - T.you.e) / ((sc.e - T.you.e) / 4)) : [0, 1, 2, 3].findIndex((i) => t >= T[`r${i}`].s - 0.1 && t < (T[`r${i + 1}`]?.s ?? T.you.s) - 0.1); return <><AbsoluteFill style={{ background: "#FFF1CF" }} /><Txt y={415} s={76} c="#fff" bg={you ? "#E03131" : "#5B32B4"} z={pop(t, (you ? T.you.s : sc.s) + 0.02)}>{you ? "到你了" : "连起来念"}</Txt>
  {words.map((w: any, i: number) => { const x = i % 2 ? 790 : 290, y = i > 1 ? 1170 : 730, on = i === cur, z = pop(t, sc.s + i * 0.08) * (on ? 1.06 : 0.97); return <div key={i} style={{ position: "absolute", left: x - 230, top: y - 205, width: 460, height: 410, borderRadius: 56, background: w.col, transform: `scale(${z})`, boxShadow: on ? "0 0 0 14px #FFE14A" : "0 12px 0 rgba(0,0,0,.12)" }}>
    <div style={{ position: "absolute", left: 230, top: 0 }}><P4 p={w.pic} x={0} bottom={235} h={200} /></div><div style={{ position: "absolute", left: 0, right: 0, top: 215, textAlign: "center", fontFamily: TH, fontSize: 112, lineHeight: 1.45, color: "#fff" }}>{w.th}</div><div style={{ position: "absolute", right: 28, top: 22, fontFamily: Z, fontWeight: 900, fontSize: 46, color: "#fff" }}>{w.zh}</div></div>; })}
  {you && <Svg><rect x={240} y={1430} width={600} height={24} rx={12} fill="#EADFC8" /><rect x={240} y={1430} width={600 * g} height={24} rx={12} fill="#E03131" /></Svg>}</>; };
const Outro: React.FC = () => { const { t, outro, sc } = useP(); const s = sc.s; return <><AbsoluteFill style={{ background: "linear-gradient(#FFF6E0,#FFE3AE)" }} />
  <Img src={staticFile("app_icon.png")} style={{ position: "absolute", left: 415, top: 470, width: 250, height: 250, borderRadius: 58, transform: `scale(${pop(t, s) * (1 + 0.02 * Math.sin(t * 3))})`, boxShadow: "0 18px 40px rgba(20,40,120,.3)" }} />
  <Txt y={810} s={70} w={700} z={pop(t, s + 0.15)}>{outro.line}</Txt><Txt y={950} s={148} c="#5B32B4" z={pop(t, s + 0.35)}>{outro.brand}</Txt><Txt y={1090} s={70} w={700} z={pop(t, s + 0.55)}>{outro.tail}</Txt></>; };
const cast = ({ scenes, T }: any): Seg[] => scenes.flatMap((s: any, k: number): Seg[] => { const at = { x: 900, v: 430 }, i = Number(s.id[1]);
  if (s.id === "hook") return []; if (s.id === "vowel") return poses(s.s, s.e, { x: 540, v: 520 }, "point", [[T.v1.s - 0.05, "speak"], [T.v1.e + 0.1, "point"], [T.v2.s - 0.05, "speak"], [T.v2.e + 0.1, "point"]]);
  if (s.id === "recap") return poses(s.s, s.e, { x: 540, v: 420 }, "speak", [[T.you.s, "listen"], [s.e - 0.7, "thumbs"]]); if (s.id === "outro") return poses(s.s, s.e + 9, { x: 540, v: 560 }, "point", [[s.s + 1.6, "wai"]]);
  return poses(s.s, s.e, at, "point", [[T[`a${i}`].s - 0.05, "speak"], [T[`b${i}`].e + 0.05, "listen"]]); });
export const Vowel4: React.FC<any> = (props) => { const t = useCurrentFrame() / 30; if (!props.scenes) return null; const T = Object.fromEntries(props.rows.map((r: any) => [r.k, r])), sc = props.scenes.find((s: any) => t >= s.s && t < s.e) || props.scenes[props.scenes.length - 1];
  return <Ctx.Provider value={{ ...props, t, T, sc }}>{sc.id === "hook" ? <Hook /> : sc.id === "vowel" ? <Vowel /> : sc.id === "recap" ? <Recap /> : sc.id === "outro" ? <Outro /> : <Word i={Number(sc.id[1])} />}<Girl t={t} segs={cast({ ...props, T })} edge={1920} />{!["hook", "outro"].includes(sc.id) && <HeroBrand />}</Ctx.Provider>; };
