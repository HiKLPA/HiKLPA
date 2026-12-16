# -*- coding: utf-8 -*-
"""生成 GitHub 个人主页所需的 SVG 资源：头像、横幅、项目面板。

用法：
    python scripts/build_assets.py
输出：
    assets/avatar.png          圆形头像，供横幅内嵌
    assets/banner.svg          头部横幅：头像、简介、My Projects 标题
    assets/projects.svg        项目面板：同一背景内 2×2 四张项目卡片
"""
import base64
import io
import os
import re
from xml.sax.saxutils import escape

from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, "assets")
AVATAR_SRC = os.path.join(ASSETS, "avatar-src.png")
AVATAR_OUT = os.path.join(ASSETS, "avatar.png")

FONT = "'Segoe UI', 'PingFang SC', 'Hiragino Sans GB', 'Microsoft YaHei', 'Noto Sans SC', sans-serif"

# ---------------------------------------------------------------- 文本宽度估算

CJK = re.compile(r"[\u2e80-\u9fff\uf900-\ufaff\uff00-\uffef\u3000-\u303f]")


def char_w(ch, size):
    if CJK.match(ch):
        return size
    if ch == " ":
        return size * 0.30
    if ch.isdigit():
        return size * 0.56
    if ch.isupper():
        return size * 0.64
    return size * 0.53


def text_w(s, size):
    return sum(char_w(c, size) for c in s)


def tokenize(s):
    """CJK 按字切，连续 ASCII 单词作为整体，避免断词。"""
    tokens, buf = [], ""
    for ch in s:
        if CJK.match(ch) or ch in "，。、；：·":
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


# ---------------------------------------------------------------- 头像

def build_avatar(size=240):
    src = AVATAR_SRC if os.path.exists(AVATAR_SRC) else AVATAR_OUT
    im = Image.open(src).convert("RGBA")
    im = im.resize((size, size), Image.LANCZOS)
    scale = 4
    mask = Image.new("L", (size * scale, size * scale), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, size * scale - 1, size * scale - 1), fill=255)
    mask = mask.resize((size, size), Image.LANCZOS)
    out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    out.paste(im, (0, 0), mask)
    out.save(AVATAR_OUT)
    return out


# ---------------------------------------------------------------- 横幅

def build_banner(avatar_img):
    W, H = 816, 470
    buf = io.BytesIO()
    avatar_img.save(buf, format="PNG")
    b64 = base64.b64encode(buf.getvalue()).decode("ascii")

    cx, cy, r = 408, 104, 62
    lines = [
        "AI Product Manager & Full-stack Developer",
        "Sun Yat-sen University · Software Engineering",
        "Focus on AI product design and LLM interaction.",
        "1157559639@qq.com",
    ]
    intro = []
    y = 262
    for i, t in enumerate(lines):
        fill = "#8b949e"
        intro.append(
            f'<text x="{cx}" y="{y}" text-anchor="middle" font-family="{FONT}" '
            f'font-size="15.5" fill="{fill}">{esc(t)}</text>'
        )
        y += 26

    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="HiKLPA — AI Product Manager">
  <defs>
    <clipPath id="av"><circle cx="{cx}" cy="{cy}" r="{r}"/></clipPath>
    <radialGradient id="glow" cx="50%" cy="22%" r="60%">
      <stop offset="0%" stop-color="#58a6ff" stop-opacity="0.10"/>
      <stop offset="100%" stop-color="#0d1117" stop-opacity="0"/>
    </radialGradient>
  </defs>
  <rect x="0.5" y="0.5" width="{W-1}" height="{H-1}" rx="18" fill="#0d1117" stroke="#21262d"/>
  <rect x="1" y="1" width="{W-2}" height="{H-2}" rx="18" fill="url(#glow)"/>
  <circle cx="{cx}" cy="{cy}" r="{r+5}" fill="none" stroke="#30363d" stroke-width="2"/>
  <image x="{cx-r}" y="{cy-r}" width="{2*r}" height="{2*r}" href="data:image/png;base64,{b64}" clip-path="url(#av)"/>
  <text x="{cx}" y="226" text-anchor="middle" font-family="{FONT}" font-size="40" font-weight="800" fill="#e6edf3">Hello, I&apos;m HiKLPA</text>
  {chr(10).join("  " + s for s in intro).strip()}
  <text x="{cx}" y="424" text-anchor="middle" font-family="{FONT}" font-size="27" font-weight="700" fill="#e6edf3">My Projects</text>
  <rect x="{cx-24}" y="440" width="48" height="4" rx="2" fill="#58a6ff"/>
</svg>
'''
    path = os.path.join(ASSETS, "banner.svg")
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(svg)
    return path


# ---------------------------------------------------------------- 项目卡片

CARDS = [
    dict(
        file="project-primebotx.svg",
        no="01",
        kicker="ROBOTICS · AI INTERACTION",
        title="PrimebotX 人机 AI 交互控制台",
        subtitle="校企合作科研 · 二次开发与软硬件交互设计",
        desc="为启元机器人定制商业化场景的 AI 增值服务，围绕导览与学习场景搭建交互路径，输出需求池与技术选型，交付可调试 MVP。",
        tags=["需求分析", "交互设计", "LLM 约束", "MVP"],
        c1="#2563eb", c2="#22d3ee",
    ),
    dict(
        file="project-traffic.svg",
        no="02",
        kicker="TRAFFIC · SIMULATION",
        title="车路云 AI 交通动态管控平台",
        subtitle="竞赛项目 · toB / toG 交管调控仿真平台",
        desc="以 AI 大模型完成方案落地前的策略演算，结合官方文档梳理竞品与差异化定位，产出需求池、优先级与验收口径。",
        tags=["需求定义", "竞品分析", "护栏设计", "验收口径"],
        c1="#0d9488", c2="#4ade80",
    ),
    dict(
        file="project-wordbout.svg",
        no="03",
        kicker="EDTECH · FULL-STACK",
        title="Wordbout 融合 AI 的外语学习软件",
        subtitle="独立全栈开发",
        desc="面向四六级与考研人群的 AI 英语学习应用，拆解学习链路断点，划分免费与阶梯付费权益，以 Expo 与 React Native 交付可装机 MVP。",
        tags=["学习链路", "商业化", "Expo / RN", "原型设计"],
        c1="#BE4B3E", c2="#f59e0b",
    ),
    dict(
        file="project-campus.svg",
        no="04",
        kicker="CULTURE · 3D WEB",
        title="学院 IP 文化 AI 交互网站",
        subtitle="独立全栈开发",
        desc="面向学院传播与新生教育的文化交互站点，界定视觉语言与内容边界，以 AI 建模与开源动效实现轻量交互验证。",
        tags=["需求调研", "视觉体系", "Blender", "Three.js"],
        c1="#7c3aed", c2="#ec4899",
    ),
]


CARD_LINKS = {
    "project-primebotx.svg": "https://github.com/HiKLPA/PrimebotX",
    "project-traffic.svg": "https://github.com/HiKLPA/Dynamic_Traffic",
    "project-wordbout.svg": "https://github.com/HiKLPA/Wordbout",
    "project-campus.svg": "https://github.com/HiKLPA/STRCAT_Online",
}


def build_card_group(c, idx, x, y, W, H):
    PAD = 22
    CW = W - PAD * 2
    COVER = 100
    uid = "c%d" % idx
    parts = []

    ty = COVER + 30
    title_lines = wrap(c["title"], 19, CW)
    for ln in title_lines[:2]:
        parts.append(
            f'<text x="{PAD}" y="{ty}" font-family="{FONT}" font-size="19" font-weight="700" fill="#f0f6fc">{esc(ln)}</text>'
        )
        ty += 25
    ty = ty - 25 + 21
    parts.append(
        f'<text x="{PAD}" y="{ty}" font-family="{FONT}" font-size="12" fill="#8b949e">{esc(c["subtitle"])}</text>'
    )
    ty += 23
    for ln in wrap(c["desc"], 12.5, CW)[:3]:
        parts.append(
            f'<text x="{PAD}" y="{ty}" font-family="{FONT}" font-size="12.5" fill="#8b949e">{esc(ln)}</text>'
        )
        ty += 18.5
    ty = ty - 18.5 + 17
    tx = PAD
    for t in c["tags"]:
        tw = text_w(t, 11.5)
        pw = tw + 20
        if tx + pw > W - PAD + 2:
            tx = PAD
            ty += 27
        parts.append(
            f'<rect x="{tx:.1f}" y="{ty:.1f}" width="{pw:.1f}" height="21" rx="6" fill="#1f6feb" fill-opacity="0.18"/>'
            f'<text x="{tx+10:.1f}" y="{ty+14.5:.1f}" font-family="{FONT}" font-size="11.5" fill="#79c0ff">{esc(t)}</text>'
        )
        tx += pw + 7
    parts.append(
        f'<text x="{PAD}" y="{H-18}" font-family="{FONT}" font-size="12.5" font-weight="600" fill="#58a6ff">View Details →</text>'
    )

    href = CARD_LINKS.get(c["file"], "#")
    return f'''  <g transform="translate({x},{y})">
    <a href="{href}" target="_blank">
    <defs>
      <clipPath id="{uid}"><rect x="0.5" y="0.5" width="{W-1}" height="{H-1}" rx="12"/></clipPath>
      <linearGradient id="g{idx}" x1="0" y1="0" x2="1" y2="1">
        <stop offset="0%" stop-color="{c['c1']}"/>
        <stop offset="100%" stop-color="{c['c2']}"/>
      </linearGradient>
    </defs>
    <g clip-path="url(#{uid})">
      <rect x="0" y="0" width="{W}" height="{H}" fill="#161b22"/>
      <rect x="0" y="0" width="{W}" height="{COVER}" fill="url(#g{idx})"/>
      <circle cx="{W-40}" cy="8" r="66" fill="#ffffff" fill-opacity="0.07"/>
      <circle cx="{W-16}" cy="84" r="36" fill="#ffffff" fill-opacity="0.08"/>
      <text x="{W-22}" y="80" text-anchor="end" font-family="{FONT}" font-size="68" font-weight="800" fill="#ffffff" fill-opacity="0.18">{c['no']}</text>
      <text x="{PAD}" y="82" font-family="{FONT}" font-size="10" font-weight="600" letter-spacing="1.5" fill="#ffffff" fill-opacity="0.95">{esc(c['kicker'])}</text>
    </g>
    <rect x="0.5" y="0.5" width="{W-1}" height="{H-1}" rx="12" fill="none" stroke="#30363d"/>
    {chr(10).join("    " + p for p in parts).strip()}
    </a>
  </g>'''


def build_projects():
    W = 816
    P = 26
    G = 16
    CW = (W - P * 2 - G) // 2
    CH = 292
    H = P * 2 + CH * 2 + G
    cards = []
    for i, c in enumerate(CARDS):
        col, row = i % 2, i // 2
        x = P + col * (CW + G)
        y = P + row * (CH + G)
        cards.append(build_card_group(c, i, x, y, CW, CH))

    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="HiKLPA — Projects">
  <defs>
    <radialGradient id="panelGlow" cx="50%" cy="0%" r="70%">
      <stop offset="0%" stop-color="#58a6ff" stop-opacity="0.08"/>
      <stop offset="100%" stop-color="#0d1117" stop-opacity="0"/>
    </radialGradient>
  </defs>
  <rect x="0.5" y="0.5" width="{W-1}" height="{H-1}" rx="18" fill="#0d1117" stroke="#21262d"/>
  <rect x="1" y="1" width="{W-2}" height="{H-2}" rx="18" fill="url(#panelGlow)"/>
{chr(10).join(cards)}
</svg>
'''
    path = os.path.join(ASSETS, "projects.svg")
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(svg)
    return path


def main():
    os.makedirs(ASSETS, exist_ok=True)
    av = build_avatar()
    print("avatar:", AVATAR_OUT)
    print("banner:", build_banner(av))
    print("projects:", build_projects())


if __name__ == "__main__":
    main()
