"""Render the checked-in Chinese report. Optional authoring dependency: reportlab."""
from pathlib import Path
from xml.sax.saxutils import escape
from reportlab.pdfgen import canvas
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib import colors
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.enums import TA_LEFT
import argparse

ROOT=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser()
parser.add_argument('--font',default='/System/Library/Fonts/Supplemental/Arial Unicode.ttf',help='TrueType font covering simplified Chinese; for example a locally installed Noto Sans SC face')
args=parser.parse_args()
pdfmetrics.registerFont(TTFont('ReportCJK',args.font))
ink=colors.HexColor('#1e343b');teal=colors.HexColor('#14665d')
body=ParagraphStyle('Body',fontName='ReportCJK',fontSize=10,leading=17,textColor=ink,wordWrap='CJK',spaceAfter=8)
heading=ParagraphStyle('Heading',parent=body,fontSize=14,leading=21,textColor=teal,spaceBefore=14,spaceAfter=10,keepWithNext=True)
subheading=ParagraphStyle('Subheading',parent=heading,fontSize=11.5,leading=18)
title=ParagraphStyle('Title',parent=heading,fontSize=24,leading=34,spaceAfter=16)
cell=ParagraphStyle('Cell',parent=body,fontSize=8.8,leading=14,spaceAfter=0)
flow=[]
lines=(ROOT/'docs/LONGTERM_REPORT.zh-CN.md').read_text().splitlines()
i=0
while i<len(lines):
    line=lines[i].strip()
    if not line:
        i+=1;continue
    if line.startswith('|'):
        rows=[]
        while i<len(lines) and lines[i].strip().startswith('|'):
            parts=[x.strip() for x in lines[i].strip().strip('|').split('|')]
            if not all(set(x)<=set('-: ') for x in parts):
                rows.append([Paragraph(escape(x),cell) for x in parts])
            i+=1
        widths=[103,180,216] if len(rows[0])==3 else None
        table=Table(rows,colWidths=widths,repeatRows=1,hAlign='LEFT')
        table.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#e4f0ec')),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor('#f7faf9')]),('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(0,0),(-1,-1),7),('RIGHTPADDING',(0,0),(-1,-1),7),('TOPPADDING',(0,0),(-1,-1),7),('BOTTOMPADDING',(0,0),(-1,-1),7),('LINEBELOW',(0,0),(-1,0),.7,teal)]))
        flow+=[table,Spacer(1,10)];continue
    style=title if line.startswith('# ') else subheading if line.startswith('### ') else heading if line.startswith('## ') else body
    text=line.lstrip('# ').strip() if line.startswith('#') else line
    flow.append(Paragraph(escape(text),style));i+=1

out=ROOT/'output/pdf/MedLens-Long-Term-Report-zh-CN.pdf'
out.parent.mkdir(parents=True,exist_ok=True)
def furniture(c,doc):
    w,h=doc.pagesize
    c.setStrokeColor(teal);c.setLineWidth(.6);c.line(48,h-34,w-48,h-34)
    c.setFont('ReportCJK',8);c.setFillColor(teal);c.drawString(48,h-25,'MEDLENS / 功能与验证报告')
    c.setFillColor(ink);c.drawString(48,28,'2026-12-01 · 本地研究原型 · 未经临床验证');c.drawRightString(w-48,28,str(doc.page))
doc=SimpleDocTemplate(str(out),pagesize=(595.28,841.89),rightMargin=48,leftMargin=48,topMargin=52,bottomMargin=48,title='MedLens 长期项目升级报告',author='MedLens project')
doc.build(flow,onFirstPage=furniture,onLaterPages=furniture)
print(out)
