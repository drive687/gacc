#!/usr/bin/env python3
"""GACC 档案库 · 全站一致性校验

检查项：
  1) 内链与资源引用是否都存在
  2) 页头 / 侧栏 / 页脚是否与 staff.html 的壳层逐字节一致
  3) 职员卷宗四件套是否齐全（无权限字段除外）
  4) staff.html 卡片与卷宗页是否互为存在
  5) GACC-P 与 OP-RPT 编号是否唯一
  6) 标签配对（<div>/<article>/<p>/<dl> 等）

用法： python3 tools/validate.py
退出码 0 = 全部通过。
"""

import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)

errors = []
warnings = []


def err(msg):
    errors.append(msg)


def warn(msg):
    warnings.append(msg)


pages = sorted(glob.glob("*.html"))
src_staff = open("staff.html", encoding="utf-8").read()


def shell_of(text):
    h = re.search(r'<header class="topbar">.*?<main class="content" id="main-content" tabindex="-1">', text, re.S)
    f = re.search(r"  </main>.*?</html>", text, re.S)
    return (h.group(0) if h else None), (f.group(0) if f else None)


ref_head, ref_foot = shell_of(src_staff)

# 1) 链接与资源
for p in pages:
    s = open(p, encoding="utf-8").read()
    for h in re.findall(r'href="([^"#][^"]*)"', s):
        if h.startswith(("http://", "https://", "mailto:")):
            continue
        if not os.path.exists(h.lstrip("./")):
            err("%s: 死链 %s" % (p, h))
    for im in re.findall(r'src="([^"]+)"', s):
        if im.startswith(("http", "data:")):
            continue
        if not os.path.exists(im.lstrip("./")):
            err("%s: 缺资源 %s" % (p, im))

# 2) 壳层一致性
for p in pages:
    s = open(p, encoding="utf-8").read()
    h, f = shell_of(s)
    if h is None or f is None:
        err("%s: 缺少共享壳层结构" % p)
        continue
    h = re.sub(r' aria-current="page"', "", h)
    ref = re.sub(r' aria-current="page"', "", ref_head)
    if h != ref:
        err("%s: 页头/侧栏与 staff.html 不一致" % p)
    if f != ref_foot:
        err("%s: 页脚与 staff.html 不一致" % p)

# 3) 卷宗完整性：以主档链接为准，没材料就允许缺页（挂「没有访问权限」）
slugs = sorted({os.path.basename(p)[6:-5].split("-")[0] for p in glob.glob("staff-*.html")})
for slug in slugs:
    base = "staff-%s.html" % slug
    have = {k: os.path.exists("staff-%s-%s.html" % (slug, k)) for k in ("oral", "record", "action")}
    b = open(base, encoding="utf-8").read()
    oral_linked = bool(re.search(r'href="\./staff-%s-oral\.html"' % re.escape(slug), b))
    if oral_linked and not have["oral"]:
        err("%s: 链到口述页但文件不存在" % base)
    if have["oral"] and not oral_linked:
        warn("%s: 有口述页但主档未链接" % base)
    # 只认「行动报告」这一行的无权限标注，其它字段的遮蔽属正常设定
    m = re.search(r"<dt>行动报告</dt>\s*<dd>(.*?)</dd>", b, re.S)
    denied = bool(m and "没有访问权限" in m.group(1))
    for k in ("record", "action"):
        if not have[k] and not denied:
            err("%s: 缺 %s 页且未标注无权限" % (base, k))
        if have[k] and denied:
            linked_ok = ('staff-%s-record.html' % slug) in b if k == "record" else False
            if not linked_ok:
                warn("%s: 有 %s 页但行动报告仍标注无权限" % (base, k))
    if have["action"] and not have["record"]:
        err("%s: 有行动报告但缺叙述记录" % base)

# 4) 目录卡片
codes = re.findall(r'dossier-card-code">([^<]+)<', src_staff)
linked = set(re.findall(r'href="\./staff-([a-z0-9-]+)\.html"', src_staff))
if len(linked) != len(codes):
    err("staff.html: 卡片数 %d 与链接数 %d 不符" % (len(codes), len(linked)))
for slug in slugs:
    if slug not in linked:
        err("staff.html: 卷宗 %s 未登记卡片" % slug)
for s in linked:
    if not os.path.exists("staff-%s.html" % s):
        err("staff.html: 卡片指向不存在的 %s" % s)
if codes != sorted(codes, key=lambda c: int(re.search(r"(\d+)$", c).group(1))):
    err("staff.html: 卡片未按编号排序")

# 5) 编号唯一
seen = {}
for p in glob.glob("staff-*.html"):
    s = open(p, encoding="utf-8").read()
    m = re.search(r"GACC-P-(\d+)", s)
    if m and not p.endswith(("-oral.html", "-record.html", "-action.html", "-eval.html")):
        seen.setdefault(m.group(1), []).append(p)
for code, ps in seen.items():
    if len(ps) > 1:
        err("GACC-P-%s 重复：%s" % (code, ", ".join(sorted(ps))))
ops = {}
for p in glob.glob("staff-*-action.html"):
    s = open(p, encoding="utf-8").read()
    m = re.search(r"OP-RPT-(\d+)", s)
    if m:
        ops.setdefault(m.group(1), []).append(p)
for code, ps in ops.items():
    if len(ps) > 1:
        warn("OP-RPT-%s 被多页复用：%s" % (code, ", ".join(sorted(ps))))

# 6) 标签配对
for p in glob.glob("*.html"):
    s = open(p, encoding="utf-8").read()
    body = s[s.index("<body"):]
    for tag in ("div", "article", "dl", "figure", "nav", "main", "header", "footer", "p"):
        o = len(re.findall(r"<%s[\s>]" % tag, body))
        c = len(re.findall(r"</%s>" % tag, body))
        if o != c:
            err("%s: <%s> 开合不匹配（%d/%d）" % (p, tag, o, c))

# 输出
print("页面 %d 个" % len(pages))
if warnings:
    print("\n警告 %d 条：" % len(warnings))
    for w in warnings:
        print("  ! " + w)
if errors:
    print("\n错误 %d 条：" % len(errors))
    for e in errors:
        print("  ✗ " + e)
    sys.exit(1)
print("\n全部通过。")
