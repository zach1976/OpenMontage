// 越 18 换钱：机场换汇柜台上方那块黑底琥珀色的电子牌。五行就是五个词，讲到哪行，那行翻牌亮起；
// 牌子下面大字是正在学的这一句。吉祥物站右下（牌子和跟读条都在她上方）。
import React from "react";
import {AbsoluteFill, useCurrentFrame, useVideoConfig} from "remotion";
import {Brand, Track, ZH, VI, VI_SERIES, SeriesCtx, ease, sceneOf} from "./Common";
import {VLayer, Mascot, Outro, BookCart, Follow, curIdx, KitProps} from "./VKit";

type It={vi:string;zh:string};
export type SceneProps=KitProps&{data:{items:It[];claim:string;hand:boolean}};
const BLK="#0e0f12",AMB="#ffb000",GRNL="#39ff88",DIM="rgba(255,176,0,.28)",TXT="#f4efe4";
const SYM=["⇄","¥","%","₫","▭"];

const Row:React.FC<{x:It;j:number;on:boolean;done:boolean;flip:number}>=({x,j,on,done,flip})=>
  <div style={{height:112,display:"flex",alignItems:"center",gap:24,padding:"0 26px",borderBottom:"2px solid #23252b",background:on?"rgba(255,176,0,.10)":"transparent",transform:`perspective(800px) rotateX(${(1-flip)*80}deg)`}}>
    <span style={{width:64,height:64,borderRadius:12,border:`3px solid ${on?AMB:DIM}`,color:on?AMB:DIM,fontFamily:VI,fontSize:38,display:"flex",alignItems:"center",justifyContent:"center"}}>{SYM[j]}</span>
    <span style={{fontFamily:ZH,fontWeight:800,fontSize:38,color:on||done?AMB:DIM,width:250,letterSpacing:2}}>{x.zh}</span>
    <span style={{fontFamily:VI,fontSize:x.vi.length>20?25:38,color:on?GRNL:done?"rgba(57,255,136,.55)":"rgba(255,255,255,.12)",flex:1,textAlign:"right",textShadow:on?`0 0 14px ${GRNL}`:"none"}}>{done||on?x.vi:"• • • • •"}</span>
  </div>;

const Cover:React.FC<{p:SceneProps}>=({p})=><AbsoluteFill style={{background:BLK}}>
  <Brand color={AMB}/>
  <div style={{position:"absolute",top:338,left:0,right:0,display:"flex",justifyContent:"center"}}><div style={{fontFamily:ZH,fontSize:28,color:AMB,border:`2px solid ${GRNL}`,borderRadius:40,padding:"6px 26px",letterSpacing:3}}>教材精读 · 换钱</div></div>
  <div style={{position:"absolute",top:690,left:0,right:0,textAlign:"center",fontFamily:ZH,fontWeight:900,fontSize:150,color:TXT}}>{p.cover[0]}</div>
  <div style={{position:"absolute",top:900,left:0,right:0,textAlign:"center",fontFamily:ZH,fontWeight:900,fontSize:150,color:AMB,textShadow:`0 0 30px rgba(255,176,0,.5)`}}>{p.cover[1]}</div>
  <div style={{position:"absolute",top:500,left:0,right:0,textAlign:"center",fontFamily:VI,fontSize:110,color:GRNL,textShadow:`0 0 24px ${GRNL}`,letterSpacing:20}}>¥ ⇄ ₫</div>
  {[0,1].map(j=><div key={j} style={{position:"absolute",top:1170,left:j?600:80,width:400,height:4,background:DIM}}/>)}
</AbsoluteFill>;

const Main:React.FC<{p:SceneProps;t:number}>=({p,t})=>{const m=p.marks,k=p.ik;const i=curIdx(t,m,k,5);const x=i>=0?p.data.items[i]:undefined;
  return <AbsoluteFill style={{background:BLK}}>
    <Brand color={AMB}/>
    <div style={{position:"absolute",top:350,left:60,right:60,borderRadius:18,background:"#16171c",border:"4px solid #2b2d34",boxShadow:"inset 0 0 40px rgba(0,0,0,.6)",overflow:"hidden"}}>
      <div style={{display:"flex",justifyContent:"space-between",padding:"14px 26px",fontFamily:ZH,fontWeight:800,fontSize:30,color:AMB,borderBottom:"3px solid #2b2d34"}}><span>换钱 · 付钱</span><span style={{color:GRNL}}>● 营业中</span></div>
      {p.data.items.map((q,j)=><Row key={j} x={q} j={j} on={j===i} done={j<i} flip={j===i?ease(t,m[`${k}${j}`],m[`${k}${j}`]+0.35):1}/>)}
    </div>
    {x&&<div style={{position:"absolute",top:1010,left:70,right:70,textAlign:"center",opacity:ease(t,m[`${k}${i}`],m[`${k}${i}`]+0.3)}}>
      <div style={{fontFamily:VI,fontSize:x.vi.length>20?64:x.vi.length>12?80:104,color:TXT,lineHeight:1.3}}>{x.vi}</div>
      <div style={{fontFamily:ZH,fontWeight:900,fontSize:60,color:AMB,marginTop:6}}>{x.zh}</div></div>}
    {x&&<div style={{position:"absolute",top:1290,left:150,width:780}}><Follow t={t} m={m} k={`${k}${i}`} fg={GRNL} track="rgba(255,255,255,.1)" muted="rgba(255,255,255,.4)" label={`${i+1} / 5`}/></div>}
  </AbsoluteFill>;};

export const Scene:React.FC<SceneProps>=(p)=>{const f=useCurrentFrame(),{fps}=useVideoConfig(),t=f/fps;const S=(id:string)=>sceneOf(p,id);
  const desk={desk:"#5c5f66",deskDark:"#2a2c31",book:"#1f6f52"};
  return <SeriesCtx.Provider value={VI_SERIES}><AbsoluteFill style={{background:BLK}}>
    <Track p={p}/>
    <VLayer s={S("cover")} t={t} first><Cover p={p}/></VLayer>
    <VLayer s={S("main")} t={t} desk={desk}><Main p={p} t={t}/></VLayer>
    <VLayer s={S("book")} t={t} desk={desk}><BookCart p={p} t={t} claim={p.data.claim} hand={p.data.hand} bg="#f4efe4" ink={BLK} accent="#c27c00"/></VLayer>
    <VLayer s={S("end")} t={t}><Outro p={p} t={t} bg={`radial-gradient(ellipse at 50% 35%, #2b2d34 0%, ${BLK} 75%)`} accent={AMB}/></VLayer>
    <Mascot p={p}/>
  </AbsoluteFill></SeriesCtx.Provider>;};
export const calculateMetadata=(({props}:{props:SceneProps})=>({durationInFrames:props.totalFrames,fps:props.fps,width:1080,height:1920})) as any;
