#!/usr/bin/env python3
"""ChatGPT in the publishing Chrome, driven the way a person would.

Follows projects/BROWSER_AUTOMATION_HUMANLIKE_SPEC.md (and zachs_app_base.md
8.6): everything goes through videopublisher/autopost/chrome.py — real mouse
and key events over CDP, no injected clicks or form filling, no focus
stealing. Replaces chatgpt_web.py (AppleScript + injected JS, disabled).

- Default window only (zachsong2026). VP_PROFILE is forced to "th".
- One tab, kept open: chrome.tab_for("chatgpt_openmontage"). Never closed here.
- One conversation per task: its URL is remembered in the state file and the
  tab stays on it. `new` starts another one only when the topic changes.
- The Chrome is shared: every command that touches the page takes
  autopost/.lock-chrome without waiting, and gives up if a publishing run
  holds it.
- Reading (status / text / images) uses Runtime.evaluate, read-only.

  chatgpt_cdp.py status
  chatgpt_cdp.py open                      make sure the tab exists (no typing)
  chatgpt_cdp.py new                       start a fresh conversation (click "New chat")
  chatgpt_cdp.py send PROMPT [IMG...] [--dry]
                                           attach, type, send. --dry: attach and type only
  chatgpt_cdp.py clear                     empty the composer (after a --dry)
  chatgpt_cdp.py wait [TIMEOUT_S]          until the reply is complete
  chatgpt_cdp.py text                      last assistant message
  chatgpt_cdp.py goto URL                 switch the tab to an earlier conversation
  chatgpt_cdp.py images OUT_DIR PREFIX     save the last message's images as PNG
"""
import base64
import fcntl
import json
import os
import random
import sys
import time
from pathlib import Path

os.environ["VP_PROFILE"] = "th"  # the Default window; never the VN one
AUTOPOST = Path.home() / "projects/videopublisher/autopost"
sys.path.insert(0, str(AUTOPOST))
import chrome  # noqa: E402

KEY = "chatgpt_openmontage"
HOME = "https://chatgpt.com/"
STATE = Path.home() / ".cache/openmontage/chatgpt_cdp.json"

# The page keeps the previous conversation mounted but hidden (zero-size)
# after "New chat": always take the composer, inputs and turns that show.
COMPOSER = ("Array.prototype.filter.call(document.querySelectorAll('div.ProseMirror[contenteditable=\"true\"]'), "
            "function (e) { return e.getBoundingClientRect().width > 0; })[0]")
# The any-file input of the visible composer's form (never one of a hidden form).
FILE_INPUT = ("(function () { var c = " + COMPOSER + "; var f = c && c.closest('form'); "
              "var pick = function (root) { return Array.prototype.filter.call("
              "root.querySelectorAll('input[type=\"file\"]'), function (i) { return i.multiple && !i.accept; }); }; "
              "var a = f ? pick(f) : []; return a[a.length - 1] || null; })()")
SEND = ("Array.prototype.filter.call(document.querySelectorAll('button[data-testid=\"send-button\"], "
        "button[aria-label=\"Send prompt\"], button[aria-label=\"Send\"], button[aria-label=\"发送\"], button[aria-label=\"发送提示\"]'), "
        "function (e) { return e.getBoundingClientRect().width > 0; })[0]")
# The sidebar row "New chat" (a wide button with that text); older pages had a link.
NEW_CHAT = ("(document.querySelector('a[data-testid=\"create-new-chat-button\"]') || "
            "Array.prototype.filter.call(document.querySelectorAll('button'), function (e) { "
            "return (e.innerText || '').trim() === 'New chat' && e.getBoundingClientRect().width > 100; })[0])")

STATUS = r'''(function () {
  var btn = document.querySelector('[data-testid="model-switcher-dropdown-button"]') ||
            document.querySelector('button[aria-label="Select ChatGPT model"]');
  var composer = Array.prototype.filter.call(document.querySelectorAll('div.ProseMirror[contenteditable="true"]'), function (e) { return e.getBoundingClientRect().width > 0; })[0];
  // Visible ones only: an idle composer keeps a zero-size "Stop" button mounted.
  var stop = Array.prototype.filter.call(document.querySelectorAll('button[data-testid="stop-button"], button[aria-label="Stop streaming"], button[aria-label="Stop generating"], button[aria-label="Stop"], button[aria-label="停止"], button[aria-label="停止流式传输"], button[aria-label="停止生成"]'), function (e) { return e.getBoundingClientRect().width > 0; })[0];
  var turns = Array.prototype.filter.call(document.querySelectorAll('[data-turn-key]'), function (e) { return e.getBoundingClientRect().width > 0; });
  var lastState = null;
  if (turns.length) {
    var st = turns[turns.length - 1].querySelector('[data-talvt-turn-state]');
    lastState = st ? st.getAttribute('data-talvt-turn-state') : 'unknown';
  }
  var body = document.body ? document.body.innerText : '';
  return {
    url: location.href,
    model: btn ? btn.innerText.replace(/\s+/g, ' ').trim() : null,
    composer: !!composer,
    draft: composer ? composer.innerText.trim() : null,
    attachments: document.querySelectorAll('form img, [data-testid*="attachment"] img').length,
    busy: !!stop || (lastState !== null && lastState !== 'complete'),
    turns: turns.length,
    lastState: lastState,
    login: !!document.querySelector('[data-testid="login-button"]'),
    limit: /limit reached|You've hit|reached (your|the) .*limit/i.test(body),
    warning: /unusual activity|suspicious|automated/i.test(body)
  };
})()'''

LAST = r'''(function () {
  var turns = Array.prototype.filter.call(document.querySelectorAll('[data-turn-key]'), function (e) { return e.getBoundingClientRect().width > 0; });
  if (!turns.length) return {text: '', srcs: [], pending: 0};
  var turn = turns[turns.length - 1];
  var units = turn.querySelectorAll('[data-chatgpt-search-unit-key$=":assistant"]');
  var text = Array.prototype.map.call(units, function (u) {
    var c = u.cloneNode(true);
    Array.prototype.forEach.call(c.querySelectorAll('h4[data-conversation-role]'), function (h) { h.remove(); });
    return c.innerText.trim();
  }).join('\n\n');
  var imgs = Array.prototype.filter.call(turn.querySelectorAll('img'), function (i) {
    if (i.closest('[data-chatgpt-search-unit-key$=":user"]')) return false;
    return i.naturalWidth >= 256 || (!i.complete && i.width >= 200);
  });
  var seen = {}, srcs = [];
  imgs.forEach(function (i) { if (i.complete && i.naturalWidth >= 256 && !seen[i.src]) { seen[i.src] = 1; srcs.push(i.src); } });
  var pending = imgs.filter(function (i) { return !i.complete || i.naturalWidth === 0; }).length;
  return {text: text, srcs: srcs, pending: pending};
})()'''


def die(msg, code=1):
    print(msg, file=sys.stderr)
    sys.exit(code)


def state():
    try:
        return json.loads(STATE.read_text())
    except Exception:
        return {}


def save_state(**kw):
    s = state()
    s.update(kw)
    STATE.parent.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps(s))


_lock = None


def take_lock():
    """The Chrome is shared with the publishing runs: never drive it while
    one of them holds the lock, and hold it ourselves while we type."""
    global _lock
    _lock = open(AUTOPOST / ".lock-chrome", "a")
    try:
        fcntl.flock(_lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        die("Chrome is being driven by another run (.lock-chrome held). Try later.", 3)


def tab(create=False):
    """Our tab; with [create] it is opened once (on the remembered
    conversation, else on the home page) and then kept."""
    chrome._load_tabs()
    live = {t["id"] for t in chrome._pages()}
    t = chrome._TABS.get(KEY)
    if t in live:
        return t
    if not create:
        die("no ChatGPT tab yet: run `open` first", 2)
    return chrome.tab_for(KEY, state().get("conversation") or HOME)


def status(t):
    return chrome.js(t, STATUS)


def check_page(t):
    s = status(t)
    if s.get("login"):
        die("ChatGPT is signed out in the Default window: sign in by hand, then retry.", 4)
    if s.get("warning"):
        die("The page shows an automation / unusual-activity notice. Stopped: ask the user.", 5)
    if not s.get("composer"):
        die(f"no composer on the page ({s.get('url')})", 6)
    return s


def cmd_status():
    t = tab()
    print(json.dumps(status(t), ensure_ascii=False, indent=1))


def cmd_open():
    take_lock()
    t = tab(create=True)
    chrome.wait_for(t, COMPOSER, timeout=60)
    chrome.dwell(1.5, 3.5)
    print(json.dumps(status(t), ensure_ascii=False, indent=1))


def cmd_goto(url):
    """Back to an earlier conversation (one per book), as a person would by
    opening its link; it becomes the remembered one."""
    if not url.startswith("https://chatgpt.com/c/"):
        die("goto takes a https://chatgpt.com/c/... link")
    take_lock()
    t = tab(create=True)
    chrome.navigate(t, url)
    chrome.wait_for(t, COMPOSER, timeout=60)
    check_page(t)
    save_state(conversation=url)
    print(json.dumps(status(t), ensure_ascii=False, indent=1))


def cmd_new():
    take_lock()
    t = tab(create=True)
    check_page(t)
    if not chrome.click(t, NEW_CHAT):
        die("could not reach the New chat link")
    chrome.dwell(1.5, 3.0)
    chrome.wait_for(t, COMPOSER, timeout=30)
    save_state(conversation=None)
    print("new conversation")


def paste_prompt(t, text):
    """Paste the whole prompt in one go (user, 2026-11-19: no simulated typing
    for messages to ChatGPT). Falls back to typing if the paste did not land."""
    text = text.strip("\n")
    chrome.paste(t, COMPOSER, text)
    time.sleep(1.5)
    got = len(chrome.js(t, f"(function(){{var e=({COMPOSER});return e?e.innerText:''}})()") or "")
    want = len("".join(text.split()))
    if got < want * 0.9:
        if got:
            chrome.select_all(t)
            chrome.press(t, "Backspace")
        chrome._cdp(t, "Input.insertText", {"text": text}, timeout=60)
        time.sleep(1.5)
        got = len(chrome.js(t, f"(function(){{var e=({COMPOSER});return e?e.innerText:''}})()") or "")
        if got < want * 0.9:
            die(f"paste did not land ({got} of about {want} characters in the composer)", 10)
    have = chrome.js(t, f"(function(){{var e=({COMPOSER});return e?e.innerText:''}})()") or ""
    if "".join(have.split()) != "".join(text.split()):
        die("pasted text differs from the prompt file; left in the composer, not sent", 10)


def type_prompt(t, text):
    """Shift+Enter between lines: a bare Enter would send the message."""
    lines = text.strip("\n").split("\n")
    for i, line in enumerate(lines):
        if line:
            chrome.type_text(t, line)
        if i < len(lines) - 1:
            chrome.press(t, "Enter", modifiers=8)
            time.sleep(random.uniform(0.2, 0.6))


def cmd_send(prompt_file, images, dry):
    text = Path(prompt_file).read_text()
    for p in images:
        if not Path(p).is_file():
            die(f"no such image: {p}")
    take_lock()
    t = tab(create=True)
    s = check_page(t)
    if s["busy"]:
        die("a reply is still being written", 7)
    if s["draft"]:
        die("the composer is not empty (run `clear`, or send what is there by hand)", 8)
    chrome.dwell(1.0, 2.5)
    for p in images:
        chrome.pick_file_pause(cover=True)
        chrome.upload_or_raise(t, FILE_INPUT, p, "attach image")
        chrome.dwell(1.5, 3.5)
    chrome.click_or_raise(t, COMPOSER, "composer")
    chrome.dwell(0.4, 1.0)
    paste_prompt(t, text)
    chrome.dwell(1.5, 4.0)  # read it over
    if dry:
        print("dry run: typed, not sent")
        print(json.dumps(status(t), ensure_ascii=False, indent=1))
        return
    # Attachments must have finished uploading: the send button is enabled.
    chrome.wait_for(t, f"(function(){{var b={SEND};return b && !b.disabled}})()", timeout=120)
    chrome.click_or_raise(t, SEND, "send")
    save_state(sent_at=time.time())
    time.sleep(3)
    print("sent")


def cmd_clear():
    take_lock()
    t = tab()
    chrome.click_or_raise(t, COMPOSER, "composer")
    chrome.select_all(t)
    chrome.press(t, "Backspace")
    print("cleared (attachments, if any, stay: remove them by hand)")


def cmd_wait(timeout):
    t = tab()
    end = time.time() + timeout
    stable, last = 0, None
    while time.time() < end:
        s = status(t)
        if s.get("warning"):
            die("automation / unusual-activity notice on the page. Stopped: ask the user.", 5)
        info = chrome.js(t, LAST)
        sig = (s["turns"], len(info["text"]), len(info["srcs"]), info["pending"])
        done = not s["busy"] and info["pending"] == 0 and s["turns"] > 0
        stable = stable + 1 if (done and sig == last) else 0
        last = sig
        if stable >= 3:
            if "/c/" in s["url"]:
                save_state(conversation=s["url"])
            print(json.dumps({"turns": s["turns"], "chars": len(info["text"]),
                              "images": len(info["srcs"]), "limit": s["limit"], "url": s["url"]}))
            return
        time.sleep(random.uniform(4, 8))  # reading only: no input events
    die("timed out waiting for the reply", 9)


def cmd_text():
    print(chrome.js(tab(), LAST)["text"])


def cmd_images(out_dir, prefix):
    t = tab()
    info = chrome.js(t, LAST)
    os.makedirs(out_dir, exist_ok=True)
    saved = 0
    for src in info["srcs"]:
        if src.startswith("data:image/"):
            # An image the reply drew with code: the data is already here.
            saved += 1
            out = Path(out_dir) / f"{prefix}_{saved:02d}.png"
            out.write_bytes(base64.b64decode(src.split(",", 1)[1]))
            print(out)
            continue
        expr = ("fetch(%s,{credentials:'include'}).then(r=>r.blob()).then(b=>new Promise((ok,no)=>{"
                "var f=new FileReader();f.onload=()=>ok(f.result.split(',')[1]);f.onerror=no;f.readAsDataURL(b)}))"
                % json.dumps(src))
        res = chrome._cdp(t, "Runtime.evaluate",
                          {"expression": expr, "awaitPromise": True, "returnByValue": True}, timeout=120)
        data = (res.get("result") or {}).get("value")
        if not data:
            # Our own attachments echoed in the turn (revoked blobs): skip.
            print(f"skipped an unreadable image ({src[:40]}...)", file=sys.stderr)
            continue
        saved += 1
        out = Path(out_dir) / f"{prefix}_{saved:02d}.png"
        out.write_bytes(base64.b64decode(data))
        print(out)
        time.sleep(random.uniform(0.5, 1.5))


def main():
    a = sys.argv[1:]
    if not a:
        die(__doc__, 0)
    cmd = a[0]
    if cmd == "status":
        cmd_status()
    elif cmd == "open":
        cmd_open()
    elif cmd == "new":
        cmd_new()
    elif cmd == "goto":
        cmd_goto(a[1])
    elif cmd == "send":
        rest = [x for x in a[1:] if x != "--dry"]
        cmd_send(rest[0], rest[1:], "--dry" in a)
    elif cmd == "clear":
        cmd_clear()
    elif cmd == "wait":
        cmd_wait(float(a[1]) if len(a) > 1 else 900)
    elif cmd == "text":
        cmd_text()
    elif cmd == "images":
        cmd_images(a[1], a[2])
    else:
        die(__doc__)


if __name__ == "__main__":
    main()
