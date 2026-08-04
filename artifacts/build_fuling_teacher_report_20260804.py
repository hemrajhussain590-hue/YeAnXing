from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib import font_manager
from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Inches, Pt, RGBColor

OUT_DIR = Path('artifacts/generated_fuling_teacher_report')
OUT_DIR.mkdir(parents=True, exist_ok=True)
OUT_DOCX = OUT_DIR / '具身智能技术赋能涪陵榨菜一二三产业融合发展调研报告.docx'

# ---------- Font setup ----------
font_candidates = [
    '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc',
    '/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc',
    '/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc',
]
for candidate in font_candidates:
    if Path(candidate).exists():
        prop = font_manager.FontProperties(fname=candidate)
        plt.rcParams['font.family'] = prop.get_name()
        break
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['figure.dpi'] = 180

# ---------- Chart helpers ----------
def save_fig(fig, name):
    path = OUT_DIR / name
    fig.savefig(path, bbox_inches='tight', facecolor='white')
    plt.close(fig)
    return path


def chart_gdp():
    years = ['2021', '2022', '2023', '2024', '2025']
    gdp = [1468.16, 1504.37, 1626.37, 1710.71, 1783.08]
    fig, ax = plt.subplots(figsize=(8.4, 4.4))
    ax.plot(years, gdp, marker='o', linewidth=2.0, color='black')
    ax.fill_between(years, gdp, [1400]*5, color='0.90')
    for x, y in zip(years, gdp):
        ax.text(x, y + 12, f'{y:.2f}', ha='center', va='bottom', fontsize=9)
    ax.set_title('2021—2025年涪陵区地区生产总值', fontsize=14, pad=12)
    ax.set_ylabel('亿元')
    ax.grid(axis='y', color='0.80', linestyle='--', linewidth=0.7)
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    ax.set_ylim(1400, 1840)
    return save_fig(fig, 'chart_gdp.png')


def chart_mustard():
    years = ['2021', '2022', '2023', '2024', '2025']
    area = [72.0, 72.92, 73.75, 74.03, 74.15]
    output = [176.72, 176.71, 178.09, 186.60, 190.50]
    fig, ax1 = plt.subplots(figsize=(8.4, 4.6))
    ax2 = ax1.twinx()
    l1 = ax1.plot(years, area, marker='o', color='black', linewidth=2, label='种植面积')
    l2 = ax2.plot(years, output, marker='s', color='0.45', linewidth=2, linestyle='--', label='青菜头产量')
    ax1.set_ylabel('种植面积（万亩）')
    ax2.set_ylabel('产量（万吨）')
    ax1.set_title('2021—2025年青菜头种植面积与产量', fontsize=14, pad=12)
    ax1.grid(axis='y', color='0.85', linestyle='--', linewidth=0.7)
    ax1.spines['top'].set_visible(False)
    ax2.spines['top'].set_visible(False)
    ax1.set_ylim(70, 75.2)
    ax2.set_ylim(172, 194)
    lines = l1 + l2
    labels = [l.get_label() for l in lines]
    ax1.legend(lines, labels, frameon=False, loc='upper left')
    return save_fig(fig, 'chart_mustard.png')


def chart_cost():
    labels = ['人工', '化肥', '其他', '农药', '种子']
    values = [71.48, 17.10, 6.84, 2.53, 2.25]
    fig, ax = plt.subplots(figsize=(8.4, 4.4))
    shades = ['0.15', '0.35', '0.55', '0.70', '0.82']
    bars = ax.barh(labels[::-1], values[::-1], color=shades[::-1], edgecolor='black', linewidth=0.6)
    for bar, value in zip(bars, values[::-1]):
        ax.text(value + 0.8, bar.get_y() + bar.get_height()/2, f'{value:.2f}%', va='center', fontsize=9)
    ax.set_xlim(0, 78)
    ax.set_xlabel('成本占比')
    ax.set_title('青菜头种植成本结构（抽样研究口径）', fontsize=14, pad=12)
    ax.grid(axis='x', color='0.85', linestyle='--', linewidth=0.7)
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    return save_fig(fig, 'chart_cost.png')


def chart_rd():
    years = ['2021', '2022', '2023', '2024', '2025']
    rd = [2504.85, 1272.53, 1105.76, 1646.66, 2614.44]
    staff = [22, 24, 27, 39, 44]
    fig, ax1 = plt.subplots(figsize=(8.4, 4.6))
    x = np.arange(len(years))
    bars = ax1.bar(x, rd, color='0.72', edgecolor='black', linewidth=0.7, width=0.58, label='研发投入')
    ax2 = ax1.twinx()
    line = ax2.plot(x, staff, color='black', marker='o', linewidth=2, label='研发人员')
    ax1.set_xticks(x)
    ax1.set_xticklabels(years)
    ax1.set_ylabel('研发投入（万元）')
    ax2.set_ylabel('研发人员（人）')
    ax1.set_title('涪陵榨菜集团研发投入与研发人员', fontsize=14, pad=12)
    ax1.grid(axis='y', color='0.85', linestyle='--', linewidth=0.7)
    ax1.spines['top'].set_visible(False)
    ax2.spines['top'].set_visible(False)
    for bar, val in zip(bars, rd):
        ax1.text(bar.get_x()+bar.get_width()/2, val+35, f'{val:.0f}', ha='center', fontsize=8)
    for xi, val in zip(x, staff):
        ax2.text(xi, val+1.2, str(val), ha='center', fontsize=8)
    handles = [bars, line[0]]
    labels = ['研发投入', '研发人员']
    ax1.legend(handles, labels, frameon=False, loc='upper left')
    return save_fig(fig, 'chart_rd.png')


def chart_metrics():
    metrics = [
        ('74.15万亩', '2025年青菜头种植面积'),
        ('190.50万吨', '2025年青菜头产量'),
        ('1258.68元/亩', '三年平均亩均生产成本'),
        ('71.48%', '人工成本占比'),
        ('12台', '直播农机集中示范'),
        ('近30倍', '机械化直播效率提升'),
        ('3秒/颗', '智能剥筋处理速度'),
        ('44人', '2025年研发人员'),
    ]
    fig, ax = plt.subplots(figsize=(8.4, 5.2))
    ax.set_xlim(0, 2)
    ax.set_ylim(0, 4)
    ax.axis('off')
    for i, (value, label) in enumerate(metrics):
        col = i % 2
        row = 3 - i // 2
        x, y = col + 0.04, row + 0.08
        rect = plt.Rectangle((x, y), 0.92, 0.80, facecolor='0.96', edgecolor='0.35', linewidth=0.9)
        ax.add_patch(rect)
        ax.text(x+0.46, y+0.50, value, ha='center', va='center', fontsize=15, fontweight='bold', color='black')
        ax.text(x+0.46, y+0.20, label, ha='center', va='center', fontsize=9, color='0.25')
    ax.set_title('关键公开数据概览', fontsize=14, pad=10)
    return save_fig(fig, 'chart_metrics.png')


def chart_chain():
    fig, ax = plt.subplots(figsize=(9.2, 3.8))
    ax.set_xlim(0, 12)
    ax.set_ylim(0, 4)
    ax.axis('off')
    boxes = [
        (0.4, 1.2, 2.6, 1.4, '第一产业\n播种·施肥·植保\n采收·田间搬运'),
        (4.0, 1.2, 3.0, 1.4, '第二产业\n清洗·腌制·剥筋\n包装·车间物流'),
        (8.2, 1.2, 3.0, 1.4, '第三产业\n仓储·物流·销售\n品牌·技术服务'),
    ]
    for x, y, w, h, text in boxes:
        ax.add_patch(plt.Rectangle((x, y), w, h, facecolor='0.94', edgecolor='black', linewidth=1.0))
        ax.text(x+w/2, y+h/2, text, ha='center', va='center', fontsize=10)
    ax.annotate('', xy=(4.0, 1.9), xytext=(3.0, 1.9), arrowprops=dict(arrowstyle='->', color='black', lw=1.4))
    ax.annotate('', xy=(8.2, 1.9), xytext=(7.0, 1.9), arrowprops=dict(arrowstyle='->', color='black', lw=1.4))
    ax.text(3.5, 2.45, '原料数量、规格、时间、质量', ha='center', fontsize=8.5)
    ax.text(7.6, 2.45, '产品、库存、质量、订单', ha='center', fontsize=8.5)
    ax.text(6.0, 0.45, '数字平台、科研、金融、监管与人才服务贯穿各环节', ha='center', fontsize=9)
    ax.set_title('具身智能赋能涪陵榨菜一二三产业的基本链条', fontsize=14, pad=10)
    return save_fig(fig, 'chart_chain.png')

# Build charts
CHARTS = {
    'gdp': chart_gdp(),
    'mustard': chart_mustard(),
    'cost': chart_cost(),
    'rd': chart_rd(),
    'metrics': chart_metrics(),
    'chain': chart_chain(),
}

# ---------- Word helpers ----------
def set_run_font(run, name='宋体', size=10.5, bold=False):
    run.font.name = name
    run._element.rPr.rFonts.set(qn('w:eastAsia'), name)
    run.font.size = Pt(size)
    run.bold = bold
    run.font.color.rgb = RGBColor(0, 0, 0)


def add_page_number(paragraph):
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = paragraph.add_run()
    fld_begin = OxmlElement('w:fldChar')
    fld_begin.set(qn('w:fldCharType'), 'begin')
    instr = OxmlElement('w:instrText')
    instr.set(qn('xml:space'), 'preserve')
    instr.text = 'PAGE'
    fld_end = OxmlElement('w:fldChar')
    fld_end.set(qn('w:fldCharType'), 'end')
    run._r.extend([fld_begin, instr, fld_end])


def set_cell_border(cell, color='666666', size='6'):
    tc_pr = cell._tc.get_or_add_tcPr()
    borders = tc_pr.first_child_found_in('w:tcBorders')
    if borders is None:
        borders = OxmlElement('w:tcBorders')
        tc_pr.append(borders)
    for edge in ('top', 'left', 'bottom', 'right', 'insideH', 'insideV'):
        tag = 'w:' + edge
        element = borders.find(qn(tag))
        if element is None:
            element = OxmlElement(tag)
            borders.append(element)
        element.set(qn('w:val'), 'single')
        element.set(qn('w:sz'), size)
        element.set(qn('w:color'), color)


def set_cell_text(cell, text, bold=False, size=9.5, align=WD_ALIGN_PARAGRAPH.LEFT):
    cell.text = ''
    p = cell.paragraphs[0]
    p.alignment = align
    p.paragraph_format.space_after = Pt(0)
    r = p.add_run(str(text))
    set_run_font(r, '宋体', size, bold)
    cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
    set_cell_border(cell)


def add_plain_table(doc, headers, rows, widths=None, font_size=9.2):
    table = doc.add_table(rows=1, cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    for i, h in enumerate(headers):
        set_cell_text(table.rows[0].cells[i], h, True, font_size, WD_ALIGN_PARAGRAPH.CENTER)
        if widths:
            table.rows[0].cells[i].width = Cm(widths[i])
    for row in rows:
        cells = table.add_row().cells
        for i, value in enumerate(row):
            set_cell_text(cells[i], value, False, font_size, WD_ALIGN_PARAGRAPH.CENTER if i == 0 else WD_ALIGN_PARAGRAPH.LEFT)
            if widths:
                cells[i].width = Cm(widths[i])
    doc.add_paragraph()
    return table


def add_heading(doc, text, level=1):
    p = doc.add_paragraph(style=f'Heading {level}')
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    return p


def add_para(doc, text, indent=True, bold_lead=None):
    p = doc.add_paragraph()
    p.paragraph_format.line_spacing = 1.5
    p.paragraph_format.space_after = Pt(6)
    if indent:
        p.paragraph_format.first_line_indent = Pt(24)
    if bold_lead and text.startswith(bold_lead):
        r1 = p.add_run(bold_lead)
        set_run_font(r1, '宋体', 10.5, True)
        r2 = p.add_run(text[len(bold_lead):])
        set_run_font(r2)
    else:
        r = p.add_run(text)
        set_run_font(r)
    return p


def add_caption(doc, text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(8)
    r = p.add_run(text)
    set_run_font(r, '宋体', 9)


def add_picture(doc, path, width=6.6):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run()
    r.add_picture(str(path), width=Inches(width))
    return p


def add_toc(doc):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run('目  录')
    set_run_font(r, '黑体', 16, True)
    p2 = doc.add_paragraph()
    run = p2.add_run()
    fld_begin = OxmlElement('w:fldChar')
    fld_begin.set(qn('w:fldCharType'), 'begin')
    instr = OxmlElement('w:instrText')
    instr.set(qn('xml:space'), 'preserve')
    instr.text = 'TOC \\o "1-3" \\h \\z \\u'
    fld_sep = OxmlElement('w:fldChar')
    fld_sep.set(qn('w:fldCharType'), 'separate')
    fld_text = OxmlElement('w:t')
    fld_text.text = '打开文档后更新目录。'
    fld_sep.append(fld_text)
    fld_end = OxmlElement('w:fldChar')
    fld_end.set(qn('w:fldCharType'), 'end')
    run._r.extend([fld_begin, instr, fld_sep, fld_end])

# ---------- Document ----------
doc = Document()
section = doc.sections[0]
section.top_margin = Cm(2.5)
section.bottom_margin = Cm(2.4)
section.left_margin = Cm(2.7)
section.right_margin = Cm(2.5)
add_page_number(section.footer.paragraphs[0])

styles = doc.styles
normal = styles['Normal']
normal.font.name = '宋体'
normal._element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
normal.font.size = Pt(10.5)
normal.paragraph_format.line_spacing = 1.5
normal.paragraph_format.space_after = Pt(6)
for level, size in [(1, 16), (2, 14), (3, 12)]:
    style = styles[f'Heading {level}']
    style.font.name = '黑体'
    style._element.rPr.rFonts.set(qn('w:eastAsia'), '黑体')
    style.font.size = Pt(size)
    style.font.bold = True
    style.font.color.rgb = RGBColor(0, 0, 0)
    style.paragraph_format.space_before = Pt(12)
    style.paragraph_format.space_after = Pt(6)

# Cover
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_before = Pt(118)
r = p.add_run('具身智能技术赋能涪陵榨菜\n一二三产业融合发展调研报告')
set_run_font(r, '黑体', 22, True)
for _ in range(6):
    doc.add_paragraph()
for label in ['作者：________________', '单位：________________', '指导教师：________________', '调研时间：________________']:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(label)
    set_run_font(r, '楷体', 13)
doc.add_page_break()

# Abstract
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run('摘  要')
set_run_font(r, '黑体', 16, True)
abstract = (
    '本报告以重庆市涪陵区榨菜产业为调研对象，围绕青菜头种植、原料加工、仓储物流、市场服务及相关支撑体系，'
    '整理2021—2026年公开统计资料、企业年度报告和代表性技术事件。报告在农村一二三产业融合理论框架下，'
    '说明具身智能技术与涪陵榨菜产业链的对应关系，重点呈现智能农机、植保无人机、四足机器人、智能剥筋设备、'
    '自动化原料车间、AGV和盐水自动化调度等应用情况，并结合农户、合作社、加工企业、产业工人、设备服务商、'
    '经销物流主体、消费者、投资者、政府部门和高校科研机构等不同主体，分析技术应用对生产组织、质量控制、'
    '劳动方式、市场服务和产业协同产生的影响。报告所列数据均注明年份和来源口径，企业预计值与已经披露的运行数据分开表述。'
)
add_para(doc, abstract)
p = doc.add_paragraph()
r = p.add_run('关键词：')
set_run_font(r, '宋体', 10.5, True)
r = p.add_run('具身智能；涪陵榨菜；一二三产业融合；智能农机；智能制造；产业协同')
set_run_font(r)
doc.add_page_break()
add_toc(doc)
doc.add_page_break()

# 1
add_heading(doc, '1.0 调研概况与产业技术总览', 1)
add_heading(doc, '1.1 调研对象与资料来源', 2)
add_para(doc, '涪陵榨菜产业链由青菜头种植、原料收购、腌制加工、包装仓储、物流销售和品牌服务等环节构成。报告采用涪陵区国民经济和社会发展统计公报、重庆市涪陵榨菜集团股份有限公司年度报告、政府部门公开资料、新华社、央视、重庆日报、国家行业网站及相关学术研究作为主要资料来源。')
add_para(doc, '第一产业具有种植季节集中、丘陵地块较多和田间运输条件差异明显等特点；第二产业涉及清洗、入池、腌制、剥筋、包装和车间转运等连续工序；第三产业包括仓储、物流、商贸、电商、质量服务和品牌展示。具身智能设备主要进入田间作业和加工制造环节，数字平台、食品科技、科研成果和金融服务则构成产业协同的配套条件。')
add_heading(doc, '1.2 关键公开数据概览', 2)
add_picture(doc, CHARTS['metrics'])
add_caption(doc, '图1  涪陵榨菜产业及智能化应用关键公开数据')
add_heading(doc, '1.3 技术应用分布', 2)
add_para(doc, '公开资料显示，第一产业已出现青菜头全程机械化种植、直播农机、植保无人机和四足机器人田间搬运等应用；第二产业已出现智能剥筋、自动化原料车间、AGV转运和盐水自动化智能化调度等项目；第三产业直接使用具身智能的公开案例相对较少，现有资料更多集中在仓储物流、线上销售、质量追溯、产业大脑和技术服务等环节。')

# 2
add_heading(doc, '2.0 一二三产业融合理论与涪陵榨菜产业对应关系', 1)
add_heading(doc, '2.1 一二三产业融合的基本内涵', 2)
add_para(doc, '农村一二三产业融合通常包括产业链延伸、产业交叉融合和先进技术要素渗透三类路径。产业链延伸是农业生产向加工、仓储、物流、销售和品牌服务环节延展；产业交叉融合是农业、制造业、服务业及文化体验等活动形成复合业务；先进技术要素渗透是传感器、自动控制、算法、机器人和数据系统进入生产与服务过程。')
add_para(doc, '从产业组织角度看，一二三产业融合表现为原料、产品、信息、资金和服务在不同环节之间持续流动。青菜头种植是原料基础，腌制加工和包装制造形成产品，仓储物流、市场销售、品牌传播、金融保险和技术服务构成产业延伸。具身智能进入其中后，技术不再仅作用于单一设备，而是通过作业记录、原料标准、生产安排、质量管理和市场反馈参与产业链衔接。')
add_heading(doc, '2.2 具身智能的技术特征', 2)
add_para(doc, '具身智能是智能系统在真实物理环境中通过感知、判断、执行和反馈完成任务的技术形态。与单纯的数据分析平台相比，具身智能具有直接作用于物理对象和生产现场的特点。在涪陵榨菜产业中，直播农机对土壤和种床进行作业，无人机完成施肥和植保，四足机器人承担田垄搬运，智能剥筋设备识别青菜头形态并执行剥筋动作，AGV完成车间转运，自动化调度系统控制盐水收集、输送和复用。')
add_heading(doc, '2.3 具身智能与涪陵榨菜一二三产业的结合', 2)
add_para(doc, '在第一产业，具身智能主要作用于播种、施肥、植保、采收和田间搬运。其直接对象是青菜头种植过程，相关数据包括作业时间、播种效率、出苗率、作业面积和现场劳动方式。')
add_para(doc, '在第二产业，具身智能主要作用于原料清洗、腌制、剥筋、转运、包装和资源调度。智能剥筋设备、自动化原料车间、AGV和盐水调度系统将机器视觉、自动控制和机械执行嵌入榨菜加工流程，公开资料涉及处理速度、合格率、损耗、人员配置、数控化率和资源复用等指标。')
add_para(doc, '在第三产业，具身智能与仓储、分拣、物流和展示服务相联系。现阶段公开资料更多体现为产业大脑、产销分析、质量追溯和线上渠道等数字化支撑。实体设备产生的生产和质量数据，经由平台进入库存管理、订单履约、市场服务和监管环节，构成第二产业向第三产业延伸的基础。')
add_picture(doc, CHARTS['chain'], width=6.9)
add_caption(doc, '图2  具身智能赋能涪陵榨菜一二三产业的基本链条')

# 3
add_heading(doc, '3.0 涪陵榨菜产业基础与企业研发投入', 1)
add_heading(doc, '3.1 涪陵区宏观经济与三次产业结构', 2)
add_plain_table(doc, ['年度', '地区生产总值（亿元）', '第一产业增加值（亿元）', '第二产业增加值（亿元）', '第三产业增加值（亿元）', '三次产业结构'], [
    ['2021', '1468.16', '—', '—', '—', '6.2∶58.1∶35.7'],
    ['2022', '1504.37', '92.45', '869.96', '541.96', '6.1∶57.8∶36.1'],
    ['2023', '1626.37', '97.36', '959.92', '569.09', '6.0∶59.0∶35.0'],
    ['2024', '1710.71', '100.56', '984.16', '625.99', '5.9∶57.5∶36.6'],
    ['2025', '1783.08', '101.02', '1041.88', '640.18', '5.7∶58.4∶35.9'],
], widths=[1.5, 2.8, 2.8, 2.8, 2.8, 2.6], font_size=8.4)
add_picture(doc, CHARTS['gdp'])
add_caption(doc, '图3  2021—2025年涪陵区地区生产总值')
add_para(doc, '2021—2025年，涪陵区地区生产总值由1468.16亿元增加至1783.08亿元。三次产业结构中，第二产业占比保持在较高水平，第一产业提供青菜头原料基础，第三产业承担物流、商贸、品牌和专业服务。榨菜产业跨越三次产业，是观察特色农业与食品制造协同发展的典型对象。')

add_heading(doc, '3.2 青菜头种植面积、产量与成本结构', 2)
add_picture(doc, CHARTS['mustard'])
add_caption(doc, '图4  2021—2025年青菜头种植面积与产量')
add_para(doc, '公开资料显示，2022年涪陵区青菜头种植面积为72.92万亩、产量为176.71万吨；2023年分别为73.75万亩和178.09万吨；2024年分别为74.03万亩和186.60万吨；2025年分别为74.15万亩和190.50万吨。上述数据反映榨菜产业的原料规模。')
add_para(doc, '《涪陵榨菜产业成本效益与全产业链发展研究》记录，2022—2023年青菜头种植周期约120—140天，从种植到收砍销售需耗时约7—8天/亩，亩均种植总成本约1400元。近三年抽样数据计算的亩均生产成本为1258.68元，其中人工成本占71.48%、化肥成本占17.10%、农药成本占2.53%、种子成本占2.25%、其他成本占6.84%。')
add_picture(doc, CHARTS['cost'])
add_caption(doc, '图5  青菜头种植成本结构')

add_heading(doc, '3.3 涪陵榨菜集团研发投入与研发人员', 2)
add_picture(doc, CHARTS['rd'])
add_caption(doc, '图6  2021—2025年涪陵榨菜集团研发投入与研发人员')
add_para(doc, '涪陵榨菜集团年度报告显示，2021—2025年研发投入分别为2504.85万元、1272.53万元、1105.76万元、1646.66万元和2614.44万元；研发人员分别为22人、24人、27人、39人和44人。研发投入属于公司整体研发口径，涵盖产品、工艺、装备和生产系统等多类项目。2025年研发投入资本化金额为996.54万元，年度报告提到盐水自动化智能化调度系统设计研发投入增加。')

# 4
add_heading(doc, '4.0 代表性技术应用及社会影响', 1)
add_heading(doc, '4.1 青菜头全程机械化种植', 2)
add_para(doc, '2023年11月，央视网报道重庆青菜头全程机械化种植技术投入大规模生产，涉及耕整、播种、施肥和采收等环节。国家级媒体对该事件的集中呈现，使青菜头种植机械化进入更广泛的公共视野，也使农户、合作社和农机服务组织能够通过公开案例了解多环节机械化作业。')
add_heading(doc, '4.2 智能剥筋设备上线', 2)
add_para(doc, '涪陵榨菜集团2024年年度报告披露，首台榨菜智能剥筋设备正式上线。设备融合智能称重和机器视觉，学习超过500万颗青菜头菜型数据，可实现3秒处理1颗，效率为人工3倍以上，合格率不低于98%，较人工提高3个百分点，损耗降低2个百分点。该事件使传统剥筋工序由人工经验操作向视觉识别与机械执行结合的加工方式转变，并通过企业年报进入行业媒体、产业从业者和投资者的信息范围。')
add_heading(doc, '4.3 新型青菜头直播农机集中示范', 2)
add_para(doc, '2025年9月，重庆市榨菜机械化生产新技术试验示范活动在涪陵区江北街道大渡村举行，现场展出12台新型青菜头直播农机，作业内容涉及种床整备、精细播种和施肥。公开报道给出亩均播种成本降低70%、播种效率提升近30倍、出苗率达到98%以上的数据。集中示范通过现场观摩和媒体传播，将播种环节的人工投入、坡耕地适配和机械化作业方式呈现给农户、农机服务主体及公众。')
add_heading(doc, '4.4 植保无人机精准施肥', 2)
add_para(doc, '涪陵区融媒体中心报道，珍溪镇斑竹村青菜头种植基地使用3架植保无人机开展施肥，半小时完成百余亩菜地喷施，每架载重可达50公斤。无人机进入青菜头施肥现场，使传统人工施肥与低空作业装备之间的差异得到直观展示，相关报道也将专业化飞防服务纳入涪陵特色农业的社会传播内容。')
add_heading(doc, '4.5 智能化原料车间与AGV协同', 2)
add_para(doc, '重庆日报报道，中国榨菜城智能化生产基地内数控中枢与AGV小车协同运行。2025年2月，1号原料车间投产，实现卸料、清洗、入池和腌制等流程数字化、智能化。报道提到，前端腌制加工环节由过去上百名工人调整为4—5名技术人员，关键工序数控化率超过60%，部分企业人力节省三分之二以上。智能车间投产使社会关注由单台设备扩展到车间流程、自动转运和岗位组织变化。')
add_heading(doc, '4.6 盐水自动化智能化调度系统', 2)
add_para(doc, '涪陵榨菜集团2025年年度报告披露，绿色智能化生产基地盐水自动化智能化调度系统完成1车间盐水管网安装和调试。年度报告预计，系统协同相关生产系统后，全年可收集复用12万吨盐水，减少约1万吨氯化钠排放。该项目把榨菜加工智能化由单机效率延伸到盐水收集、跨车间输送、资源复用和排放管理。上述两项数值为年度报告披露的项目预计值。')
add_heading(doc, '4.7 机器狗公益助收与田垄搬运', 2)
add_para(doc, '2026年2月，新华社及农业农村相关媒体报道四足机器人参与涪陵青菜头采收搬运。应用场景为坡地起伏、田埂狭窄湿滑、普通车辆难以进入的地块，机器狗承担采收点至集中堆放点的短距离运输。事件传播使丘陵农业肩挑背扛、田垄运输“最后一公里”和采收季劳动强度进入更广泛讨论，也提高了具身智能进入山地特色农业场景的社会可见度。')

# 5
add_heading(doc, '5.0 具身智能在一二三产业中的作用表现', 1)
add_heading(doc, '5.1 第一产业：田间作业与原料供给', 2)
add_para(doc, '第一产业中的具身智能应用集中在播种、施肥、植保和搬运。直播农机与无人机直接作用于种植过程，四足机器人进入丘陵田垄运输场景。对涪陵榨菜产业而言，这些技术首先影响作业时间、人工投入和田间组织方式，同时通过出苗整齐度、原料到达时间和集中运输方式与加工端发生联系。')
add_heading(doc, '5.2 第二产业：加工制造与质量控制', 2)
add_para(doc, '第二产业中的具身智能应用涉及原料处理、剥筋、车间转运和流程调度。智能剥筋设备对青菜头形态进行识别并执行加工动作，自动化原料车间与AGV形成连续转运，盐水调度系统面向资源收集和跨车间输送。公开数据主要体现处理速度、合格率、损耗、人员配置、数控化率和资源复用。')
add_heading(doc, '5.3 第三产业：仓储物流、市场服务与品牌传播', 2)
add_para(doc, '第三产业包括仓储、分拣、物流、销售、质量服务和品牌展示。现阶段涪陵榨菜的公开资料更多集中在产业大脑、产销分析、线上销售和质量追溯等数字化环节。实体设备产生的生产和质量信息可进入库存管理、订单履约和品牌传播，使技术应用由生产现场延伸到市场服务。')
add_heading(doc, '5.4 三次产业之间的衔接', 2)
add_para(doc, '第一产业向第二产业提供青菜头原料及其数量、规格、时间和质量信息；第二产业通过加工、包装和质量控制形成产品，并向第三产业提供库存、质量和订单信息；第三产业形成的销售、价格、评价和消费需求又会影响加工安排和原料采购。具身智能设备与数据平台共同参与这一循环，使田间作业、加工制造和市场服务形成更紧密的信息联系。')

# 6
add_heading(doc, '6.0 多主体视角下的影响分析', 1)
add_heading(doc, '6.1 农户视角', 2)
add_para(doc, '对农户而言，具身智能技术的影响主要体现在田间劳动方式和作业组织上。青菜头种植成本结构中人工成本占比达到71.48%，播种、施肥和采收搬运又集中在较短的农时窗口。直播农机、植保无人机和田间搬运设备能够承担部分重复性、强体力和时效性作业，使农户从单纯依靠家庭劳动力转向使用机械化和社会化服务。对于丘陵地块，设备是否适应坡地、田埂和湿滑环境，直接关系到农户的实际使用感受。')
add_heading(doc, '6.2 合作社与农机服务组织视角', 2)
add_para(doc, '合作社和农机服务组织连接分散农户与专业设备。直播农机、无人机等设备具有一定的购置、维护和操作门槛，由合作社统一组织作业，可以扩大设备服务范围，提高农忙季调度效率。设备租赁、按亩作业、维修保养和操作培训也成为农业生产性服务的一部分，使第一产业与第三产业中的技术服务发生联系。')
add_heading(doc, '6.3 加工企业视角', 2)
add_para(doc, '对加工企业而言，具身智能主要影响生产节拍、质量稳定、原料损耗、人员配置和资源利用。智能剥筋设备公开指标显示其处理效率、合格率和损耗控制具有明确量化数据；智能化原料车间与AGV则把自动化由单一工位扩展到连续流程。盐水调度系统进一步将智能控制应用于资源复用和环境管理。企业在使用这些技术时，需要同时考虑生产规模、工艺适配、设备运行和质量管理。')
add_heading(doc, '6.4 产业工人视角', 2)
add_para(doc, '对产业工人而言，智能化带来的变化不仅是人员数量调整，也包括岗位内容变化。重点车间公开报道中，传统前端腌制加工环节由上百名工人调整为4—5名技术人员，显示生产现场对设备操作、监控、维护和质量管理岗位的需求增加。重复搬运和简单操作减少后，工人的工作内容更偏向技术协同和生产管理。')
add_heading(doc, '6.5 设备与技术服务商视角', 2)
add_para(doc, '对设备制造商和技术服务商而言，涪陵榨菜提供了丘陵农业与高盐高湿食品加工相结合的复合场景。田间设备需要适应坡地、小地块和季节集中作业，加工设备则需要满足食品卫生、耐腐蚀、连续运行和原料差异等要求。设备供应之外，安装调试、维修保养、软件升级和人员培训构成持续服务内容。')
add_heading(doc, '6.6 经销商与物流主体视角', 2)
add_para(doc, '对经销商和物流主体而言，具身智能与智能制造的影响主要通过供货稳定、库存周转、产品一致性和订单履约体现。加工端质量控制和生产数据越稳定，仓储、分拣和渠道管理越容易形成统一标准。产业大脑、质量追溯和线上渠道将生产信息传递至销售端，也使经销商能够更及时地了解产品、库存和市场变化。')
add_heading(doc, '6.7 消费者视角', 2)
add_para(doc, '消费者接触到的不是设备本身，而是技术所形成的产品品质、食品安全信息和生产透明度。智能剥筋、自动化车间和质量追溯能够通过稳定规格、清晰标识和可追溯信息转化为消费体验。机器狗助收、无人机施肥和智能工厂等事件也增强了涪陵榨菜的科技传播属性，使传统地方食品与现代生产方式形成新的品牌叙事。')
add_heading(doc, '6.8 投资者与金融机构视角', 2)
add_para(doc, '对投资者和金融机构而言，具身智能项目的关注重点集中在设备投入、生产能力、成本变化、质量指标、资源效率和长期运营。涪陵榨菜集团年度报告中的研发投入、研发人员、智能剥筋设备和盐水调度项目，为观察企业技术投入提供了公开资料。产业大脑相关报道中出现贴息贷款申请案例，表明数字平台也参与企业与金融服务之间的信息连接。')
add_heading(doc, '6.9 政府与监管部门视角', 2)
add_para(doc, '对政府和监管部门而言，具身智能技术涉及农业机械化、食品安全、绿色生产、就业结构和产业服务等多个领域。政府部门通过示范活动、农机政策、产业平台和项目管理推动技术进入生产现场，同时需要依据统计公报、项目验收、质量检测和环境监测形成统一的公共数据。智能设备和数字平台产生的过程信息，也为生产监管和产业治理提供了新的资料来源。')
add_heading(doc, '6.10 高校与科研机构视角', 2)
add_para(doc, '高校和科研机构在涪陵榨菜产业中承担装备研发、工艺适配、中试验证、专利形成和人才培养等职能。长江师范学院公开资料涉及种质育种、绿色栽培、专用加工设备、智能热泵风脱水、低盐发酵和风味调控等成果。科研机构将农业、机械、自动化和食品科学结合，可以使具身智能装备更符合青菜头原料特性和榨菜加工工艺。')

# 7
add_heading(doc, '7.0 主要公开指标汇总', 1)
add_plain_table(doc, ['指标', '公开数据', '适用范围与来源'], [
    ['青菜头种植面积', '74.15万亩', '2025年涪陵区统计公报'],
    ['青菜头产量', '190.50万吨', '2025年涪陵区统计公报'],
    ['亩均生产成本', '1258.68元/亩', '近三年抽样研究口径'],
    ['人工成本占比', '71.48%', '青菜头种植成本结构'],
    ['直播农机示范', '12台', '2025年机械化生产新技术试验示范活动'],
    ['机械化直播', '成本降低70%、效率提升近30倍、出苗率98%以上', '2025年示范活动公开数据'],
    ['植保无人机作业', '3架，半小时完成百余亩', '珍溪镇斑竹村现场作业报道'],
    ['智能剥筋', '3秒/颗、效率为人工3倍以上、合格率≥98%', '涪陵榨菜集团2024年年度报告'],
    ['智能化原料车间', '前端环节4—5名技术人员、关键工序数控化率超过60%', '中国榨菜城重点车间报道'],
    ['盐水自动化调度', '预计复用12万吨盐水、减少约1万吨氯化钠排放', '涪陵榨菜集团2025年年度报告预计值'],
], widths=[3.6, 6.0, 7.0], font_size=9.0)
add_para(doc, '以上指标分别来自全区统计、抽样研究、企业年度报告、重点车间报道和现场示范活动。不同数据所对应的对象、时间和统计口径不同，报告按原始资料口径使用。')

# References
add_heading(doc, '参考文献', 1)
refs = [
    '[1] 重庆市涪陵区统计局. 重庆市涪陵区2022年国民经济和社会发展统计公报[R]. 2023.',
    '[2] 重庆市涪陵区统计局. 重庆市涪陵区2023年国民经济和社会发展统计公报[R]. 2024.',
    '[3] 重庆市涪陵区统计局. 重庆市涪陵区2024年国民经济和社会发展统计公报[R]. 2025.',
    '[4] 重庆市涪陵区统计局. 重庆市涪陵区2025年国民经济和社会发展统计公报[R]. 2026.',
    '[5] 重庆市涪陵榨菜集团股份有限公司. 2021年年度报告[R]. 2022.',
    '[6] 重庆市涪陵榨菜集团股份有限公司. 2022年年度报告[R]. 2023.',
    '[7] 重庆市涪陵榨菜集团股份有限公司. 2023年年度报告[R]. 2024.',
    '[8] 重庆市涪陵榨菜集团股份有限公司. 2024年年度报告[R]. 2025.',
    '[9] 重庆市涪陵榨菜集团股份有限公司. 2025年年度报告[R]. 2026.',
    '[10] 央视网. 重庆青菜头全程机械化种植技术投入大规模生产[EB/OL]. 2023-11-06.',
    '[11] 中国农业机械化信息网. 亩均成本降70% 效率提30倍 “钢铁农友”助涪陵榨菜产业机械化再提速[EB/OL]. 2025-09-25.',
    '[12] 涪陵区融媒体中心. 涪陵千亩青菜头吃上“空中营养餐” 植保无人机精准施肥[EB/OL]. 2025-12-28.',
    '[13] 重庆日报. “再造一个涪陵工业” 一碟“国民下饭菜”加速新旧动能转化[EB/OL]. 2025-04-20.',
    '[14] 新华网. 打通田垄运输最后一公里 云深处机器狗公益助收涪陵榨菜[EB/OL]. 2026-02-10.',
    '[15] 重庆市发展改革委, 重庆市涪陵区发展改革委. 涪陵榨菜产业成本效益与全产业链发展研究[R].',
    '[16] 罗小梅. 产业融合视域下涪陵区榨菜产业高质量发展研究[D]. 重庆师范大学.',
    '[17] 谭明交. 农村一二三产业融合发展：理论与实证研究[D]. 华中农业大学, 2016.',
]
for ref in refs:
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Pt(18)
    p.paragraph_format.first_line_indent = Pt(-18)
    p.paragraph_format.line_spacing = 1.3
    p.paragraph_format.space_after = Pt(3)
    r = p.add_run(ref)
    set_run_font(r, '宋体', 9.5)

# Appendix: clean timeline only
add_heading(doc, '附录  代表性技术事件时间线', 1)
for year, title, text in [
    ('2023年11月', '青菜头全程机械化种植', '央视网报道相关技术进入耕整、播种、施肥和采收等环节。'),
    ('2024年', '首台智能剥筋设备上线', '企业年度报告披露3秒/颗、效率为人工3倍以上、合格率不低于98%。'),
    ('2025年2月', '智能化原料车间投产', '中国榨菜城1号原料车间实现卸料、清洗、入池和腌制等流程数字化、智能化。'),
    ('2025年9月', '直播农机集中示范', '现场展出12台设备，公开报道给出成本、效率和出苗率数据。'),
    ('2025年12月', '植保无人机精准施肥', '3架无人机半小时完成百余亩菜地喷施。'),
    ('2025年年报', '盐水自动化智能化调度', '完成1车间盐水管网安装调试，并披露项目预计资源指标。'),
    ('2026年2月', '机器狗公益助收', '四足机器人进入丘陵田垄短距离搬运场景。'),
]:
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(5)
    r1 = p.add_run(f'{year}  {title}：')
    set_run_font(r1, '宋体', 10.5, True)
    r2 = p.add_run(text)
    set_run_font(r2)

# Core properties
props = doc.core_properties
props.title = '具身智能技术赋能涪陵榨菜一二三产业融合发展调研报告'
props.subject = '涪陵榨菜产业调研'
props.author = ''
props.keywords = '具身智能, 涪陵榨菜, 一二三产业融合'

# Save
doc.save(OUT_DOCX)
print(OUT_DOCX)
