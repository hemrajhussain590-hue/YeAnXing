from __future__ import annotations

from pathlib import Path
from typing import Iterable

import matplotlib.pyplot as plt
from matplotlib import font_manager
from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Inches, Pt, RGBColor

OUT_DIR = Path('artifacts')
OUT_DIR.mkdir(parents=True, exist_ok=True)
DOCX_PATH = OUT_DIR / '具身智能技术在涪陵榨菜一二三产业融合发展中的应用调研资料报告_客观资料版.docx'


def set_east_asia_font(run, name: str) -> None:
    run.font.name = name
    run._element.rPr.rFonts.set(qn('w:eastAsia'), name)


def set_cell_shading(cell, fill: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = tc_pr.find(qn('w:shd'))
    if shd is None:
        shd = OxmlElement('w:shd')
        tc_pr.append(shd)
    shd.set(qn('w:fill'), fill)


def set_cell_text(cell, text: str, bold: bool = False, size: float = 9.5, align=WD_ALIGN_PARAGRAPH.LEFT) -> None:
    cell.text = ''
    p = cell.paragraphs[0]
    p.alignment = align
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = 1.15
    r = p.add_run(str(text))
    r.bold = bold
    r.font.size = Pt(size)
    set_east_asia_font(r, '宋体' if not bold else '黑体')
    cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER


def add_table(doc: Document, headers: list[str], rows: Iterable[Iterable[object]], widths: list[float] | None = None, font_size: float = 9.2):
    rows = list(rows)
    table = doc.add_table(rows=1, cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.style = 'Table Grid'
    hdr = table.rows[0].cells
    for i, h in enumerate(headers):
        set_cell_text(hdr[i], h, bold=True, size=font_size, align=WD_ALIGN_PARAGRAPH.CENTER)
        set_cell_shading(hdr[i], 'E7E6E6')
    for row in rows:
        cells = table.add_row().cells
        for i, value in enumerate(row):
            set_cell_text(cells[i], '' if value is None else str(value), size=font_size)
    if widths:
        for row in table.rows:
            for i, width in enumerate(widths):
                row.cells[i].width = Cm(width)
    doc.add_paragraph().paragraph_format.space_after = Pt(0)
    return table


def add_heading(doc: Document, text: str, level: int) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(10 if level == 1 else 7)
    p.paragraph_format.space_after = Pt(5)
    r = p.add_run(text)
    r.bold = True
    r.font.size = Pt({1: 16, 2: 14, 3: 12}.get(level, 12))
    set_east_asia_font(r, '黑体')
    if level == 1:
        p.paragraph_format.keep_with_next = True
        pPr = p._p.get_or_add_pPr()
        pbdr = OxmlElement('w:pBdr')
        bottom = OxmlElement('w:bottom')
        bottom.set(qn('w:val'), 'single')
        bottom.set(qn('w:sz'), '4')
        bottom.set(qn('w:space'), '4')
        bottom.set(qn('w:color'), 'A6A6A6')
        pbdr.append(bottom)
        pPr.append(pbdr)


def add_body(doc: Document, text: str, first_line: bool = True) -> None:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.line_spacing = 1.5
    p.paragraph_format.space_after = Pt(5)
    if first_line:
        p.paragraph_format.first_line_indent = Pt(24)
    r = p.add_run(text)
    r.font.size = Pt(12)
    set_east_asia_font(r, '宋体')


def add_note(doc: Document, text: str) -> None:
    table = doc.add_table(rows=1, cols=1)
    table.style = 'Table Grid'
    cell = table.cell(0, 0)
    set_cell_shading(cell, 'F2F2F2')
    set_cell_text(cell, text, size=9.5)
    doc.add_paragraph().paragraph_format.space_after = Pt(0)


def setup_styles(doc: Document) -> None:
    normal = doc.styles['Normal']
    normal.font.name = '宋体'
    normal._element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
    normal.font.size = Pt(12)
    normal.paragraph_format.line_spacing = 1.5
    for sec in doc.sections:
        sec.top_margin = Cm(2.4)
        sec.bottom_margin = Cm(2.4)
        sec.left_margin = Cm(2.6)
        sec.right_margin = Cm(2.3)


def add_page_number(section) -> None:
    footer = section.footer
    p = footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run()
    fld_char1 = OxmlElement('w:fldChar')
    fld_char1.set(qn('w:fldCharType'), 'begin')
    instr_text = OxmlElement('w:instrText')
    instr_text.set(qn('xml:space'), 'preserve')
    instr_text.text = 'PAGE'
    fld_char2 = OxmlElement('w:fldChar')
    fld_char2.set(qn('w:fldCharType'), 'end')
    run._r.append(fld_char1)
    run._r.append(instr_text)
    run._r.append(fld_char2)
    run.font.size = Pt(9)


def choose_cjk_font():
    candidates = ['Noto Sans CJK SC', 'Noto Sans CJK JP', 'WenQuanYi Zen Hei', 'SimHei']
    names = {f.name for f in font_manager.fontManager.ttflist}
    for name in candidates:
        if name in names:
            plt.rcParams['font.sans-serif'] = [name]
            plt.rcParams['axes.unicode_minus'] = False
            return


def make_charts() -> tuple[Path, Path, Path]:
    choose_cjk_font()
    years = [2021, 2022, 2023, 2024, 2025]
    gdp = [1468.16, 1504.37, 1626.37, 1710.71, 1783.08]
    production = [176.72, 176.71, 178.09, 186.60, 190.50]
    revenue = [25.1865, 25.4832, 24.4985, 23.8713, 24.3192]
    rd = [2504.85, 1272.53, 1105.76, 1646.66, 2614.44]
    rd_people = [22, 24, 27, 39, 44]

    p1 = OUT_DIR / '图1_涪陵区GDP与青菜头产量.png'
    fig, ax1 = plt.subplots(figsize=(8.2, 4.6))
    ax1.plot(years, gdp, marker='o', linewidth=2, label='地区生产总值（亿元）')
    ax1.set_ylabel('地区生产总值（亿元）')
    ax1.set_xticks(years)
    ax1.grid(True, axis='y', alpha=0.3)
    ax2 = ax1.twinx()
    ax2.plot(years, production, marker='s', linewidth=2, label='青菜头产量（万吨）')
    ax2.set_ylabel('青菜头产量（万吨）')
    lines, labels = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(lines + lines2, labels + labels2, loc='upper left')
    ax1.set_title('2021—2025年涪陵区GDP与青菜头产量（不同口径双轴展示）')
    fig.tight_layout()
    fig.savefig(p1, dpi=220, bbox_inches='tight')
    plt.close(fig)

    p2 = OUT_DIR / '图2_涪陵榨菜集团营业收入与研发投入.png'
    fig, ax1 = plt.subplots(figsize=(8.2, 4.6))
    ax1.bar(years, revenue, alpha=0.8, label='营业收入（亿元）')
    ax1.set_ylabel('营业收入（亿元）')
    ax1.set_xticks(years)
    ax2 = ax1.twinx()
    ax2.plot(years, rd, marker='o', linewidth=2, label='研发投入（万元）')
    ax2.set_ylabel('研发投入（万元）')
    lines, labels = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(lines + lines2, labels + labels2, loc='upper left')
    ax1.set_title('2021—2025年涪陵榨菜集团营业收入与研发投入')
    fig.tight_layout()
    fig.savefig(p2, dpi=220, bbox_inches='tight')
    plt.close(fig)

    p3 = OUT_DIR / '图3_涪陵榨菜集团研发人员.png'
    fig, ax = plt.subplots(figsize=(7.8, 4.3))
    ax.plot(years, rd_people, marker='o', linewidth=2)
    for x, y in zip(years, rd_people):
        ax.text(x, y + 0.7, str(y), ha='center', fontsize=9)
    ax.set_xticks(years)
    ax.set_ylabel('研发人员数量（人）')
    ax.set_title('2021—2025年涪陵榨菜集团研发人员数量')
    ax.grid(True, axis='y', alpha=0.3)
    fig.tight_layout()
    fig.savefig(p3, dpi=220, bbox_inches='tight')
    plt.close(fig)
    return p1, p2, p3


def build_document() -> None:
    chart1, chart2, chart3 = make_charts()
    doc = Document()
    setup_styles(doc)
    for sec in doc.sections:
        add_page_number(sec)

    # Cover
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(105)
    r = p.add_run('具身智能技术在涪陵榨菜\n一二三产业融合发展中的应用调研资料报告')
    r.bold = True
    r.font.size = Pt(22)
    set_east_asia_font(r, '黑体')
    p2 = doc.add_paragraph()
    p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p2.add_run('——2021—2026年产业数据、技术事件及社会影响资料汇编')
    r.font.size = Pt(14)
    set_east_asia_font(r, '楷体')
    for _ in range(4):
        doc.add_paragraph()
    for label in ['作者：________________', '单位：________________', '指导教师：________________', '调研时间：________________']:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run(label)
        r.font.size = Pt(14)
        set_east_asia_font(r, '楷体')
    doc.add_page_break()

    # Abstract
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run('摘　要')
    r.bold = True
    r.font.size = Pt(16)
    set_east_asia_font(r, '黑体')
    abstract = ('本报告以重庆市涪陵区榨菜产业为调研对象，整理2021—2026年间公开发布的区域统计公报、上市公司年度报告、政府及行业网站、权威媒体报道和既有研究资料。资料内容包括涪陵区三次产业结构、青菜头种植面积与产量、涪陵榨菜集团经营和研发数据，以及全程机械化种植、直播农机、植保无人机、智能剥筋设备、智能化原料车间、AGV、盐水自动化调度和四足机器人助收等事件。对设备事件的记录以事件发生、公开数据、传播范围和当时引发的社会关注为主，不展开与报告目的无直接关系的设备型号、结构和性能参数。全文区分统计数据、企业个案、单次示范、媒体报道和企业预计值，不对未公开数据进行推算，不设置发展结论、趋势预测或推广建议。')
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.line_spacing = 1.5
    r = p.add_run(abstract)
    r.font.size = Pt(10.5)
    set_east_asia_font(r, '楷体')
    p = doc.add_paragraph()
    r = p.add_run('关键词：具身智能；涪陵榨菜；一二三产业；智能农机；智能制造；社会影响')
    r.font.size = Pt(10.5)
    set_east_asia_font(r, '楷体')
    add_note(doc, '资料使用原则：同一指标存在不同口径时分别保留；单次示范数据不外推为全区平均；企业预计值不写作已实现值；社会影响只记录公开可观察的传播、主体反应和议题变化。')

    add_heading(doc, '1　调研对象与资料边界', 1)
    add_heading(doc, '1.1　调研对象', 2)
    add_body(doc, '调研对象为涪陵榨菜产业链中已经公开披露的具身智能设备、智能农机、自动化生产单元及其相关事件。第一产业资料主要涉及青菜头播种、施肥、植保、采收和田间搬运；第二产业资料主要涉及原料卸载、清洗、入池、腌制、剥筋、包装和车间转运；第三产业资料主要涉及仓储、物流、销售传播和生产性服务。')
    add_heading(doc, '1.2　术语与分类', 2)
    add_table(doc, ['资料类别', '报告中的处理方式', '代表内容'], [
        ['具身智能及实体智能装备', '作为主要事件对象', '直播农机、植保无人机、四足机器人、智能剥筋设备、AGV、机器视觉执行设备'],
        ['自动化生产与流程系统', '记录投运事实、用工和环境数据', '自动化原料车间、盐水自动化智能化调度、自动输送'],
        ['数字平台', '作为配套信息系统单列', '产业大脑、“五个助手”、产销分析平台'],
        ['食品科技与农业科技', '作为产业科研背景登记', '低盐发酵、分子育种、生防菌剂、专用肥'],
        ['政策、论文与专利', '作为来源和制度背景登记', '智慧农业政策、农业机械化规划、科研论文与专利']
    ], widths=[4.0, 6.2, 7.0])
    add_heading(doc, '1.3　资料来源和等级', 2)
    add_table(doc, ['等级', '来源', '用途'], [
        ['A类', '统计公报、企业年报、正式公告、学术论文', '产业基础数据、企业经营和研发数据、正式披露项目'],
        ['B类', '新华社、央视、重庆日报、国家行业网站', '技术事件、现场应用和阶段性数据'],
        ['C类', '地方融媒体、转载资料、单次活动材料', '社会传播、现场主体反应及待核实信息']
    ], widths=[2.0, 7.0, 8.0])

    add_heading(doc, '2　2021—2025年涪陵区产业背景数据', 1)
    add_heading(doc, '2.1　地区生产总值与三次产业结构', 2)
    add_table(doc, ['年份', '地区生产总值（亿元）', '第一产业比重（%）', '第二产业比重（%）', '第三产业比重（%）'], [
        [2021, '1468.16', '6.2', '58.1', '35.7'],
        [2022, '1504.37', '6.1', '57.8', '36.1'],
        [2023, '1626.37', '6.0', '59.0', '35.0'],
        [2024, '1710.71', '5.9', '57.5', '36.6'],
        [2025, '1783.08', '5.7', '58.4', '35.9']
    ], widths=[2.2, 4.0, 3.5, 3.5, 3.5])
    add_note(doc, '来源：涪陵区2022—2025年统计公报及其历年图表。2021年三次产业比重采用2022年统计公报中的2018—2022年结构图数据。')
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run().add_picture(str(chart1), width=Inches(6.5))
    cp = doc.add_paragraph('图1　2021—2025年涪陵区GDP与青菜头产量（双轴、不同单位）')
    cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cp.runs[0].font.size = Pt(9.5)
    set_east_asia_font(cp.runs[0], '宋体')

    add_heading(doc, '2.2　青菜头种植面积与产量', 2)
    add_table(doc, ['年份', '青菜头面积（万亩）', '青菜头产量（万吨）', '资料说明'], [
        [2021, '公开研究显示近年保持72万亩以上，未在本报告统一填入精确面积', '176.72', '产量来自公开研究；面积保留口径说明'],
        [2022, '72.92', '176.71', '涪陵区2022年统计公报'],
        [2023, '73.75', '178.09', '涪陵区2023年统计公报'],
        [2024, '74.03', '186.60', '涪陵区2024年统计公报'],
        [2025, '74.15', '190.50', '涪陵区2025年统计公报']
    ], widths=[2.0, 4.5, 4.0, 6.5])
    add_body(doc, '2025年统计公报记录全区蔬菜播种面积123.38万亩，其中青菜头面积74.15万亩；蔬菜产量280.07万吨，其中青菜头产量190.50万吨。该组数据属于全区农业统计口径，与行业新闻中的产业综合产值、品牌辐射范围等数据不直接合并。')

    add_heading(doc, '3　涪陵榨菜集团经营与研发公开数据', 1)
    add_heading(doc, '3.1　营业收入与研发投入', 2)
    add_table(doc, ['年份', '营业收入（亿元）', '研发投入（万元）', '研发人员（人）', '研发投入占营业收入比例'], [
        [2021, '25.1865', '2504.85', '22', '0.99%'],
        [2022, '25.4832', '1272.53', '24', '0.50%'],
        [2023, '24.4985', '1105.76', '27', '0.45%'],
        [2024, '23.8713', '1646.66', '39', '0.69%'],
        [2025, '24.3192', '2614.44', '44', '1.08%']
    ], widths=[2.0, 4.0, 4.0, 3.5, 4.5])
    add_note(doc, '来源：涪陵榨菜集团2021—2025年年度报告。营业收入和研发投入均采用公司年度报告披露值，金额仅作年度记录，不在本报告中建立其与单项设备事件之间的因果关系。')
    for img, title in [(chart2, '图2　2021—2025年涪陵榨菜集团营业收入与研发投入'), (chart3, '图3　2021—2025年涪陵榨菜集团研发人员数量')]:
        p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.add_run().add_picture(str(img), width=Inches(6.35))
        cp = doc.add_paragraph(title); cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        cp.runs[0].font.size = Pt(9.5); set_east_asia_font(cp.runs[0], '宋体')

    add_heading(doc, '3.2　2024—2025年研发项目与资产建设资料', 2)
    add_table(doc, ['资料项目', '公开数据', '数据状态'], [
        ['智能剥筋设备', '首台设备上线；超500万颗青菜头菜型数据学习；3秒/颗；效率为人工3倍以上；合格率不低于98%；损耗降低2个百分点', '2024年年度报告披露的企业设备数据'],
        ['盐水自动化智能化调度系统', '完成1车间盐水管网安装、调试；预计全年复用12万吨盐水、减少约1万吨氯化钠排放', '2025年年度报告披露，后两项为预计值'],
        ['固定资产及在建工程', '2024年期末账面价值合计139610.93万元；2025年期末合计170232.08万元', '公司合并财务报表关键审计事项数据'],
        ['2021年非公开发行募集资金', '募集资金总额及净额327992.71万元；2024年末累计使用37148.79万元', '2024年年度报告募集资金表']
    ], widths=[4.2, 9.0, 4.0])

    add_heading(doc, '4　代表性技术事件及当时社会影响记录', 1)
    add_note(doc, '本章不把设备参数作为重点。每个事件主要记录：发生了什么、由什么来源传播、当时哪些产业问题进入公众视野、哪些主体作出公开反应，以及资料能够证明到什么程度。')

    events = [
        ('4.1　2023年青菜头全程机械化种植技术报道',
         '2023年11月，央视网报道重庆青菜头全程机械化种植技术投入大规模生产，内容涉及耕整、播种、施肥和采收等环节的衔接。',
         '中央媒体报道使青菜头种植机械化进入更广泛的社会传播范围，田间季节性用工、标准化种植和丘陵农业机械应用成为报道中的主要议题。公开资料可以证明该技术进入规模化应用报道，但设备数量、覆盖面积和全区采用比例未完整披露。'),
        ('4.2　2024年首台榨菜智能剥筋设备上线',
         '涪陵榨菜集团2024年年度报告披露首台榨菜智能剥筋设备上线，设备将智能称重、AI视觉识别和机械剥筋用于传统加工工序。',
         '年报披露使该设备成为可核验的企业智能制造案例。事件将社会关注从一般自动化生产线进一步引向具体传统工序的机器视觉应用，也使加工效率、合格率、损耗和重复性岗位变化成为可量化讨论对象。现有数据只适用于该企业首台设备。'),
        ('4.3　2025年新型青菜头直播农机集中示范',
         '2025年9月，涪陵区江北街道大渡村开展榨菜机械化生产新技术试验示范，现场展出12台新型直播农机，公开报道给出成本、效率和出苗率数据。',
         '现场示范为农户、技术人员和农机企业提供了直接观察和操作交流场景。相关报道中，农户认可设备的轻便和作业方式，同时提出价格、坡地适配和后续维修等问题。事件的社会影响主要表现为机械化种植方式的公开展示以及设备成本、售后服务和小地块适用性讨论的增加。'),
        ('4.4　2025年植保无人机精准施肥示范',
         '涪陵区融媒体中心报道珍溪镇斑竹村青菜头种植基地使用3架植保无人机开展精准施肥，半小时完成百余亩作业。',
         '报道以“空中营养餐”等通俗表达向公众展示无人机进入青菜头田间管理，增强了社会对精准施肥和农业社会化服务的可见度。该事件同时涉及种植户、无人机操作人员和技术服务主体，但公开资料未给出持续采用面积和服务收入。'),
        ('4.5　2025年智能化原料车间与AGV协同运行',
         '重庆日报报道中国榨菜城智能化生产基地数控中枢与AGV小车协同运行，1号原料车间实现卸料、清洗、入池和腌制流程数字化、智能化。',
         '该事件通过省级主流媒体集中呈现涪陵榨菜加工端的自动化改造。报道中的人员配置变化使产业工人岗位转移、技术人员需求和传统食品制造转型成为社会关注内容；同时强化了“中国榨菜城”作为区域智能制造项目的公众形象。数据属于重点车间和部分企业案例。'),
        ('4.6　2025年盐水自动化智能化调度系统推进',
         '涪陵榨菜集团2025年年度报告记录盐水自动化智能化调度系统已完成1车间盐水管网安装和调试，并披露项目目标。',
         '该项目把智能化议题从生产效率延伸到盐水收集、复用和排放管理。其社会关联主要涉及企业绿色生产、食品加工环境治理和公共环保议题。报告中的复用量和减排量属于预计效益，尚不能作为全面投运后的实际社会效果。'),
        ('4.7　2026年四足机器人公益助收',
         '2026年2月，新华网及农业农村部门网站报道四足机器人参与涪陵青菜头采收搬运，在坡地起伏、田埂狭窄湿滑、普通车辆难进入的地块承担短距离运输。',
         '事件经新华网等渠道传播后，使丘陵田垄“最后一公里”运输和菜农肩挑背扛的劳动场景获得较高社会关注。四足机器人由工业、巡检等常见场景进入地方特色农业，也形成了具身智能服务农业的直观公共案例。该活动具有公益助收和示范性质，公开资料不支持将其表述为常态化商业应用。'),
        ('4.8　2025年无人机运输与网络直播助农活动',
         '2025年2月，涪陵区开展“农邮携手·涪陵青菜头新鲜到家”直播活动，使用无人机将田间收砍的青菜头运至直播点。公开报道记录活动时长1小时、观看5000人次、青菜头销售1500单、胭脂萝卜800单、销售金额近2.3万元。',
         '该事件把田间运输设备与直播销售结合，社会影响主要体现为特色农产品生产现场、物流方式和消费端传播在同一活动中集中展示。网络直播本身属于数字营销，不归入具身智能设备；无人机运输作为实体作业环节单独记录。')
    ]
    for title, fact, impact in events:
        add_heading(doc, title, 2)
        add_body(doc, '事件事实：' + fact, first_line=False)
        add_body(doc, '当时社会影响记录：' + impact, first_line=False)

    add_heading(doc, '5　一二三产业对应资料表', 1)
    add_table(doc, ['产业环节', '公开技术或事件', '直接涉及主体', '社会关注内容', '资料边界'], [
        ['第一产业', '全程机械化、直播农机、植保无人机、四足机器人助收', '农户、合作社、农机服务商、设备企业', '农忙用工、丘陵作业、设备价格、维修服务、劳动强度', '多为示范和报道，缺少全区覆盖率'],
        ['第二产业', '智能剥筋、自动化原料车间、AGV、盐水调度', '加工企业、产业工人、设备商、监管部门', '加工效率、质量稳定、岗位变化、绿色生产', '主要为龙头企业和重点车间数据'],
        ['第三产业', '直播助农、智能仓储和自动分拣待补充', '消费者、经销商、物流平台、直播团队', '产地直销、消费认知、仓储配送效率', '直接具身智能案例较少，直播属于数字营销'],
        ['配套支撑', '产业大脑、高校科研、政策和金融服务', '政府、高校、金融机构、企业', '数据服务、成果转化、融资和监管', '不作为具身智能实体设备统计']
    ], widths=[2.5, 5.2, 4.2, 5.0, 4.0])

    add_heading(doc, '6　不同主体调研视角与待采集数据', 1)
    add_table(doc, ['主体', '已有公开资料', '建议继续采集的客观字段'], [
        ['农户', '直播农机示范、机器狗助收和无人机作业报道中的现场反应', '人工费用、实际服务价格、采用次数、作业面积、满意度、故障经历'],
        ['合作社/农机服务组织', '公开资料较少', '设备购置额、年服务面积、收费方式、利用率、维修频次、操作人员'],
        ['加工企业', '年报、媒体报道和项目公告', '设备投资、维护费、产能、单位成本、停机率、用工和培训变化'],
        ['产业工人', '重点车间人员变化报道', '智能化前后岗位、工资、工时、劳动强度、培训时长和转岗情况'],
        ['设备与技术服务商', '示范活动和设备应用报道', '设备报价、租赁价、客户数量、售后响应、备件周期和场景适配'],
        ['消费者', '直播活动观看和销售数据；企业线上渠道数据', '购买频率、价格区间、对智能制造和生产透明的认知'],
        ['投资者/金融机构', '上市公司年报、募集资金和固定资产数据', '项目筛选指标、融资期限、回收期要求、担保和风险字段'],
        ['政府/监管部门', '统计公报、政策和示范活动资料', '项目数量、补贴金额、覆盖主体、食品安全、环保和就业数据'],
        ['高校/科研机构', '科创赋能报道和科研项目资料', '专利、论文、中试设备、企业采用、成果转化金额和培训人数']
    ], widths=[3.2, 7.0, 8.8])

    add_heading(doc, '7　数据口径与缺失项登记', 1)
    add_table(doc, ['数据项目', '现有状态', '使用限制'], [
        ['区域统计数据', '2021—2025年GDP和2022—2025年青菜头面积、产量较完整', '按统计公报年度口径使用'],
        ['直播农机数据', '有成本、效率和出苗率', '单次示范，不作为全区平均'],
        ['植保无人机数据', '有设备数量、载重和现场作业时间', '缺少每亩成本、连续作业和全年服务数据'],
        ['机器狗事件', '有场景和媒体传播资料', '不详细记录设备参数；不能表述为常态化推广'],
        ['智能剥筋设备', '有年报量化数据', '只适用于企业首台设备，缺少批量部署数据'],
        ['智能化车间与AGV', '有重点车间用工和数控化率报道', '不能代表全部加工企业'],
        ['盐水调度', '有建设进度和预计效益', '全面投运后需用实测值替换预计值'],
        ['消费者与投资者数据', '缺少专项调查', '需通过问卷、访谈和项目财务资料补充']
    ], widths=[4.0, 8.2, 7.0])

    add_heading(doc, '参考文献与资料来源', 1)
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
        '[15] 涪陵区融媒体中心. 直播助力涪陵青菜头搭上“云快车”[EB/OL]. 2025-02-17.',
        '[16] 罗小梅. 产业融合视域下涪陵区榨菜产业高质量发展研究[D].',
        '[17] 涪陵榨菜产业成本效益与全产业链发展研究[R].'
    ]
    for ref in refs:
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Pt(18)
        p.paragraph_format.first_line_indent = Pt(-18)
        p.paragraph_format.space_after = Pt(3)
        r = p.add_run(ref); r.font.size = Pt(10.5); set_east_asia_font(r, '宋体')

    doc.add_page_break()
    add_heading(doc, '附录A　关键事件资料登记表', 1)
    add_table(doc, ['时间', '事件', '主要来源', '已公开事实', '社会影响记录', '数据状态'], [
        ['2023-11-06', '青菜头全程机械化种植', '央视网', '多环节机械化应用报道', '机械化种植和季节性用工问题进入中央媒体传播', '事件事实'],
        ['2024年报', '智能剥筋设备上线', '企业年报', '3秒/颗、人工3倍以上、合格率≥98%', '传统工序机器视觉应用成为可核验企业案例', '企业个案'],
        ['2025-09', '直播农机示范', '国家行业网站', '12台、降本70%、效率近30倍、出苗率98%以上', '农户和技术人员围绕价格、维修、坡地适配展开现场交流', '单次示范'],
        ['2025-12', '植保无人机施肥', '地方融媒体', '3架、载重50公斤、半小时百余亩', '精准施肥和飞防服务获得地方公共传播', '现场示范'],
        ['2025-02/04', '智能化车间与AGV', '重庆日报', '前端环节人员变化、数控化率超过60%', '区域智能制造形象与产业工人岗位变化受到关注', '重点车间'],
        ['2025年报', '盐水智能调度', '企业年报', '完成1车间安装调试；披露预计复用与减排量', '智能制造与环境治理议题产生连接', '建设进度+预计值'],
        ['2026-02-10', '机器狗公益助收', '新华网', '进入丘陵田垄短距搬运', '丘陵农业运输和劳动强度问题获得广泛关注', '公益示范'],
        ['2025-02-17', '无人机运输+直播助农', '涪陵区融媒体', '1小时、5000人次、2300单、近2.3万元', '生产现场、物流方式和消费传播形成联动展示', '活动数据']
    ], widths=[2.2, 3.6, 3.2, 5.0, 6.0, 3.0], font_size=8.6)

    add_heading(doc, '附录B　后续数据登记模板', 1)
    add_table(doc, ['编号', '指标或事实', '数值', '单位', '年份', '主体', '数据类型', '来源及页码', '备注'], [
        ['1', '', '', '', '', '', '统计/年报/企业个案/单次示范/预计值', '', ''],
        ['2', '', '', '', '', '', '', '', ''],
        ['3', '', '', '', '', '', '', '', ''],
        ['4', '', '', '', '', '', '', '', '']
    ], widths=[1.2, 4.0, 2.0, 1.8, 1.8, 2.5, 4.0, 4.5, 3.0], font_size=8.4)

    doc.save(DOCX_PATH)
    print(DOCX_PATH)


if __name__ == '__main__':
    build_document()
