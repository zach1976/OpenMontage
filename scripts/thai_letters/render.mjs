// 全系列共用一个 bundle。用法：
//   node render.mjs stills <输出目录> id…            每集抽 3 帧（封面 / 写完 / 对比）
//   node render.mjs video id…                       逐集渲染并合上音轨 → projects/<pid>/renders/<pid>_vN.mp4
import { createRequire } from "module"; import fs from "fs"; import path from "path"; import os from "os"; import { execFileSync } from "child_process"; import { fileURLToPath } from "url";
const HERE = path.dirname(fileURLToPath(import.meta.url)), R = path.resolve(HERE, "../.."), req = createRequire(R + "/remotion-composer/package.json");
const { bundle } = req("@remotion/bundler"), { selectComposition, renderStill, renderMedia, openBrowser } = req("@remotion/renderer");
const SH = R + "/projects/_shared/thai_letters", [mode, ...rest] = process.argv.slice(2), out = mode === "stills" ? rest.shift() : null, CONC = Number(process.env.CONC || 3);
const ORDER = JSON.parse(execFileSync("python3", ["-c", "import json;from write_data import ORDER;print(json.dumps(ORDER))"], { cwd: HERE }));
const src = fs.mkdtempSync(R + "/projects/_shared/thai_letters/src-"), pub = fs.mkdtempSync(os.tmpdir() + "/tlpub-");
fs.cpSync(R + "/projects/_shared/mascot/thai", pub + "/girl", { recursive: true }); for (const f of ["Film.tsx", "Girl.tsx", "index.tsx"]) fs.copyFileSync(`${HERE}/${f}`, `${src}/${f}`); fs.copyFileSync(R + "/projects/thai-regional-dialects/composition/fontdata.ts", src + "/fontdata.ts");
for (const d of ["art", "rec"]) { fs.mkdirSync(`${pub}/${d}`); for (const i of rest) { const e = d === "art" ? "png" : "mp4", f = `${SH}/${d}/${i}.${e}`; fs.copyFileSync(fs.existsSync(f) ? f : `${SH}/${d}/ko_kai.${e}`, `${pub}/${d}/${i}.${e}`); } }
fs.copyFileSync(os.homedir() + "/projects/AlphabetLearningFramework/play_upload/thai/icon_512.png", pub + "/app_icon.png");
const AR = (i) => { const f = `${SH}/art/${i}.png`; if (!fs.existsSync(f)) return 1; const h = fs.readFileSync(f).subarray(16, 24); return h.readUInt32BE(4) / h.readUInt32BE(0); };
const serveUrl = await bundle({ entryPoint: src + "/index.tsx", publicDir: pub }); fs.rmSync(src, { recursive: true }); fs.rmSync(pub, { recursive: true });
const puppeteerInstance = await openBrowser("chrome");
for (const id of rest) {
  const pid = `thai-letter-write-${String(ORDER.indexOf(id) + 1).padStart(2, "0")}-${id.replaceAll("_", "-")}`, P = `${R}/projects/${pid}`;
  try {
    const inputProps = { ...JSON.parse(fs.readFileSync(P + "/composition/props.json")), hero: process.env.OLD ? undefined : 1, ar: AR(id) }, o = { serveUrl, inputProps, puppeteerInstance, timeoutInMilliseconds: 120000 }, composition = await selectComposition({ ...o, id: "ThaiLetter" });
    if (mode === "hook" || mode === "cover") { const n = Math.ceil(inputProps.scenes[0].e * 30); if (mode === "cover") await renderStill({ ...o, composition, frame: 0, scale: 0.35, output: `${process.env.OUT}/${pid}.png` }); else { await renderMedia({ ...o, composition, codec: "h264", crf: 16, pixelFormat: "yuv420p", muted: true, concurrency: 3, frameRange: [0, n - 1], outputLocation: P + "/renders/_hook.mp4" }); } console.log("ok", pid, n); continue; }
    if (mode === "stills") { const S = Object.fromEntries(inputProps.scenes.map((s) => [s.id, s])); let k = 0; for (const f of process.env.FULL ? [0, ...inputProps.rows.slice(1).map((r) => ((r.s + r.e) / 2) * 30), S.app.e * 30 - 15, (inputProps.rows.filter((r) => r.sc === "recall")[1].e + 0.8) * 30, S.outro.e * 30 - 10].sort((a, b) => a - b) : [0, S.write.e * 30 - 8, S.wrong.e * 30 - 8]) await renderStill({ ...o, composition, frame: Math.round(f), scale: 0.25, output: `${out}/${String(ORDER.indexOf(id) + 1).padStart(2, "0")}_${String(k++).padStart(2, "0")}.png` }); }
    else {
      const n = fs.readdirSync(P + "/renders").filter((f) => /_v\d+\.mp4$/.test(f)).length + 1, tmp = P + "/renders/_tmp.mp4", O = `${P}/renders/${pid}_v${n}.mp4`, t0 = Date.now();
      await renderMedia({ ...o, composition, codec: "h264", crf: 18, pixelFormat: "yuv420p", muted: true, concurrency: CONC, outputLocation: tmp });
      execFileSync("ffmpeg", ["-v", "error", "-y", "-i", tmp, "-i", P + "/composition/public/mix.mp3", "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest", O]); fs.rmSync(tmp);
      fs.writeFileSync(P + "/artifacts/render_report.json", JSON.stringify({ version: "1.0", outputs: [{ path: `renders/${pid}_v${n}.mp4`, format: "mp4", codec: "h264", audio_codec: "aac", resolution: "1080x1920", fps: 30, duration_seconds: inputProps.total, file_size_bytes: fs.statSync(O).size }], render_grammar: "remotion" }, null, 1));
      console.log("完成", pid, "v" + n, Math.round((Date.now() - t0) / 1000) + " 秒");
    }
  } catch (e) { console.log("失败", id, String(e).slice(0, 400)); process.exitCode = 1; }
}
await puppeteerInstance.close({ silent: true }); fs.rmSync(serveUrl, { recursive: true, force: true });
