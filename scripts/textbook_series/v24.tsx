// 越 24 量词：一块黑板。上面三格「数 + 量词 + 名词」，越南语一行、中文一行上下对齐 —— 量词那一格用黄粉笔圈出来，
// 看得出两种语言的顺序一模一样；下面是这一格出自的那句完整例句。吉祥物站右下。
import React from "react";
import {AbsoluteFill, useCurrentFrame, useVideoConfig} from "remotion";
import {Brand, Track, ZH, VI, VI_SERIES, SeriesCtx, ease, sceneOf} from "./Common";
import {VLayer, Mascot, Outro, BookCart, Follow, curIdx, KitProps} from "./VKit";

type It={vi:string;zh:string;parts:string[];zhParts:string[]};
export type SceneProps=KitProps&{data:{items:It[];claim:string;hand:boolean}};
const BOARD="#1f3b2d",CHALK="#f2efe6",YEL="#ffe066",MUTE="rgba(242,239,230,.42)";
const SLOT=["数","量词","名词"];

const Slots:React.FC<{it?:It;a:number;t:number}>=({it,a,t})=><div style={{display:"flex",justifyContent:"center",gap:26}}>
  {SLOT.map((lab,j)=>{const hot=j===1;const d=ease(t,0,1);void d;return <div key={j} style={{width:j===1?300:250,textAlign:"center"}}>
    <div style={{fontFamily:ZH,fontWeight:800,fontSize:30,color:hot?YEL:MUTE,marginBottom:10}}>{lab}</div>
    <div style={{height:150,borderRadius:22,border:`5px ${hot?"solid":"dashed"} ${hot?YEL:"rgba(242,239,230,.5)"}`,display:"flex",alignItems:"center",justifyContent:"center",fontFamily:VI,fontSize:it&&it.parts[j].length>4?62:76,color:hot?YEL:CHALK,
      boxShadow:hot&&it?`0 0 ${30*a}px rgba(255,224,102,.55)`:"none"}}>{it?it.parts[j]:"?"}</div>
    <div style={{fontFamily:ZH,fontWeight:900,fontSize:62,color:hot?YEL:CHALK,marginTop:16,opacity:a}}>{it?it.zhParts[j]:""}</div>
  </div>;})}</div>;

const Cover:React.FC<{p:SceneProps}>=({p})=><AbsoluteFill style={{background:BOARD}}>
  <Brand color={CHALK}/>
  <div style={{position:"absolute",top:338,left:0,right:0,display:"flex",justifyContent:"center"}}><div style={{fontFamily:ZH,fontSize:28,color:CHALK,border:`2px solid ${YEL}`,borderRadius:40,padding:"6px 26px",letterSpacing:3}}>教材精读 · 量词</div></div>
  <div style={{position:"absolute",top:690,left:0,right:0,textAlign:"center",fontFamily:ZH,fontWeight:900,fontSize:140,color:CHALK}}>{p.cover[0]}</div>
  <div style={{position:"absolute",top:900,left:0,right:0,textAlign:"center",fontFamily:ZH,fontWeight:900,fontSize:150,color:YEL}}>{p.cover[1]}</div>
  <div style={{position:"absolute",top:1250,left:40,width:640,display:"flex",gap:16}}>{["一","杯","水"].map((w,j)=><div key={j} style={{flex:1,height:150,borderRadius:22,border:`5px ${j===1?"solid":"dashed"} ${j===1?YEL:"rgba(242,239,230,.5)"}`,display:"flex",alignItems:"center",justifyContent:"center",fontFamily:ZH,fontWeight:900,fontSize:84,color:j===1?YEL:CHALK}}>{w}</div>)}</div>
</AbsoluteFill>;

const Main:React.FC<{p:SceneProps;t:number}>=({p,t})=>{const m=p.marks,k=p.ik;const i=curIdx(t,m,k,5);const x=i>=0?p.data.items[i]:undefined;
  const a=i>=0?ease(t,m[`${k}${i}`],m[`${k}${i}`]+0.4):0;
  return <AbsoluteFill style={{background:BOARD,boxShadow:"inset 0 0 120px rgba(0,0,0,.45)"}}>
    <Brand color={CHALK}/>
    <div key={i} style={{position:"absolute",top:370,left:0,right:0,opacity:i<0?1:a}}><Slots it={x} a={a} t={t}/></div>
    {x&&<div style={{position:"absolute",top:790,left:70,right:70,textAlign:"center",opacity:ease(t,m[`${k}${i}`]+0.3,m[`${k}${i}`]+0.7)}}>
      <div style={{fontFamily:VI,fontSize:x.vi.length>22?62:72,color:CHALK,lineHeight:1.3}}>{x.vi}</div>
      <div style={{fontFamily:ZH,fontWeight:900,fontSize:52,color:MUTE,marginTop:6}}>{x.zh}</div></div>}
    <div style={{position:"absolute",top:1070,left:70,right:70,display:"flex",gap:14}}>{p.data.items.map((q,j)=><div key={j} style={{flex:1,height:80,borderRadius:16,border:`3px solid ${j===i?YEL:"rgba(242,239,230,.25)"}`,display:"flex",alignItems:"center",justifyContent:"center",fontFamily:ZH,fontWeight:900,fontSize:44,color:j===i?YEL:j<i?CHALK:MUTE}}>{q.zhParts[1]}</div>)}</div>
    {x&&<div style={{position:"absolute",top:1220,left:150,width:780}}><Follow t={t} m={m} k={`${k}${i}`} fg={YEL} track="rgba(255,255,255,.12)" muted={MUTE} label={`${i+1} / 5`}/></div>}
  </AbsoluteFill>;};

export const Scene:React.FC<SceneProps>=(p)=>{const f=useCurrentFrame(),{fps}=useVideoConfig(),t=f/fps;const S=(id:string)=>sceneOf(p,id);
  const desk={desk:"#a68a64",deskDark:"#5a4630",book:"#1f3b2d"};
  return <SeriesCtx.Provider value={VI_SERIES}><AbsoluteFill style={{background:BOARD}}>
    <Track p={p}/>
    <VLayer s={S("cover")} t={t} first><Cover p={p}/></VLayer>
    <VLayer s={S("main")} t={t} desk={desk}><Main p={p} t={t}/></VLayer>
    <VLayer s={S("book")} t={t} desk={desk}><BookCart p={p} t={t} claim={p.data.claim} hand={p.data.hand} bg={CHALK} ink={BOARD} accent="#b08900"/></VLayer>
    <VLayer s={S("end")} t={t}><Outro p={p} t={t} bg={`radial-gradient(ellipse at 50% 35%, #2f5a45 0%, ${BOARD} 75%)`} accent={YEL}/></VLayer>
    <Mascot p={p}/>
  </AbsoluteFill></SeriesCtx.Provider>;};
export const calculateMetadata=(({props}:{props:SceneProps})=>({durationInFrames:props.totalFrames,fps:props.fps,width:1080,height:1920})) as any;
