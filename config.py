# -*- coding: utf-8 -*-
"""
站点配置。想改站点名字、作者、简介，只改这个文件，然后重新跑 build.py。
"""

# ↓↓↓ 改这一行：你的网名（公开页面上显示的名字）
AUTHOR = "你的ID"

# ↓↓↓ 改这一行：站点名（浏览器标签页和页头显示）
SITE_NAME = "代码与题"

# ↓↓↓ 改这一行：一句话简介
SITE_DESC = "一个大一开始写代码的人的记录：环境、报错、题解。"

# 首页每页显示几篇
PAGE_SIZE = 10

# 输出目录（build.py 会清空并重建它）
OUT_DIR = "docs"

# 输入目录
CONTENT_DIR = "content"
TPL_DIR = "templates"
STATIC_DIR = "static"
