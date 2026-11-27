# -*- coding: utf-8 -*-
"""
极简静态博客生成器 —— 只用 Python 标准库，没有第三方依赖。

用法：
    python build.py          生成站点到 docs/
    python build.py --serve  生成后本地起一个 http 服务预览

它做的事只有四步：
    1. 读 content/*.md
    2. 把 Markdown 转成 HTML
    3. 套上 templates/ 里的模板
    4. 写到 docs/
"""

import html
import re
import shutil
import sys
from datetime import datetime, timedelta, timezone
from email.utils import format_datetime
from pathlib import Path

import config


# ============================================================
# 一、Markdown 解析
# 只支持写博客真正会用到的那几种语法，够用就好。
# ============================================================

RE_INLINE_CODE = re.compile(r"`([^`\n]+)`")
RE_BOLD = re.compile(r"\*\*(.+?)\*\*")
RE_ITALIC = re.compile(r"(?<!\*)\*(?!\s)(.+?)(?<!\s)\*(?!\*)")
RE_IMG = re.compile(r"!\[([^\]]*)\]\(([^)\s]+)\)")
RE_LINK = re.compile(r"\[([^\]]+)\]\(([^)\s]+)\)")

RE_HEADING = re.compile(r"^(#{1,6})\s+(.*)$")
RE_UL = re.compile(r"^\s*[-*+]\s+(.*)$")
RE_OL = re.compile(r"^\s*\d+\.\s+(.*)$")
RE_HR = re.compile(r"^(?:-{3,}|\*{3,})$")


def inline(text):
    """处理一行文字里的行内语法：`代码` **加粗** *斜体* 链接 图片。"""
    # 行内代码先换成占位符，免得里面的 * 和 _ 被当成强调
    codes = []

    def stash(m):
        codes.append(m.group(1))
        return "\x00%d\x00" % (len(codes) - 1)

    text = RE_INLINE_CODE.sub(stash, text)
    text = html.escape(text, quote=False)

    # 图片要在链接之前处理，否则 ![...](...) 会被链接规则先吃掉
    text = RE_IMG.sub(r'<img src="\2" alt="\1" loading="lazy">', text)
    text = RE_LINK.sub(r'<a href="\2">\1</a>', text)
    text = RE_BOLD.sub(r"<strong>\1</strong>", text)
    text = RE_ITALIC.sub(r"<em>\1</em>", text)

    def pop(m):
        return "<code>%s</code>" % html.escape(codes[int(m.group(1))])

    return re.sub(r"\x00(\d+)\x00", pop, text)


def is_block_start(line):
    """判断这一行是不是一个新块的开头（用来决定段落在哪里结束）。"""
    s = line.strip()
    if not s:
        return True
    if s.startswith("```") or s.startswith(">"):
        return True
    if RE_HEADING.match(s) or RE_UL.match(line) or RE_OL.match(line):
        return True
    if RE_HR.match(s):
        return True
    return False


def markdown_to_html(text):
    """把整篇 Markdown 切成块，逐块转换。"""
    lines = text.split("\n")
    out = []
    i, n = 0, len(lines)

    while i < n:
        line = lines[i]
        s = line.strip()

        if not s:
            i += 1
            continue

        # 围栏代码块
        if s.startswith("```"):
            lang = s[3:].strip()
            i += 1
            buf = []
            while i < n and not lines[i].strip().startswith("```"):
                buf.append(lines[i])
                i += 1
            i += 1
            body = html.escape("\n".join(buf))
            cls = ' class="lang-%s"' % lang if lang else ""
            out.append("<pre><code%s>%s</code></pre>" % (cls, body))
            continue

        # 标题
        m = RE_HEADING.match(s)
        if m:
            level = len(m.group(1))
            out.append("<h%d>%s</h%d>" % (level, inline(m.group(2)), level))
            i += 1
            continue

        # 分隔线
        if RE_HR.match(s):
            out.append("<hr>")
            i += 1
            continue

        # 引用块
        if s.startswith(">"):
            buf = []
            while i < n and lines[i].strip().startswith(">"):
                buf.append(lines[i].strip().lstrip(">").strip())
                i += 1
            out.append("<blockquote><p>%s</p></blockquote>" % inline(" ".join(buf)))
            continue

        # 无序列表
        if RE_UL.match(line):
            buf = []
            while i < n and RE_UL.match(lines[i]):
                buf.append(RE_UL.match(lines[i]).group(1))
                i += 1
            items = "".join("<li>%s</li>" % inline(b) for b in buf)
            out.append("<ul>%s</ul>" % items)
            continue

        # 有序列表
        if RE_OL.match(line):
            buf = []
            while i < n and RE_OL.match(lines[i]):
                buf.append(RE_OL.match(lines[i]).group(1))
                i += 1
            items = "".join("<li>%s</li>" % inline(b) for b in buf)
            out.append("<ol>%s</ol>" % items)
            continue

        # 段落：一直吃到下一个块的开头
        buf = [line.strip()]
        i += 1
        while i < n and not is_block_start(lines[i]):
            buf.append(lines[i].strip())
            i += 1
        out.append("<p>%s</p>" % inline(" ".join(buf)))

    return "\n".join(out)


# ============================================================
# 二、读文章
# 文件开头用 --- 包起来的几行是元信息（front matter）。
# ============================================================

def parse_front_matter(text):
    meta = {}
    if not text.startswith("---"):
        return meta, text

    parts = text.split("---", 2)
    if len(parts) < 3:
        return meta, text

    for line in parts[1].strip().split("\n"):
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        meta[key.strip()] = value.strip()

    return meta, parts[2].lstrip("\n")


def read_posts():
    posts = []
    for path in sorted(Path(config.CONTENT_DIR).glob("*.md")):
        raw = path.read_text(encoding="utf-8")
        meta, body = parse_front_matter(raw)

        title = meta.get("title") or path.stem
        date_str = meta.get("date") or datetime.fromtimestamp(path.stat().st_mtime).strftime("%Y-%m-%d")
        tags = [t.strip() for t in meta.get("tags", "").split(",") if t.strip()]
        summary = meta.get("summary", "")

        body_html = markdown_to_html(body)
        # 摘要没写就取正文前 80 个字
        if not summary:
            plain = re.sub(r"<[^>]+>", "", body_html).replace("\n", " ")
            summary = plain[:80] + ("…" if len(plain) > 80 else "")

        # 估算阅读时间：中文按每分钟 400 字
        plain_len = len(re.sub(r"<[^>]+>", "", body_html))
        minutes = max(1, round(plain_len / 400))

        posts.append({
            "slug": path.stem,
            "title": title,
            "date": date_str,
            "date_disp": date_str,
            "tags": tags,
            "summary": summary,
            "html": body_html,
            "minutes": minutes,
            "is_page": meta.get("type") == "page",
        })

    # 按日期倒序，新的在前
    posts.sort(key=lambda p: (p["date"], p["slug"]), reverse=True)
    return posts


# ============================================================
# 三、模板渲染
# 模板里写 {{key}}，这里做简单的字符串替换。
# ============================================================

def render_tpl(name, **kw):
    tpl = (Path(config.TPL_DIR) / name).read_text(encoding="utf-8")
    for key, value in kw.items():
        tpl = tpl.replace("{{%s}}" % key, str(value))
    return tpl


def render_page(inner_tpl, page_title=None, **kw):
    """先渲染页内内容，再套进 base.html 这一层壳。"""
    body = render_tpl(inner_tpl, **kw)
    return render_tpl(
        "base.html",
        page_title=page_title or config.SITE_NAME,
        site_name=config.SITE_NAME,
        site_desc=config.SITE_DESC,
        author=config.AUTHOR,
        year=datetime.now().year,
        nav=kw.get("nav", ""),
        content=body,
    )


def post_card(p, base=""):
    tags = "".join('<span class="tag">%s</span>' % t for t in p["tags"])
    return (
        '<article class="card">'
        '<h2><a href="%s%s.html">%s</a></h2>'
        '<div class="meta">%s · %d 分钟 %s</div>'
        '<p class="summary">%s</p>'
        "</article>"
    ) % (base, p["slug"], p["title"], p["date_disp"], p["minutes"], tags, p["summary"])


# ============================================================
# 四、生成
# ============================================================

def _rfc822(date_str):
    """RSS 要求的时间格式，例如 Fri, 27 Nov 2026 00:00:00 +0800。"""
    dt = datetime.strptime(date_str, "%Y-%m-%d").replace(tzinfo=timezone(timedelta(hours=8)))
    return format_datetime(dt)


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def build():
    out = Path(config.OUT_DIR)
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)

    # 静态文件原样拷过去
    if Path(config.STATIC_DIR).exists():
        shutil.copytree(config.STATIC_DIR, out, dirs_exist_ok=True)

    posts = [p for p in read_posts() if not p["is_page"]]
    pages = [p for p in read_posts() if p["is_page"]]

    # 上一篇 / 下一篇（列表已按日期倒序）
    for idx, p in enumerate(posts):
        p["prev"] = posts[idx + 1] if idx + 1 < len(posts) else None  # 更早的一篇
        p["next"] = posts[idx - 1] if idx > 0 else None              # 更新的一篇

    nav_links = "".join(
        '<a href="%s.html">%s</a>' % (pg["slug"], pg["title"]) for pg in pages
    )

    # --- 首页 ---
    cards = "\n".join(post_card(p) for p in posts[: config.PAGE_SIZE])
    write(out / "index.html", render_page(
        "index.html",
        site_name=config.SITE_NAME,
        site_desc=config.SITE_DESC,
        author=config.AUTHOR,
        year=datetime.now().year,
        nav=nav_links,
        content=cards or "<p>还没有文章。</p>",
    ))

    # --- 文章页 ---
    for idx, p in enumerate(posts):
        prev_link = ('<a href="%s.html">← %s</a>' % (p["prev"]["slug"], p["prev"]["title"])) if p["prev"] else "<span></span>"
        next_link = ('<a href="%s.html">%s →</a>' % (p["next"]["slug"], p["next"]["title"])) if p["next"] else "<span></span>"
        tags = " ".join('<span class="tag">%s</span>' % t for t in p["tags"])
        write(out / ("%s.html" % p["slug"]), render_page(
            "post.html",
            page_title=p["title"],
            site_name=config.SITE_NAME,
            author=config.AUTHOR,
            year=datetime.now().year,
            title=p["title"],
            date=p["date_disp"],
            minutes=p["minutes"],
            tags=tags,
            content=p["html"],
            prev=prev_link,
            next=next_link,
        ))

    # --- 归档页 ---
    rows = []
    for year in sorted({p["date"][:4] for p in posts}, reverse=True):
        rows.append("<h2>%s</h2><ul class='archive'>" % year)
        for p in posts:
            if p["date"][:4] == year:
                rows.append(
                    '<li><span class="d">%s</span> <a href="%s.html">%s</a></li>'
                    % (p["date"][5:], p["slug"], p["title"])
                )
        rows.append("</ul>")
    write(out / "archive.html", render_page(
        "archive.html",
        page_title="归档 · " + config.SITE_NAME,
        site_name=config.SITE_NAME,
        author=config.AUTHOR,
        year=datetime.now().year,
        nav=nav_links,
        content="\n".join(rows) or "<p>还没有文章。</p>",
    ))

    # --- 标签页 ---
    tag_map = {}
    for p in posts:
        for t in p["tags"]:
            tag_map.setdefault(t, []).append(p)
    blocks = []
    for t in sorted(tag_map):
        items = "".join(
            '<li><a href="%s.html">%s</a> <span class="d">%s</span></li>'
            % (p["slug"], p["title"], p["date_disp"])
            for p in tag_map[t]
        )
        blocks.append('<h2 id="%s">%s <small>%d</small></h2><ul class="archive">%s</ul>'
                      % (t, t, len(tag_map[t]), items))
    write(out / "tags.html", render_page(
        "archive.html",
        page_title="标签 · " + config.SITE_NAME,
        site_name=config.SITE_NAME,
        author=config.AUTHOR,
        year=datetime.now().year,
        nav=nav_links,
        content="\n".join(blocks) or "<p>还没有标签。</p>",
    ))

    # --- 独立页面（about.md 之类）---
    for pg in pages:
        write(out / ("%s.html" % pg["slug"]), render_page(
            "post.html",
            page_title=pg["title"],
            site_name=config.SITE_NAME,
            author=config.AUTHOR,
            year=datetime.now().year,
            title=pg["title"],
            date=pg["date_disp"],
            minutes=pg["minutes"],
            tags="",
            content=pg["html"],
            prev="<span></span>",
            next="<span></span>",
        ))

    # --- RSS ---
    site_url = config.SITE_URL
    items = "".join(
        "<item><title>%s</title><link>%s%s.html</link>"
        "<pubDate>%s</pubDate><description>%s</description></item>"
        % (
            html.escape(p["title"]),
            site_url,
            p["slug"],
            _rfc822(p["date"]),
            html.escape(p["summary"]),
        )
        for p in posts[:20]
    )
    write(out / "feed.xml", (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<rss version="2.0"><channel>'
        "<title>%s</title><description>%s</description>"
        "<link>%s</link>%s</channel></rss>"
    ) % (html.escape(config.SITE_NAME), html.escape(config.SITE_DESC), site_url, items))

    # --- 让 GitHub Pages 别跑 Jekyll（否则 _ 开头的文件会被忽略）---
    write(out / ".nojekyll", "")

    print("生成完成：%d 篇文章，%d 个页面 → %s/" % (len(posts), len(pages), out.resolve()))


def main():
    build()
    if "--serve" in sys.argv:
        import http.server
        import socketserver
        import webbrowser

        port = 8000
        handler = lambda *a, **kw: http.server.SimpleHTTPRequestHandler(*a, directory=config.OUT_DIR, **kw)
        with socketserver.TCPServer(("127.0.0.1", port), handler) as httpd:
            url = "http://127.0.0.1:%d/" % port
            print("本地预览：%s  （Ctrl+C 停止）" % url)
            webbrowser.open(url)
            httpd.serve_forever()


if __name__ == "__main__":
    main()
