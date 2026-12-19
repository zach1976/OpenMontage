import { continueRender, delayRender, staticFile } from "remotion";
import { loadFonts as loadCjkFonts, ZH_TITLE, ZH_UI, ZH_ZEN } from "./CjkFonts";

export { ZH_TITLE, ZH_UI, ZH_ZEN };
export const VI_BOLD = "VietBold, sans-serif";
export const VI_SEMI = "VietSemi, sans-serif";

let _vietLoaded = false;

export function loadVietLiveFonts() {
  loadCjkFonts();
  if (_vietLoaded || typeof document === "undefined") return;
  _vietLoaded = true;
  const handle = delayRender("viet-live-fonts", { timeoutInMilliseconds: 300000 });
  Promise.allSettled([
    new FontFace("VietBold", `url(${staticFile("fonts/BeVietnamPro-Bold.ttf")})`).load(),
    new FontFace("VietSemi", `url(${staticFile("fonts/BeVietnamPro-SemiBold.ttf")})`).load(),
  ])
    .then((res) => {
      for (const r of res) {
        if (r.status === "fulfilled") {
          (document.fonts as FontFaceSet).add(r.value);
        }
      }
      continueRender(handle);
    })
    .catch(() => continueRender(handle));
}
