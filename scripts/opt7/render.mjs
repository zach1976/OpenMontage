// node render.mjs stills <id> 秒,秒…   |  node render.mjs video <id>   （先跑 data.py <id> 生成 work/<id>/{props.json,pub/}）
import { createRequire } from "module"; import fs from "fs"; import path from "path"; import { execFileSync } from "child_process"; import { fileURLToPath } from "url";
const HERE = path.dirname(fileURLToPath(import.meta.url)), R = path.resolve(HERE, "../.."), req = createRequire(R + "/remotion-composer/package.json");
const { bundle } = req("@remotion/bundler"), { selectComposition, renderStill, renderMedia, openBrowser } = req("@remotion/renderer");
process.on("uncaughtException", (e) => console.log("未捕获", String(e).slice(0, 160)));
const [mode, id, secs] = process.argv.slice(2), W = `${R}/projects/_review/opt1224`, K = `${W}/work/${id}`, inputProps = JSON.parse(fs.readFileSync(K + "/props.json"));
const src = fs.mkdtempSync(K + "/src-"); for (const f of ["Film.tsx", "index.tsx"]) fs.copyFileSync(`${HERE}/${f}`, `${src}/${f}`);
fs.writeFileSync(src + "/fontdata.ts", `export const SB = "data:font/ttf;base64,${fs.readFileSync(K + "/pub/Sarabun-Bold.ttf").toString("base64")}";`);  // 内嵌：中途换页时走网络会卡死
const serveUrl = await bundle({ entryPoint: src + "/index.tsx", publicDir: K + "/pub", webpackOverride: (c) => ({ ...c, resolve: { ...c.resolve, modules: [R + "/remotion-composer/node_modules", "node_modules"] } }) }); fs.rmSync(src, { recursive: true });
const puppeteerInstance = await openBrowser("chrome"), o = { serveUrl, inputProps, puppeteerInstance, timeoutInMilliseconds: 120000 }, composition = await selectComposition({ ...o, id: "Opt7" });
if (mode === "stills") for (const s of secs.split(",")) await renderStill({ ...o, composition, frame: Math.round(s * 30), scale: 0.33, output: `${K}/s_${s}.png` });
else { // 分段渲（每段 600 帧），整机内存紧时某段失败只重跑那一段；已完成的段下次直接用
  const N = composition.durationInFrames, tag = fs.statSync(K + "/props.json").mtimeMs.toString(36) + fs.statSync(HERE + "/Film.tsx").mtimeMs.toString(36), D = `${K}/seg-${tag}`, L = []; fs.mkdirSync(D, { recursive: true });
  for (let a = 0; a < N; a += 600) { const b = Math.min(N, a + 600) - 1, O = `${D}/${String(a).padStart(5, "0")}.mp4`; L.push(`file '${O}'`); if (fs.existsSync(O)) continue;
    for (let k = 1; ; k++) try { const br = await openBrowser("chrome"); try { await renderMedia({ ...o, puppeteerInstance: br, composition, frameRange: [a, b], codec: "h264", crf: 19, pixelFormat: "yuv420p", muted: true, concurrency: 2, outputLocation: O + ".tmp.mp4" }); } finally { await br.close({ silent: true }).catch(() => {}); } fs.renameSync(O + ".tmp.mp4", O); console.log("段", a, b); break; } catch (e) { console.log("段失败", a, k, String(e).slice(0, 160)); if (k > 3) throw e; } }
  fs.writeFileSync(D + "/l.txt", L.join("\n")); execFileSync("ffmpeg", ["-nostdin", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", D + "/l.txt", "-c", "copy", K + "/mute.mp4"]);
  execFileSync("ffmpeg", ["-nostdin", "-v", "error", "-y", "-i", K + "/mute.mp4", "-i", inputProps.lib, "-map", "0:v", "-map", "1:a", "-c", "copy", "-movflags", "+faststart", `${W}/${id}.mp4`]); }
await puppeteerInstance.close({ silent: true }); fs.rmSync(serveUrl, { recursive: true, force: true }); console.log("done", id);
