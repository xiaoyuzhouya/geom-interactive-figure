#!/usr/bin/env python3
"""把 MODEL 注入模板，生成交互图成品。

为什么不用 re.sub：
    re.sub 的替换串会把 \\frac 里的 \\f 解释成换页符（0x0C），
    生成的 JS 里就成了 '<FF>rac{8}{3}'，页面上显示为乱码 ⨯rac{8}{3}。
    这里一律用字符串切片拼接，反斜杠原样保留。

用法：
    # 用独立 MODEL 文件生成（--template 可省，默认用本 skill 自带模板）
    python scripts/build.py --model work/model.js --out ../课前图.html

    # 升级引擎：从旧成品里提取 MODEL，注入新模板
    python scripts/build.py --from-html ../旧图.html --out ../旧图.html

    # 生成 + 全套自检（几何断言 + 单文件体检）
    python scripts/build.py --model work/model.js --out ../课前图.html --verify

生成后自动做两件事：① 查控制字符 ② node --check 校验 script 块。
加 --verify 再跑：③ selftest.mjs 几何断言 ④ check_html.py 单文件体检。
"""
import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile

START = '/* ---- MODEL START ---- */'
END = '/* ---- MODEL END ---- */'

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
DEFAULT_TPL = os.path.join(SKILL, 'assets', 'template.html')


def cut(html, label='文件'):
    i = html.find(START)
    j = html.find(END)
    if i < 0 or j < 0:
        sys.exit(f'[x] {label}里找不到 MODEL 标记，无法定位注入点')
    return i, j + len(END)


def splice(tpl, model):
    i, j = cut(tpl, '模板')
    body = model.strip()
    if not body.startswith('/*'):
        body = START + '\n' + body + '\n' + END
    return tpl[:i] + body + tpl[j:]


def check_control_chars(out):
    bad = [(k, f'U+{ord(c):04X}') for k, c in enumerate(out)
           if ord(c) < 9 or 11 <= ord(c) <= 31]
    if bad:
        print('[x] 输出里含控制字符（多半是 \\f 被转义了）：', bad[:6])
        return False
    return True


def check_js(out):
    node = shutil.which('node')
    if not node:
        print('[!] 没找到 node，跳过语法检查')
        return True
    blocks = re.findall(r'<script>([\s\S]*?)</script>', out)
    if not blocks:
        print('[!] 没找到 script 块')
        return True
    ok = True
    for idx, block in enumerate(blocks):
        fd, path = tempfile.mkstemp(suffix='.js')
        try:
            with os.fdopen(fd, 'w', encoding='utf-8') as fh:
                fh.write(block)
            r = subprocess.run([node, '--check', path],
                               capture_output=True, text=True)
            if r.returncode != 0:
                ok = False
                print(f'[x] script[{idx}] 语法错误：\n{r.stderr[:800]}')
        finally:
            os.unlink(path)
    if ok:
        print(f'[✓] 语法检查通过（{len(blocks)} 个 script 块）')
    return ok


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    return r.returncode, (r.stdout or '') + (r.stderr or '')


def verify(out_path):
    """跑几何断言 + 单文件体检，两道关都过才算成。"""
    print('\n' + '─' * 60)
    ok = True

    node = shutil.which('node')
    if node:
        selftest = os.path.join(HERE, 'selftest.mjs')
        code, txt = run([node, selftest, out_path])
        print(txt.rstrip())
        if code != 0:
            ok = False
    else:
        print('[!] 没找到 node，跳过几何断言')

    code, txt = run([sys.executable, os.path.join(HERE, 'check_html.py'), out_path])
    print(txt.rstrip())
    if code != 0:
        ok = False

    print('─' * 60)
    print('[✓] 全部检查通过，可以交付' if ok else '[x] 有检查未通过，先修再交')
    return ok


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--template', default=DEFAULT_TPL,
                    help='模板路径（默认用本 skill 的 assets/template.html）')
    ap.add_argument('--out', required=True, help='输出 HTML 路径')
    ap.add_argument('--verify', action='store_true',
                    help='生成后跑几何断言与单文件体检')
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument('--model', help='独立 MODEL 的 .js 文件')
    g.add_argument('--from-html', help='从已有成品里提取 MODEL')
    a = ap.parse_args()

    if not os.path.isfile(a.template):
        sys.exit(f'[x] 找不到模板：{a.template}')

    tpl = open(a.template, encoding='utf-8').read()
    if a.model:
        model = open(a.model, encoding='utf-8').read()
        src = a.model
    else:
        old = open(a.from_html, encoding='utf-8').read()
        i, j = cut(old, '旧成品')
        model = old[i:j]
        src = a.from_html

    out = splice(tpl, model)
    with open(a.out, 'w', encoding='utf-8') as fh:
        fh.write(out)

    print(f'[✓] 已写入 {a.out}（{len(out)} 字节，MODEL 来自 {src}）')
    ok = check_control_chars(out) and check_js(out)
    if not ok:
        sys.exit(1)
    if a.verify:
        ok = verify(a.out)
    sys.exit(0 if ok else 1)


if __name__ == '__main__':
    main()
