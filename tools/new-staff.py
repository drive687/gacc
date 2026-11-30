#!/usr/bin/env python3
"""GACC 档案库 · 职员卷宗生成器

从现有页面抽取共享壳层（页头 / 侧栏 / 页脚），按数据文件渲染四页卷宗并登记目录卡片。
壳层永远取自仓库里已有的 staff.html，因此生成结果与现有页面逐字节一致。

用法：
    python3 tools/new-staff.py --data tools/dossiers/<slug>.json
    python3 tools/new-staff.py --data ... --parts action,record   # 只补部分页
    python3 tools/new-staff.py --data ... --no-card               # 不动 staff.html

数据文件字段见 tools/dossiers/_template.json。字符串内允许直接写 HTML
（例如 <span class="redacted">██████</span>）。
"""

import argparse
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHELL_SOURCE = os.path.join(ROOT, "staff.html")
STAFF_INDEX = os.path.join(ROOT, "staff.html")

TOTAL_LABEL = '<span class="dossier-class">%s</span>'


# ── 壳层 ──────────────────────────────────────────────────────────────

def load_shell():
    src = open(SHELL_SOURCE, encoding="utf-8").read()
    head = re.search(r"<head>.*?</head>", src, re.S).group(0)
    top = re.search(
        r'<body data-page-id="staff">.*?<main class="content" id="main-content" tabindex="-1">\n',
        src, re.S).group(0)
    bottom = src[src.index("  </main>"):]
    return head, top, bottom


def render_page(title, content, shell):
    head, top, bottom = shell
    head = re.sub(r"<title>.*?</title>", "<title>%s</title>" % title, head, count=1, flags=re.S)
    return ('<!doctype html>\n<html lang="zh-CN">\n%s\n%s%s%s'
            % (head, top, content, bottom))


# ── 渲染片段 ──────────────────────────────────────────────────────────

def seal(arc_id, confidential="最高机密 · 授权签发 · CONFIDENTIAL"):
    return '''        <div class="seal-center" aria-hidden="true">
          <svg viewBox="0 0 120 120">
            <defs>
              <path id="%s" d="M60,60 m-41,0 a41,41 0 1,1 82,0 a41,41 0 1,1 -82,0"/>
            </defs>
            <circle cx="60" cy="60" r="57" fill="none" stroke="#9c2f26" stroke-width="3.5"/>
            <circle cx="60" cy="60" r="44" fill="none" stroke="#9c2f26" stroke-width="2"/>
            <text fill="#9c2f26" font-size="11.5" letter-spacing="3.2" font-family="serif">
              <textPath href="#%s" startOffset="0%%">GACC · 全球异常收容指挥部 · 机密档案 · GACC · 全球异常收容指挥部</textPath>
            </text>
            <text x="60" y="56" text-anchor="middle" fill="#9c2f26" font-size="22" font-family="serif" font-weight="800">GACC</text>
            <text x="60" y="80" text-anchor="middle" fill="#9c2f26" font-size="9">★ 机密 ★</text>
          </svg>
        </div>

        <div class="seal-footer">
          <div class="seal-rect">
            <div class="seal-title">GACC 全球异常收容指挥部</div>
            <div class="seal-sub">%s</div>
          </div>
        </div>
''' % (arc_id, arc_id, confidential)


def dl(rows, cls, indent=8):
    pad = " " * indent
    out = [pad + '<div class="dossier-fields%s">' % (" " + cls if cls else ""), pad + "  <dl>"]
    for k, v in rows:
        out.append(pad + "    <dt>%s</dt>" % k)
        out.append(pad + "    <dd>%s</dd>" % v)
    out += [pad + "  </dl>", pad + "</div>"]
    return "\n".join(out) + "\n"


def paras(items):
    return "\n".join("          <p>%s</p>" % p for p in items)


def section(title, items):
    return '''        <h2 class="dossier-section-title">%s</h2>
        <div class="dossier-narrative">
%s
        </div>
''' % (title, paras(items))


def act_link(href, label):
    return ('<a class="act-link" href="%s">%s'
            '<span class="act-link-arrow">→</span></a>' % (href, label))


# ── 四种页面 ──────────────────────────────────────────────────────────

def page_base(d, shell):
    slug, name, code = d["slug"], d["name"], d["code"]
    rows = list(d["fields"])
    if d.get("action_report") == "denied":
        rows.append(["行动报告", '<span class="no-access">⚠️ 没有访问权限</span>'])
    else:
        rows.append(["行动报告", act_link("./staff-%s-action.html" % slug, "行动报告")])

    photo = d.get("photo", "assets/staff-unknown.png")
    alt = d.get("photo_alt", "问号人型 · 未留存证件照")
    cap = d.get("photo_caption", "问号人型")
    seal_key = d.get("seal_key") or "Seal" + slug[:1].upper() + slug[1:]

    # 没有口述材料时，不出「个人口述档案」链接（与「没有访问权限」的既有做法一致）
    oral_line = ""
    if "oral" in d:
        oral_line = '          <p class="record-link">%s</p>\n' % act_link(
            "./staff-%s-oral.html" % slug, "个人口述档案")

    content = '''    <article class="dossier">
      <div class="dossier-paper">
        <div class="dossier-head">
          <span>%s</span>
          <span class="dossier-class">内部传阅 · 限制级</span>
        </div>
        <h1 class="dossier-title">%s</h1>
        <p class="dossier-sub">%s · 职员档案</p>

        <div class="dossier-body">
          <figure class="dossier-photo">
            <img src="./%s" alt="%s" />
            <figcaption>%s</figcaption>
          </figure>
%s        </div>

        <h2 class="dossier-section-title">经历档案</h2>
        <div class="dossier-narrative">
%s
%s        </div>

''' % (code, name, code, photo, alt, cap, dl(rows, "", 10), paras(d["experience"]),
       oral_line)

    content += seal("sealArc" + seal_key)
    if d.get("remarks") or "eval" in d:
        rem = paras(d.get("remarks", []))
        if "record" in d and d.get("action_report") == "denied":
            rem += ('\n          <p class="record-link">%s</p>\n'
                    % act_link("./staff-%s-record.html" % slug, "个人叙述记录"))
        if "eval" in d:
            rem += ('\n          <p class="record-link">%s</p>\n'
                    % act_link("./staff-%s-eval.html" % slug, d["eval"].get("link_label", "附加档案")))
        content += '''
        <h2 class="dossier-section-title">备注</h2>
        <div class="dossier-narrative">
%s        </div>

''' % rem
        content += seal("sealFooter" + seal_key, "最高机密 · 授权签发 · CONFIDENTIAL")

    content += '''      </div>
      <a class="dossier-back" href="./staff.html">← 返回职员档案</a>
    </article>
'''
    return render_page("%s · 职员档案 · GACC" % name, content, shell)


def page_oral(d, shell):
    slug, name, code = d["slug"], d["name"], d["code"]
    seal_key = d.get("seal_key") or "Seal" + slug[:1].upper() + slug[1:]
    o = d.get("oral_meta", {})
    head_label = o.get("head_label", "个人口述档案")
    head_class = o.get("head_class", "本人口述 · 原文照录")
    title_label = o.get("title_label", "个人口述档案")
    sub = o.get("sub", "%s · 本人自述" % code)
    section_title = o.get("section_title", "口述记录")
    method = o.get("method", "本人口述 · 原文照录")
    content = '''    <article class="dossier">
      <div class="dossier-paper">
        <div class="dossier-head">
          <span>%s · %s</span>
          <span class="dossier-class">%s</span>
        </div>
        <h1 class="dossier-title">%s · %s</h1>
        <p class="dossier-sub">%s</p>

%s
''' % (code, head_label, head_class, title_label, name, sub,
       dl([["人员", "%s · %s" % (name, code)], ["记录方式", method]], "act-fields"))

    content += section(section_title, d["oral"])
    content += "\n" + seal("sealArcOral" + seal_key, "机密 · 授权签发 · CONFIDENTIAL")
    content += '''      </div>
      <a class="dossier-back" href="./staff-%s.html">← 返回 %s 职员档案</a>
    </article>
''' % (slug, name)
    return render_page("%s · %s · GACC" % (title_label, name), content, shell)


def page_record(d, shell):
    slug, name, code = d["slug"], d["name"], d["code"]
    seal_key = d.get("seal_key") or "Seal" + slug[:1].upper() + slug[1:]
    content = '''    <article class="dossier">
      <div class="dossier-paper">
        <div class="dossier-head">
          <span>%s · 个人行动报告叙述记录</span>
          <span class="dossier-class">本人叙述 · 原文照录</span>
        </div>
        <h1 class="dossier-title">个人行动报告叙述记录 · %s</h1>
        <p class="dossier-sub">%s · 本人叙述</p>

%s
''' % (code, name, code, dl([["人员", "%s · %s" % (name, code)],
                             ["记录方式", "本人叙述 · 原文照录"]], "act-fields"))

    content += section("叙述记录", d["record"])
    content += "\n" + seal("sealArcRec" + seal_key, "机密 · 授权签发 · CONFIDENTIAL")
    content += '''      </div>
      <a class="dossier-back" href="./staff-%s%s.html">← 返回 %s %s</a>
    </article>
''' % (slug, "-action" if "action" in d else "", name,
        "行动报告" if "action" in d else "职员档案")
    return render_page("个人行动报告叙述记录 · %s · GACC" % name, content, shell)


def page_eval(d, shell):
    slug, name = d["slug"], d["name"]
    e = d["eval"]
    content = '''    <article class="dossier">
      <div class="dossier-paper">
        <div class="dossier-head">
          <span>%s</span>
          <span class="dossier-class">%s</span>
        </div>
        <h1 class="dossier-title">%s</h1>
        <p class="dossier-sub">%s</p>

%s
''' % (e["head_code"], e.get("head_class", "机密 · RESTRICTED"), e["title"],
        e["sub"], dl(e["fields"], "act-fields"))

    for sec in e["sections"]:
        content += section(sec["title"], sec["paragraphs"])

    content += "\n" + seal("sealArcEval", e.get("seal_confidential", "机密 · 授权签发 · CONFIDENTIAL"))
    content += '''      </div>
      <a class="dossier-back" href="./staff-%s.html">← 返回 %s 职员档案</a>
    </article>
''' % (slug, name)
    return render_page("%s · %s · GACC" % (e["title"], name), content, shell)


def page_action(d, shell):
    slug, name = d["slug"], d["name"]
    a = d["action"]
    content = '''    <article class="dossier">
      <div class="dossier-paper">
        <div class="dossier-head">
          <span>%s</span>
          <span class="dossier-class">%s</span>
        </div>
        <h1 class="dossier-title">%s</h1>
        <p class="dossier-sub">%s</p>

%s
''' % (a["head_code"], a.get("head_class", "机密 · RESTRICTED"), a["title"],
       a["sub"], dl(a["fields"], "act-fields"))

    for s in a["sections"]:
        content += section(s["title"], s["paragraphs"])

    content += '\n        <p class="record-link">%s</p>\n\n' % act_link(
        "./staff-%s-record.html" % slug, "个人行动报告叙述记录")
    content += seal("sealArcAct", a.get("seal_confidential", "机密 · 授权签发 · CONFIDENTIAL"))
    content += '''      </div>
      <a class="dossier-back" href="./staff-%s.html">← 返回 %s 职员档案</a>
    </article>
''' % (slug, name)
    op_name = a["title"].split("·")[-1].strip()
    return render_page("行动报告 · %s · GACC" % op_name, content, shell)


# ── 目录卡片 ──────────────────────────────────────────────────────────

CARD = '''      <a class="dossier-card" href="./staff-%s.html">
        <div class="dossier-card-body">
          <span class="dossier-card-code">%s</span>
          <h2 class="dossier-card-name">%s</h2>
          <p class="dossier-card-role">%s</p>
          <span class="dossier-card-enter">调阅卷宗 →</span>
        </div>
      </a>
'''


def card_number(code):
    m = re.search(r"(\d+)$", code)
    return int(m.group(1)) if m else 10 ** 6


CARD_RE = re.compile(r'(?ms)^      <a class="dossier-card".*?^      </a>\n')
GRID_OPEN = '<div class="dossier-grid">'


def upsert_card(d):
    src = open(STAFF_INDEX, encoding="utf-8").read()
    if re.search(r'href="\./staff-%s\.html"' % re.escape(d["slug"]), src):
        return "skip (卡片已存在)"

    start = src.index(GRID_OPEN) + len(GRID_OPEN)
    close = re.search(r'(?m)^    </div>$', src[start:])
    if not close:
        return "error (找不到目录结尾)"
    end = start + close.start()
    grid = src[start:end]

    blocks = list(CARD_RE.finditer(grid))
    if not blocks:
        return "error (找不到目录卡片)"

    n = card_number(d["code"])
    offset = blocks[-1].end()          # 默认追加到末尾
    for i, b in enumerate(blocks):
        m = re.search(r'dossier-card-code">([^<]+)<', b.group(0))
        if m and card_number(m.group(1)) > n:
            offset = b.start()
            print("目录：插到 %s 之前" % m.group(1))
            break

    marker = (CARD % (d["slug"], d["code"], d["name"], d["role"])) + "\n"
    src = src[:start] + grid[:offset] + marker + grid[offset:] + src[end:]
    open(STAFF_INDEX, "w", encoding="utf-8").write(src)
    return "inserted (%d 张卡片)" % (len(blocks) + 1)


# ── 主流程 ────────────────────────────────────────────────────────────

BUILDERS = {
    "base": (page_base, "staff-%s.html"),
    "oral": (page_oral, "staff-%s-oral.html"),
    "record": (page_record, "staff-%s-record.html"),
    "action": (page_action, "staff-%s-action.html"),
    "eval": (page_eval, "staff-%s-eval.html"),
}


def main():
    ap = argparse.ArgumentParser(description="生成 GACC 职员卷宗页面")
    ap.add_argument("--data", required=True, help="dossiers/<slug>.json")
    ap.add_argument("--parts", default="base,oral,record,action")
    ap.add_argument("--no-card", action="store_true", help="不更新 staff.html 目录")
    ap.add_argument("--force", action="store_true", help="覆盖已存在的页面")
    args = ap.parse_args()

    data = json.load(open(args.data, encoding="utf-8"))
    for need in ("slug", "name", "code", "role"):
        if need not in data:
            sys.exit("数据文件缺少字段：%s" % need)

    parts = [p.strip() for p in args.parts.split(",") if p.strip()]
    for p in parts:
        if p not in BUILDERS:
            sys.exit("未知页面类型：%s（可选 base/oral/record/action）" % p)
    # 按需校验：只生成哪几页，就只要求哪几页的数据
    needs = {"base": ("fields", "experience"), "oral": ("oral",),
             "record": ("record",), "action": ("action",), "eval": ("eval",)}
    for p in parts:
        for need in needs[p]:
            if need not in data:
                sys.exit("生成 %s 页需要数据字段：%s" % (p, need))

    shell = load_shell()
    written = []
    for p in parts:
        fn, pattern = BUILDERS[p]
        path = os.path.join(ROOT, pattern % data["slug"])
        if os.path.exists(path) and not args.force:
            print("跳过（已存在）：%s" % os.path.basename(path))
            continue
        open(path, "w", encoding="utf-8").write(fn(data, shell))
        written.append(os.path.basename(path))

    print("生成 %d 页：%s" % (len(written), ", ".join(written) or "无"))
    if not args.no_card and "base" in parts:
        print("目录：%s" % upsert_card(data))


if __name__ == "__main__":
    main()
