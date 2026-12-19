// 越 21 买衣服：服装店里的一根衣架杆。讲到哪句，中间就演哪一幕 —— 衣服挂着等你试、试衣间帘子拉上、
// 裤子被勒紧冒出紧绷线、尺码牌从 S 换成 L、最后合身打勾。吉祥物站左下（镜像，往右上指衣服）。
import React from "react";
import {AbsoluteFill, useCurrentFrame, useVideoConfig, interpolate} from "remotion";
import {Brand, Track, ZH, VI, VI_SERIES, SeriesCtx, ease, sceneOf, cl} from "./Common";
import {VLayer, Mascot, Outro, BookCart, Follow, curIdx, KitProps} from "./VKit";

type It={vi:string;zh:string};
export type SceneProps=KitProps&{data:{items:It[];claim:string;hand:boolean}};
const CHIP=["试穿","试衣间","太紧","大一号","合身"];
const BLUSH="#ffe5ec",CHAR="#2d2d2d",TEAL="#2a9d8f",ROSE="#e5989b",MUTE="rgba(45,45,45,.4)";

const Shirt:React.FC<{c:string;w:number}>=({c,w})=><svg width={w} height={w} viewBox="0 0 200 200"><path d="M70 20 L40 32 L8 70 L34 92 L50 76 L50 188 L150 188 L150 76 L166 92 L192 70 L160 32 L130 20 Q100 44 70 20Z" fill={c} stroke={CHAR} strokeWidth="5" strokeLinejoin="round"/></svg>;
const Pants:React.FC<{c:string;w:number;sq:number}>=({c,w,sq})=><svg width={w} height={w*1.25} viewBox="0 0 200 250"><g transform={`translate(100 0) scale(${sq} 1) translate(-100 0)`}><path d="M40 10 L160 10 L172 240 L112 240 L100 90 L88 240 L28 240Z" fill={c} stroke={CHAR} strokeWidth="5" strokeLinejoin="round"/><rect x="40" y="10" width="120" height="22" fill={CHAR} opacity=".25"/></g></svg>;
const Hanger:React.FC=()=><svg width="220" height="90" viewBox="0 0 220 90"><path d="M110 40 Q110 10 128 12 Q140 16 134 28" fill="none" stroke={CHAR} strokeWidth="6" strokeLinecap="round"/><path d="M110 40 L20 82 L200 82 Z" fill="none" stroke={CHAR} strokeWidth="6" strokeLinejoin="round"/></svg>;

const Stage:React.FC<{i:number;t:number;a:number}>=({i,t,a})=>{
  const sway=Math.sin(t*2)*3;
  if(i<=0)return <div style={{position:"absolute",left:430,top:0,transform:`rotate(${sway}deg)`,transformOrigin:"110px 0"}}><Hanger/><div style={{marginLeft:10,marginTop:-20}}><Shirt c={ROSE} w={200}/></div>
    {i===0&&<div style={{position:"absolute",left:200,top:120,width:90,height:90,borderRadius:"50%",background:TEAL,color:"#fff",fontFamily:ZH,fontWeight:900,fontSize:60,display:"flex",alignItems:"center",justifyContent:"center",transform:`scale(${a})`}}>?</div>}</div>;
  if(i===1)return <><div style={{position:"absolute",left:250,top:0,width:580,height:14,borderRadius:7,background:CHAR}}/>
    <div style={{position:"absolute",left:440,top:60}}><Shirt c={ROSE} w={200}/></div>
    {[0,1].map(j=><div key={j} style={{position:"absolute",top:14,height:420,width:290*a,left:j?830-290*a:250,background:`repeating-linear-gradient(90deg, ${TEAL} 0 30px, #238b7e 30px 46px)`,borderRadius:"0 0 12px 12px"}}/>)}
    <div style={{position:"absolute",left:250,top:190,width:580,textAlign:"center",fontFamily:ZH,fontWeight:900,fontSize:56,color:"#fff",opacity:a}}>试衣间</div></>;
  const sq=i===2?interpolate(a,[0,1],[1,0.78]):1;const big=i===3?a:i===4?1:0;
  return <><div style={{position:"absolute",left:440,top:0,transform:`scale(${1+big*0.12})`,transformOrigin:"50% 0"}}><Pants c={i===4?TEAL:"#6d6875"} w={200} sq={sq}/></div>
    {i===2&&[0,1,2].map(j=><div key={j} style={{position:"absolute",left:j%2?690:330,top:90+j*90,width:60,height:8,borderRadius:4,background:"#d62828",opacity:a*(0.6+0.4*Math.sin(t*12+j)),transform:`rotate(${j%2?-20:20}deg)`}}/>)}
    {i===3&&<div style={{position:"absolute",left:700,top:40,width:120,height:120,borderRadius:16,background:"#fff",border:`5px solid ${CHAR}`,fontFamily:VI,fontSize:70,color:CHAR,display:"flex",alignItems:"center",justifyContent:"center",transform:`rotateY(${a*180}deg)`}}><span style={{transform:a>0.5?"scaleX(-1)":"none"}}>{a>0.5?"L":"S"}</span></div>}
    {i===4&&<svg width="160" height="160" viewBox="0 0 46 46" style={{position:"absolute",left:690,top:60,opacity:a}}><circle cx="23" cy="23" r="21" fill={TEAL}/><path d="M12 24 L20 32 L35 14" stroke="#fff" strokeWidth="5" fill="none" strokeLinecap="round" strokeLinejoin="round"/></svg>}</>;
};

const Cover:React.FC<{p:SceneProps;t:number}>=({p,t})=><AbsoluteFill style={{background:BLUSH}}>
  <Brand color={CHAR}/>
  <div style={{position:"absolute",top:338,left:0,right:0,display:"flex",justifyContent:"center"}}><div style={{fontFamily:ZH,fontSize:28,color:CHAR,border:`2px solid ${TEAL}`,borderRadius:40,padding:"6px 26px",letterSpacing:3}}>教材精读 · 买衣服</div></div>
  <div style={{position:"absolute",top:690,left:0,right:0,textAlign:"center",fontFamily:ZH,fontWeight:900,fontSize:140,color:CHAR}}>{p.cover[0]}</div>
  <div style={{position:"absolute",top:900,left:0,right:0,textAlign:"center",fontFamily:ZH,fontWeight:900,fontSize:150,color:TEAL}}>{p.cover[1]}</div>
  <div style={{position:"absolute",top:1240,left:60,width:600,height:10,borderRadius:5,background:CHAR}}/>
  {[ROSE,TEAL,"#6d6875"].map((c,j)=><div key={j} style={{position:"absolute",top:1240,left:80+j*190,transform:`rotate(${Math.sin(t*2+j)*3}deg)`,transformOrigin:"80px 0"}}><svg width="160" height="60" viewBox="0 0 220 90"><path d="M110 40 L20 82 L200 82 Z" fill="none" stroke={CHAR} strokeWidth="8"/><path d="M110 40 L110 0" stroke={CHAR} strokeWidth="8"/></svg><Shirt c={c} w={160}/></div>)}
</AbsoluteFill>;

const Main:React.FC<{p:SceneProps;t:number}>=({p,t})=>{const m=p.marks,k=p.ik;const i=curIdx(t,m,k,5);const x=i>=0?p.data.items[i]:undefined;
  const a=i>=0?ease(t,m[`${k}${i}`]+0.2,m[`${k}${i}`]+0.9):0;
  return <AbsoluteFill style={{background:BLUSH}}>
    <Brand color={CHAR}/>
    <div style={{position:"absolute",top:350,left:0,right:0,display:"flex",justifyContent:"center",gap:14}}>{p.data.items.map((q,j)=><div key={j} style={{padding:"8px 26px",borderRadius:30,fontFamily:ZH,fontWeight:800,fontSize:32,background:j===i?TEAL:j<i?"rgba(42,157,143,.25)":"rgba(45,45,45,.07)",color:j===i?"#fff":j<i?CHAR:MUTE}}>{CHIP[j]}</div>)}</div>
    <div key={i} style={{position:"absolute",top:450,left:0,width:1080,height:520,transformOrigin:"540px 0",transform:"scale(1.15)",opacity:i>=0?ease(t,m[`${k}${i}`],m[`${k}${i}`]+0.3):1}}><Stage i={i} t={t} a={a}/></div>
    {x&&<div style={{position:"absolute",top:1000,left:70,right:70,textAlign:"center",opacity:ease(t,m[`${k}${i}`],m[`${k}${i}`]+0.3)}}>
      <div style={{fontFamily:VI,fontSize:x.vi.length>16?68:96,color:CHAR,lineHeight:1.3}}>{x.vi}</div>
      <div style={{fontFamily:ZH,fontWeight:900,fontSize:56,color:TEAL,marginTop:4}}>{x.zh}</div></div>}
    {x&&<div style={{position:"absolute",top:1290,left:150,width:780}}><Follow t={t} m={m} k={`${k}${i}`} fg={TEAL} track="rgba(0,0,0,.08)" muted={MUTE} label={`${i+1} / 5`}/></div>}
  </AbsoluteFill>;};

export const Scene:React.FC<SceneProps>=(p)=>{const f=useCurrentFrame(),{fps}=useVideoConfig(),t=f/fps;const S=(id:string)=>sceneOf(p,id);
  const desk={desk:"#c9a9a6",deskDark:"#6b4f4d",book:"#2a9d8f"};
  return <SeriesCtx.Provider value={VI_SERIES}><AbsoluteFill style={{background:BLUSH}}>
    <Track p={p}/>
    <VLayer s={S("cover")} t={t} first><Cover p={p} t={t}/></VLayer>
    <VLayer s={S("main")} t={t} desk={desk}><Main p={p} t={t}/></VLayer>
    <VLayer s={S("book")} t={t} desk={desk}><BookCart p={p} t={t} claim={p.data.claim} hand={p.data.hand} bg="#fff7f9" ink={CHAR} accent={TEAL}/></VLayer>
    <VLayer s={S("end")} t={t}><Outro p={p} t={t} bg={`radial-gradient(ellipse at 50% 35%, #3fb5a6 0%, ${TEAL} 45%, #1d6b62 100%)`} accent="#fff1f4"/></VLayer>
    <Mascot p={p}/>
  </AbsoluteFill></SeriesCtx.Provider>;};
export const calculateMetadata=(({props}:{props:SceneProps})=>({durationInFrames:props.totalFrames,fps:props.fps,width:1080,height:1920})) as any;
void cl;
