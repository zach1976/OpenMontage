// 越 22 求助：红白警示的应急面板。顶上一排警灯在转；中间是一块警示牌（斜纹边），讲哪句就挂哪句；
// 下面五个应急按钮依次按亮。最后一场是越南的两个号码 113 / 115，像拨号盘一样逐位跳出来。吉祥物站右下。
import React from "react";
import {AbsoluteFill, useCurrentFrame, useVideoConfig} from "remotion";
import {Brand, Track, ZH, VI, VI_SERIES, SeriesCtx, ease, sceneOf} from "./Common";
import {VLayer, Mascot, Outro, BookCart, Follow, curIdx, KitProps} from "./VKit";

type It={vi:string;zh:string};
export type SceneProps=KitProps&{data:{items:It[];claim:string;hand:boolean}};
const RED="#c1121f",DARK="#1b1b1e",WHITE="#fdf0d5",MUTE="rgba(253,240,213,.45)";
const STRIPE=`repeating-linear-gradient(135deg, ${RED} 0 26px, ${WHITE} 26px 52px)`;

const Beacon:React.FC<{t:number;top:number}>=({t,top})=><div style={{position:"absolute",top,left:0,right:0,display:"flex",justifyContent:"center",gap:40}}>
  {[0,1,2].map(j=>{const on=Math.floor(t*3+j)%2===0;return <div key={j} style={{width:90,height:44,borderRadius:"44px 44px 8px 8px",background:on?"#ff3b3b":"#5a1015",boxShadow:on?"0 0 40px #ff3b3b":"none"}}/>;})}</div>;

const Cover:React.FC<{p:SceneProps;t:number}>=({p,t})=><AbsoluteFill style={{background:DARK}}>
  <Brand color={WHITE}/>
  <div style={{position:"absolute",top:338,left:0,right:0,display:"flex",justifyContent:"center"}}><div style={{fontFamily:ZH,fontSize:28,color:WHITE,border:`2px solid ${RED}`,borderRadius:40,padding:"6px 26px",letterSpacing:3}}>教材精读 · 求助</div></div>
  <Beacon t={t} top={470}/>
  <div style={{position:"absolute",top:650,left:60,right:60,height:500,padding:16,background:STRIPE,borderRadius:30}}><div style={{width:"100%",height:"100%",background:DARK,borderRadius:20}}/></div>
  <div style={{position:"absolute",top:690,left:0,right:0,textAlign:"center",fontFamily:ZH,fontWeight:900,fontSize:140,color:WHITE}}>{p.cover[0]}</div>
  <div style={{position:"absolute",top:900,left:0,right:0,textAlign:"center",fontFamily:ZH,fontWeight:900,fontSize:150,color:"#ff4d4d"}}>{p.cover[1]}</div>
</AbsoluteFill>;

const Main:React.FC<{p:SceneProps;t:number}>=({p,t})=>{const m=p.marks,k=p.ik;const i=curIdx(t,m,k,5);const x=i>=0?p.data.items[i]:undefined;
  const a=i>=0?ease(t,m[`${k}${i}`],m[`${k}${i}`]+0.3):0;
  return <AbsoluteFill style={{background:DARK}}>
    <Brand color={WHITE}/>
    <Beacon t={t} top={350}/>
    <div style={{position:"absolute",top:440,left:60,right:60,height:430,padding:16,background:STRIPE,borderRadius:30}}>
      <div style={{width:"100%",height:"100%",background:WHITE,borderRadius:20,display:"flex",flexDirection:"column",alignItems:"center",justifyContent:"center",gap:6,opacity:x?1:.3}}>
        {x&&<><div style={{fontFamily:VI,fontSize:x.vi.length>14?78:100,color:DARK,lineHeight:1.25,textAlign:"center",transform:`scale(${0.9+0.1*a})`,opacity:a}}>{x.vi}</div>
          <div style={{fontFamily:ZH,fontWeight:900,fontSize:70,color:RED,opacity:a}}>{x.zh}</div></>}
      </div></div>
    <div style={{position:"absolute",top:920,left:60,right:60,display:"grid",gridTemplateColumns:"1fr 1fr 1fr",gap:16}}>
      {p.data.items.map((q,j)=><div key={j} style={{height:96,borderRadius:48,display:"flex",alignItems:"center",justifyContent:"center",fontFamily:ZH,fontWeight:900,fontSize:34,
        background:j===i?RED:j<i?"#5a1015":"rgba(253,240,213,.08)",color:j<=i?WHITE:MUTE,boxShadow:j===i?"0 0 30px rgba(255,59,59,.7)":"none",transform:j===i?`scale(${1.06-0.06*a})`:"none"}}>{q.zh}</div>)}
    </div>
    {x&&<div style={{position:"absolute",top:1200,left:150,width:780}}><Follow t={t} m={m} k={`${k}${i}`} fg="#ff4d4d" track="rgba(255,255,255,.1)" muted={MUTE} label={`${i+1} / 5`}/></div>}
  </AbsoluteFill>;};

const Num:React.FC<{p:SceneProps;t:number}>=({p,t})=>{const s=sceneOf(p,"num");const m=p.marks.extra;
  const row=(n:string,label:string,t0:number)=><div style={{display:"flex",alignItems:"center",gap:30,justifyContent:"center"}}>
    <div style={{display:"flex",gap:16}}>{n.split("").map((d,j)=>{const a=ease(t,t0+j*0.18,t0+j*0.18+0.25);return <div key={j} style={{width:150,height:190,borderRadius:28,background:WHITE,color:RED,fontFamily:VI,fontSize:140,display:"flex",alignItems:"center",justifyContent:"center",opacity:a,transform:`translateY(${(1-a)*40}px)`}}>{d}</div>;})}</div>
    <div style={{fontFamily:ZH,fontWeight:900,fontSize:72,color:WHITE,width:200,opacity:ease(t,t0+0.6,t0+0.9)}}>{label}</div></div>;
  return <AbsoluteFill style={{background:DARK}}>
    <Brand color={WHITE}/>
    <div style={{position:"absolute",top:380,left:0,right:0,textAlign:"center",fontFamily:ZH,fontWeight:900,fontSize:72,color:"#ff4d4d"}}>越南的电话</div>
    <div style={{position:"absolute",top:560,left:0,right:0}}>{row("113","报警",m+0.3)}</div>
    <div style={{position:"absolute",top:840,left:0,right:0}}>{row("115","急救",m+(s.end-m-0.6)*0.5)}</div>
  </AbsoluteFill>;};

export const Scene:React.FC<SceneProps>=(p)=>{const f=useCurrentFrame(),{fps}=useVideoConfig(),t=f/fps;const S=(id:string)=>sceneOf(p,id);
  const desk={desk:"#4a4e57",deskDark:"#1f2126",book:RED};
  return <SeriesCtx.Provider value={VI_SERIES}><AbsoluteFill style={{background:DARK}}>
    <Track p={p}/>
    <VLayer s={S("cover")} t={t} first><Cover p={p} t={t}/></VLayer>
    <VLayer s={S("main")} t={t} desk={desk}><Main p={p} t={t}/></VLayer>
    <VLayer s={S("num")} t={t} desk={desk}><Num p={p} t={t}/></VLayer>
    <VLayer s={S("book")} t={t} desk={desk}><BookCart p={p} t={t} claim={p.data.claim} hand={p.data.hand} bg={WHITE} ink={DARK} accent={RED}/></VLayer>
    <VLayer s={S("end")} t={t}><Outro p={p} t={t} bg={`radial-gradient(ellipse at 50% 35%, #e0303d 0%, ${RED} 45%, #6a0a12 100%)`} accent={WHITE}/></VLayer>
    <Mascot p={p}/>
  </AbsoluteFill></SeriesCtx.Provider>;};
export const calculateMetadata=(({props}:{props:SceneProps})=>({durationInFrames:props.totalFrames,fps:props.fps,width:1080,height:1920})) as any;
