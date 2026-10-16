"""A readable code appendix from explicitly allowed source directories, never .env."""
from pathlib import Path
import hashlib,textwrap
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4,landscape
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'submission/MedLens-Code-Appendix.pdf'
FONT='/System/Library/Fonts/Menlo.ttc'
try:pdfmetrics.registerFont(TTFont('CodeMono',FONT,subfontIndex=0));CODE='CodeMono'
except Exception:CODE='Courier'
allowed=['backend','frontend','scripts','tests','evaluation','sites/medlens/worker','sites/medlens/scripts']
exclude={'assets.mjs','bundle.js','fixtures.mjs'}
paths=set()
for directory in allowed:
 for p in (ROOT/directory).rglob('*'):
  if p.is_file() and p.suffix in {'.py','.js','.mjs','.cjs','.html','.css','.sh'} and not any(part in {'.git','__pycache__','node_modules','dist'} for part in p.relative_to(ROOT).parts) and p.name not in exclude:paths.add(p)
paths=sorted(paths)
W,H=landscape(A4);c=canvas.Canvas(str(OUT),pagesize=(W,H));c.setTitle('MedLens authored source code appendix');c.setAuthor('MedLens project')
page=0;y=0

def start(title):
 global page,y
 if page:c.showPage()
 page+=1;y=H-55
 c.setFillColorRGB(.08,.23,.20);c.setFont('Helvetica-Bold',13);c.drawString(36,H-28,'MedLens / authored source appendix')
 c.setFont('Helvetica',8);c.drawRightString(W-36,H-28,f'Page {page}')
 c.setFont('Helvetica',9);c.drawString(36,y,title);y-=21
 c.setFillColorRGB(.08,.11,.10)

def para(text,font='Helvetica',size=11,lineh=16):
 global y
 c.setFont(font,size)
 for line in textwrap.wrap(text,110):
  if y<40:start('Source appendix / continued');c.setFont(font,size)
  c.drawString(40,y,line);y-=lineh
 y-=8
start('Scope, privacy and reproduction')
para('This appendix prints the authored application, tests, evaluation and build scripts. The complete project ZIP contains the exact source tree plus synthetic data, screenshots and submission assets. No real patient information or credentials are included.')
para('Offline extraction uses explicit fixture annotations. It is not OCR or live model inference. The provider interface separates perception from deterministic normalization, reconciliation and verification.')
para('Generated deployment payload files assets.mjs, fixtures.mjs and bundle.js duplicate the source and embedded image/data bytes; they are not printed here. Their complete contents are included in the ZIP. Dependency internals, .env, environment directories, Git metadata and binary assets are excluded. No project redistribution license has been selected.')
para(f'{len(paths)} authored source files follow. Source hashes permit comparison with the project archive. Long lines wrap without omitting content. Numbered prefixes are display aids, not part of the source.')
para('Online demonstration: https://medlens-evidence-reconciliation.satiny-sole-7547.chatgpt.site')
para('No competition submission, clinical validation or paid model evaluation is implied by this appendix.')
for p in paths:
 data=p.read_bytes();text=data.decode('utf-8');relative=p.relative_to(ROOT).as_posix()
 start(relative)
 c.setFont('Helvetica',7.5);c.drawString(40,y,'SHA256 '+hashlib.sha256(data).hexdigest());y-=17
 c.setFont(CODE,7.4)
 for number,line in enumerate(text.splitlines(),1):
  expanded=line.expandtabs(4)
  chunks=textwrap.wrap(expanded,width=155,replace_whitespace=False,drop_whitespace=False,break_long_words=True,break_on_hyphens=False) or ['']
  for j,part in enumerate(chunks):
   if y<37:start(relative+' / continued');c.setFont(CODE,7.4)
   prefix=f'{number:5d}  ' if j==0 else '       '
   c.drawString(36,y,prefix+part);y-=10
c.save();print(f'{OUT}: {page} pages, {len(paths)} authored files')
