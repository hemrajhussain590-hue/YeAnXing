from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

OUT_DIR = Path('artifacts/fuling_teacher_assets')
OUT_DIR.mkdir(parents=True, exist_ok=True)
OUT = Path('artifacts/具身智能技术赋能涪陵榨菜一二三产业融合发展调研报告.docx')

# ---------- 图表：仅黑白灰 ----------
for fp in ['/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc', '/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc']:
    if Path(fp).exists():
        font_manager.fontManager.addfont(fp)
plt.rcParams['font.family'] = ['Noto Sans CJK SC', 'Noto Sans CJK JP', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['figure.dpi'] = 180
BLACK, DARK, MID, LIGHT, PALE, WHITE = '#111111', '#444444', '#777777', '#B5B5B5', '#E7E7E7', '#FFFFFF'

def clean(ax):
    ax.spines['top'].set_visible(False); ax.spines['right'].set_visible(False)
    ax.spines['left'].set_color(MID); ax.spines['bottom'].set_color(MID)
    ax.tick_params(colors=DARK, labelsize=9); ax.grid(axis='y', color=PALE, linewidth=0.7)

def fig_gdp():
    y=['2021','2022','2023','2024','2025']; v=[1468.16,1504.37,1626.37,1710.71,1783.08]
    fig,ax=plt.subplots(figsize=(7.2,3.7)); ax.plot(y,v,color=BLACK,marker='o',linewidth=2.2)
    for x,n in zip(y,v): ax.text(x,n+18,f'{n:.2f}',ha='center',fontsize=8.3,color=DARK)
    ax.set_title('2021—2025年涪陵区地区生产总值',fontsize=13,pad=12); ax.set_ylabel('亿元',fontsize=9.5); ax.set_ylim(1400,1850); clean(ax)
    fig.tight_layout(); p=OUT_DIR/'gdp.png'; fig.savefig(p,bbox_inches='tight',facecolor=WHITE); plt.close(fig); return p

def fig_mustard():
    y=['2021','2022','2023','2024','2025']; a=[72.0,72.92,73.75,74.03,74.15]; o=[176.72,176.71,178.09,186.60,190.50]
    fig,ax1=plt.subplots(figsize=(7.2,3.9)); ax2=ax1.twinx()
    ax1.plot(y,a,color=BLACK,marker='o',linewidth=2,label='种植面积'); ax2.plot(y,o,color=MID,marker='s',linestyle='--',linewidth=2,label='产量')
    ax1.set_title('2021—2025年青菜头种植面积与产量',fontsize=13,pad=12); ax1.set_ylabel('万亩',fontsize=9.5); ax2.set_ylabel('万吨',fontsize=9.5)
    ax1.set_ylim(70,75); ax2.set_ylim(172,194); ax1.grid(axis='y',color=PALE,linewidth=.7); ax1.spines['top'].set_visible(False); ax2.spines['top'].set_visible(False)
    lines=ax1.get_lines()+ax2.get_lines(); ax1.legend(lines,[i.get_label() for i in lines],loc='upper left',frameon=False,fontsize=9)
    fig.tight_layout(); p=OUT_DIR/'mustard.png'; fig.savefig(p,bbox_inches='tight',facecolor=WHITE); plt.close(fig); return p

def fig_cost():
    lab=['人工','化肥','其他','农药','种子']; val=[71.48,17.10,6.84,2.53,2.25]
    fig,ax=plt.subplots(figsize=(7.2,3.6)); bars=ax.barh(lab[::-1],val[::-1],color=[BLACK,DARK,MID,LIGHT,LIGHT][::-1],edgecolor=BLACK,linewidth=.5)
    for b,n in zip(bars,val[::-1]): ax.text(n+.7,b.get_y()+b.get_height()/2,f'{n:.2f}%',va='center',fontsize=8.5,color=DARK)
    ax.set_title('青菜头种植成本结构（抽样研究口径）',fontsize=13,pad=12); ax.set_xlabel('占比',fontsize=9.5); ax.set_xlim(0,78); clean(ax)
    fig.tight_layout(); p=OUT_DIR/'cost.png'; fig.savefig(p,bbox_inches='tight',facecolor=WHITE); plt.close(fig); return p

def fig_rd():
    y=['2021','2022','2023','2024','2025']; inv=[25.048,12.725,11.058,16.467,26.144]; staff=[22,24,27,39,44]
    fig,ax1=plt.subplots(figsize=(7.2,3.9)); ax2=ax1.twinx(); bars=ax1.bar(y,inv,color=LIGHT,edgecolor=BLACK,linewidth=.7,width=.58,label='研发投入')
    ax2.plot(y,staff,color=BLACK,marker='o',linewidth=2,label='研发人员')
    for b,n in zip(bars,inv): ax1.text(b.get_x()+b.get_width()/2,n+.6,f'{n:.1f}',ha='center',fontsize=8.2,color=DARK)
    ax1.set_title('2021—2025年涪陵榨菜集团研发投入与研发人员',fontsize=13,pad=12); ax1.set_ylabel('百万元',fontsize=9.5); ax2.set_ylabel('人',fontsize=9.5)
    ax1.set_ylim(0,31); ax2.set_ylim(0,50); ax1.grid(axis='y',color=PALE,linewidth=.7); ax1.spines['top'].set_visible(False); ax2.spines['top'].set_visible(False)
    ax1.legend([bars,ax2.get_lines()[0]],['研发投入','研发人员'],loc='upper left',frameon=False,fontsize=9)
    fig.tight_layout(); p=OUT_DIR/'rd.png'; fig.savefig(p,bbox_inches='tight',facecolor=WHITE); plt.close(fig); return p

def fig_chain():
    fig,ax=plt.subplots(figsize=(8.4,3.2)); ax.set_xlim(0,12); ax.set_ylim(0,4); ax.axis('off')
    boxes=[(.5,1.2,3,1.6,'第一产业','播种、施肥、植保\n采收、田间搬运'),(4.5,1.2,3,1.6,'第二产业','清洗、腌制、剥筋\n包装、车间物流'),(8.5,1.2,3,1.6,'第三产业','仓储、物流、销售\n品牌与技术服务')]
    for x,y,w,h,t,b in boxes:
        ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=.03,rounding_size=.06',edgecolor=BLACK,facecolor=WHITE,linewidth=1.1))
        ax.text(x+w/2,y+1.15,t,ha='center',fontsize=11.5,weight='bold'); ax.text(x+w/2,y+.5,b,ha='center',fontsize=9.1,color=DARK)
    ax.add_patch(FancyArrowPatch((3.55,2),(4.42,2),arrowstyle='-|>',mutation_scale=14,color=DARK,linewidth=1.2)); ax.add_patch(FancyArrowPatch((7.55,2),(8.42,2),arrowstyle='-|>',mutation_scale=14,color=DARK,linewidth=1.2))
    ax.text(4,2.35,'原料、规格、质量与时间',ha='center',fontsize=8.2,color=MID); ax.text(8,2.35,'产品、库存、质量与订单',ha='center',fontsize=8.2,color=MID)
    ax.text(6,.45,'支撑：数字平台、科研、金融、监管与人才服务',ha='center',fontsize=9.2,color=DARK)
    ax.set_title('涪陵榨菜一二三产业链条及信息连接',fontsize=13,pad=8)
    p=OUT_DIR/'chain.png'; fig.savefig(p,bbox_inches='tight',facecolor=WHITE); plt.close(fig); return p

def fig_timeline():
    fig,ax=plt.subplots(figsize=(8.4,3.0)); ax.set_xlim(2022.7,2026.3); ax.set_ylim(-1.2,1.2); ax.axis('off'); ax.plot([2023,2026],[0,0],color=BLACK,linewidth=1.2)
    ev=[(2023,.55,'全程机械化\n种植报道'),(2024,-.55,'智能剥筋\n设备上线'),(2025,.58,'直播农机、无人机\n智能车间与AGV'),(2025.45,-.58,'盐水智能调度\n项目推进'),(2026,.55,'机器狗公益助收\n田垄搬运')]
    for x,y,t in ev:
        ax.scatter([x],[0],s=32,color=BLACK,zorder=3); ax.plot([x,x],[0,y*.78],color=MID,linewidth=.9); ax.text(x,y,t,ha='center',va='center',fontsize=8.7,color=DARK)
    ax.set_title('2023—2026年代表性技术事件',fontsize=13,pad=8)
    p=OUT_DIR/'timeline.png'; fig.savefig(p,bbox_inches='tight',facecolor=WHITE); plt.close(fig); return p

GDP,MUSTARD,COST,RD,CHAIN,TIMELINE=fig_gdp(),fig_mustard(),fig_cost(),fig_rd(),fig_chain(),fig_timeline()

# ---------- Word 工具 ----------
def font(run,name='宋体',size=12,bold=False):
    run.font.name=name; run._element.get_or_add_rPr().rFonts.set(qn('w:eastAsia'),name); run.font.size=Pt(size); run.bold=bold; run.font.color.rgb=RGBColor(0,0,0)

def shade(cell,fill='E1E1E1'):
    tcPr=cell._tc.get_or_add_tcPr(); shd=OxmlElement('w:shd'); shd.set(qn('w:fill'),fill); tcPr.append(shd)

def cell_text(cell,text,bold=False,size=9.5,center=True):
    cell.text=''; p=cell.paragraphs[0]; p.alignment=WD_ALIGN_PARAGRAPH.CENTER if center else WD_ALIGN_PARAGRAPH.LEFT; p.paragraph_format.line_spacing=1.25
    r=p.add_run(str(text)); font(r,'宋体',size,bold); cell.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER

def table(doc,headers,rows,widths=None,size=9.3):
    t=doc.add_table(rows=1,cols=len(headers)); t.style='Table Grid'; t.alignment=WD_TABLE_ALIGNMENT.CENTER
    for i,h in enumerate(headers):
        cell_text(t.rows[0].cells[i],h,True,size,True); shade(t.rows[0].cells[i],'D9D9D9')
        if widths: t.rows[0].cells[i].width=Cm(widths[i])
    for row in rows:
        cs=t.add_row().cells
        for i,v in enumerate(row):
            cell_text(cs[i],v,False,size,i==0)
            if widths: cs[i].width=Cm(widths[i])
    doc.add_paragraph(); return t

def para(doc,text,indent=True,size=12):
    p=doc.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.JUSTIFY; p.paragraph_format.line_spacing=1.5; p.paragraph_format.space_after=Pt(5)
    if indent: p.paragraph_format.first_line_indent=Pt(24)
    r=p.add_run(text); font(r,'宋体',size,False); return p

def heading(doc,text,level=1):
    p=doc.add_paragraph(style=f'Heading {level}'); p.paragraph_format.keep_with_next=True; r=p.add_run(text); return p

def figure(doc,path,caption,w=15.8):
    p=doc.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER; p.add_run().add_picture(str(path),width=Cm(w))
    c=doc.add_paragraph(); c.alignment=WD_ALIGN_PARAGRAPH.CENTER; c.paragraph_format.space_after=Pt(8); font(c.add_run(caption),'宋体',10.5)

def page_no(p):
    p.alignment=WD_ALIGN_PARAGRAPH.CENTER; r=p.add_run(); a=OxmlElement('w:fldChar'); a.set(qn('w:fldCharType'),'begin'); b=OxmlElement('w:instrText'); b.set(qn('xml:space'),'preserve'); b.text='PAGE'; c=OxmlElement('w:fldChar'); c.set(qn('w:fldCharType'),'end'); r._r.extend([a,b,c])

# ---------- 生成正文 ----------
doc=Document(); s=doc.sections[0]; s.top_margin=Cm(2.5); s.bottom_margin=Cm(2.3); s.left_margin=Cm(2.7); s.right_margin=Cm(2.5); page_no(s.footer.paragraphs[0])
normal=doc.styles['Normal']; normal.font.name='宋体'; normal._element.rPr.rFonts.set(qn('w:eastAsia'),'宋体'); normal.font.size=Pt(12); normal.font.color.rgb=RGBColor(0,0,0); normal.paragraph_format.line_spacing=1.5
for lv,sz in [(1,16),(2,14),(3,12)]:
    st=doc.styles[f'Heading {lv}']; st.font.name='黑体'; st._element.rPr.rFonts.set(qn('w:eastAsia'),'黑体'); st.font.size=Pt(sz); st.font.bold=True; st.font.color.rgb=RGBColor(0,0,0); st.paragraph_format.space_before=Pt(12 if lv==1 else 8); st.paragraph_format.space_after=Pt(6)

p=doc.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.space_before=Pt(120); font(p.add_run('具身智能技术赋能涪陵榨菜\n一二三产业融合发展调研报告'),'黑体',22,True)
for _ in range(6): doc.add_paragraph()
for x in ['作者：________________','单位：________________','指导教师：________________','调研时间：________________']:
    p=doc.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER; font(p.add_run(x),'楷体',13)
doc.add_page_break()

p=doc.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER; font(p.add_run('摘  要'),'黑体',16,True)
p=doc.add_paragraph(); p.paragraph_format.line_spacing=1.5; p.paragraph_format.first_line_indent=Pt(24)
font(p.add_run('本报告以重庆市涪陵区榨菜产业为对象，依据2021—2026年统计公报、企业年度报告、政府网站、权威媒体、行业资料和学术文献，梳理具身智能技术在青菜头种植、田间管理、采收搬运、原料处理、加工制造、车间物流和产业服务中的应用情况。报告首先说明农村一二三产业融合的理论内涵及其与涪陵榨菜产业链的对应关系，随后整理产业规模、种植成本、企业研发投入和代表性技术事件，并从农户、合作社、加工企业、产业工人、消费者、投资者、设备服务商、政府部门和高校科研机构等主体角度分析技术应用产生的影响。'),'楷体',10.5)
p=doc.add_paragraph(); font(p.add_run('关键词：'),'楷体',10.5,True); font(p.add_run('具身智能；涪陵榨菜；一二三产业融合；智能农机；智能制造；社会影响'),'楷体',10.5)

heading(doc,'1.0 调研概况与产业技术总览',1)
heading(doc,'1.1 调研对象与资料范围',2)
para(doc,'涪陵榨菜产业链由青菜头种植、原料收购、腌制加工、包装仓储、物流销售和品牌服务等环节构成。第一产业具有种植季节集中、丘陵地块较多和田间运输条件差异明显等特点；第二产业包括清洗、入池、腌制、剥筋、包装和车间转运等连续工序；第三产业涉及仓储、物流、商贸、电商、质量服务和品牌展示。具身智能技术主要以智能农机、无人机、四足机器人、机器视觉设备、自动化生产单元和智能物流设备等形式进入上述环节。')
para(doc,'报告资料包括涪陵区国民经济和社会发展统计公报、重庆市涪陵榨菜集团股份有限公司年度报告、政府部门公开信息、新华社和央视等权威媒体报道、行业网站资料以及产业融合和成本效益研究文献。不同来源中的数据分别保留其年份、应用场景和统计口径。')
heading(doc,'1.2 关键数据概览',2)
table(doc,['指标','公开数据','年份与来源'],[
['青菜头种植面积','74.15万亩','2025年统计公报'],['青菜头产量','190.50万吨','2025年统计公报'],['三年平均亩均生产成本','1258.68元/亩','成本效益抽样研究'],['人工成本占比','71.48%','成本效益抽样研究'],['企业研发投入','2614.44万元','2025年企业年报'],['智能剥筋速度','3秒/颗','2024年企业年报'],['直播农机示范','12台；播种效率近30倍','2025年机械化示范活动'],['盐水复用指标','预计12万吨/年','2025年企业年报']],widths=[5,5,6.5])

heading(doc,'2.0 一二三产业融合理论与具身智能应用框架',1)
heading(doc,'2.1 一二三产业融合的基本含义',2)
para(doc,'农村一二三产业融合通常包括产业链延伸、产业交叉融合和先进技术要素渗透三类路径。产业链延伸是农业生产向加工、仓储、物流、销售和品牌服务延展；产业交叉融合是农业、制造业、服务业及文化产业之间形成复合业务；先进技术要素渗透是传感器、自动控制、算法、机器人和数据系统进入生产与服务过程。')
para(doc,'涪陵榨菜具有从青菜头种植到加工制造、市场销售和品牌服务的完整链条。第一产业向第二产业输送原料数量、规格、质量和到厂时间，第二产业向第三产业输出产品、库存、质量和订单信息，第三产业中的市场需求、渠道反馈和消费评价又会影响加工安排和原料采购。一二三产业融合由此表现为原料、产品、信息、资金和服务在不同环节之间的连续流动。')
heading(doc,'2.2 具身智能与涪陵榨菜产业的对应关系',2)
para(doc,'具身智能强调智能系统在真实物理环境中完成感知、判断、执行和反馈。对应涪陵榨菜产业，第一产业中的直播农机、植保无人机和四足机器人直接作用于土壤、作物和田间道路；第二产业中的智能剥筋、自动化原料车间和AGV直接作用于青菜头原料、生产设备和车间物流；盐水自动化调度通过传感、管网控制和跨车间输送管理生产介质。')
para(doc,'产业大脑、质量追溯、产销分析、食品工艺和种质育种等内容与产业发展密切相关，但作用方式与实体装备不同。数字平台主要承担信息连接和业务协调，食品科技主要作用于产品与工艺，高校科研和政策金融则为装备研发、试验应用和产业服务提供支撑。')
figure(doc,CHAIN,'图1  涪陵榨菜一二三产业链条及信息连接',16.2)

heading(doc,'3.0 涪陵榨菜产业基础数据',1)
heading(doc,'3.1 宏观经济与产业结构',2)
para(doc,'2021—2025年，涪陵区地区生产总值由1468.16亿元增至1783.08亿元。2025年第一、第二和第三产业增加值分别为101.02亿元、1041.88亿元和640.18亿元，三次产业结构为5.7∶58.4∶35.9。榨菜产业横跨农业生产、食品制造和市场服务，与三次产业的基础条件均存在联系。')
figure(doc,GDP,'图2  2021—2025年涪陵区地区生产总值',15.5)
heading(doc,'3.2 青菜头种植面积、产量与成本结构',2)
para(doc,'青菜头种植面积由2021年的72万亩以上增至2025年的74.15万亩，产量由176.72万吨增至190.50万吨。年度变化同时受到气候、价格、品种、种植组织和生产条件等因素影响。')
figure(doc,MUSTARD,'图3  2021—2025年青菜头种植面积与产量',15.5)
para(doc,'《涪陵榨菜产业成本效益与全产业链发展研究》记录，2022—2023年青菜头种植周期约120—140天，从种植到收砍销售需耗时约7—8天/亩，亩均种植总成本约1400元。近三年抽样计算的亩均生产成本为1258.68元，其中人工成本占71.48%，化肥成本占17.10%，其他成本占6.84%，农药和种子分别占2.53%和2.25%。')
figure(doc,COST,'图4  青菜头种植成本结构（抽样研究口径）',15.2)
heading(doc,'3.3 企业研发投入与技术项目',2)
para(doc,'涪陵榨菜集团年度报告显示，2021—2025年研发投入分别为2504.85万元、1272.53万元、1105.76万元、1646.66万元和2614.44万元，研发人员由22人增至44人。2025年研发投入占营业收入的1.08%，年报同时披露研发投入资本化金额996.54万元，主要与盐水自动化智能化调度系统设计研发投入增加有关。')
figure(doc,RD,'图5  2021—2025年涪陵榨菜集团研发投入与研发人员',15.5)
para(doc,'企业年度报告披露的实体智能装备项目包括榨菜自动化剥筋设备研发、首台智能剥筋设备上线、盐水自动化智能化调度系统和榨菜原料智能化整理系统研发购置项目。2023年形成的第三代剥筋样机单台处理能力达到每分钟28颗以上；2024年上线设备学习超过500万颗青菜头菜型数据，可实现3秒处理1颗，效率为人工3倍以上，合格率不低于98%，损耗降低2个百分点。')

heading(doc,'4.0 代表性技术事件及社会影响',1)
figure(doc,TIMELINE,'图6  2023—2026年代表性技术事件',16.2)
heading(doc,'4.1 青菜头全程机械化种植技术应用',2)
para(doc,'2023年11月，央视网报道重庆青菜头全程机械化种植技术投入大规模生产，内容涉及耕整、播种、施肥和采收等环节。国家级媒体的报道使青菜头种植机械化进入更广泛的公共视野，也把传统种植环节与机械化作业之间的衔接过程呈现给农户、合作社、农机服务组织和农业管理部门。')
heading(doc,'4.2 首台榨菜智能剥筋设备上线',2)
para(doc,'2024年，涪陵榨菜集团首台智能剥筋设备正式上线。机器视觉对青菜头形态进行识别，机械执行机构完成剥筋动作，使传统依赖人工经验的工序进入可量化的智能加工场景。设备性能通过企业年度报告公开后，智能加工同时进入投资者、产业从业者和社会公众的观察范围。')
heading(doc,'4.3 新型青菜头直播农机集中示范',2)
para(doc,'2025年9月，重庆市榨菜机械化生产新技术试验示范活动在涪陵区江北街道大渡村举行，现场展示12台新型青菜头直播农机，涉及种床整备、精细播种和施肥。公开报道给出亩均播种成本降低70%、播种效率提升近30倍、出苗率达到98%以上等数据。集中示范使播种人工投入、坡耕地适配和机械化作业方式得到直观展示，也提升了地方榨菜机械化生产的社会可见度。')
heading(doc,'4.4 植保无人机精准施肥',2)
para(doc,'2025年，珍溪镇斑竹村青菜头种植基地使用3架植保无人机开展施肥，半小时完成百余亩菜地喷施，每架载重可达50公斤。无人机进入青菜头生产现场，使低空作业装备在特色农业中的使用方式被公众直接观察，相关报道将农忙季作业、农业科技展示和专业化飞防服务联系起来。')
heading(doc,'4.5 智能化原料车间与AGV协同',2)
para(doc,'2025年2月，中国榨菜城1号原料车间投产，数控中枢与AGV小车协同完成卸料、清洗、入池和腌制等流程。重庆日报报道，前端腌制加工环节由过去上百名工人调整为4—5名技术人员，关键工序数控化率超过60%，部分企业人力节省三分之二以上。该事件使社会关注从单台设备扩展到车间流程、自动转运和岗位组织变化。')
heading(doc,'4.6 盐水自动化智能化调度系统',2)
para(doc,'涪陵榨菜集团2025年年度报告披露，绿色智能化生产基地盐水自动化智能化调度系统完成1车间盐水管网安装和调试。年报预计，系统与相关生产系统协同运行后，全年可收集复用12万吨盐水，减少约1万吨氯化钠排放。该项目把智能制造的公开内容由加工效率延伸到盐水复用、跨车间输送和排放管理。')
heading(doc,'4.7 机器狗公益助收与田垄搬运',2)
para(doc,'2026年2月，新华社及农业农村相关媒体报道四足机器人参与涪陵青菜头采收搬运。机器狗进入坡地起伏、田埂狭窄湿滑且普通车辆难以进入的地块，承担采收点到集中堆放点的短距离运输。事件使丘陵农业中的肩挑背扛、田垄运输“最后一公里”和采收季劳动强度问题受到更多社会关注，也使具身智能由工业巡检等常见场景进入地方特色农业。')

heading(doc,'5.0 具身智能在一二三产业中的作用关系',1)
heading(doc,'5.1 第一产业：田间作业与原料供给',2)
para(doc,'直播农机、植保无人机和田间搬运设备直接作用于播种、施肥、植保和采收运输。直播农机示范数据反映了机械化在作业速度、播种成本和出苗整齐度方面的变化，无人机作业反映了低空装备在集中施肥中的覆盖能力，四足机器人则展示了复杂丘陵地块中的短距离搬运方式。这些环节与加工端的联系主要体现在原料数量、规格、质量和到厂时间。')
heading(doc,'5.2 第二产业：加工标准化与车间物流',2)
para(doc,'智能剥筋、自动化原料车间、AGV和盐水调度直接进入加工制造过程。机器视觉和机械执行使剥筋速度、合格率和损耗能够通过设备指标呈现；自动化车间和AGV使原料转运、生产节拍和人员配置发生变化；盐水调度则把生产介质复用和排放管理纳入车间控制。第二产业形成的质量、库存和生产数据可进一步连接仓储物流、订单履约和监管服务。')
heading(doc,'5.3 第三产业：物流、销售与产业服务',2)
para(doc,'第三产业包括仓储、物流、销售、品牌展示、质量检测、设备维修和人员培训等活动。具身智能在田间和车间的应用扩大了设备租赁、维修调试、操作培训和检测认证等生产性服务需求。产业大脑、产销分析和质量追溯等数字平台连接农户、加工企业和市场渠道，使生产信息能够进入订单管理、质量展示和市场沟通。')
heading(doc,'5.4 一二三产业之间的连续联系',2)
para(doc,'第一产业提供青菜头原料和田间作业数据，第二产业完成清洗、腌制、剥筋和包装并形成质量与库存信息，第三产业承担仓储、物流、销售和品牌服务。具身智能设备位于物理生产环节，数字平台位于信息连接环节，食品科技位于原料和工艺环节，科研、金融和监管位于产业支撑环节。不同技术通过原料流、产品流、信息流和服务流共同作用于榨菜产业链。')

heading(doc,'6.0 多主体视角下的影响分析',1)
heading(doc,'6.1 农户视角',2)
para(doc,'青菜头种植成本研究中人工成本占比为71.48%，劳动投入是种植端成本的重要组成部分。直播农机、植保无人机和机器狗分别作用于播种、施肥和田间搬运，在公开示范场景中表现为作业速度提高、人工环节减少和复杂地块运输方式变化。对农户而言，具身智能的直接影响集中在农忙季劳动力安排、体力劳动强度、作业及时性和种植环节标准化。机械化服务由合作社或专业组织统一提供时，农户与设备之间的关系也由个人购置转向按作业面积或作业次数使用服务。')
heading(doc,'6.2 合作社与农机服务组织视角',2)
para(doc,'合作社和农机服务组织连接分散农户与规模化设备。直播农机和无人机具有明显的季节性作业特征，集中调度能够在不同村组和地块之间安排设备使用。具身智能进入农业后，合作社的业务范围由组织种植和原料销售扩展到农机作业、设备租赁、操作培训、维修协调和作业记录，服务能力成为设备持续进入生产环节的重要条件。')
heading(doc,'6.3 加工企业视角',2)
para(doc,'加工企业关注生产节拍、质量稳定、原料损耗、用工配置和资源利用。智能剥筋设备公开的3秒/颗、人工3倍以上和合格率不低于98%等指标，使传统加工工序能够以设备性能进行记录；智能原料车间与AGV把单机自动化扩展到卸料、清洗、入池和腌制等连续流程；盐水调度将资源复用和排放管理纳入生产系统。具身智能在加工企业中的影响主要体现在工序标准化、生产连续性、质量控制和车间组织方式。')
heading(doc,'6.4 产业工人视角',2)
para(doc,'智能车间和自动化设备改变了部分岗位的工作内容。重点车间前端环节由上百名工人调整为4—5名技术人员的报道，反映了重复体力劳动与设备操作、维护、质检和生产管理岗位之间的结构变化。对产业工人而言，影响不仅表现为人数变化，也表现为工作环境、操作技能、质量责任和设备协作方式的变化。')
heading(doc,'6.5 消费者视角',2)
para(doc,'消费者接触到的不是田间设备或车间控制系统本身，而是产品品质、食品安全信息、供货稳定和品牌形象。智能剥筋和自动化加工能够通过合格率、计量精度和生产记录体现质量控制；质量追溯和产业数据平台则把生产过程转化为可展示的信息。具身智能对消费端的影响通过口感稳定、包装质量、生产透明度和市场履约等可感知结果体现。')
heading(doc,'6.6 投资者与金融机构视角',2)
para(doc,'上市公司年度报告使研发投入、研发人员、智能设备项目和绿色制造项目进入投资者的信息体系。2025年研发投入增至2614.44万元，盐水自动化调度和原料智能化整理等项目体现了企业在生产装备和流程控制方面的投入方向。投资者和金融机构主要从项目建设进度、产能利用、成本变化、质量稳定、资源节约和现金流等方面观察技术投入；贴息贷款、技改融资和设备租赁融资则把产业技术项目与金融服务连接起来。')
heading(doc,'6.7 设备企业与技术服务商视角',2)
para(doc,'涪陵榨菜产业同时包含丘陵田间、高湿高盐车间和食品安全环境，对设备的地形适应、材料耐受、清洁维护和售后服务提出具体要求。智能农机、无人机、四足机器人、机器视觉、AGV和流程控制系统的进入，为设备供应、软件调试、零部件保障、维修保养和人员培训形成了实际服务场景。')
heading(doc,'6.8 政府与监管部门视角',2)
para(doc,'政府部门在产业中的作用涉及统计监测、机械化示范、项目补贴、食品安全、环境治理和公共服务。直播农机集中示范、智能生产基地建设和产业大脑等项目，使农业生产、工业技改和数字治理在同一特色产业中发生联系。监管部门可通过生产记录、质量追溯、环保监测和项目验收等资料观察智能化项目的运行情况。')
heading(doc,'6.9 高校与科研机构视角',2)
para(doc,'高校和科研机构围绕种质育种、绿色栽培、加工装备、低盐发酵和风味调控开展研究。公开资料提到3套专用加工设备、智能热泵风脱水和相关工艺成果。具身智能装备需要与青菜头形态、加工工艺、食品卫生和企业生产条件相适配，高校的中试、专利、人才培养和企业合作构成技术从实验研究进入产业现场的连接环节。')

heading(doc,'7.0 社会经济影响的资料分析',1)
heading(doc,'7.1 劳动投入与生产组织',2)
para(doc,'种植端人工成本占比较高，机械化播种、无人机施肥和机器狗搬运均指向劳动密集环节；加工端的智能剥筋、自动化车间和AGV则指向重复工序和车间物流。公开案例显示，具身智能对劳动的影响同时包含体力劳动减少、操作岗位变化和专业服务岗位增加。')
heading(doc,'7.2 质量、标准化与供应衔接',2)
para(doc,'直播农机示范中的出苗率、智能剥筋设备的合格率和损耗指标、智能车间的数控化率，均以量化方式记录生产过程。田间原料规格、到厂时间和加工排产之间的衔接，以及加工质量、库存和订单之间的衔接，是具身智能由单个设备应用延伸到产业链运行的重要表现。')
heading(doc,'7.3 绿色生产与资源利用',2)
para(doc,'盐水自动化智能化调度系统将盐水收集、复用、排污和跨车间输送纳入统一控制，企业年报预计全年可复用12万吨盐水并减少约1万吨氯化钠排放。该项目使资源利用、生产控制和环境管理在同一流程中形成数据联系。')
heading(doc,'7.4 科技传播与区域产业形象',2)
para(doc,'全程机械化种植、无人机施肥和机器狗助收通过央视、新华社、农业农村部门和地方媒体传播，使涪陵榨菜由传统食品和地方特产的形象延伸到山地农业机械化和智能制造场景。技术事件的传播提高了公众对丘陵农业生产条件、采收劳动强度和现代榨菜加工方式的认识。')

heading(doc,'8.0 参考文献',1)
refs=['[1] 重庆市涪陵区统计局. 重庆市涪陵区2022年国民经济和社会发展统计公报[R]. 2023.','[2] 重庆市涪陵区统计局. 重庆市涪陵区2023年国民经济和社会发展统计公报[R]. 2024.','[3] 重庆市涪陵区统计局. 重庆市涪陵区2024年国民经济和社会发展统计公报[R]. 2025.','[4] 重庆市涪陵区统计局. 重庆市涪陵区2025年国民经济和社会发展统计公报[R]. 2026.','[5] 重庆市涪陵榨菜集团股份有限公司. 2021年年度报告[R]. 2022.','[6] 重庆市涪陵榨菜集团股份有限公司. 2022年年度报告[R]. 2023.','[7] 重庆市涪陵榨菜集团股份有限公司. 2023年年度报告[R]. 2024.','[8] 重庆市涪陵榨菜集团股份有限公司. 2024年年度报告[R]. 2025.','[9] 重庆市涪陵榨菜集团股份有限公司. 2025年年度报告[R]. 2026.','[10] 央视网. 重庆青菜头全程机械化种植技术投入大规模生产[EB/OL]. 2023-11-06.','[11] 中国农业机械化信息网. 亩均成本降70% 效率提30倍“钢铁农友”助涪陵榨菜产业机械化再提速[EB/OL]. 2025-09-25.','[12] 涪陵区融媒体中心. 涪陵千亩青菜头吃上“空中营养餐”植保无人机精准施肥[EB/OL]. 2025-12-28.','[13] 重庆日报. “再造一个涪陵工业”一碟“国民下饭菜”加速新旧动能转化[EB/OL]. 2025-04-20.','[14] 新华网. 打通田垄运输最后一公里 云深处机器狗公益助收涪陵榨菜[EB/OL]. 2026-02-10.','[15] 重庆市发展改革委, 重庆市涪陵区发展改革委. 涪陵榨菜产业成本效益与全产业链发展研究[R].','[16] 罗小梅. 产业融合视域下涪陵区榨菜产业高质量发展研究[D]. 重庆师范大学.','[17] 谭明交. 农村一二三产业融合发展：理论与实证研究[D]. 华中农业大学, 2016.']
for x in refs:
    p=doc.add_paragraph(); p.paragraph_format.left_indent=Pt(18); p.paragraph_format.first_line_indent=Pt(-18); p.paragraph_format.line_spacing=1.3; p.paragraph_format.space_after=Pt(3); font(p.add_run(x),'宋体',10)

doc.save(OUT)
print(OUT)
