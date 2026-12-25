"""一批提示词依次交给网页版 ChatGPT 出图。只在 新建/发送 时占浏览器锁（阻塞排队，轮到才动），等图、存图是只读的，锁让给别的任务。
    python3 scripts/chatgpt_queue.py <prompts目录> <输出目录> <名字> ...   已有图的跳过，可重跑"""
import fcntl, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import chatgpt_cdp as C
def blocking():
    C._lock = open(C.AUTOPOST / '.lock-chrome', 'a'); fcntl.flock(C._lock, fcntl.LOCK_EX)
C.take_lock = blocking
# 别的窗口也在用 chatgpt_openmontage 那个标签页：这里用自己的标签页和会话记录，互不串
C.KEY = 'chatgpt_queue'; C.STATE = C.STATE.with_name('chatgpt_queue_state.json')
_status = C.status
def status(t):   # ChatGPT 自动给的灰色建议（Press Tab to accept）不算草稿
    s = _status(t)
    if (s.get('draft') or '').endswith('Press Tab to accept'): s['draft'] = ''
    return s
C.status = status
def step(f, *a):
    t = time.time()
    try: f(*a)
    finally:
        if C._lock: C._lock.close(); C._lock = None
    print('  ', f.__name__, round(time.time() - t), '秒', flush=True)
def used():   # Codex / ChatGPT 每周额度；用户要求最后 10% 留着不用
    import re
    fs = sorted((Path.home() / '.codex/sessions').glob('*/*/*/*.jsonl'), key=lambda p: p.stat().st_mtime)[-6:]; v = [(f.stat().st_mtime, re.findall(r'"used_percent":([\d.]+),"window_minutes":10080', f.read_text(errors='ignore'))) for f in fs]
    v = [x for x in v if x[1]]; return float(v[-1][1][-1]) if v else 0
src, out = Path(sys.argv[1]), Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
todo = [n for n in sys.argv[3:] if not list(out.glob(f'{n}_*.png'))]; print('要出', todo, flush=True)
if todo: step(C.cmd_open)
for k, n in enumerate(todo):
    if k % 8 == 0: step(C.cmd_new)   # 一个会话最多 8 张，免得页面越来越慢
    if used() >= float(__import__('os').environ.get('QUOTA_STOP', 88)): sys.exit(f'每周额度已用 {used()}%，停在 {n} 之前')
    print(n, f'额度 {used()}%', flush=True); step(C.cmd_send, str(src / f'{n}.txt'), [], False); step(C.cmd_wait, 420); step(C.cmd_images, str(out), n)
    if not list(out.glob(f'{n}_*.png')): C.cmd_text(); sys.exit(f'{n} 没有图，停下')
print('全部完成', flush=True)
