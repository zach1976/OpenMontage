#!/usr/bin/env python3
"""打印某个号的 Flow 标签 ID；没有就在那个号的 Chrome 里开一个。用法：flow_tab.py th|vn
th = 9222（泰语号），vn = 9224（越南语号，2026-12-24 用户同意用它的每日免费额度）。标签 ID 会随 Chrome 重启变，别写死。"""
import os, sys, time
from pathlib import Path
os.environ["VP_PROFILE"] = sys.argv[1]
sys.path.insert(0, str(Path.home() / "projects/videopublisher/autopost"))
import chrome  # noqa: E402
t = next((p["id"] for p in chrome._pages() if p.get("url", "").startswith("https://flow.google.com")), None)
if not t:
    t = chrome.open_tab("https://flow.google.com/"); time.sleep(12)
print(t)
