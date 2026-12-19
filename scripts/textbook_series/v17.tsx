// 越 17 砍价：市场摊位上挂着的一张价签，在绳子上晃。问价时价钱亮出来，喊贵就盖一个「贵」，
// 讲价和「钱不够」各划掉一次、价钱往下掉 —— 五句话就是一场砍价。吉祥物站左下（镜像，往右上指价签）。
import React from "react";
import {AbsoluteFill, useCurrentFrame, useVideoConfig} from "remotion";
import {Brand, Track, ZH, VI, VI_SERIES, SeriesCtx, ease, sceneOf} from "./Common";
import {VLayer, Mascot, Outro, BookCart, Follow, curIdx, KitProps} from "./VKit";

type It={vi:string;zh:string};
export type SceneProps=KitProps&{data:{items:It[];claim:string;hand:boolean}};
const YEL="#ffd23f",GRN="#1b4332",RED="#d62828",MUTE="rgba(27,67,50,.45)";
const CHIP=["砍价","多少钱","太贵","钱不够","成交"];
const PRICE=["?","200.000₫","150.000₫","120.000₫","120.000₫"];

const Tag:React.FC<{t:number;i:number;m:Record<string,number>;k:string;scale?:number}>=({t,i,m,k,scale=1})=>{
  const sway=Math.sin(t*2.2)*5;const prev=(i===2||i===3)?PRICE[i-1]:null;const cut=prev?ease(t,m[`${k}${i}`]+0.7,m[`${k}${i}`]+1.1):0;
  const stamp=(i===2||i===4)?ease(t,m[`${k}${i}`]+0.1,m[`${k}${i}`]+0.35):0;const sc=i===4?"#2d6a4f":RED;
  return <div style={{position:"absolute",left:540-260*scale,top:0,width:520*scale,transformOrigin:"50% 0",transform:`rotate(${sway}deg)`}}>
    <svg width={520*scale} height={140*scale} viewBox="0 0 520 140" style={{display:"block"}}><path d="M260 0 L260 120" stroke={GRN} strokeWidth="6"/><circle cx="260" cy="126" r="14" fill="none" stroke={GRN} strokeWidth="6"/></svg>
    <div style={{background:"#fffaf0",borderRadius:28*scale,border:`${8*scale}px solid ${GRN}`,padding:`${30*scale}px 0`,textAlign:"center",position:"relative",boxShadow:"0 24px 50px rgba(27,67,50,.25)"}}>
      <div style={{fontFamily:ZH,fontWeight:800,fontSize:34*scale,color:MUTE}}>价钱</div>
      <div style={{position:"relative",height:64*scale,fontFamily:VI,fontSize:48*scale,color:MUTE,opacity:prev?cut:0}}>{prev}<div style={{position:"absolute",left:"28%",right:"28%",top:"50%",height:6,background:RED,transform:`scaleX(${cut})`,transformOrigin:"left"}}/></div>
      <div style={{fontFamily:VI,fontSize:104*scale,color:i>=2?RED:GRN}}>{prev&&cut<0.3?prev:PRICE[Math.max(i,0)]}</div>
      {stamp>0&&<div style={{position:"absolute",right:-30*scale,top:-30*scale,width:150*scale,height:150*scale,borderRadius:"50%",border:`${8*scale}px solid ${sc}`,color:sc,fontFamily:ZH,fontWeight:900,fontSize:(i===4?56:76)*scale,display:"flex",alignItems:"center",justifyContent:"center",transform:`rotate(-14deg) scale(${2-stamp})`,opacity:stamp}}>{i===4?"成交":"贵"}</div>}
    </div></div>;};

const Cover:React.FC<{p:SceneProps;t:number}>=({p,t})=><AbsoluteFill style={{background:YEL}}>
  <Brand color={GRN}/>
  <div style={{position:"absolute",top:338,left:0,right:0,display:"flex",justifyContent:"center"}}><div style={{fontFamily:ZH,fontSize:28,color:GRN,border:`2px solid ${RED}`,borderRadius:40,padding:"6px 26px",letterSpacing:3}}>教材精读 · 砍价</div></div>
  <div style={{position:"absolute",top:690,left:0,right:0,textAlign:"center",fontFamily:ZH,fontWeight:900,fontSize:150,color:GRN}}>{p.cover[0]}</div>
  <div style={{position:"absolute",top:900,left:0,right:0,textAlign:"center",fontFamily:ZH,fontWeight:900,fontSize:150,color:RED}}>{p.cover[1]}</div>
  <div style={{position:"absolute",top:1250,left:60,width:1080}}><Tag t={t} i={4} m={{t4:-9,t4_f:0}} k="t" scale={0.7}/></div>
</AbsoluteFill>;

const Main:React.FC<{p:SceneProps;t:number}>=({p,t})=>{const m=p.marks,k=p.ik;const i=curIdx(t,m,k,5);const x=i>=0?p.data.items[i]:undefined;
  return <AbsoluteFill style={{background:YEL}}>
    <Brand color={GRN}/>
    <div style={{position:"absolute",top:330,left:0,width:1080,height:420}}><Tag t={t} i={i} m={m} k={k} scale={0.95}/></div>
    {x&&<div style={{position:"absolute",top:790,left:80,right:80,padding:"28px 36px",borderRadius:40,background:GRN,opacity:ease(t,m[`${k}${i}`],m[`${k}${i}`]+0.3)}}>
      <div style={{fontFamily:VI,fontSize:x.vi.length>15?70:92,color:"#fff",lineHeight:1.3}}>{x.vi}</div>
      <div style={{fontFamily:ZH,fontWeight:900,fontSize:60,color:YEL}}>{x.zh}</div>
      <div style={{position:"absolute",left:90,bottom:-36,width:0,height:0,borderLeft:"20px solid transparent",borderRight:"20px solid transparent",borderTop:`40px solid ${GRN}`}}/></div>}
    <div style={{position:"absolute",top:1130,left:80,right:80,display:"flex",gap:12}}>{p.data.items.map((q,j)=><div key={j} style={{flex:1,height:64,borderRadius:32,display:"flex",alignItems:"center",justifyContent:"center",fontFamily:ZH,fontWeight:800,fontSize:30,background:j===i?RED:j<i?"rgba(27,67,50,.85)":"rgba(27,67,50,.12)",color:j<=i?"#fff":MUTE}}>{CHIP[j]}</div>)}</div>
    {x&&<div style={{position:"absolute",top:1240,left:150,width:780}}><Follow t={t} m={m} k={`${k}${i}`} fg={GRN} track="rgba(27,67,50,.15)" muted={MUTE} label={`${i+1} / 5`}/></div>}
  </AbsoluteFill>;};

export const Scene:React.FC<SceneProps>=(p)=>{const f=useCurrentFrame(),{fps}=useVideoConfig(),t=f/fps;const S=(id:string)=>sceneOf(p,id);
  const desk={desk:"#4f6d3a",deskDark:"#23361a",book:"#c98a1b"};
  return <SeriesCtx.Provider value={VI_SERIES}><AbsoluteFill style={{background:YEL}}>
    <Track p={p}/>
    <VLayer s={S("cover")} t={t} first><Cover p={p} t={t}/></VLayer>
    <VLayer s={S("main")} t={t} desk={desk}><Main p={p} t={t}/></VLayer>
    <VLayer s={S("book")} t={t} desk={desk}><BookCart p={p} t={t} claim={p.data.claim} hand={p.data.hand} bg="#fff8dc" ink={GRN} accent={RED}/></VLayer>
    <VLayer s={S("end")} t={t}><Outro p={p} t={t} bg={`radial-gradient(ellipse at 50% 35%, #2d6a4f 0%, ${GRN} 70%)`} accent={YEL}/></VLayer>
    <Mascot p={p}/>
  </AbsoluteFill></SeriesCtx.Provider>;};
export const calculateMetadata=(({props}:{props:SceneProps})=>({durationInFrames:props.totalFrames,fps:props.fps,width:1080,height:1920})) as any;
