// 越 19 问时间：一只大钟。问「几点了」时指针乱转；问开门、关门时钟顶挂出「开门 / 关门」的牌子，指针拨到那个钟点；
// 「早上八点」出太阳；「再等十分钟」分针扫出一块十分钟的扇形。吉祥物站左下（镜像，往右上指钟）。
import React from "react";
import {AbsoluteFill, useCurrentFrame, useVideoConfig, interpolate} from "remotion";
import {Brand, Track, ZH, VI, VI_SERIES, SeriesCtx, ease, sceneOf, cl} from "./Common";
import {VLayer, Mascot, Outro, BookCart, Follow, curIdx, KitProps} from "./VKit";

type It={vi:string;zh:string};
export type SceneProps=KitProps&{data:{items:It[];claim:string;hand:boolean}};
const NAVY="#14213d",CREAM="#fefae0",ORG="#fca311",MUTE="rgba(254,250,224,.45)";
// 每句对应的钟点（时, 分）与钟顶的牌子
const AT:[number,number][]=[[0,0],[8,0],[22,0],[8,0],[8,10]];
const SIGN=["几点了？","银行 · 开门","店 · 关门","早上八点","再等 10 分钟"];

const Clock:React.FC<{cx:number;cy:number;r:number;hh:number;mm:number;wedge?:number;spin?:boolean;t:number;sun?:number}>=({cx,cy,r,hh,mm,wedge=0,spin,t,sun=0})=>{
  const ma=spin?t*720:mm*6,ha=spin?t*90:(hh%12)*30+mm*0.5;
  const pt=(a:number,l:number)=>[cx+Math.sin(a*Math.PI/180)*l,cy-Math.cos(a*Math.PI/180)*l];
  const w1=pt(0,r*0.86),w2=pt(wedge*6,r*0.86);
  return <svg width={1080} height={cy+r+40} style={{position:"absolute",left:0,top:0}}>
    {sun>0&&<g opacity={sun}><circle cx={cx+r*1.2} cy={cy-r*0.9} r={70} fill={ORG}/>{Array.from({length:10}).map((_,j)=>{const [a,b]=pt(j*36+t*30,0);const q=(x:number)=>[cx+r*1.2+Math.sin((j*36+t*30)*Math.PI/180)*x,cy-r*0.9-Math.cos((j*36+t*30)*Math.PI/180)*x];void a;void b;const [x1,y1]=q(90),[x2,y2]=q(120);return <line key={j} x1={x1} y1={y1} x2={x2} y2={y2} stroke={ORG} strokeWidth={10} strokeLinecap="round"/>;})}</g>}
    <circle cx={cx} cy={cy} r={r} fill={CREAM} stroke={ORG} strokeWidth={14}/>
    {wedge>0&&<path d={`M${cx} ${cy} L${w1[0]} ${w1[1]} A${r*0.86} ${r*0.86} 0 0 1 ${w2[0]} ${w2[1]} Z`} fill="rgba(252,163,17,.45)"/>}
    {Array.from({length:12}).map((_,j)=>{const [x1,y1]=pt(j*30,r*0.88),[x2,y2]=pt(j*30,r*(j%3?0.8:0.72));return <line key={j} x1={x1} y1={y1} x2={x2} y2={y2} stroke={NAVY} strokeWidth={j%3?6:12} strokeLinecap="round"/>;})}
    <line x1={cx} y1={cy} x2={pt(ha,r*0.5)[0]} y2={pt(ha,r*0.5)[1]} stroke={NAVY} strokeWidth={20} strokeLinecap="round"/>
    <line x1={cx} y1={cy} x2={pt(ma,r*0.78)[0]} y2={pt(ma,r*0.78)[1]} stroke={ORG} strokeWidth={12} strokeLinecap="round"/>
    <circle cx={cx} cy={cy} r={18} fill={NAVY}/>
  </svg>;};

const Cover:React.FC<{p:SceneProps;t:number}>=({p,t})=><AbsoluteFill style={{background:NAVY}}>
  <Brand color={CREAM}/>
  <div style={{position:"absolute",top:338,left:0,right:0,display:"flex",justifyContent:"center"}}><div style={{fontFamily:ZH,fontSize:28,color:CREAM,border:`2px solid ${ORG}`,borderRadius:40,padding:"6px 26px",letterSpacing:3}}>教材精读 · 时间</div></div>
  <div style={{position:"absolute",top:690,left:0,right:0,textAlign:"center",fontFamily:ZH,fontWeight:900,fontSize:150,color:CREAM}}>{p.cover[0]}</div>
  <div style={{position:"absolute",top:900,left:0,right:0,textAlign:"center",fontFamily:ZH,fontWeight:900,fontSize:150,color:ORG}}>{p.cover[1]}</div>
  <div style={{position:"absolute",top:1170,left:0,width:1080,height:500}}><Clock cx={380} cy={230} r={200} hh={8} mm={10} wedge={10} t={t}/></div>
</AbsoluteFill>;

const Main:React.FC<{p:SceneProps;t:number}>=({p,t})=>{const m=p.marks,k=p.ik;const i=curIdx(t,m,k,5);const x=i>=0?p.data.items[i]:undefined;
  const a=i>=0?ease(t,m[`${k}${i}`],m[`${k}${i}`]+0.8):1;const prev=i>0?AT[i-1]:[0,0];const cur=i>=0?AT[i]:[0,0];
  const tot=(h:number,mi:number)=>h*60+mi;const now=tot(prev[0],prev[1])+(tot(cur[0],cur[1])-tot(prev[0],prev[1]))*a;
  const wedge=i===4?interpolate(t,[m[`${k}4`]+0.2,m[`${k}4`]+1.4],[0,10],cl):0;
  return <AbsoluteFill style={{background:NAVY}}>
    <Brand color={CREAM}/>
    {i>=0&&<div style={{position:"absolute",top:340,left:0,right:0,display:"flex",justifyContent:"center",opacity:ease(t,m[`${k}${i}`],m[`${k}${i}`]+0.3)}}>
      <div style={{fontFamily:ZH,fontWeight:900,fontSize:44,color:NAVY,background:i===2?"#e76f51":ORG,borderRadius:16,padding:"8px 34px"}}>{SIGN[i]}</div></div>}
    <div style={{position:"absolute",top:300,left:0}}><Clock cx={540} cy={380} r={240} hh={i===4?8:Math.floor(now/60)} mm={i===4?wedge:now%60} wedge={wedge} spin={i===0||i<0} t={t} sun={i===3?a:0}/></div>
    {x&&<div style={{position:"absolute",top:960,left:70,right:70,textAlign:"center",opacity:ease(t,m[`${k}${i}`],m[`${k}${i}`]+0.3)}}>
      <div style={{fontFamily:VI,fontSize:x.vi.length>24?62:x.vi.length>14?74:100,color:CREAM,lineHeight:1.3}}>{x.vi}</div>
      <div style={{fontFamily:ZH,fontWeight:900,fontSize:58,color:ORG,marginTop:6}}>{x.zh}</div></div>}
    {x&&<div style={{position:"absolute",top:1290,left:150,width:780}}><Follow t={t} m={m} k={`${k}${i}`} fg={ORG} track="rgba(255,255,255,.12)" muted={MUTE} label={`${i+1} / 5`}/></div>}
  </AbsoluteFill>;};

export const Scene:React.FC<SceneProps>=(p)=>{const f=useCurrentFrame(),{fps}=useVideoConfig(),t=f/fps;const S=(id:string)=>sceneOf(p,id);
  const desk={desk:"#8a7356",deskDark:"#433522",book:"#14213d"};
  return <SeriesCtx.Provider value={VI_SERIES}><AbsoluteFill style={{background:NAVY}}>
    <Track p={p}/>
    <VLayer s={S("cover")} t={t} first><Cover p={p} t={t}/></VLayer>
    <VLayer s={S("main")} t={t} desk={desk}><Main p={p} t={t}/></VLayer>
    <VLayer s={S("book")} t={t} desk={desk}><BookCart p={p} t={t} claim={p.data.claim} hand={p.data.hand} bg={CREAM} ink={NAVY} accent="#e07a00"/></VLayer>
    <VLayer s={S("end")} t={t}><Outro p={p} t={t} bg={`radial-gradient(ellipse at 50% 35%, #243b6b 0%, ${NAVY} 75%)`} accent={ORG}/></VLayer>
    <Mascot p={p}/>
  </AbsoluteFill></SeriesCtx.Provider>;};
export const calculateMetadata=(({props}:{props:SceneProps})=>({durationInFrames:props.totalFrames,fps:props.fps,width:1080,height:1920})) as any;
