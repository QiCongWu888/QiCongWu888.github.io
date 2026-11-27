# 我的博客（自写静态生成器）

零依赖的静态博客：一个 `build.py` + 一个 `templates/` + 一堆 Markdown。
生成结果在 `docs/`，可以直接交给 GitHub Pages。

## 目录结构

```
myblog/
├── config.py          站点配置：网名、站名、简介（只改这里）
├── build.py           生成器本体，约 260 行
├── content/           文章，一个 .md 一个文件
│   ├── about.md       独立页面（type: page）
│   ├── 2026-11-24-hello.md
│   ├── 2026-11-26-env.md
│   └── 2026-11-27-p1001.md
├── templates/         base.html（外壳） + index/post/archive（页内内容）
├── static/style.css   样式，会原样拷进 docs/
└── docs/              生成结果（要提交，GitHub Pages 从这里读）
```

## 怎么用

```powershell
cd D:\2-代码项目\myblog

python build.py          # 生成到 docs/
python build.py --serve  # 生成并起本地服务器预览（自动开浏览器）
```

## 怎么加一篇文章

在 `content/` 里新建 `2026-12-01-随便一个英文名.md`，开头写这段：

```markdown
---
title: 文章标题
date: 2026-12-01
tags: Python, 算法
summary: 一句话摘要，显示在首页
---

正文从这里开始。
```

然后 `python build.py`。文件名里的日期只是方便排序，真正的日期看 front matter。

## 支持的 Markdown

够用就行的子集：

- `#` 到 `######` 标题
- `**加粗**`、`*斜体*`、`` `行内代码` ``
- 三个反引号围栏代码块（带语言名会写成 `class="lang-xxx"`）
- `- ` 无序列表、`1. ` 有序列表
- `> 引用`、`---` 分隔线
- `[文字](链接)`、`![说明](图片路径)`

**不支持**：表格、脚注、HTML 混写。要加就自己改 `build.py` 里的 `markdown_to_html`。

## 发布到 GitHub Pages

1. 在 GitHub 上新建一个仓库，名字随意（比如 `blog`）
2. 运行（把地址换成你的）：

```powershell
.\deploy.ps1 -Repo https://github.com/你的用户名/blog.git
```

3. 打开仓库 → Settings → Pages → Source 选 **Deploy from a branch**，
   Branch 选 `main`，目录选 **/docs**，保存。
4. 等 1–2 分钟，地址是 `https://你的用户名.github.io/blog/`

## 换成自己的网名

打开 `config.py`，改第一行：

```python
AUTHOR = "你的ID"
```

然后重新 `python build.py`。

## 为什么输出到 docs/ 而不是 gh-pages 分支

因为这样只用一次 `git push`，不用维护两个分支——对一个人写博客足够了。
`docs/.nojekyll` 这个空文件是给 GitHub Pages 看的，告诉它别用 Jekyll 处理，否则某些文件会被忽略。
