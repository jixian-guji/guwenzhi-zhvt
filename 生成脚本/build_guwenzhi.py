# -*- coding: utf-8 -*-
r"""《古文觀止》竖排雕版 2 册 + 独立总目 生成器（2026-12-22）。

路线（沿用列女传 / 水经注定稿）：
  · 主干 zhvt-5ju-2lie：每段只写一行 `\hspace*{2em}…\\`，折列全交 class；末段 `\par` 收尾（防空页）。
  · 外观 zhvt-shukou-fontcolor：宫墙红 #9A2E2E + qiji-combo 书口，18pt/vskip12pt、
    页码 16pt/vskip9.2pt；title chars=4 / page chars=5。
  · ★ 钤印用 class 原生 title 框（列女传方案）：\setstaticcontents*{title}{…\rotatebox…}，
    避免东坡词手写 staticframe 的坐标漂移。
  · 篇题：篇名独占列（宫墙红 21pt）+ 出处小字副题（棕色仿宋 18pt）。
  · 分册：上册卷一~六（周秦汉），下册卷七~十二（六朝唐宋明），各册独立编译；总目 222 篇带册次。
  · 简繁：opencc s2t + 「云」说义回退（诗云/云云/云尔/句末）+ 「糹善→繕」异体修复。
  · 句读（2026-12-23）：正文现代标点 → 传统圆圈句读（class 原生 \\ju 圆圈 / \\dou 顿点），
    与二十四史系列定稿一致；题注出处的书名号保留。

底本：C:/git/core-books/总集/古文观止.txt（UTF-8，简体整理本，12 卷 222 篇）。
"""
import io
import pathlib
import re
import shutil
import subprocess
import sys

import opencc

BASE = pathlib.Path(__file__).resolve().parent
ROOT = BASE.parent
OUT = ROOT / "源码"
SRC = pathlib.Path("C:/git/core-books/总集/古文观止.txt")
SEAL = ROOT / "模板" / "yshs.png"
FONT_PATH = "C:/Users/Administrator/Desktop/LaTex/fonts/"             # qiji-combo.ttf 所在目录
MAIN_FONT_PATH = "C:/Users/Administrator/texmf/fonts/opentype/public/GenRyuMin2TW/"  # GenRyuMin2TW-SB 等
XIELATEX = "xelatex"

CN = "一二三四五六七八九十"
VOL_NAMES = {
    "一": "周文", "二": "周文", "三": "周文", "四": "秦文", "五": "秦文", "六": "漢文",
    "七": "六朝唐文", "八": "唐文", "九": "唐宋文", "十": "宋文", "十一": "宋文", "十二": "明文",
}
VOL_ORDER = ["一", "二", "三", "四", "五", "六", "七", "八", "九", "十", "十一", "十二"]

# ────────────────────── 导言模板 ──────────────────────
PREAMBLE = r"""\documentclass{zhvt-classic}
\usepackage{xcolor}
\usepackage{graphicx}
\definecolor{gongqianghong}{HTML}{9A2E2E}
\definecolor{jingbrown}{HTML}{86592D}
\ExplSyntaxOn
\color_set:nnn { gongqianghong } { HTML } { 9A2E2E }
\color_set:nnn { jingbrown } { HTML } { 86592D }
\ExplSyntaxOff
\zhvtset{
  grid color       = gongqianghong,
  main font        = GenRyuMin2TW-SB,
  main font path   = @MAIN_FONTPATH@,
  jiazhu font      = GenRyuMin2TW-M,
  jiazhu font path = @MAIN_FONTPATH@,
  % 页码框 5 字（每册约 170 页，「一百七十五」5 字）
  shukou page number chars = 5,
  % 书名框 4 字（「古文觀止」），chapter 框容纳 18pt 书名 + 卷名
  shukou title chars = 4,
}

\newCJKfontfamily{\qijifont}[Path=@FONTPATH@, Extension=.ttf, RawFeature={vertical:+vert:+vhal}]{qiji-combo}
% 出处小字副题字体：棕色仿宋（只写 +vert，加 +vhal 会静默回退）
\newCJKfontfamily{\fuzhu}[Path=C:/Windows/Fonts/, Extension=.ttf,
  RawFeature={vertical:+vert}, Color=86592D]{simfang}

\title{古文觀止}[@DISPLAY@][2.2]
\author{清·吳楚材　吳調侯　編}
\maker{闲叟漫记·重製}

\ExplSyntaxOn
\AtBeginDocument{
  \dim_set:Nn \l__zhvt_shukou_chapter_title_start_dim
    { \l__zhvt_shukou_title_height_dim + \l__zhvt_font_size_dim * 2 }
  \dim_set:Nn \l__zhvt_shukou_page_number_start_dim
    { \l__zhvt_shukou_chapter_title_start_dim + \l__zhvt_shukou_chapter_title_height_dim }
}
% flowfram 双半叶：thisframe=2(back)末尾用 \clearpage 会空跳整叶，改 \newpage\newpage
\NewDocumentCommand { \smartclear } { } {
  \int_compare:nNnTF { \value{thisframe} } = { 2 }
    { \newpage\newpage }
    { \clearpage }
}
% 卷题命令：#1=书口卷名 #2=卷端题；卷标目入目录（独立一列，不折行）
\NewDocumentCommand { \juan } { mm } {
  \smartclear
  \tl_set:Nn \l__zhvt_chapter_title_tl { #1 }
  \tl_set:Nn \l_tmpa_tl { #2 }
  \addtocontents { toc } { \par \hspace { 2em } #1 }
  \skip_horizontal:n { \l__zhvt_font_size_dim * 4 }
  \l_tmpa_tl
  \par
  \thispagestyle { empty }
}
% 篇题命令：#1=篇名 #2=出处（小字副题）
% 目录条目＝「篇名补至 12 字位 + 1em + 页码」，前导 0.5em；
% 最长 0.5+12+1+5=18.5em < 21 字列容量，杜绝折列串位。
\NewDocumentCommand { \pian } { mm } {
  \par
  \skip_horizontal:n { \l__zhvt_font_size_dim * 2 }
  { \color{gongqianghong}\fontsize{21pt}{27.2pt}\selectfont #1 }
  \par
  \skip_horizontal:n { \l__zhvt_font_size_dim * 2 }
  { \fuzhu\fontsize{18pt}{27.2pt}\selectfont #2 }
  \par
  \tl_set:Nn \l_tmpc_tl { #1 }
  \int_step_inline:nn { 12 - \str_count:n { #1 } }
    { \tl_put_right:Nn \l_tmpc_tl { 　 } }
  \tl_set:Nx \l_tmpb_tl { \zhnum { page } }
  \tl_put_left:Nn \l_tmpb_tl { \hspace { 1em } }
  \tl_put_left:Nn \l_tmpb_tl { \l_tmpc_tl }
  \tl_put_left:Nn \l_tmpb_tl { \par \hspace { 0.5em } }
  \addtocontents { toc } { \l_tmpb_tl }
}
\ExplSyntaxOff

\begin{document}
\xeCJKDeclareCharClass{CJK}{"25A1}

\ExplSyntaxOn
\cs_set_protected:Npn \__zhvt_set_shukou_content: {
  % ★ 钤印：class 原生 title 框（鱼尾上方），列女传定稿方案，坐标稳定
  \setstaticcontents * { title } {
    \vbox_to_ht:nn { \l__zhvt_baseline_skip_dim } {
      \vskip 14.2pt
      \hbox_to_wd:nn { \l__zhvt_shukou_title_height_dim } {
        \hfil
        \rotatebox [ origin = c ] { 90 } {
          \includegraphics [ width = 7mm , height = 33.8mm ] { yshs.png }
        }
        \hfil
      }
    }
  }
  \setdynamiccontents * { chapter }
  { \color{gongqianghong} \vbox { \vskip 8.2pt \hbox to \l__zhvt_shukou_chapter_title_height_dim
      { \hfil \fontsize{18pt}{18pt}\selectfont \l__zhvt_title_str \quad \l__zhvt_chapter_title_tl \hfil } } }
  \setdynamiccontents * { page~number }
  { \color{gongqianghong} \vbox { \vskip 9.2pt \hbox to \l__zhvt_shukou_page_number_height_dim
      { \hfil \fontsize{16pt}{16pt}\selectfont \zhnum { page } \hfil } } }
}
\__zhvt_set_shukou_content:
\ExplSyntaxOff

\maketitle
\tableofcontents
"""

TOC_PREAMBLE_EXTRA = r"""
% 总目：222 篇逐篇列目 + 册次。
% 不用 \@starttoc（第二遍会截断同名 .toc），改预生成 mulu.toc 直接 \input。
\RenewDocumentCommand \tableofcontents { } {
  \clearpage
  目錄
  \input{mulu.toc}
  \clearpage
}
"""


def head(display):
    return (PREAMBLE.replace("@FONTPATH@", FONT_PATH)
                    .replace("@MAIN_FONTPATH@", MAIN_FONT_PATH)
                    .replace("@DISPLAY@", display))


# ────────────────────── 简繁转换 ──────────────────────
CC = opencc.OpenCC("s2t")

# 「云」说义回退：句末（。；）、冒号（：）、云者/云尔/云乎/云云、书名号后、特定代词/人名
YUN_PATTERNS = [
    (re.compile(r"雲(?=[。；])"), "云"),
    (re.compile(r"雲(?=[：:])"), "云"),
    (re.compile(r"雲(?=者|爾|乎|云)"), "云"),
    (re.compile(r"(?<=》)雲"), "云"),
    (re.compile(r"(?<=[君孰自來曰])雲(?=[「\"'])"), "云"),
    (re.compile(r"雲(?=曰)"), "云"),
]


def to_fan(s):
    s = CC.convert(s)
    for pat, rep in YUN_PATTERNS:
        s = pat.sub(rep, s)
    # 异体修复：纟善 → 繕（底本「征纟善」= 征缮，opencc 转出「糹善」缺字）
    s = s.replace("糹善", "繕").replace("糸善", "繕")
    # PUA 私用造字（U+E848 足旁）→ □（底本 2 处：瘇/挛宛）
    s = re.sub(r"[\ue000-\uf8ff]", "□", s)
    # 特定词回退（说义，模式匹配不到）
    s = s.replace("自雲", "自云").replace("孰雲", "孰云")
    s = s.replace("東野雲", "東野云").replace("吏目雲", "吏目云")
    return s


def to_judu(s):
    """现代标点 → 传统句读。

    class 原生：。= \\ju（零宽悬挂圆圈，句）、、= \\dou（零宽悬挂顿点，读）。
    规则同《北史》《北齐书》定稿：
      冒号/叹号/问号 → 。（圆圈句）；分号/逗号 → 、（顿点读）；
      引号、书名号、括号、破折号、省略号一律删去。
    底本拆字标记 {罒鹿} <月卺> → □；《易?蛊》的 ? → ·（间隔号）。
    """
    s = re.sub(r"\{[^}]{1,4}\}", "□", s)
    s = re.sub(r"<[^>]{1,4}>", "□", s)
    s = s.replace("?", "·")
    for ch in "“”‘’《》（）()…—":
        s = s.replace(ch, "")
    s = s.replace("：", "。").replace("！", "。").replace("？", "。")
    s = s.replace("；", "、").replace("，", "、")
    return s


def tex_escape(s):
    s = s.replace("\\", r"\textbackslash{}")
    for ch, rep in (("#", r"\#{}"), ("%", r"\%{}"), ("&", r"\&{}"),
                    ("_", r"\_"), ("{", r"\{"), ("}", r"\}"),
                    ("$", r"\$"), ("~", r"\textasciitilde{}"),
                    ("^", r"\textasciicircum{}")):
        s = s.replace(ch, rep)
    return s


def han_count(s):
    return sum(1 for c in s if "\u4e00" <= c <= "\u9fff")


# ────────────────────── 底本解析 ──────────────────────
def merge_quote_lines(lines):
    """底本把长自然段按物理行拆开，按引号平衡合并回完整段落。"""
    out, buf = [], ""
    for ln in lines:
        t = ln.strip()
        if not t:
            if buf:
                out.append(buf); buf = ""
            continue
        buf = buf + t if buf else t
        # 引号（含单引号嵌套）平衡才收段；超长强制收段防底本错误
        if (buf.count("“") == buf.count("”") and buf.count("‘") == buf.count("’")
                and buf.count("\"") % 2 == 0):
            out.append(buf); buf = ""
        elif len(buf) > 1200:
            out.append(buf); buf = ""
    if buf:
        out.append(buf)
    return out


def parse():
    raw = open(SRC, encoding="utf-8").read().splitlines()
    BODY_START = 264  # 行 265 起为正文
    lines = raw[BODY_START:]
    vols = []
    cur = None
    cur_pian = None
    vol_re = re.compile(r"^卷([一二三四五六七八九十]+)")
    pian_re = re.compile(r"^【([^】]+)】（([^）]*)）")
    for ln in lines:
        t = ln.strip()
        if not t:
            continue
        m = vol_re.match(t)
        if m:
            v = m.group(1)
            tail = t[m.end():].strip()
            cur = {"vol": v, "name": tail or VOL_NAMES.get(v, v), "pians": []}
            vols.append(cur)
            cur_pian = None
            continue
        m = pian_re.match(t)
        if m:
            title, src = m.group(1).strip(), m.group(2).strip()
            cur_pian = {"title": title, "src": src, "paras": []}
            if cur is None:
                cur = {"vol": "?", "name": "?", "pians": []}
                vols.append(cur)
            cur["pians"].append(cur_pian)
            continue
        # 正文段落：累积到当前篇
        if cur_pian is not None:
            cur_pian["paras"].append(t)
        else:
            # 卷题后的过渡行（如「周文」）——忽略
            pass
    # 段落合并（引号跨行）
    for v in vols:
        for p in v["pians"]:
            merged = merge_quote_lines(p["paras"])
            p["paras_fan"] = [to_judu(to_fan(x)) for x in merged]
            p["title_fan"] = to_fan(p["title"])
            p["src_fan"] = to_fan(p["src"])
    return vols


def split2(vols):
    """上册卷一~六，下册卷七~十二。"""
    idx = 6
    return [vols[:idx], vols[idx:]], 0


# ────────────────────── 正文生成 ──────────────────────
def body_lines(part, vol_offset_label):
    out = []
    npara = 0
    nchar = 0
    for v in part:
        juan_name = to_fan(v["name"])
        vol_fan = to_fan(v["vol"])
        out.append("\\juan{卷%s%s}{卷%s %s}" % (vol_fan, juan_name, vol_fan, juan_name))
        for p in v["pians"]:
            out.append("\\pian{%s}{%s}" % (p["title_fan"], p["src_fan"]))
            nz = [x for x in p["paras_fan"] if x]
            for k, para in enumerate(nz):
                para = para.replace("□", "　")
                out.append("\\hspace*{2em}%s%s" % (para, "\\\\" if k < len(nz) - 1 else "\\par"))
                npara += 1
                nchar += han_count(para)
    return out, npara, nchar


def compile_tex(tex_path, jobname):
    """两遍编译，返回 (page_count, log_text)。"""
    cwd = str(tex_path.parent)
    log = ""
    for _ in range(2):
        r = subprocess.run([XIELATEX, "-interaction=nonstopmode", "-jobname", jobname,
                            "-output-directory", cwd, str(tex_path)],
                           capture_output=True, cwd=cwd)
        log = r.stdout.decode("utf-8", "ignore") + r.stderr.decode("utf-8", "ignore")
    # 从 PDF 直接读页数（日志里 Output written 行会换行截断，正则不可靠）
    pdf = pathlib.Path(cwd) / (jobname + ".pdf")
    if pdf.exists():
        try:
            import pymupdf
            with pymupdf.open(str(pdf)) as d:
                pages = len(d)
        except Exception:
            pages = -1
    else:
        pages = -1
    return pages, log


def main():
    sample = None
    if len(sys.argv) > 2 and sys.argv[1] == "--sample":
        sample = int(sys.argv[2])
    vols = parse()
    n_pian = sum(len(v["pians"]) for v in vols)
    n_para = sum(len(p["paras_fan"]) for v in vols for p in v["pians"])
    print("卷数 = %d | 篇数 = %d | 正文段 = %d" % (len(vols), n_pian, n_para))

    # 钤印图片复制到源码目录（编译 cwd）
    shutil.copyfile(SEAL, OUT / "yshs.png")

    parts, _ = split2(vols)
    if sample:
        small = [dict(parts[0][0])]
        small[0]["pians"] = [dict(p) for p in small[0]["pians"][:sample]]
        body, npara, nchar = body_lines(small, "上册")
        tex = head("古文觀止　樣張") + "\n" + "\n".join(body) + "\n\\end{document}\n"
        out = OUT / "样张.tex"
        out.write_text(tex, encoding="utf-8")
        pages, log = compile_tex(out, "gwz_sample")
        print("样张 → %s（%d 篇 %d 段 %d 汉字，%d 页）" % (out.name, sample, npara, nchar, pages))
        return

    total_han = 0
    toc_entries = []
    for i, part in enumerate(parts, 1):
        body, npara, nchar = body_lines(part, CN[i - 1])
        total_han += nchar
        tex = head("古文觀止　冊" + CN[i - 1]) + "\n" + "\n".join(body) + "\n\\end{document}\n"
        out = OUT / ("古文觀止_冊%s.tex" % CN[i - 1])
        out.write_text(tex, encoding="utf-8")
        pages, log = compile_tex(out, "gwz%d" % i)
        over = len(re.findall("Overfull", log))
        missing = len(re.findall("Missing character", log))
        err = len(re.findall(r"^!", log, re.M))
        print("冊%s: %d 卷 %d 篇 %d 段 %d 汉字 → %d 页 (Overfull %d / Missing %d / Error %d)"
              % (CN[i - 1], len(part), sum(len(v["pians"]) for v in part),
                 npara, nchar, pages, over, missing, err))
        # 从 .toc 提取该册条目（含页码）
        toc_path = OUT / ("gwz%d.toc" % i)
        if toc_path.exists():
            toc_entries.extend(toc_path.read_text(encoding="utf-8").splitlines())

    (OUT / "mulu.toc").write_text("\n".join(toc_entries) + "\n", encoding="utf-8")
    mulu = (head("古文觀止　總目")
            .replace("\n\\tableofcontents\n", "\n" + TOC_PREAMBLE_EXTRA + "\n\\tableofcontents\n")
            + "\n" + r"\end{document}" + "\n")
    mulu_path = OUT / "古文觀止_總目.tex"
    mulu_path.write_text(mulu, encoding="utf-8")
    pages, log = compile_tex(mulu_path, "gwz_mulu")
    print("總目: %d 条 → %d 页 (Overfull %d / Error %d)"
          % (len(toc_entries), pages, len(re.findall("Overfull", log)), len(re.findall(r"^!", log, re.M))))

    print("\n正文汉字合计: %d" % total_han)


if __name__ == "__main__":
    main()
