// 越南语教材带货 16–25（2026-12-18）共用的三样：场景层（书桌外壳，不贴教材拍立得）、吉祥物、规范片尾。
// 规则来源：2026-12-18 用户指令 —— 每条都有会动的越南女孩吉祥物（不挡教学内容）；
// 片尾只许 app 图标 + 越南语千词 + 在越南生活够用了，不加口号、不加书、不加第二个 app。
// 各集的创意组件（版式 / 配色 / 动效）不放这里，在各自的 vNN.tsx 里从零写。
import React from "react";
import {AbsoluteFill, Img, staticFile, spring, interpolate, useCurrentFrame} from "remotion";
import {BaseProps, SceneT, Desk, DeskCtx, Brand, ZH, cl, ease, sceneOf} from "./Common";

export type Spot={cx:number;bottom:number;h:number;flip?:boolean};
export type Cue={at:number;pose:string;spot:Spot;enter:boolean};
export type KitProps=BaseProps&{ik:string;mascot:Record<string,number>;mascotPlan:Cue[];outro:{brand:string;line:string;icon:string;audio:string}};

/* 场景层：淡入淡出；正文套书桌（纸 = 原场景缩 0.9），封面（第一帧）和片尾不套 */
export const VLayer:React.FC<{s:SceneT;t:number;first?:boolean;desk?:{desk:string;deskDark:string;book:string};children:React.ReactNode}>=({s,t,first,desk,children})=>{
  if(t<s.start-0.01||t>=s.end+0.3)return null;
  const o=Math.min(first?1:interpolate(t,[s.start,s.start+0.27],[0,1],cl),interpolate(t,[s.end,s.end+0.27],[1,0],cl));
  if(s.id==="cover"||s.id==="end")return <AbsoluteFill style={{opacity:o}}>{children}</AbsoluteFill>;
  const body=<Desk snap={false}>{children}</Desk>;
  return <AbsoluteFill style={{opacity:o}}>{desk?<DeskCtx.Provider value={desk}>{body}</DeskCtx.Provider>:body}</AbsoluteFill>;
};

/* 吉祥物：姿势表（mascotPlan）由 build 脚本按旁白时间排好 ——
   讲中文意思时指着词、越南语播放时侧耳听、跟读空档时张嘴领读、讲教材时托腮靠书、片尾叉手问好。
   enter=true 的那一拍从下面弹簧弹上来；同一场景里换姿势只压一下。待机时上下浮动 + 呼吸。 */
export const Mascot:React.FC<{p:KitProps}>=({p})=>{
  const f=useCurrentFrame(),t=f/p.fps;const ar=p.mascot,plan=p.mascotPlan;
  if(!ar||!plan||!plan.length)return null;
  let i=0;for(let k=0;k<plan.length;k++)if(t>=plan[k].at)i=k;
  const c=plan[i];let e=i;while(e>0&&!plan[e].enter)e--;const enterAt=plan[e].at;
  const pose=ar[c.pose]?c.pose:"chin";const s=c.spot;
  const inS=enterAt===0?1:spring({frame:f-Math.round(enterAt*p.fps),fps:p.fps,config:{damping:11,stiffness:120}});
  const sw=f-Math.round(c.at*p.fps);const pop=sw>=0&&sw<12&&c.at!==enterAt?1-Math.sin((sw/12)*Math.PI)*0.07:1;
  const bob=Math.sin(t*Math.PI*1.1)*6,rot=Math.sin(t*Math.PI*0.9)*(pose==="wave"?2.4:1.4);
  const breathe=1+Math.sin(t*Math.PI*0.8)*0.012;
  const hh=s.h*(pose==="chin"?0.8:1),w=hh*ar[pose];
  return <div style={{position:"absolute",left:s.cx-w/2,top:s.bottom-hh,width:w,transform:`translateY(${(1-inS)*460+bob}px) rotate(${rot}deg)`,transformOrigin:"50% 100%"}}>
    <div style={{position:"absolute",left:"15%",width:"70%",bottom:-10,height:34,borderRadius:"50%",background:"rgba(0,0,0,.28)",filter:"blur(10px)"}}/>
    <Img src={staticFile(`mascot/${pose}.png`)} style={{width:"100%",display:"block",transform:`scale(${(s.flip?-1:1)*breathe*(2-pop)}, ${breathe*pop})`,transformOrigin:"50% 100%",filter:"drop-shadow(0 10px 22px rgba(0,0,0,.35))"}}/>
  </div>;
};

/* 规范片尾：只有 app 图标 + 越南语千词 + 在越南生活够用了（画面与口播一字不差） */
export const Outro:React.FC<{p:KitProps;t:number;bg:string;accent:string;ink?:string}>=({p,t,bg,accent,ink="#fff"})=>{
  const s=sceneOf(p,"end");const a=ease(t,s.start,s.start+0.45),b=ease(t,s.start+0.25,s.start+0.7);
  return <AbsoluteFill style={{background:bg}}>
    <div style={{position:"absolute",top:330,left:0,right:0,display:"flex",justifyContent:"center",opacity:a,transform:`scale(${0.85+0.15*a})`}}>
      <Img src={staticFile(p.outro.icon)} style={{width:300,height:300,borderRadius:68,border:`5px solid ${accent}`,boxShadow:"0 24px 60px rgba(0,0,0,.35)"}}/></div>
    <div style={{position:"absolute",top:700,left:0,right:0,textAlign:"center",fontFamily:ZH,fontWeight:900,fontSize:120,color:ink,opacity:a}}>{p.outro.brand}</div>
    <div style={{position:"absolute",top:880,left:0,right:0,textAlign:"center",fontFamily:ZH,fontWeight:800,fontSize:64,letterSpacing:6,color:accent,opacity:b,transform:`translateY(${(1-b)*24}px)`}}>{p.outro.line}</div>
  </AbsoluteFill>;
};

/* 教材 + 小黄车：画面跟旁白走 —— 先说教材（书 + 一句可核实的说法），再说小黄车（箭头指左下角） */
export const BookCart:React.FC<{p:BaseProps;t:number;claim:string;bg:string;ink:string;accent:string;hand?:boolean}>=({p,t,claim,bg,ink,accent,hand})=>{
  const s=sceneOf(p,"book");const up=ease(t,s.start,s.start+0.6);const cta=p.marks.cta;const c=ease(t,cta-0.1,cta+0.35);
  const bob=Math.sin(t*6)*14;
  return <AbsoluteFill style={{background:bg}}>
    <Brand color={ink}/>
    <div style={{position:"absolute",top:360,left:0,right:0,textAlign:"center",fontFamily:ZH,fontWeight:900,fontSize:72,color:ink}}>《基础越南语》<span style={{color:accent}}>1–4 册</span></div>
    <div style={{position:"absolute",top:500+(1-up)*60,left:0,right:0,display:"flex",justifyContent:"center",gap:36,opacity:up}}>
      <div style={{width:hand?440:560,height:(hand?440:560)*816/900,borderRadius:14,overflow:"hidden",boxShadow:"0 24px 60px rgba(0,0,0,.25)"}}><Img src={staticFile("img/books.png")} style={{width:"100%",height:"100%",objectFit:"cover"}}/></div>
      {hand&&<div style={{width:300,height:399,borderRadius:14,overflow:"hidden",boxShadow:"0 24px 60px rgba(0,0,0,.25)"}}><Img src={staticFile("img/handbook.png")} style={{width:"100%",height:"100%",objectFit:"cover"}}/></div>}
    </div>
    <div style={{position:"absolute",top:hand?960:1040,left:60,right:60,textAlign:"center",whiteSpace:"pre-line",lineHeight:1.35,fontFamily:ZH,fontWeight:900,fontSize:48,color:ink,opacity:ease(t,s.start+0.7,s.start+1.1)*(1-c*0.6)}}>{claim}</div>
    <div style={{position:"absolute",top:1210,left:0,right:0,textAlign:"center",fontFamily:ZH,fontWeight:900,fontSize:84,color:ink,opacity:c,transform:`translateY(${(1-c)*40}px)`}}>点左下角<span style={{color:"#e8a400"}}>小黄车</span></div>
    <svg style={{position:"absolute",left:120,top:1345+bob,opacity:c}} width="220" height="200" viewBox="0 0 220 200"><path d="M200 10 Q 120 40 50 150" stroke="#e8a400" strokeWidth="14" fill="none" strokeLinecap="round"/><path d="M28 112 L 44 170 L 98 150" stroke="#e8a400" strokeWidth="14" fill="none" strokeLinecap="round" strokeLinejoin="round"/></svg>
  </AbsoluteFill>;
};

/* 跟读状态条（各集换色）：听两遍 → 你来读 */
export const Follow:React.FC<{t:number;m:Record<string,number>;k:string;fg:string;track:string;muted:string;label?:string;font?:number}>=({t,m,k,fg,track,muted,label,font=40})=>{
  const f=m[`${k}_f`],e=m[`${k}_e`];const listening=t<f;const prog=interpolate(t,[f,e],[0,1],cl);
  return <div><div style={{display:"flex",justifyContent:"space-between",fontFamily:ZH,fontWeight:800,fontSize:font,color:listening?muted:fg}}><span>{listening?"听两遍":"你来读"}</span><span style={{color:muted}}>{label}</span></div>
  <div style={{marginTop:10,height:12,borderRadius:8,background:track}}><div style={{height:12,borderRadius:8,width:`${prog*100}%`,background:fg}}/></div></div>;
};

/* 当前讲到第几条（按 marks 里的 key{i}） */
export const curIdx=(t:number,m:Record<string,number>,key:string,n:number)=>{let r=-1;for(let i=0;i<n;i++)if(m[`${key}${i}`]!==undefined&&t>=m[`${key}${i}`])r=i;return r;};
