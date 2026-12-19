// 越 16 点菜：服务员的点菜单。每说一句，就在单子上手写一行、打一个红勾 —— 五句写满，这顿饭从点菜走到买单。
// 吉祥物站右下（单子和跟读条都在她上方）。
import React from "react";
import {AbsoluteFill, useCurrentFrame, useVideoConfig, interpolate} from "remotion";
import {Brand, Track, ZH, VI, VI_SERIES, SeriesCtx, ease, sceneOf, cl} from "./Common";
import {VLayer, Mascot, Outro, BookCart, Follow, curIdx, KitProps} from "./VKit";

type It={vi:string;zh:string};
export type SceneProps=KitProps&{data:{items:It[];claim:string;hand:boolean}};
const PAPER="#fff6e5",RED="#d64933",INK="#2b2118",MUTE="rgba(43,33,24,.35)",LINE="#b9d4e8";

const Pad:React.FC<{items:It[];m:Record<string,number>;t:number;k:string;top:number;all?:boolean}>=({items,m,t,k,top,all})=>
  <div style={{position:"absolute",top,left:110,width:860,background:"#fff",borderRadius:10,boxShadow:"0 20px 50px rgba(60,30,10,.18)",overflow:"hidden",transform:"rotate(-1.2deg)"}}>
    <div style={{background:RED,color:"#fff",fontFamily:ZH,fontWeight:900,fontSize:40,padding:"16px 30px",display:"flex",justifyContent:"space-between"}}><span>点菜单</span><span style={{opacity:.8}}>No. 016</span></div>
    {items.map((x,i)=>{const at=m[`${k}${i}`];const w=all?1:ease(t,at,at+0.6);const done=all||t>=m[`${k}${i}_f`];
      return <div key={i} style={{height:104,borderBottom:`3px solid ${LINE}`,display:"flex",alignItems:"center",padding:"0 30px",gap:22}}>
        <span style={{fontFamily:ZH,fontSize:34,color:MUTE,width:34}}>{i+1}</span>
        <span style={{fontFamily:VI,fontSize:x.vi.length>13?44:52,color:INK,clipPath:`inset(0 ${100-w*100}% 0 0)`,flex:1,whiteSpace:"nowrap"}}>{x.vi}</span>
        <span style={{fontFamily:ZH,fontWeight:800,fontSize:36,color:RED,opacity:w}}>{x.zh}</span>
        <svg width="46" height="46" viewBox="0 0 46 46" style={{opacity:done?1:0}}><path d="M6 24 L18 36 L40 8" stroke={RED} strokeWidth="7" fill="none" strokeLinecap="round" strokeLinejoin="round"/></svg>
      </div>;})}
  </div>;

const Cover:React.FC<{p:SceneProps}>=({p})=><AbsoluteFill style={{background:PAPER}}>
  <Brand color={INK}/>
  <div style={{position:"absolute",top:338,left:0,right:0,display:"flex",justifyContent:"center"}}><div style={{fontFamily:ZH,fontSize:28,color:INK,border:`2px solid ${RED}`,borderRadius:40,padding:"6px 26px",letterSpacing:3}}>教材精读 · 点菜</div></div>
  <div style={{position:"absolute",top:690,left:0,right:0,textAlign:"center",fontFamily:ZH,fontWeight:900,fontSize:150,color:INK}}>{p.cover[0]}</div>
  <div style={{position:"absolute",top:900,left:0,right:0,textAlign:"center",fontFamily:ZH,fontWeight:900,fontSize:150,color:RED}}>{p.cover[1]}</div>
  <div style={{position:"absolute",top:1290,left:90,width:560,height:300,background:"#fff",borderTop:`26px solid ${RED}`,borderRadius:10,transform:"rotate(-4deg)",boxShadow:"0 18px 40px rgba(60,30,10,.15)",
    backgroundImage:`repeating-linear-gradient(180deg, transparent 0 58px, ${LINE} 58px 61px)`}}/>
</AbsoluteFill>;

const Main:React.FC<{p:SceneProps;t:number}>=({p,t})=>{const m=p.marks,k=p.ik;const i=curIdx(t,m,k,5);const x=i>=0?p.data.items[i]:undefined;
  return <AbsoluteFill style={{background:PAPER}}>
    <Brand color={INK}/>
    <Pad items={p.data.items} m={m} t={t} k={k} top={360}/>
    {x&&<div style={{position:"absolute",top:1000,left:110,right:110,textAlign:"center",opacity:ease(t,m[`${k}${i}`],m[`${k}${i}`]+0.3)}}>
      <div style={{fontFamily:VI,fontSize:x.vi.length>13?88:110,color:INK,lineHeight:1.3}}>{x.vi}</div>
      <div style={{fontFamily:ZH,fontWeight:900,fontSize:64,color:RED}}>{x.zh}</div></div>}
    {x&&<div style={{position:"absolute",top:1260,left:150,width:780}}><Follow t={t} m={m} k={`${k}${i}`} fg={RED} track="rgba(0,0,0,.08)" muted={MUTE} label={`${i+1} / 5`}/></div>}
  </AbsoluteFill>;};

export const Scene:React.FC<SceneProps>=(p)=>{const f=useCurrentFrame(),{fps}=useVideoConfig(),t=f/fps;const S=(id:string)=>sceneOf(p,id);
  return <SeriesCtx.Provider value={VI_SERIES}><AbsoluteFill style={{background:PAPER}}>
    <Track p={p}/>
    <VLayer s={S("cover")} t={t} first><Cover p={p}/></VLayer>
    <VLayer s={S("main")} t={t} desk={{desk:"#7a5236",deskDark:"#3e2a1c",book:"#a33a2a"}}><Main p={p} t={t}/></VLayer>
    <VLayer s={S("book")} t={t} desk={{desk:"#7a5236",deskDark:"#3e2a1c",book:"#a33a2a"}}><BookCart p={p} t={t} claim={p.data.claim} hand={p.data.hand} bg={PAPER} ink={INK} accent={RED}/></VLayer>
    <VLayer s={S("end")} t={t}><Outro p={p} t={t} bg={`radial-gradient(ellipse at 50% 35%, #e0644f 0%, ${RED} 45%, #7d2416 100%)`} accent="#ffe2b8"/></VLayer>
    <Mascot p={p}/>
  </AbsoluteFill></SeriesCtx.Provider>;};
export const calculateMetadata=(({props}:{props:SceneProps})=>({durationInFrames:props.totalFrames,fps:props.fps,width:1080,height:1920})) as any;
void interpolate;void cl;
