# -*- coding: utf-8 -*-
"""
伴知云 · 产品介绍演示文稿生成器
按 docs/网审材料大纲_确认版.md v2.3 的 11 页叙述路线生成 .pptx。

实现约定（沿用项目 PPT 铁律）：
  - 一律 prs.slide_layouts[6] 空白版式自建，不使用模板包、不继承版式
  - 画布 1280x720 设计像素 -> 12192000 x 6858000 EMU，1px = 9525 EMU
  - 配色取自 伴知云产品介绍.html 的 CSS 变量，不套校徽模板、不引入外部图片
  - 字体：标题宋体、正文微软雅黑；写入 a:ea 保证中文生效
"""
import os
from pptx import Presentation
from pptx.util import Emu, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.oxml.ns import qn
from pptx.oxml.xmlchemy import OxmlElement

OUT = os.environ.get('BZY_OUT') or os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), '伴知云产品介绍.pptx')
PX = 9525

# 配色：取自介绍页 :root
PAPER   = '#FFFFFF'
WARM    = '#FBFaf7'
INK     = '#2B3641'
INK2    = '#57646F'
BLUE50  = '#F5FAFD'
BLUE100 = '#E9F3F9'
BLUE200 = '#D8E8F3'
BLUE    = '#7AA1C0'
DEEP    = '#4E7FA4'
BLUEINK = '#356A8C'
LINE    = '#E5ECF2'
ACCENT  = '#C87533'   # 强调色：仅关键数字 / 结论条，全篇 <=10%
WHITE   = '#FFFFFF'

FONT_S = '宋体'
FONT_B = '微软雅黑'

# 字号（Pt）
FS_COVER, FS_H1, FS_H2, FS_BODY, FS_TABLE, FS_NOTE, FS_BIG, FS_NUM = 58, 28, 20, 16, 13, 11, 96, 66


def E(v):
    return Emu(int(round(v * PX)))


def C(h):
    h = h.lstrip('#')
    return RGBColor(int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


prs = Presentation()
prs.slide_width = Emu(12192000)
prs.slide_height = Emu(6858000)
BLANK = prs.slide_layouts[6]


def new():
    return prs.slides.add_slide(BLANK)


def shape(slide, x, y, w, h, fill=None, line=None, lw=1, rounded=False, oval=False):
    st = MSO_SHAPE.OVAL if oval else (MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE)
    sp = slide.shapes.add_shape(st, E(x), E(y), E(w), E(h))
    if fill is None:
        sp.fill.background()
    else:
        sp.fill.solid()
        sp.fill.fore_color.rgb = C(fill)
    if line is None:
        sp.line.fill.background()
    else:
        sp.line.color.rgb = C(line)
        sp.line.width = Pt(lw)
    sp.shadow.inherit = False
    if rounded:
        try:
            sp.adjustments[0] = 0.08
        except Exception:
            pass
    return sp


def rect(slide, x, y, w, h, fill=None, line=None, lw=1, rounded=False):
    return shape(slide, x, y, w, h, fill, line, lw, rounded)


def circle(slide, x, y, d, line=None, lw=1, fill=None):
    return shape(slide, x, y, d, d, fill, line, lw, oval=True)


def hline(slide, x, y, w, color=LINE, thick=1):
    return rect(slide, x, y, w, thick, fill=color)


def txt(slide, x, y, w, h, text, size=FS_BODY, bold=False, color=INK,
        font=FONT_B, align=PP_ALIGN.LEFT, spacing=1.35, anchor=MSO_ANCHOR.TOP):
    tb = slide.shapes.add_textbox(E(x), E(y), E(w), E(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    for i, line in enumerate(str(text).split('\n')):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        r = p.add_run()
        r.text = line
        r.font.size = Pt(size)
        r.font.bold = bold
        r.font.color.rgb = C(color)
        r.font.name = font
        rPr = r._r.get_or_add_rPr()
        ea = rPr.find(qn('a:ea'))
        if ea is None:
            ea = OxmlElement('a:ea')
            rPr.append(ea)
        ea.set('typeface', font)
        p.alignment = align
        p.line_spacing = spacing
        p.space_after = Pt(0)
    return tb


def header(slide, n, title):
    txt(slide, 60, 58, 1000, 44, title, FS_H1, True, BLUEINK, FONT_S)
    hline(slide, 60, 108, 1160)
    footer(slide, n)


def footer(slide, n):
    txt(slide, 60, 668, 700, 20, '依据：网审材料确认版大纲 v2.3', FS_NOTE, False, INK2)
    txt(slide, 1060, 668, 160, 20, '%02d / 11' % n, FS_NOTE, False, INK2, align=PP_ALIGN.RIGHT)


def band(slide, y, text, h=58, fill=BLUE100, color=BLUEINK, size=FS_BODY, x=60, w=1160):
    rect(slide, x, y, w, h, fill=fill, rounded=True)
    txt(slide, x + 24, y + 8, w - 48, h - 16, text, size, True, color,
        anchor=MSO_ANCHOR.MIDDLE)


# ============================================================
# P1 封面
# ============================================================
s = new()
rect(s, 0, 0, 14, 720, fill=BLUE100)
circle(s, 980, 420, 460, line=BLUE100, lw=1)
txt(s, 100, 205, 1000, 96, '让教育抵达每一个课桌', FS_COVER, True, BLUEINK, FONT_S)
txt(s, 100, 322, 960, 46, '伴知云 · 轻量化学情跟踪智能体', 24, True, INK)
hline(s, 100, 388, 1000)
txt(s, 100, 412, 960, 44, '把一张错题照片，变成能打印、能追踪、能诊断的教学材料', 18, False, INK2)
txt(s, 100, 588, 1000, 26,
    'AI 青年行——2026 高校好事计划　|　公益教育参赛作品　|　个人作品　|　2026 年 11 月',
    FS_NOTE, False, INK2)

# ============================================================
# P2 现实困境（两层时态目标锚点 + 可核查处境 + 六维结构性限制）
# ============================================================
s = new()
header(s, 2, '最难的一段在批改之后')

# 目标锚点：终极目标与现阶段并列，避免把愿景写成已落地
rect(s, 60, 118, 1160, 46, fill=BLUE100, rounded=True)
txt(s, 82, 124, 1116, 34,
    '最终目标：落地教育资源贫瘠地区（山区县域）　｜　现阶段：在一处课后辅导场景打磨，山区尚无使用记录',
    14.5, True, BLUEINK, anchor=MSO_ANCHOR.MIDDLE)

rect(s, 60, 174, 340, 466, fill=BLUEINK, rounded=True)
txt(s, 90, 184, 280, 60, '02', 44, True, WHITE, FONT_S)
txt(s, 90, 258, 280, 124,
    '难处不在「有没有教育」，\n在一位老师独自扛完\n批改到反馈的整套流程',
    19, True, WHITE, spacing=1.4)
hline(s, 90, 390, 280, color=BLUE, thick=1)
txt(s, 90, 402, 280, 24, '公开报道可核查处境', 12.5, True, BLUE200)
txt(s, 90, 430, 282, 110,
    '18 县 · 130 校 · 260 余名教师\n'
    '一人一校 1 : 1　生源 137 → 3\n'
    '单程 4 小时　坚守 41 年\n'
    '基础差异 2 年　走读 7 公里',
    11.5, False, WHITE, spacing=1.35)
txt(s, 90, 564, 282, 28,
    '教学点为极端样本，不作县域高中日常', 11, False, BLUE200)

rows2 = [
    ('师资', '教学点一人一校，一位老师承担全校教学工作；县域高中一带两个班、上百名学生，无余力逐生长期跟踪'),
    ('学情基础', '基础薄弱，同类漏洞反复；记不清谁、哪次、哪一类出错'),
    ('班级共性', '个体错题散在各自卷面，比对全班集中出错处又是一层额外工作'),
    ('经费设备', '学校经费有限，重部署的系统用不上，工具必须轻量、零成本'),
    ('校园管理', '手机管控严格，晚自习以纸质练习为主，材料必须能落到纸面'),
    ('家校结构', '家长多在外务工，家校距离远，反馈难送达、难看懂'),
]
for i, (k, v) in enumerate(rows2):
    y = 170 + i * 68
    txt(s, 430, y + 8, 140, 34, k, FS_H2, True, BLUEINK)
    txt(s, 580, y + 6, 640, 54, v, FS_BODY, False, INK, spacing=1.3)
    if i < 5:
        hline(s, 430, y + 64, 790)

band(s, 580, '回应方式：免费 · 零部署 · A4 可打印 · 不依赖学生手机', h=48, x=430, w=790)
txt(s, 430, 636, 790, 26,
    '新华社教学点为极端样本，不作县域高中日常；目标梯度：山区县域 → 一人一校教学点，目前均无使用记录。',
    FS_NOTE, False, INK2)

# ============================================================
# P3 是什么 / 流程链
# ============================================================
s = new()
header(s, 3, '人机协同助手，不是功能集合')
rect(s, 60, 138, 1160, 88, fill=BLUE100, rounded=True)
txt(s, 84, 150, 1112, 70,
    '为什么是我做：公开报道引发关注；一线辅导中想做错题集却耗在整理上；'
    '基于 WorkBuddy 搭出伴知云。作者是开发者与辅导者，不是山区高中教师。',
    FS_BODY, False, INK, spacing=1.4)

nodes = [
    ('01', '一批错题照片', '离线工具裁图，图片不出本机'),
    ('02', '按批次归集', '一题一页，A4 错题卡成册'),
    ('03', '三口径学情诊断', '讲评版 / 学生版 / 家长版'),
    ('04', '五类 A4 产物', '含错题集、诊断与家长版'),
]
for i, (num, t, d) in enumerate(nodes):
    x = 60 + i * 295
    rect(s, x, 250, 265, 128, fill=WHITE, line=BLUE200, lw=1, rounded=True)
    txt(s, x + 18, 264, 60, 24, num, FS_TABLE, True, ACCENT)
    txt(s, x + 18, 292, 230, 34, t, FS_H2, True, BLUEINK)
    txt(s, x + 18, 330, 230, 40, d, FS_TABLE, False, INK2, spacing=1.3)
    if i < 3:
        txt(s, x + 265, 294, 30, 34, '→', 22, True, BLUE, align=PP_ALIGN.CENTER)

rect(s, 60, 400, 1160, 62, fill=BLUE50, rounded=True)
txt(s, 84, 410, 1112, 44,
    '班级集中出错处按题目与知识点口径汇总 → 回流讲评提纲与备课；提供依据，'
    '不判定「老师哪个点没教好」', FS_BODY, False, INK, anchor=MSO_ANCHOR.MIDDLE)

txt(s, 60, 484, 1160, 84,
    '规则写在随包提供的文件中，每个新会话现读，不依赖模型的长期记忆；'
    '错题集服务学生订正，学情诊断服务老师备课，个人学情档案按人落盘。',
    FS_BODY, False, INK2, spacing=1.45)
band(s, 582, '不替老师作教学判断，只接手批改之后的归档、整批复盘与反馈', h=58, fill=BLUEINK, color=WHITE)

# ============================================================
# P4 怎么跑
# ============================================================
s = new()
header(s, 4, '六条固定指令，评委可自行验证')
txt(s, 60, 142, 700, 34, '六条固定指令 · 逐段推进', FS_H2, True, BLUEINK)
cmds = [
    '整理这道题，归入错题集',
    '对这份错题集做学情诊断，输出【…】口径',
    '生成讲评提纲',
    '生成本批次档案摘要',
    '出成绩曲线（可选）',
    '离线裁图工具 + 纯文本兜底',
]
for i, c in enumerate(cmds):
    y = 190 + i * 56
    rect(s, 60, y, 30, 30, fill=BLUE100, rounded=True)
    txt(s, 60, y + 3, 30, 26, str(i + 1), FS_TABLE, True, BLUEINK, align=PP_ALIGN.CENTER)
    txt(s, 104, y + 2, 640, 34, c, FS_BODY, False, INK)
    if i < 5:
        hline(s, 104, y + 42, 640)

txt(s, 60, 540, 700, 76,
    '全链路输出 A4 可打印 PDF；图片只在本机浏览器内处理，不上传、不联网。'
    '作品分享链接与完整体验包可供评委自行跑一遍。', FS_BODY, False, INK2, spacing=1.4)

rect(s, 790, 142, 430, 470, fill=BLUE50, line=BLUE200, lw=1, rounded=True)
txt(s, 814, 164, 382, 34, '出成绩曲线 · 可视化输出', FS_H2, True, BLUEINK)
txt(s, 814, 212, 382, 150,
    '输入 5 次成绩，输出单页 A4 折线图：\n含平均线、统计条与一句解读，\n重点看回落后能否拉回。',
    FS_BODY, False, INK, spacing=1.45)
hline(s, 814, 372, 382)
txt(s, 814, 390, 382, 130,
    '四组实际成绩 A–D，各 5 次、满分 150；来自同一课后辅导场景的连续测验，'
    '以辅导机构为原点记录。', FS_BODY, False, INK, spacing=1.4)
txt(s, 814, 530, 382, 66,
    '本页为指令输出形态说明；成绩已脱敏，不与校名、考试名绑定，不作成效结论。', FS_TABLE, False, INK2, spacing=1.35)

# ============================================================
# P5 四方获益
# ============================================================
s = new()
header(s, 5, '节省的时间回流到备课与课堂')
cards5 = [
    (60, 146, 560, 196, '01  老师', '手工环节由固定指令承接，人工只保留核验；教师自述反馈时间转用于备课与逐个了解学生。'),
    (650, 146, 570, 166, '02  学生', '免去逐题手抄，按批次拿到 A4 可打印错题集；原本因整理耗时而搁置的错题集得以形成。'),
    (60, 366, 500, 196, '03  家长', '拿到含错因分布、薄弱知识点（附题号）、批次特征与下批检验点的书面记录，可追溯到具体题目。'),
    (590, 336, 630, 226, '04  办学方', '家校沟通有可留存、可复核的材料基础；家长主动表达认可属单条沟通记录，未经第三方核验。'),
]
for x, y, w, h, t, d in cards5:
    rect(s, x, y, w, h, fill=BLUE50, line=BLUE200, lw=1, rounded=True)
    txt(s, x + 24, y + 20, w - 48, 34, t, FS_H2, True, BLUEINK)
    txt(s, x + 24, y + 66, w - 48, h - 84, d, FS_BODY, False, INK, spacing=1.45)

band(s, 584, '一次使用即产出可直接交付学生与家长的材料——参与性的写实落点', h=58)
txt(s, 60, 650, 1160, 20, '教师自述与项目方观察，未经第三方核验，不作实测结论或课堂质量提升的验证结果。',
    FS_NOTE, False, INK2)

# ============================================================
# P6 差异化（七维对照表）
# ============================================================
s = new()
header(s, 6, '不做校级全能平台，只接手批改之后那一段')
X0, Y0, W = 60, 138, 1160
COLW = [180, 245, 245, 245, 245]
rect(s, X0, Y0, W, 402, fill=WHITE, line=BLUE200, lw=1, rounded=True)
heads = ['对比维度', '校级智慧学情平台', '刷题／搜题应用', '学习硬件', '伴知云']
rect(s, X0, Y0, W, 46, fill=BLUEINK, rounded=False)
cx = X0
for i, h in enumerate(heads):
    txt(s, cx + 10, Y0 + 9, COLW[i] - 20, 30, h, FS_TABLE, True,
        WHITE if i < 4 else WHITE, align=PP_ALIGN.LEFT)
    cx += COLW[i]

table6 = [
    ('部署方式', '需校级部署', '无需部署', '需购置设备', '零部署'),
    ('使用主体', '学校／教师', '学生', '学生', '老师'),
    ('依赖学生手机', '否', '是', '否', '否'),
    ('处理单位', '班级／校级数据', '单题', '单题', '一次作业、一张试卷的批次'),
    ('是否可打印', '视方案而定', '通常否', '多数支持', '是，A4 可打印'),
    ('累积个人档案', '视方案而定', '通常按题记录', '通常按题记录', '按批次落盘，先读后写'),
    ('讲评与家长材料', '视方案而定', '通常否', '通常否', '讲评提纲、家长版报告'),
]
for r, row in enumerate(table6):
    y = Y0 + 46 + r * 50
    if r % 2 == 1:
        rect(s, X0 + 1, y, W - 2, 50, fill=BLUE50)
    cx = X0
    for c, cell in enumerate(row):
        txt(s, cx + 10, y + 9, COLW[c] - 20, 34, cell, FS_TABLE,
            c == 4, BLUEINK if c == 4 else INK, spacing=1.25)
        cx += COLW[c]
    if r < 6:
        hline(s, X0 + 1, y + 49, W - 2, BLUE100)

band(s, 556,
     '差异落点：老师端 · 零部署 · 不依赖学生手机 · 按批次处理 · A4 可打印；'
     '错题集 → 档案 → 讲评 → 家长反馈的连续链路', h=62, size=15)
txt(s, 60, 630, 1160, 24,
    '按公开可见的通用产品形态归纳，未对具体产品逐款测评；'
    '不确定处标注「视方案而定／通常」，不作全称判断。', FS_NOTE, False, INK2)

# ============================================================
# P7 真实使用证据（Hero 巨型数字）
# ============================================================
s = new()
header(s, 7, '一处课后辅导场景的小型推广试验')
txt(s, 84, 150, 200, 150, '4', FS_BIG, True, ACCENT, FONT_S)
txt(s, 250, 228, 130, 60, '个月', 30, True, ACCENT, anchor=MSO_ANCHOR.BOTTOM)
txt(s, 84, 330, 500, 44, '约 20 位老师 · 百余名学生', FS_H2, True, BLUEINK)
txt(s, 84, 392, 470, 118,
    '参与学生来自不同学校，以辅导机构为原点记录，不按就读学校划分；'
    '试验未向机构、老师或家长收取任何费用。', FS_BODY, False, INK, spacing=1.45)

metrics7 = [
    ('5–10 分钟', '／份 · 逐生课后反馈'),
    ('约 30 分钟', '／轮 · 一轮课后反馈'),
    ('约 1 小时', '／10 题 · 错题集手工制作'),
]
for i, (v, d) in enumerate(metrics7):
    y = 148 + i * 122
    rect(s, 620, y, 600, 106, fill=BLUE50, line=BLUE200, lw=1, rounded=True)
    txt(s, 644, y + 16, 260, 48, v, 28, True, BLUEINK)
    txt(s, 644, y + 64, 552, 30, d, FS_BODY, False, INK2)

band(s, 522,
     '一批错题照片／5 次成绩  →  五类 A4 可打印产物  →  人工仅保留核验',
     h=64, fill=BLUEINK, color=WHITE, size=17)
txt(s, 60, 606, 1160, 52,
    '耗时均为参与教师自述估计，非秒表实测；未设前后对照测量，故不计算节省量与提效比例；'
    '单份与一轮口径未统一，不作乘积推算。\n'
    '家长认可与转介绍意愿属项目方观察与单条沟通记录，无统计数据、未经第三方核验，不作满意度或经营成效结论。',
    FS_TABLE, False, INK2, spacing=1.4)

# ============================================================
# P8 分数旁证
# ============================================================
s = new()
header(s, 8, '分数只作旁证，不看成效结论')
rect(s, 60, 146, 550, 246, fill=BLUE50, line=BLUE200, lw=1, rounded=True)
txt(s, 86, 168, 500, 34, '学生 A · 基础较好', FS_H2, True, BLUEINK)
txt(s, 86, 222, 500, 82, '90 → 105', 48, True, ACCENT, FONT_S)
txt(s, 86, 320, 500, 54, '高二 · 满分 150 · 首末呈小幅上行', FS_BODY, False, INK)

rect(s, 670, 146, 550, 246, fill=BLUE50, line=BLUE200, lw=1, rounded=True)
txt(s, 696, 168, 500, 34, '学生 B · 基础较弱', FS_H2, True, BLUEINK)
txt(s, 696, 232, 500, 60, '中考 70 多 / 月考 70 多', 26, True, INK)
txt(s, 696, 320, 500, 54, '高一 · 两次考试口径不同，仅作过程留存', FS_BODY, False, INK)

txt(s, 60, 414, 1160, 100,
    '同期四组实际成绩首末呈小幅上行，属伴随变化，不作因果归因，也不作为课堂质量提升的验证结果。'
    '教师自述：反馈撰写的时间转用于备课与逐个了解学生。\n'
    '项目方观察：错题按批次归集成错题集后便于集中复盘，错题集是这条链路的起点。',
    FS_BODY, False, INK2, spacing=1.45)
band(s, 530,
     '家长对可打印错题集与连续学情记录的认可，属单条沟通记录、未经第三方核验，'
     '不作满意度、经营成效或产品效果结论', h=68, size=15)
txt(s, 60, 618, 1160, 26,
    '两名学生基础不同、分数不可合并成趋势线，也不可互相比对；样本与试验周期有限，不作成效结论。',
    FS_NOTE, False, INK2)

# ============================================================
# P9 可信度与边界
# ============================================================
s = new()
header(s, 9, '每条限制都配一个在用的做法')
txt(s, 60, 142, 430, 34, '限制', FS_H2, True, BLUEINK)
txt(s, 520, 142, 700, 34, '当前应对', FS_H2, True, BLUEINK)
hline(s, 60, 182, 1160, BLUE200)
bounds9 = [
    ('错因标签是题目与知识点口径', '报告内注明口径，不作教学判定，不宣称读懂学生真实错因'),
    ('会话上下文不跨会话', '个人学情台账落盘，新会话先读、诊断后写回；不宣称自动长期记忆'),
    ('无文件写入能力时', '摘要粘回会话作兜底，跨批对照仍可进行'),
    ('「出成绩曲线」需 5 次成绩', '可视化页满足输入要求；不足时先说明，不硬凑数据'),
    ('人工核验不可省', '题目条件存疑先质疑、卷面批改明显冲突先提问；保留人在回路'),
]
for i, (a, b) in enumerate(bounds9):
    y = 196 + i * 76
    txt(s, 60, y + 12, 430, 52, a, FS_BODY, True, INK, spacing=1.3)
    txt(s, 520, y + 12, 700, 52, b, FS_BODY, False, INK2, spacing=1.3)
    if i < 4:
        hline(s, 60, y + 68, 1160)

band(s, 590,
     '档案累积不等于学生真实认知归因；能力边界按发布包规则 v1.2 收紧',
     h=56, fill=BLUEINK, color=WHITE)

# ============================================================
# P10 路线图
# ============================================================
s = new()
header(s, 10, '山区既是起点，也是终点')
hline(s, 100, 300, 1080, BLUE200, 2)
phases = [
    (80, '① 缘起 · 已发生', '由公开报道注意到教育贫瘠地区师生困境，结合一线教课经验；非亲历或支教。'),
    (480, '② 打磨 · 进行中', '在一处课后辅导场景跑通全链路，把离线、A4 可打印、纯文本兜底跑稳。'),
    (880, '③ 普惠 · 目标', '成熟后须再适配一次设备与网络受限学校；山区县域目前无使用记录，试用记录待建立。'),
]
for i, (x, t, d) in enumerate(phases):
    circle(s, x + 148, 288, 24, line=BLUEINK, lw=2, fill=WHITE)
    rect(s, x, 340, 320, 190, fill=BLUE50, line=BLUE200, lw=1, rounded=True)
    txt(s, x + 20, 358, 280, 34, t, FS_H2, True, BLUEINK)
    txt(s, x + 20, 404, 280, 126, d, FS_BODY, False, INK, spacing=1.4)

band(s, 556,
     '现有试验是打磨阶段，不是山区试点；从机构到山区须再适配一次：设备与网络受限、老师端使用、'
     '离线、A4 可打印、纯文本兜底、图片不出本机；服务覆盖指老师使用、学生家长接收、学校机构落地',
     h=66, size=15)
txt(s, 60, 636, 1160, 24,
    '愿景里的「面向所有人」指服务对象覆盖，不指四套独立产品；普惠阶段仍属目标，尚未发生。',
    FS_NOTE, False, INK2)

# ============================================================
# P11 收尾
# ============================================================
s = new()
rect(s, 0, 0, 14, 720, fill=BLUE100)
circle(s, -180, 470, 460, line=BLUE100, lw=1)
txt(s, 100, 214, 1080, 96, '让教育抵达每一个课桌', FS_COVER, True, BLUEINK, FONT_S)
hline(s, 100, 340, 1000)
txt(s, 100, 372, 1080, 120,
    '零部署 · A4 可打印 · 离线可用 · 纯文本兜底 · 图片不出本机\n'
    '低边际成本，支撑长期免费提供', 20, False, INK, spacing=1.55)
txt(s, 100, 578, 1080, 30,
    '伴知云 · 轻量化学情跟踪智能体 · 人机协同助手', FS_NOTE, False, INK2)

prs.save(OUT)
print('SAVED', OUT, 'slides=', len(prs.slides))
