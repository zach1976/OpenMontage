// node render.mjs stills <输出目录> <id>…（每段抽一帧，另加第 0 帧）｜ node render.mjs video <id>…
import { createRequire } from "module"; import fs from "fs"; import path from "path"; import os from "os"; import { execFileSync } from "child_process"; import { fileURLToPath } from "url";
const HERE = path.dirname(fileURLToPath(import.meta.url)), R = path.resolve(HERE, "../.."), req = createRequire(R + "/remotion-composer/package.json");
const { bundle } = req("@remotion/bundler"), { selectComposition, renderStill, renderMedia, openBrowser } = req("@remotion/renderer");
const SH = R + "/projects/_shared/thai_letters", [mode, ...keys] = process.argv.slice(2), out = mode === "stills" ? keys.shift() : null;
const src = fs.mkdtempSync(SH + "/src-"), pub = fs.mkdtempSync(os.tmpdir() + "/tlpub-");
for (const f of ["Blend.tsx", "index.tsx", "../thai_letters/Film.tsx"]) fs.copyFileSync(`${HERE}/${f}`, `${src}/${path.basename(f)}`); fs.copyFileSync(R + "/projects/thai-regional-dialects/composition/fontdata.ts", src + "/fontdata.ts");
fs.cpSync(SH + "/art", pub + "/art", { recursive: true }); fs.cpSync(SH + "/icons", pub + "/icons", { recursive: true }); fs.mkdirSync(pub + "/rec"); for (const f of fs.readdirSync(SH + "/rec")) if (/^sara_.*mp4$/.test(f)) fs.copyFileSync(`${SH}/rec/${f}`, `${pub}/rec/${f}`);
fs.copyFileSync(os.homedir() + "/projects/AlphabetLearningFramework/play_upload/thai/icon_512.png", pub + "/app_icon.png");
if (mode === "stills") for (const k of keys) { const v = JSON.parse(fs.readFileSync(`${R}/projects/${fs.readdirSync(R + "/projects").find((d) => d.startsWith("thai-letter-blend-") && d.endsWith("-" + k))}/composition/props.json`)).vowel.id; if (!fs.existsSync(`${pub}/rec/${v}.mp4`)) fs.copyFileSync(SH + "/rec/sara_uu.mp4", `${pub}/rec/${v}.mp4`); }
const serveUrl = await bundle({ entryPoint: src + "/index.tsx", publicDir: pub }); fs.rmSync(src, { recursive: true }); fs.rmSync(pub, { recursive: true });
const puppeteerInstance = await openBrowser("chrome"), dirs = fs.readdirSync(R + "/projects");
for (const k of keys) try {
  const pid = dirs.find((d) => d.startsWith("thai-letter-blend-") && d.endsWith("-" + k)), P = `${R}/projects/${pid}`, inputProps = JSON.parse(fs.readFileSync(P + "/composition/props.json")), o = { serveUrl, inputProps, puppeteerInstance, timeoutInMilliseconds: 120000 }, composition = await selectComposition({ ...o, id: "ThaiBlend" });
  if (mode === "stills") { const Tk = Object.fromEntries(inputProps.rows.map((r) => [r.k, r])), T = process.env.FEW ? [0, Tk.b2.e, (Tk.join.s + 0.7 + Tk.join.e) / 2, Tk.r1b.e - 0.1, ...(Tk.fin ? [Tk.fin.e] : []), Tk.f1.e + 0.6, ...(Tk.s1z ? [Tk.s1z.e] : []), ...(Tk.s2z ? [Tk.s2z.e] : [])] : [0, ...inputProps.rows.slice(1).map((r) => (r.s + r.e) / 2), ...inputProps.rows.filter((r) => ["f1", "s2", "app"].includes(r.k)).map((r) => r.e + 0.8)].sort((x, y) => x - y); let n = 0; for (const t of T) await renderStill({ ...o, composition, frame: Math.round(t * 30), scale: 0.3, output: `${out}/${pid.slice(18, 20)}_${String(n++).padStart(2, "0")}.png` }); }
  else { const n = fs.readdirSync(P + "/renders").filter((f) => /_v\d+\.mp4$/.test(f)).length + 1, tmp = P + "/renders/_tmp.mp4", O = `${P}/renders/${pid}_v${n}.mp4`;
    await renderMedia({ ...o, composition, codec: "h264", crf: 18, pixelFormat: "yuv420p", muted: true, concurrency: Number(process.env.CONC || 4), outputLocation: tmp });
    execFileSync("ffmpeg", ["-v", "error", "-y", "-i", tmp, "-i", P + "/composition/public/mix.mp3", "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest", O]); fs.rmSync(tmp);
    fs.writeFileSync(P + "/artifacts/render_report.json", JSON.stringify({ version: "1.0", outputs: [{ path: `renders/${pid}_v${n}.mp4`, format: "mp4", codec: "h264", audio_codec: "aac", resolution: "1080x1920", fps: 30, duration_seconds: inputProps.total, file_size_bytes: fs.statSync(O).size }], render_grammar: "remotion" }, null, 1)); console.log("完成", pid, "v" + n); }
} catch (e) { console.log("失败", k, String(e).slice(0, 600)); process.exitCode = 1; }
await puppeteerInstance.close({ silent: true }); fs.rmSync(serveUrl, { recursive: true, force: true });
