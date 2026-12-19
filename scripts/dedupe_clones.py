#!/usr/bin/env python3
"""把仓库里内容完全相同的大文件换成 APFS 克隆（copy-on-write），磁盘上只存一份，行为零变化。

为什么不用软链接 / 硬链接：各集的 build 脚本用 shutil.copy2 把 _shared 的字体、图标、垫乐拷进
composition/public；目标若是指向源的链接，copy2 会抛 SameFileError，构建直接断。
APFS 克隆出来的是独立的普通文件（不同 inode），脚本、Remotion、git 都看不出区别；
以后哪一份被改写，系统自动拆开，另一份不受影响。

注意：du 仍按每份完整大小统计，省下的空间要看 df 的可用空间。

    python3 scripts/dedupe_clones.py            # 试运行：只报告能省多少
    python3 scripts/dedupe_clones.py --apply    # 执行

新拷进来的重复文件不会自动克隆（copy2 是整份复制），隔一段时间重跑一次即可。
"""
from __future__ import annotations

import collections
import hashlib
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MIN = 1_000_000
SKIP = {".git", "node_modules"}


def walk():
    for root, ds, fs in os.walk(ROOT):
        ds[:] = [d for d in ds if d not in SKIP]
        for f in fs:
            p = os.path.join(root, f)
            if not os.path.islink(p):
                st = os.stat(p)
                if st.st_size >= MIN:
                    yield p, st


def digest(p: str) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 22), b""):
            h.update(b)
    return h.hexdigest()


def main() -> int:
    apply = "--apply" in sys.argv
    by_size = collections.defaultdict(list)
    for p, st in walk():
        by_size[st.st_size].append((p, st))
    saved = n = 0
    for size, ps in by_size.items():
        if len(ps) < 2:
            continue
        groups = collections.defaultdict(list)
        for p, st in ps:
            groups[digest(p)].append((p, st))
        for g in groups.values():
            if len(g) < 2:
                continue
            # 母本优先取 _shared 里的那份
            g.sort(key=lambda x: ("/_shared/" not in x[0], x[0]))
            src = g[0][0]
            for p, st in g[1:]:
                if (st.st_dev, st.st_ino) == (g[0][1].st_dev, g[0][1].st_ino):
                    continue  # 已经是硬链接
                n += 1
                saved += size
                if apply:
                    tmp = p + ".clonetmp"
                    subprocess.run(["cp", "-c", src, tmp], check=True)
                    if digest(tmp) != digest(p):
                        os.remove(tmp)
                        raise SystemExit(f"克隆后内容不一致，停止：{p}")
                    os.chmod(tmp, st.st_mode & 0o7777)
                    os.utime(tmp, ns=(st.st_atime_ns, st.st_mtime_ns))  # 保留原修改时间（can_deleted 的 older: 规则看它）
                    os.replace(tmp, p)
    print(f"{'已克隆' if apply else '可克隆'} {n} 个重复文件，省 {saved / 1e9:.2f} GB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
