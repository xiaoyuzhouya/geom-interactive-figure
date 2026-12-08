#!/usr/bin/env python3
"""单文件体检。用法: python check_html.py <file.html>

检查交互图是否真的"拷进 U 盘就能上课"：无外链、有 MODEL、有滑块、
字号不低于投影下限、文件不太大。退出码 0 表示通过。
"""
import re
import sys
import os


def main(path):
    if not os.path.isfile(path):
        print(f"❌ 文件不存在: {path}")
        return 2

    html = open(path, encoding="utf-8").read()
    fails, warns = [], []

    def need(cond, msg):
        if not cond:
            fails.append(msg)

    need(len(html) > 2000, "文件过小，可能不是完整页面")
    need("<svg" in html, "没有 <svg>，图形画在哪？")
    need("MODEL START" in html and "MODEL END" in html, "缺少 MODEL 块标记，自检无法运行")
    need("type=\"range\"" in html or "type='range'" in html, "缺少滑块（input type=range）")
    need("requestFullscreen" in html, "缺少全屏能力")
    need("__selftest" in html, "缺少 __selftest 自检接口")
    need("viewport" in html, "缺少 viewport meta，手机上会缩放错乱")

    # 控制字符：多半是 JS 字符串里少写一个反斜杠，\frac 变成了换页符
    ctrl = [(k, f"U+{ord(c):04X}") for k, c in enumerate(html)
            if ord(c) < 9 or 11 <= ord(c) <= 31]
    need(not ctrl, f"文件含控制字符 {ctrl[:4]}，可能是 \\frac 的反斜杠少写了一个")

    # 外链检查：src/href/url() 里出现 http(s) 或 //
    for m in re.finditer(r'(?:src|href)\s*=\s*["\']([^"\']+)["\']', html):
        u = m.group(1)
        if u.startswith(("http://", "https://", "//")):
            fails.append(f"存在外链资源（断网会挂）: {u}")
    for m in re.finditer(r'url\(\s*["\']?(https?:)?//', html):
        fails.append(f"CSS 里存在外链资源: {m.group(0)}")
    if re.search(r'<link[^>]+stylesheet', html):
        fails.append("引用了外部样式表 <link rel=stylesheet>")
    for m in re.finditer(r'<script[^>]+src=', html):
        fails.append("引用了外部脚本 <script src=...>")

    # 字号：SVG 内写死的小字号在投屏上看不清
    for m in re.finditer(r'font-size\s*:\s*(\d+(?:\.\d+)?)px', html):
        v = float(m.group(1))
        if v < 12:
            fails.append(f"出现 {v}px 的字号，投影后排不可读")
        elif v < 14:
            warns.append(f"出现 {v}px 的字号，建议 ≥14px")

    # 参数范围是否写全
    for key in ("min", "max", "step", "value"):
        if f"{key}:" not in html:
            warns.append(f"params 里可能缺 {key}")

    size_kb = len(html.encode("utf-8")) / 1024
    if size_kb > 800:
        warns.append(f"文件 {size_kb:.0f}KB，偏大，检查是否误嵌图片")

    print(f"\n文件: {os.path.basename(path)}  ({size_kb:.0f} KB)")
    print("-" * 56)
    for w in warns:
        print(f"⚠  {w}")
    for f in fails:
        print(f"✗  {f}")
    if not fails:
        print("✅ 单文件体检通过（无外链、控件齐全、字号达标）")
    print("-" * 56)
    return 0 if not fails else 1


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("用法: python check_html.py <file.html>")
        sys.exit(2)
    sys.exit(main(sys.argv[1]))
