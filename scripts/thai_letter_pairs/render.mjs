// node render.mjs stills <输出目录> <a-b>…（每段抽一帧，另加第 0 帧）｜ node render.mjs video <a-b>…
import { createRequire } from "module"; import fs from "fs"; import path from "path"; import os from "os"; import { execFileSync } from "child_process"; import { fileURLToPath } from "url";
const HERE = path.dirname(fileURLToPath(import.meta.url)), R = path.resolve(HERE, "../.."), req = createRequire(R + "/remotion-composer/package.json");
const { bundle } = req("@remotion/bundler"), { selectComposition, renderStill, renderMedia, openBrowser } = req("@remotion/renderer");
const SH = R + "/projects/_shared/thai_letters", [mode, ...keys] = process.argv.slice(2), out = mode === "stills" ? keys.shift() : null;
const src = fs.mkdtempSync(SH + "/src-"), pub = fs.mkdtempSync(os.tmpdir() + "/tlpub-");
for (const f of ["Pair.tsx", "index.tsx", "../thai_letters/Film.tsx", "../thai_letters/Girl.tsx"]) fs.copyFileSync(`${HERE}/${f}`, `${src}/${path.basename(f)}`); fs.copyFileSync(R + "/projects/thai-regional-dialects/composition/fontdata.ts", src + "/fontdata.ts");
fs.mkdirSync(pub + "/art"); fs.mkdirSync(pub + "/quiz");
for (const k of keys) { for (const i of k.split("-")) fs.copyFileSync(`${SH}/art/${i}.png`, `${pub}/art/${i}.png`); const q = `${SH}/quiz/${k}.mp4`; if (fs.existsSync(q) || mode === "video") fs.copyFileSync(q, `${pub}/quiz/${k}.mp4`); else fs.copyFileSync(SH + "/rec/ko_kai.mp4", `${pub}/quiz/${k}.mp4`); }
fs.copyFileSync(os.homedir() + "/projects/AlphabetLearningFramework/play_upload/thai/icon_512.png", pub + "/app_icon.png");
fs.cpSync(R + "/projects/_shared/mascot/thai", pub + "/girl", { recursive: true });
const AR = (i) => { const f = `${SH}/art/${i}.png`; if (!fs.existsSync(f)) return 1; const h = fs.readFileSync(f).subarray(16, 24); return h.readUInt32BE(4) / h.readUInt32BE(0); };
const serveUrl = await bundle({ entryPoint: src + "/index.tsx", publicDir: pub }); fs.rmSync(src, { recursive: true }); fs.rmSync(pub, { recursive: true });
const puppeteerInstance = await openBrowser("chrome"), dirs = fs.readdirSync(R + "/projects");
for (const k of keys) try {
  const pid = dirs.find((d) => d.startsWith("thai-letter-pair-") && d.endsWith("-" + k.replaceAll("_", ""))), P = `${R}/projects/${pid}`, inputProps = { ...JSON.parse(fs.readFileSync(P + "/composition/props.json")), hero: process.env.OLD ? undefined : 1, ars: k.split("-").map(AR) }, o = { serveUrl, inputProps, puppeteerInstance, timeoutInMilliseconds: 120000 }, composition = await selectComposition({ ...o, id: "ThaiPair" });
  if (mode === "hook" || mode === "cover") { const n = Math.ceil(inputProps.scenes[0].e * 30); if (mode === "cover") await renderStill({ ...o, composition, frame: 0, scale: 0.35, output: `${process.env.OUT}/${pid}.png` }); else { await renderMedia({ ...o, composition, codec: "h264", crf: 16, pixelFormat: "yuv420p", muted: true, concurrency: 3, frameRange: [0, n - 1], outputLocation: P + "/renders/_hook.mp4" }); } console.log("ok", pid, n); continue; }
  if (mode === "stills") { const T = [0]; for (const s of inputProps.scenes) { const d = s.e - s.s; T.push(...(s.id === "hook" ? [] : ["guess", "outro", "app"].includes(s.id) ? [s.e - 0.5] : [s.s + d * 0.4, s.e - 0.3])); } if (process.env.FEW) { const g = (sc, i) => inputProps.rows.filter((r) => r.sc === sc)[i]; T.splice(0, 99, 0, g("diff", 0).s + 0.55, g("diff", 1).e, g("diff", 2).e + 0.2, g("write", 1).e, g("quiz", 1).e, g("word", 3).e); } let n = 0; for (const t of T) await renderStill({ ...o, composition, frame: Math.round(t * 30), scale: 0.3, output: `${out}/${pid.slice(17, 19)}_${String(n++).padStart(2, "0")}.png` }); }
  else { const n = fs.readdirSync(P + "/renders").filter((f) => /_v\d+\.mp4$/.test(f)).length + 1, tmp = P + "/renders/_tmp.mp4", O = `${P}/renders/${pid}_v${n}.mp4`;
    await renderMedia({ ...o, composition, codec: "h264", crf: 18, pixelFormat: "yuv420p", muted: true, concurrency: Number(process.env.CONC || 4), outputLocation: tmp });
    execFileSync("ffmpeg", ["-v", "error", "-y", "-i", tmp, "-i", P + "/composition/public/mix.mp3", "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest", O]); fs.rmSync(tmp);
    fs.writeFileSync(P + "/artifacts/render_report.json", JSON.stringify({ version: "1.0", outputs: [{ path: `renders/${pid}_v${n}.mp4`, format: "mp4", codec: "h264", audio_codec: "aac", resolution: "1080x1920", fps: 30, duration_seconds: inputProps.total, file_size_bytes: fs.statSync(O).size }], render_grammar: "remotion" }, null, 1)); console.log("完成", pid, "v" + n); }
} catch (e) { console.log("失败", k, String(e).slice(0, 600)); process.exitCode = 1; }
await puppeteerInstance.close({ silent: true }); fs.rmSync(serveUrl, { recursive: true, force: true });
