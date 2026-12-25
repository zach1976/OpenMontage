// node render.mjs stills <id> 秒,秒…   |  node render.mjs video <id>   （先跑 data.py <id> 生成 work/<id>/{props.json,pub/}）
import { createRequire } from "module"; import fs from "fs"; import path from "path"; import { execFileSync } from "child_process"; import { fileURLToPath } from "url";
const HERE = path.dirname(fileURLToPath(import.meta.url)), R = path.resolve(HERE, "../.."), req = createRequire(R + "/remotion-composer/package.json");
const { bundle } = req("@remotion/bundler"), { selectComposition, renderStill, renderMedia, openBrowser } = req("@remotion/renderer");
const [mode, id, secs] = process.argv.slice(2), W = `${R}/projects/_review/opt1224`, K = `${W}/work/${id}`, inputProps = JSON.parse(fs.readFileSync(K + "/props.json"));
const src = fs.mkdtempSync(K + "/src-"); for (const f of ["Film.tsx", "index.tsx"]) fs.copyFileSync(`${HERE}/${f}`, `${src}/${f}`);
const serveUrl = await bundle({ entryPoint: src + "/index.tsx", publicDir: K + "/pub", webpackOverride: (c) => ({ ...c, resolve: { ...c.resolve, modules: [R + "/remotion-composer/node_modules", "node_modules"] } }) }); fs.rmSync(src, { recursive: true });
const puppeteerInstance = await openBrowser("chrome"), o = { serveUrl, inputProps, puppeteerInstance, timeoutInMilliseconds: 120000 }, composition = await selectComposition({ ...o, id: "Opt3" });
if (mode === "stills") for (const s of secs.split(",")) await renderStill({ ...o, composition, frame: Math.round(s * 30), scale: 0.33, output: `${K}/s_${s}.png` });
else { await renderMedia({ ...o, composition, codec: "h264", crf: 19, pixelFormat: "yuv420p", muted: true, concurrency: 3, outputLocation: K + "/mute.mp4" });
  if (inputProps.kind === "vow") execFileSync("ffmpeg", ["-nostdin", "-v", "error", "-y", "-i", inputProps.lib, "-i", K + "/mute.mp4", "-filter_complex", "[0:v]scale=1080:1920,fps=30,setsar=1[b];[1:v]format=yuva420p,fade=t=out:st=4.2:d=0.4:alpha=1[o];[b][o]overlay=eof_action=pass,format=yuv420p[v]", "-map", "[v]", "-map", "0:a", "-c:v", "libx264", "-crf", "18", "-preset", "medium", "-c:a", "copy", "-movflags", "+faststart", `${W}/${id}.mp4`]);
  else execFileSync("ffmpeg", ["-nostdin", "-v", "error", "-y", "-i", K + "/mute.mp4", "-i", inputProps.lib, "-map", "0:v", "-map", "1:a", "-c", "copy", "-movflags", "+faststart", `${W}/${id}.mp4`]); }
await puppeteerInstance.close({ silent: true }); fs.rmSync(serveUrl, { recursive: true, force: true }); console.log("done", id);
