// node render.mjs stills <输出目录> <id>… ｜ node render.mjs video <id>…  → projects/_review/opt1224/<id>.mp4
import { createRequire } from "module"; import fs from "fs"; import path from "path"; import os from "os"; import { execFileSync } from "child_process"; import { fileURLToPath } from "url";
const HERE = path.dirname(fileURLToPath(import.meta.url)), R = path.resolve(HERE, "../.."), req = createRequire(R + "/remotion-composer/package.json");
const { bundle } = req("@remotion/bundler"), { selectComposition, renderStill, renderMedia, openBrowser } = req("@remotion/renderer");
const SH = R + "/projects/_shared/thai_letters", [mode, ...ids] = process.argv.slice(2), out = mode === "stills" ? ids.shift() : null, src = fs.mkdtempSync(SH + "/src-"), pub = fs.mkdtempSync(os.tmpdir() + "/tlpub-");
for (const f of ["Vowel4.tsx", "index.tsx", "../thai_letters/Film.tsx", "../thai_letters/Girl.tsx", "../thai_letter_blend/Blend.tsx"]) fs.copyFileSync(`${HERE}/${f}`, `${src}/${path.basename(f)}`);
fs.copyFileSync(R + "/projects/thai-regional-dialects/composition/fontdata.ts", src + "/fontdata.ts"); for (const d of ["art", "icons"]) fs.cpSync(`${SH}/${d}`, `${pub}/${d}`, { recursive: true });
fs.cpSync(R + "/projects/_shared/mascot/thai", pub + "/girl", { recursive: true }); fs.copyFileSync(os.homedir() + "/projects/AlphabetLearningFramework/play_upload/thai/icon_512.png", pub + "/app_icon.png");
const serveUrl = await bundle({ entryPoint: src + "/index.tsx", publicDir: pub }); fs.rmSync(src, { recursive: true }); fs.rmSync(pub, { recursive: true });
const puppeteerInstance = await openBrowser("chrome");
for (const id of ids) { const P = `${R}/projects/thai-vowel4-${id}`, inputProps = JSON.parse(fs.readFileSync(P + "/composition/props.json")), o = { serveUrl, inputProps, puppeteerInstance, timeoutInMilliseconds: 120000 }, composition = await selectComposition({ ...o, id: "V4" }), T = Object.fromEntries(inputProps.rows.map((r) => [r.k, r]));
  if (mode === "stills") { let k = 0; for (const s of [0, T.v1.e, T.tip.e, T.at.e, T.a0.e, T.b1.e + 0.3, T.a2.e, T.a3.e, T.r1.e, T.you.e + 1.5, inputProps.total - 0.5]) await renderStill({ ...o, composition, frame: Math.min(composition.durationInFrames - 1, Math.round(s * 30)), scale: 0.25, output: `${out}/${id}_${String(k++).padStart(2, "0")}.png` }); }
  else { const tmp = P + "/renders/_tmp.mp4", O = `${P}/renders/thai-vowel4-${id}.mp4`; await renderMedia({ ...o, composition, codec: "h264", crf: 18, pixelFormat: "yuv420p", muted: true, concurrency: 3, outputLocation: tmp });
    execFileSync("ffmpeg", ["-nostdin", "-v", "error", "-y", "-i", tmp, "-i", P + "/composition/public/mix.mp3", "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest", O]); fs.rmSync(tmp); fs.copyFileSync(O, `${R}/projects/_review/opt1224/${id}.mp4`); }
  console.log("done", id); }
await puppeteerInstance.close({ silent: true }); fs.rmSync(serveUrl, { recursive: true, force: true });
