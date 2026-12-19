import React from "react";

/**
 * 逐词跟读（用户 2026-12-08：人物说到哪里，哪里的词要有所区别）。
 * tokens 由构建脚本用 pythainlp 切好；按 sayStart→sayEnd 的时间按字符长度分给每个词。
 * 已念：正常；正在念：色块高亮；未念：变淡。核心词（core=[起,止)）另加下划线。
 * 引擎知识，各集拷贝一份；颜色、字号由各集自己的视觉语言传进来。
 */
export const KaraokeTokens: React.FC<{
  tokens: string[];
  time: number;
  sayStart?: number;
  sayEnd?: number;
  core?: number[];
  ink: string;        // 已念 / 未念的文字色
  accent: string;     // 正在念的色块 & 核心词下划线
  activeInk?: string; // 正在念的文字色
  dim?: number;       // 未念的不透明度
}> = ({ tokens, time, sayStart, sayEnd, core = [-1, -1], ink, accent, activeInk = "#FFFFFF", dim = 0.38 }) => {
  const has = sayStart !== undefined && sayEnd !== undefined && sayEnd > sayStart;
  const weights = tokens.map((t) => Math.max(1, t.trim().length));
  const total = weights.reduce((a, b) => a + b, 0);
  let acc = 0;
  return (
    <>
      {tokens.map((t, i) => {
        const t0 = has ? sayStart! + ((sayEnd! - sayStart!) * acc) / total : 0;
        acc += weights[i];
        const t1 = has ? sayStart! + ((sayEnd! - sayStart!) * acc) / total : 0;
        const state = !has ? 1 : time < t0 ? 0 : time < t1 ? 2 : 1;
        const isCore = i >= core[0] && i < core[1];
        const word = t.replace(/\s+$/, "");
        const space = t.slice(word.length);
        return (
          <React.Fragment key={i}>
            <span
              style={{
                color: state === 2 ? activeInk : ink,
                opacity: state === 0 ? dim : 1,
                background: state === 2 ? accent : "transparent",
                borderRadius: 8,
                padding: "0 3px",
                margin: "0 -3px",
                boxShadow: isCore && state !== 2 ? `inset 0 -5px 0 ${accent}` : "none",
                whiteSpace: "nowrap", // 词内不许断行（Chrome 会把 ดีขึ้น 劈成 ดี|ขึ้น）
              }}
            >
              {word}
            </span>
            {space || "\u200B" /* 泰语词间无空格：零宽空格给出唯一的断行点 */}
          </React.Fragment>
        );
      })}
    </>
  );
};
