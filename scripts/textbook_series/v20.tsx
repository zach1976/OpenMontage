// 越 20 方位：一张蓝图纸。每个方位词画一张小平面图 —— 咖啡店贴着银行、餐厅隔着马路对着酒店、
// 一栋楼的楼上楼下、「我」周围一圈附近 —— 红色大头针扎在旁白说的那个地方。吉祥物站右下。
import React from "react";
import {AbsoluteFill, useCurrentFrame, useVideoConfig, spring} from "remotion";
import {Brand, Track, ZH, VI, VI_SERIES, SeriesCtx, ease, sceneOf} from "./Common";
import {VLayer, Mascot, Outro, BookCart, Follow, curIdx, KitProps} from "./VKit";

type It={vi:string;zh:string};
export type SceneProps=KitProps&{data:{items:It[];claim:string;hand:boolean}};
const BLUE="#1d3557",LINE="#a8dadc",PIN="#e63946",PAPER="#f1faee",MUTE="rgba(168,218,220,.55)";
const GRID=`linear-gradient(rgba(168,218,220,.13) 2px, transparent 2px), linear-gradient(90deg, rgba(168,218,220,.13) 2px, transparent 2px)`;

const Box:React.FC<{x:number;y:number;w:number;h:number;label:string;hot?:boolean}>=({x,y,w,h,label,hot})=>
  <div style={{position:"absolute",left:x,top:y,width:w,height:h,border:`5px solid ${hot?PIN:LINE}`,background:hot?"rgba(230,57,70,.16)":"rgba(168,218,220,.06)",borderRadius:10,display:"flex",alignItems:"center",justifyContent:"center",fontFamily:ZH,fontWeight:900,fontSize:46,color:hot?PAPER:LINE}}>{label}</div>;
const Pin:React.FC<{x:number;y:number;s:number}>=({x,y,s})=><svg width="70" height="96" viewBox="0 0 70 96" style={{position:"absolute",left:x-35,top:y-96-(1-s)*120,opacity:Math.min(1,s*1.5)}}><path d="M35 94 C35 94 4 52 4 34 A31 31 0 0 1 66 34 C66 52 35 94 35 94Z" fill={PIN}/><circle cx="35" cy="34" r="12" fill={PAPER}/></svg>;
const Road:React.FC<{y:number}>=({y})=><div style={{position:"absolute",left:60,right:60,top:y,height:90,background:"rgba(168,218,220,.12)"}}><div style={{position:"absolute",left:0,right:0,top:42,height:6,backgroundImage:`repeating-linear-gradient(90deg, ${LINE} 0 40px, transparent 40px 70px)`}}/></div>;

// 五张平面图，大头针扎在旁白说的那个地方
const Plan:React.FC<{i:number;s:number}>=({i,s})=>{
  if(i===0)return <><Box x={130} y={170} w={380} h={300} label="银行"/><Box x={530} y={170} w={380} h={300} label="咖啡店" hot/><Pin x={720} y={200} s={s}/></>;
  if(i===1)return <><Box x={300} y={40} w={440} h={210} label="酒店"/><Road y={280}/><Box x={300} y={400} w={440} h={210} label="餐厅" hot/><Pin x={520} y={430} s={s}/></>;
  if(i===2||i===3){const up=i===2;return <><div style={{position:"absolute",left:300,top:30,width:440,height:0,borderLeft:"230px solid transparent",borderRight:"230px solid transparent",borderBottom:`90px solid ${LINE}`,marginLeft:-10,opacity:.6}}/>
    <Box x={300} y={130} w={440} h={230} label="楼上 · 餐厅" hot={up}/><Box x={300} y={370} w={440} h={230} label="楼下 · 超市" hot={!up}/><Pin x={520} y={up?160:400} s={s}/></>;}
  return <><div style={{position:"absolute",left:300,top:80,width:440,height:440,borderRadius:"50%",border:`5px dashed ${PIN}`,opacity:s}}/>
    <div style={{position:"absolute",left:480,top:265,width:80,height:80,borderRadius:"50%",background:LINE,color:BLUE,fontFamily:ZH,fontWeight:900,fontSize:40,display:"flex",alignItems:"center",justifyContent:"center"}}>我</div>
    <Box x={590} y={140} w={130} h={130} label="" hot/><div style={{position:"absolute",left:575,top:290,width:160,textAlign:"center",fontFamily:ZH,fontWeight:900,fontSize:34,color:PAPER}}>便利店</div><Pin x={655} y={160} s={s}/></>;
};

const Cover:React.FC<{p:SceneProps;t:number}>=({p,t})=><AbsoluteFill style={{background:BLUE,backgroundImage:GRID,backgroundSize:"60px 60px"}}>
  <Brand color={PAPER}/>
  <div style={{position:"absolute",top:338,left:0,right:0,display:"flex",justifyContent:"center"}}><div style={{fontFamily:ZH,fontSize:28,color:PAPER,border:`2px solid ${PIN}`,borderRadius:40,padding:"6px 26px",letterSpacing:3}}>教材精读 · 方位</div></div>
  <div style={{position:"absolute",top:690,left:0,right:0,textAlign:"center",fontFamily:ZH,fontWeight:900,fontSize:150,color:PAPER}}>{p.cover[0]}</div>
  <div style={{position:"absolute",top:900,left:0,right:0,textAlign:"center",fontFamily:ZH,fontWeight:900,fontSize:150,color:PIN}}>{p.cover[1]}</div>
  <div style={{position:"absolute",top:1250,left:420,width:600,height:500}}><Box x={0} y={60} w={250} h={200} label="银行"/><Box x={270} y={60} w={250} h={200} label="咖啡" hot/><Pin x={395} y={90} s={1}/></div>
  {void t}
</AbsoluteFill>;

const Main:React.FC<{p:SceneProps;t:number}>=({p,t})=>{const f=useCurrentFrame();const m=p.marks,k=p.ik;const i=curIdx(t,m,k,5);const x=i>=0?p.data.items[i]:undefined;
  const s=i>=0?spring({frame:f-Math.round((m[`${k}${i}`]+0.5)*p.fps),fps:p.fps,config:{damping:9}}):0;
  return <AbsoluteFill style={{background:BLUE,backgroundImage:GRID,backgroundSize:"60px 60px"}}>
    <Brand color={PAPER}/>
    {i>=0&&<div key={i} style={{position:"absolute",top:340,left:0,width:1080,height:640,opacity:ease(t,m[`${k}${i}`],m[`${k}${i}`]+0.3)}}><Plan i={i} s={s}/></div>}
    {x&&<div style={{position:"absolute",top:990,left:70,right:70,textAlign:"center",opacity:ease(t,m[`${k}${i}`],m[`${k}${i}`]+0.3)}}>
      <div style={{fontFamily:VI,fontSize:x.vi.length>20?68:104,color:PAPER,lineHeight:1.3}}>{x.vi}</div>
      <div style={{fontFamily:ZH,fontWeight:900,fontSize:58,color:PIN,marginTop:4}}>{x.zh}</div></div>}
    {x&&<div style={{position:"absolute",top:1290,left:150,width:780}}><Follow t={t} m={m} k={`${k}${i}`} fg={PIN} track="rgba(255,255,255,.12)" muted={MUTE} label={`${i+1} / 5`}/></div>}
  </AbsoluteFill>;};

export const Scene:React.FC<SceneProps>=(p)=>{const f=useCurrentFrame(),{fps}=useVideoConfig(),t=f/fps;const S=(id:string)=>sceneOf(p,id);
  const desk={desk:"#6d7f8f",deskDark:"#323d48",book:"#e63946"};
  return <SeriesCtx.Provider value={VI_SERIES}><AbsoluteFill style={{background:BLUE}}>
    <Track p={p}/>
    <VLayer s={S("cover")} t={t} first><Cover p={p} t={t}/></VLayer>
    <VLayer s={S("main")} t={t} desk={desk}><Main p={p} t={t}/></VLayer>
    <VLayer s={S("book")} t={t} desk={desk}><BookCart p={p} t={t} claim={p.data.claim} hand={p.data.hand} bg={PAPER} ink={BLUE} accent={PIN}/></VLayer>
    <VLayer s={S("end")} t={t}><Outro p={p} t={t} bg={`radial-gradient(ellipse at 50% 35%, #2f5480 0%, ${BLUE} 75%)`} accent={LINE}/></VLayer>
    <Mascot p={p}/>
  </AbsoluteFill></SeriesCtx.Provider>;};
export const calculateMetadata=(({props}:{props:SceneProps})=>({durationInFrames:props.totalFrames,fps:props.fps,width:1080,height:1920})) as any;
