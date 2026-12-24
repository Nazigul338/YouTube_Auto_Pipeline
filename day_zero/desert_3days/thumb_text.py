from PIL import Image, ImageDraw, ImageFont, ImageEnhance
import sys
im = Image.open(sys.argv[1]).convert('RGB').resize((1280, 720), Image.LANCZOS)
im = ImageEnhance.Color(im).enhance(1.12)
d = ImageDraw.Draw(im)
F = '/usr/share/fonts/opentype/inter/InterDisplay-Black.otf'
def text(x, y, s, size, fill):
    d.text((x, y), s, font=ImageFont.truetype(F, size), fill=fill, stroke_width=size // 11, stroke_fill='#141018')
text(50, 60, '2 BOTTLES', 112, '#ffffff')
text(50, 190, '3 DAYS', 150, '#ffd21f')
f = ImageFont.truetype(F, 58); w = d.textlength('STAY OR WALK?', font=f)
d.rounded_rectangle((50, 385, 50 + w + 48, 475), 18, fill='#d7261e', outline='#141018', width=6)
d.text((74, 394), 'STAY OR WALK?', font=f, fill='#ffffff')
im.save(sys.argv[2], quality=93)
