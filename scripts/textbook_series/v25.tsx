// 越 25 酸甜苦辣咸：一只五色味道转盘。讲哪个味道，转盘就转到哪一格停在顶上的指针下，
// 中心那块写这一格的越南语，下面是中文和旁白里打的比方（柠檬 / 奶茶 / 药 / 辣椒 / 鱼露）。吉祥物站左下。
import React from "react";
import {AbsoluteFill, useCurrentFrame, useVideoConfig, interpolate} from "remotion";
import {Brand, Track, ZH, VI, VI_SERIES, SeriesCtx, ease, sceneOf} from "./Common";
import {VLayer, Mascot, Outro, BookCart, Follow, curIdx, KitProps} from "./VKit";

type It={vi:string;zh:string};
export type SceneProps=KitProps&{data:{items:It[];claim:string;hand:boolean}};
const BG="#231f20",CREAM="#fff4e0",MUTE="rgba(255,244,224,.45)";
const COL=["#f4d03f","#f78fb3","#6d4c41","#e53935","#4fa3d1"];
const CH=["酸","甜","苦","辣","咸"],LIKE=["像柠檬","像奶茶","像药","像辣椒","像鱼露"];

const Wheel:React.FC<{r:number;rot:number;hot:number}>=({r,rot,hot})=>{const seg=(j:number)=>{const a0=(j*72-36)*Math.PI/180,a1=(j*72+36)*Math.PI/180;
  const p=(a:number,l:number)=>`${r+Math.sin(a)*l} ${r-Math.cos(a)*l}`;return `M${r} ${r} L${p(a0,r)} A${r} ${r} 0 0 1 ${p(a1,r)} Z`;};
  return <svg width={2*r} height={2*r} style={{transform:`rotate(${rot}deg)`}}>
    {COL.map((c,j)=><g key={j}><path d={seg(j)} fill={c} opacity={hot<0||j===hot?1:.45} stroke={BG} strokeWidth={8}/>
      <text x={r+Math.sin(j*72*Math.PI/180)*r*0.72} y={r-Math.cos(j*72*Math.PI/180)*r*0.72+30} textAnchor="middle" fontFamily={ZH} fontWeight={900} fontSize={r*0.28} fill={j===2?CREAM:BG} transform={`rotate(${j*72} ${r+Math.sin(j*72*Math.PI/180)*r*0.72} ${r-Math.cos(j*72*Math.PI/180)*r*0.72})`}>{CH[j]}</text></g>)}
  </svg>;};

const Cover:React.FC<{p:SceneProps;t:number}>=({p,t})=><AbsoluteFill style={{background:BG}}>
  <Brand color={CREAM}/>
  <div style={{position:"absolute",top:338,left:0,right:0,display:"flex",justifyContent:"center"}}><div style={{fontFamily:ZH,fontSize:28,color:CREAM,border:`2px solid ${COL[0]}`,borderRadius:40,padding:"6px 26px",letterSpacing:3}}>教材精读 · 味道</div></div>
  <div style={{position:"absolute",top:690,left:0,right:0,textAlign:"center",fontFamily:ZH,fontWeight:900,fontSize:150,color:CREAM}}>{p.cover[0]}</div>
  <div style={{position:"absolute",top:900,left:0,right:0,display:"flex",justifyContent:"center",fontFamily:ZH,fontWeight:900,fontSize:150}}>{CH.map((c,j)=><span key={j} style={{color:COL[j]==="#6d4c41"?"#a1887f":COL[j]}}>{c}</span>)}</div>
  <div style={{position:"absolute",top:1240,left:-130,opacity:.95}}><Wheel r={230} rot={t*20} hot={-1}/></div>
</AbsoluteFill>;

const Main:React.FC<{p:SceneProps;t:number}>=({p,t})=>{const m=p.marks,k=p.ik;const i=curIdx(t,m,k,5);const x=i>=0?p.data.items[i]:undefined;
  const a=i>=0?ease(t,m[`${k}${i}`],m[`${k}${i}`]+0.9):0;const from=i>0?-(i-1)*72:0,to=i>=0?-i*72:0;const rot=i<0?(t*15)%360:interpolate(a,[0,1],[from,to])-(i===0?360*(1-a):0);
  return <AbsoluteFill style={{background:BG}}>
    <Brand color={CREAM}/>
    <svg width="80" height="70" viewBox="0 0 80 70" style={{position:"absolute",left:500,top:335}}><path d="M40 66 L6 6 L74 6 Z" fill={CREAM}/></svg>
    <div style={{position:"absolute",top:390,left:240}}><Wheel r={300} rot={rot} hot={i}/></div>
    <div style={{position:"absolute",top:560,left:410,width:260,height:260,borderRadius:"50%",background:BG,border:`8px solid ${CREAM}`,display:"flex",alignItems:"center",justifyContent:"center"}}>
      {x&&<div style={{fontFamily:VI,fontSize:x.vi.length>5?54:72,color:CREAM,opacity:a,textAlign:"center",lineHeight:1.2}}>{x.vi}</div>}</div>
    {x&&<div style={{position:"absolute",top:1020,left:0,right:0,textAlign:"center",opacity:a}}>
      <span style={{fontFamily:ZH,fontWeight:900,fontSize:110,color:COL[i]==="#6d4c41"?"#bcaaa4":COL[i]}}>{x.zh}</span>
      <span style={{fontFamily:ZH,fontWeight:800,fontSize:54,color:MUTE,marginLeft:26}}>{LIKE[i]}</span></div>}
    {x&&<div style={{position:"absolute",top:1220,left:150,width:780}}><Follow t={t} m={m} k={`${k}${i}`} fg={COL[i]==="#6d4c41"?"#bcaaa4":COL[i]} track="rgba(255,255,255,.12)" muted={MUTE} label={`${i+1} / 5`}/></div>}
  </AbsoluteFill>;};

export const Scene:React.FC<SceneProps>=(p)=>{const f=useCurrentFrame(),{fps}=useVideoConfig(),t=f/fps;const S=(id:string)=>sceneOf(p,id);
  const desk={desk:"#8d6e63",deskDark:"#3e2723",book:"#e53935"};
  return <SeriesCtx.Provider value={VI_SERIES}><AbsoluteFill style={{background:BG}}>
    <Track p={p}/>
    <VLayer s={S("cover")} t={t} first><Cover p={p} t={t}/></VLayer>
    <VLayer s={S("main")} t={t} desk={desk}><Main p={p} t={t}/></VLayer>
    <VLayer s={S("book")} t={t} desk={desk}><BookCart p={p} t={t} claim={p.data.claim} hand={p.data.hand} bg={CREAM} ink={BG} accent="#e53935"/></VLayer>
    <VLayer s={S("end")} t={t}><Outro p={p} t={t} bg={`radial-gradient(ellipse at 50% 35%, #3a3335 0%, ${BG} 75%)`} accent={COL[0]}/></VLayer>
    <Mascot p={p}/>
  </AbsoluteFill></SeriesCtx.Provider>;};
export const calculateMetadata=(({props}:{props:SceneProps})=>({durationInFrames:props.totalFrames,fps:props.fps,width:1080,height:1920})) as any;
