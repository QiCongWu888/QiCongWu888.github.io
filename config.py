# -*- coding: utf-8 -*-
"""
站点配置。想改站点名字、作者、简介，只改这个文件，然后重新跑 build.py。
"""

# ↓↓↓ 改这一行：你的网名（公开页面上显示的名字）
AUTHOR = "启明"

# ↓↓↓ 改这一行：站点名（浏览器标签页和页头显示）
SITE_NAME = "启明记"

# ↓↓↓ 改这一行：一句话简介
SITE_DESC = "一个大一开始写代码的人：环境、报错、题解。"

# 站点地址（开了 GitHub Pages 之后换成真实地址，RSS 里要用）
SITE_URL = "https://qicongwu888.github.io/"

# 首页每页显示几篇
PAGE_SIZE = 10

# 输出目录（build.py 会清空并重建它）
OUT_DIR = "docs"

# 输入目录
CONTENT_DIR = "content"
TPL_DIR = "templates"
STATIC_DIR = "static"
