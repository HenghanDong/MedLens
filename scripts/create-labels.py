"""Project-authored fictional label fixtures, not clinical imagery."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageFilter
out=Path('datasets/synthetic/images');out.mkdir(exist_ok=True)
font_path='/System/Library/Fonts/Helvetica.ttc'
try: font=ImageFont.truetype(font_path,44);small=ImageFont.truetype(font_path,30)
except OSError: font=ImageFont.load_default(size=44);small=ImageFont.load_default(size=30)
im=Image.new('RGB',(1200,720),'white');d=ImageDraw.Draw(im)
d.rectangle((30,30,1170,690),outline='#194B43',width=5)
for y,text in [(65,'SYNTHETIC LABEL - NOT FOR MEDICATION USE'),(160,'Metformin'),(240,'500 mg tablet'),(320,'Route: oral'),(400,'Once daily'),(540,'Fictional test evidence. No patient information.')]:
 d.text((70,y),text,fill='#173b35',font=small if y in [65,540] else font)
im.save(out/'clear-label.png')
im.filter(ImageFilter.GaussianBlur(35)).save(out/'blurred-label.png')
im.resize((180,108)).save(out/'low-resolution-label.png')
print('Created 3 fictional quality-gate fixtures')
