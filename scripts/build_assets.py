# -*- coding: utf-8 -*-
"""生成 GitHub 个人主页整图（瑞士国际主义风格）。

用法：
    python scripts/build_assets.py
输出：
    assets/avatar.png          头像（方形、灰度）
    assets/profile.svg         整页：简介与 2×2 项目卡片同处一个白色背景
字体：
    scripts/fonts/Barlow-*.woff2        英文 Barlow（latin 子集）
    scripts/fonts/NotoSansSC-sub.woff2  中文思源黑体（按用字裁剪）
"""
import base64
import io
import os
import re
from xml.sax.saxutils import escape

from PIL import Image, ImageOps
from fontTools.ttLib import TTFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, "assets")
FONTS = os.path.join(ROOT, "scripts", "fonts")
AVATAR_SRC = os.path.join(ASSETS, "avatar-src.png")
AVATAR_OUT = os.path.join(ASSETS, "avatar.png")

FONT = "'Barlow', 'Source Han Sans SC', 'Noto Sans SC', 'Source Han Sans CN', 'PingFang SC', 'Microsoft YaHei', sans-serif"

INK = "#181818"
BODY = "#2D2D2D"
MUTED = "#555555"
RULE = "#E8E8E8"
RED = "#D82E2F"
BG = "#F5F5F5"

# ---------------------------------------------------------------- 文本宽度估算

CJK = re.compile(r"[\u2e80-\u9fff\uf900-\ufaff\uff00-\uffef\u3000-\u303f]")


def char_w(ch, size):
    if CJK.match(ch):
        return size
    if ch == " ":
        return size * 0.28
    if ch.isdigit():
        return size * 0.55
    if ch.isupper():
        return size * 0.63
    return size * 0.52


def text_w(s, size):
    return sum(char_w(c, size) for c in s)


def tokenize(s):
    """CJK 按字切，连续 ASCII 单词作为整体，避免断词。"""
    tokens, buf = [], ""
    for ch in s:
        if ch in "，。、；：！？）》」』·":
            if buf:
                tokens.append(buf)
                buf = ""
            if tokens:
                tokens[-1] += ch
            else:
                tokens.append(ch)
        elif CJK.match(ch):
            if buf:
                tokens.append(buf)
                buf = ""
            tokens.append(ch)
        elif ch == " ":
            if buf:
                tokens.append(buf)
                buf = ""
            tokens.append(" ")
        else:
            buf += ch
    if buf:
        tokens.append(buf)
    return tokens


def wrap(s, size, max_w):
    lines, cur = [], ""
    for tok in tokenize(s):
        if tok == " " and not cur:
            continue
        if text_w(cur + tok, size) <= max_w:
            cur += tok
        else:
            if cur.strip():
                lines.append(cur.rstrip())
            cur = "" if tok == " " else tok
    if cur.strip():
        lines.append(cur.rstrip())
    return lines


def esc(s):
    return escape(s)


# ---------------------------------------------------------------- 字体

def font_css():
    faces = []
    for w in (500, 600, 700):
        p = os.path.join(FONTS, "Barlow-%d.woff2" % w)
        b64 = base64.b64encode(open(p, "rb").read()).decode("ascii")
        faces.append(
            "@font-face{font-family:'Barlow';font-style:normal;font-weight:%d;"
            "src:url(data:font/woff2;base64,%s) format('woff2');}" % (w, b64)
        )
    p = os.path.join(FONTS, "NotoSansSC-sub.woff2")
    b64 = base64.b64encode(open(p, "rb").read()).decode("ascii")
    faces.append(
        "@font-face{font-family:'Source Han Sans SC';font-style:normal;font-weight:500 700;"
        "src:url(data:font/woff2;base64,%s) format('woff2');}" % b64
    )
    return "<style>\n" + "\n".join(faces) + "\n</style>"


# ---------------------------------------------------------------- 真实字宽（用于标题自适应）

_BARLOW = TTFont(os.path.join(FONTS, "Barlow-700.woff2"))
_NOTO = TTFont(os.path.join(FONTS, "NotoSansSC-sub.woff2"))


def _adv(font, ch):
    cmap = font.getBestCmap()
    g = cmap.get(ord(ch))
    if g is None:
        return None
    return font["hmtx"][g][0] / font["head"].unitsPerEm


def measure(s, size):
    """按内嵌字体的真实字宽计算像素宽度。"""
    w = 0.0
    for ch in s:
        a = _adv(_BARLOW, ch)
        if a is None:
            a = _adv(_NOTO, ch)
        w += (1.0 if a is None else a) * size
    return w


# ---------------------------------------------------------------- 头像

def build_avatar(size=256):
    src = AVATAR_SRC if os.path.exists(AVATAR_SRC) else AVATAR_OUT
    im = Image.open(src).convert("RGB").resize((size, size), Image.LANCZOS)
    im.save(AVATAR_OUT)
    return im


# ---------------------------------------------------------------- 项目数据

CARDS = [
    dict(
        no="01",
        kicker="ROBOTICS · AI INTERACTION",
        title="PrimebotX 机器人智能情感交互平台",
        subtitle="AI Native | 需求分析与软硬件交互设计",
        desc="校企合作科研项目，为提高特定商业化场景中人机交互的情感支持、对话仿真与动态感知水平，定制以启元机器人为硬件载体的 AI 虚拟增值服务及交互平台",
        tags=["需求调研与分析", "交互设计", "LLM 约束"],
        href="https://github.com/HiKLPA/PrimebotX",
    ),
    dict(
        no="02",
        kicker="TRAFFIC · SIMULATION",
        title="车路云 AI 交通动态管控平台",
        subtitle="AI Native | 需求分析与 AI 功能设计",
        desc="响应国家“人工智能+交通运输”相关政策，打造 toB / toG 的交通管控方案验证平台，主要通过 AI 为企业与交管部门提供多维度校验策略与高仿真参考结论",
        tags=["需求调研与分析", "竞品分析", "LLM 约束"],
        href="https://github.com/HiKLPA/Dynamic_Traffic",
    ),
    dict(
        no="03",
        kicker="EDTECH · FULL-STACK",
        title="Wordbout 外语学习软件",
        subtitle="AI-Enabled | 独立全栈开发",
        desc="面向高校四六级与考研人群的 AI 英语学习应用，包含查词与翻译、AI 词汇探索与问答、课程学习、练习与测验、AI 评分与建议等核心功能模块，缓解多工具切换造成的学习中断与数据割裂",
        tags=["需求调研与分析", "竞品分析", "商业方案", "验证与迭代"],
        href="https://github.com/HiKLPA/Wordbout",
    ),
    dict(
        no="04",
        kicker="CULTURE · 3D WEB",
        title="STRCAT 学院 IP 文化交互网站",
        subtitle="AI Native | 独立全栈开发",
        desc="面向学院文化传播与新生教育场景，通过模板化 AIGC 能力，搭建统一的对外文化宣传与院内社交平台，降低学院文化产品的生产与分享门槛",
        tags=["AIGC", "视觉设计", "交互设计"],
        href="https://github.com/HiKLPA/STRCAT_Online",
    ),
]


def build_card_group(c, x, y, W, H):
    CW = W
    parts = []

    # 顶部分隔线
    parts.append(f'<rect x="0" y="0" width="{CW}" height="1.5" fill="{INK}"/>')
    # 序号
    parts.append(
        f'<text x="0" y="52" font-family="{FONT}" font-size="48" font-weight="700" '
        f'fill="{RED}">{c["no"]}</text>'
    )
    # 英文分类
    parts.append(
        f'<text x="{CW}" y="34" text-anchor="end" font-family="{FONT}" font-size="12" '
        f'font-weight="600" fill="{MUTED}">{esc(c["kicker"])}</text>'
    )
    # 标题（过长时自动缩字号，保证不越过卡片宽度）
    tsize = 20.0
    while tsize > 12 and measure(c["title"], tsize) > CW - 4:
        tsize -= 0.5
    parts.append(
        f'<text x="0" y="96" font-family="{FONT}" font-size="{tsize:g}" font-weight="700" '
        f'fill="{INK}">{esc(c["title"])}</text>'
    )
    # 副标题
    parts.append(
        f'<text x="0" y="118" font-family="{FONT}" font-size="12" font-weight="500" '
        f'fill="{MUTED}">{esc(c["subtitle"])}</text>'
    )
    # 描述
    dy = 144
    for ln in wrap(c["desc"], 12, CW - 8)[:3]:
        parts.append(
            f'<text x="0" y="{dy}" font-family="{FONT}" font-size="12" font-weight="500" '
            f'fill="{BODY}">{esc(ln)}</text>'
        )
        dy += 18.5
    # 标签（纯文字，红色斜杠分隔）
    tag_y = H - 62
    spans = []
    for i, t in enumerate(c["tags"]):
        if i:
            spans.append(f'<tspan fill="{RED}"> / </tspan>')
        spans.append(f'<tspan>{esc(t)}</tspan>')
    parts.append(
        f'<text x="0" y="{tag_y}" font-family="{FONT}" font-size="12" font-weight="500" '
        f'fill="{BODY}">{"".join(spans)}</text>'
    )
    # 底部细线与链接
    parts.append(f'<rect x="0" y="{H-44}" width="{CW}" height="1" fill="{RULE}"/>')
    parts.append(
        f'<text x="0" y="{H-18}" font-family="{FONT}" font-size="12" font-weight="600" '
        f'fill="{RED}">VIEW DETAILS →</text>'
    )

    return f'''  <g transform="translate({x},{y})">
    <a href="{c["href"]}" target="_blank">
    {chr(10).join("    " + p for p in parts).strip()}
    </a>
  </g>'''


# ---------------------------------------------------------------- 整页

def build_profile(avatar_img):
    W = 816
    M = 32
    buf = io.BytesIO()
    avatar_img.save(buf, format="PNG")
    b64 = base64.b64encode(buf.getvalue()).decode("ascii")

    meta = [
        "Sun Yat-sen University · Software Engineering",
        "Focus on AI product design and LLM interaction.",
        "1157559639@qq.com",
    ]
    meta_svg = []
    y = 188
    for t in meta:
        meta_svg.append(
            f'<text x="{M}" y="{y}" font-family="{FONT}" font-size="14" font-weight="500" '
            f'fill="{MUTED}">{esc(t)}</text>'
        )
        y += 21

    AV = 128
    ax = W - M - AV
    ay = 32

    G = 32
    CW = (W - M * 2 - G) // 2
    CH = 272
    BOTTOM = 32
    # 页面比例 2:3（W=816 → H=1224），多余高度留作项目区上方的空白
    H = W * 3 // 2
    top = H - BOTTOM - (CH * 2 + G)
    cards = []
    for i, c in enumerate(CARDS):
        col, row = i % 2, i // 2
        x = M + col * (CW + G)
        yy = top + row * (CH + G)
        cards.append(build_card_group(c, x, yy, CW, CH))

    div_x = M + CW + G // 2
    div_y = top + CH + G // 2
    grid_bottom = top + CH * 2 + G

    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="HiKLPA — AI Product Manager">
  {font_css()}
  <rect x="0" y="0" width="{W}" height="{H}" fill="{BG}"/>

  <!-- 页眉 -->
  <rect x="{M}" y="32" width="10" height="10" fill="{RED}"/>
  <text x="{M+20}" y="41" font-family="{FONT}" font-size="11" font-weight="600" fill="{INK}">PORTFOLIO — AI PRODUCT MANAGER</text>
  <text x="{M-6}" y="132" font-family="{FONT}" font-size="96" font-weight="700" fill="{INK}">HiKLPA<tspan fill="{RED}">.</tspan></text>
  <text x="{M}" y="{ay+AV}" font-family="{FONT}" font-size="18" font-weight="600" fill="{INK}">AI Product Manager &amp; Full-stack Developer</text>
  {chr(10).join("  " + s for s in meta_svg).strip()}
  <image x="{ax}" y="{ay}" width="{AV}" height="{AV}" href="data:image/png;base64,{b64}" preserveAspectRatio="xMidYMid slice"/>

  <!-- 分隔线与栏目 -->
  <rect x="{M}" y="266" width="{W - M*2}" height="1.5" fill="{INK}"/>
  <text x="{M}" y="302" font-family="{FONT}" font-size="14" font-weight="700" fill="{INK}">SELECTED PROJECTS</text>

  <!-- 网格分隔线 -->
  <rect x="{div_x}" y="{top}" width="1" height="{grid_bottom - top}" fill="{RULE}"/>
  <rect x="{M}" y="{div_y}" width="{W - M*2}" height="1" fill="{RULE}"/>

{chr(10).join(cards)}
</svg>
'''
    path = os.path.join(ASSETS, "profile.svg")
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(svg)
    return path


def main():
    os.makedirs(ASSETS, exist_ok=True)
    av = build_avatar()
    print("avatar:", AVATAR_OUT)
    print("profile:", build_profile(av))


if __name__ == "__main__":
    main()
