// 越 23 疑问词：深紫底上五颗键帽。讲哪个疑问词，那颗键就按下去；上面大字是这个词，
// 中间把一句词库例句拆成一块块词砖，疑问词那一块亮成青柠色 —— 一眼看到它在句子里的位置。吉祥物站左下。
import React from "react";
import {AbsoluteFill, useCurrentFrame, useVideoConfig} from "remotion";
import {Brand, Track, ZH, VI, VI_SERIES, SeriesCtx, ease, sceneOf} from "./Common";
import {VLayer, Mascot, Outro, BookCart, Follow, curIdx, KitProps} from "./VKit";

type It={vi:string;zh:string;ex:string;exZh:string};
export type SceneProps=KitProps&{data:{items:It[];claim:string;hand:boolean}};
const VIO="#3c096c",VIO2="#5a189a",LIME="#c6f432",WHITE="#f8f4ff",MUTE="rgba(248,244,255,.45)";

// 例句拆词砖：疑问词（可能是两个音节）整块高亮
const bricks=(ex:string,q:string)=>{const lo=ex.toLowerCase(),ql=q.toLowerCase();const at=lo.indexOf(ql);
  const pre=ex.slice(0,at).trim(),post=ex.slice(at+q.length).trim();
  return [...(pre?pre.split(" ").map(w=>({w,hot:false})):[]),{w:ex.slice(at,at+q.length),hot:true},...(post?post.split(" ").map(w=>({w,hot:false})):[])];};

const Key:React.FC<{label:string;on:boolean;done:boolean;press:number}>=({label,on,done,press})=><div style={{flex:1,height:120,borderRadius:22,background:on?LIME:done?VIO2:"rgba(255,255,255,.06)",
  boxShadow:on?`0 ${10-8*press}px 0 #7a9a12`:`0 10px 0 ${done?"#2a0650":"rgba(0,0,0,.35)"}`,transform:`translateY(${on?8*press:0}px)`,display:"flex",alignItems:"center",justifyContent:"center",
  fontFamily:ZH,fontWeight:900,fontSize:label.length>3?30:40,color:on?VIO:done?WHITE:MUTE}}>{label}</div>;

const Cover:React.FC<{p:SceneProps}>=({p})=><AbsoluteFill style={{background:`linear-gradient(170deg, ${VIO2}, ${VIO})`}}>
  <Brand color={WHITE}/>
  <div style={{position:"absolute",top:338,left:0,right:0,display:"flex",justifyContent:"center"}}><div style={{fontFamily:ZH,fontSize:28,color:WHITE,border:`2px solid ${LIME}`,borderRadius:40,padding:"6px 26px",letterSpacing:3}}>教材精读 · 疑问词</div></div>
  <div style={{position:"absolute",top:440,left:0,right:0,textAlign:"center",fontFamily:VI,fontSize:200,color:LIME,opacity:.9}}>?</div>
  <div style={{position:"absolute",top:690,left:0,right:0,textAlign:"center",fontFamily:ZH,fontWeight:900,fontSize:150,color:WHITE}}>{p.cover[0]}</div>
  <div style={{position:"absolute",top:900,left:0,right:0,textAlign:"center",fontFamily:ZH,fontWeight:900,fontSize:150,color:LIME}}>{p.cover[1]}</div>
  <div style={{position:"absolute",top:1230,left:70,width:560,display:"flex",gap:14}}>{["什么","谁","哪里"].map((w,j)=><Key key={j} label={w} on={j===0} done={false} press={0}/>)}</div>
</AbsoluteFill>;

const Main:React.FC<{p:SceneProps;t:number}>=({p,t})=>{const m=p.marks,k=p.ik;const i=curIdx(t,m,k,5);const x=i>=0?p.data.items[i]:undefined;
  const a=i>=0?ease(t,m[`${k}${i}`],m[`${k}${i}`]+0.3):0;
  return <AbsoluteFill style={{background:`linear-gradient(170deg, ${VIO2}, ${VIO})`}}>
    <Brand color={WHITE}/>
    {x&&<div style={{position:"absolute",top:350,left:0,right:0,textAlign:"center",opacity:a}}>
      <div style={{fontFamily:VI,fontSize:140,color:LIME,lineHeight:1.25}}>{x.vi}</div>
      <div style={{fontFamily:ZH,fontWeight:900,fontSize:66,color:WHITE}}>{x.zh}</div></div>}
    {x&&<div style={{position:"absolute",top:680,left:60,right:60,padding:"34px 30px",borderRadius:30,background:"rgba(255,255,255,.08)",border:"3px solid rgba(255,255,255,.15)",opacity:ease(t,m[`${k}${i}`]+0.3,m[`${k}${i}`]+0.7)}}>
      <div style={{display:"flex",flexWrap:"wrap",justifyContent:"center",gap:14}}>{bricks(x.ex,x.vi).map((b,j)=><span key={j} style={{fontFamily:VI,fontSize:56,padding:"8px 20px",borderRadius:16,background:b.hot?LIME:"rgba(255,255,255,.12)",color:b.hot?VIO:WHITE}}>{b.w}</span>)}</div>
      <div style={{marginTop:20,textAlign:"center",fontFamily:ZH,fontWeight:800,fontSize:46,color:MUTE}}>{x.exZh}</div></div>}
    <div style={{position:"absolute",top:1000,left:60,right:60,display:"flex",gap:16}}>{p.data.items.map((q,j)=><Key key={j} label={q.zh} on={j===i} done={j<i} press={j===i?a:0}/>)}</div>
    {x&&<div style={{position:"absolute",top:1200,left:150,width:780}}><Follow t={t} m={m} k={`${k}${i}`} fg={LIME} track="rgba(255,255,255,.12)" muted={MUTE} label={`${i+1} / 5`}/></div>}
  </AbsoluteFill>;};

export const Scene:React.FC<SceneProps>=(p)=>{const f=useCurrentFrame(),{fps}=useVideoConfig(),t=f/fps;const S=(id:string)=>sceneOf(p,id);
  const desk={desk:"#7b6a8f",deskDark:"#3a2d4a",book:"#9bc41f"};
  return <SeriesCtx.Provider value={VI_SERIES}><AbsoluteFill style={{background:VIO}}>
    <Track p={p}/>
    <VLayer s={S("cover")} t={t} first><Cover p={p}/></VLayer>
    <VLayer s={S("main")} t={t} desk={desk}><Main p={p} t={t}/></VLayer>
    <VLayer s={S("book")} t={t} desk={desk}><BookCart p={p} t={t} claim={p.data.claim} hand={p.data.hand} bg={WHITE} ink={VIO} accent={VIO2}/></VLayer>
    <VLayer s={S("end")} t={t}><Outro p={p} t={t} bg={`radial-gradient(ellipse at 50% 35%, ${VIO2} 0%, ${VIO} 75%)`} accent={LIME}/></VLayer>
    <Mascot p={p}/>
  </AbsoluteFill></SeriesCtx.Provider>;};
export const calculateMetadata=(({props}:{props:SceneProps})=>({durationInFrames:props.totalFrames,fps:props.fps,width:1080,height:1920})) as any;
