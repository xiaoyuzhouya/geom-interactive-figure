#!/usr/bin/env python3
"""给交互图拍一张静态底图（PNG），用于出题前跟老师核对图形。

用途：Step 1 发「要素表 + 底图」给老师确认。文字描述要老师自己在脑子里
翻译成图形，容易放过错误；一张底图，老师三秒就能说"对"或"不对"。

用法：
    python scripts/snapshot.py ../课前图.html
    python scripts/snapshot.py ../课前图.html --q 2 --out ../核对.png
    python scripts/snapshot.py ../课前图.html --width 1280 --height 720

依赖本机已装的 Edge 或 Chrome（无头模式），不需要额外安装包。
"""
import argparse
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

CANDIDATES = [
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    "/usr/bin/google-chrome",
    "/usr/bin/chromium",
    "/usr/bin/chromium-browser",
]


def find_browser():
    for p in CANDIDATES:
        if os.path.isfile(p):
            return p
    for name in ('msedge', 'google-chrome', 'chromium', 'chrome'):
        hit = shutil.which(name)
        if hit:
            return hit
    return None


def to_url(path: Path, q=None):
    uri = 'file:///' + path.as_posix().lstrip('/')
    if q is not None:
        uri += f'?q={q}'
    return uri


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('html', help='交互图 HTML 路径')
    ap.add_argument('--q', type=int, default=None, help='第几个小问（0 起，不给则默认）')
    ap.add_argument('--out', default=None, help='输出 PNG，默认与 HTML 同名')
    ap.add_argument('--width', type=int, default=1440)
    ap.add_argument('--height', type=int, default=900)
    a = ap.parse_args()

    src = Path(a.html).resolve()
    if not src.is_file():
        sys.exit(f'[x] 找不到文件：{src}')

    exe = find_browser()
    if not exe:
        sys.exit('[x] 没找到 Edge/Chrome。请手动打开 HTML 截一张图发给老师。')

    out = Path(a.out).resolve() if a.out else src.with_suffix('.png')
    profile = tempfile.mkdtemp(prefix='gfig-shot-')
    cmd = [
        exe, '--headless=new', '--disable-gpu', '--no-first-run',
        '--no-default-browser-check', '--hide-scrollbars',
        f'--user-data-dir={profile}',
        f'--window-size={a.width},{a.height}',
        '--virtual-time-budget=4000',
        f'--screenshot={out}',
        to_url(src, a.q),
    ]
    r = subprocess.run(cmd, capture_output=True, text=True)
    shutil.rmtree(profile, ignore_errors=True)

    if not out.is_file():
        sys.exit(f'[x] 截图失败：{(r.stderr or r.stdout)[-400:]}')
    print(f'[✓] 底图已生成：{out}（{out.stat().st_size} 字节）')
    print('    发给老师：这就是我对这道题图形的理解，请核对。')


if __name__ == '__main__':
    main()
