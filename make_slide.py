"""Usage: python3 make_slide.py https://your-app.onrender.com   (builds Arrival_game_slide.pptx)"""
import sys, os, io, json, math, random
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from reportlab.graphics.barcode.qrencoder import QRCode, QRErrorCorrectLevel
from PIL import Image, ImageDraw, ImageFilter

url = sys.argv[1] if len(sys.argv) > 1 else "https://YOUR-APP.onrender.com"
here = os.path.dirname(os.path.abspath(__file__))
order = json.load(open(os.path.join(here, "shoes", "order.json")))
shoes = [os.path.join(here, "shoes", f) for f in order]
random.seed(7)

GOLD, RED, GREEN, CREAM = RGBColor(0xF5,0xC8,0x42), RGBColor(0xC8,0x1E,0x2E), RGBColor(0x0E,0x4D,0x2F), RGBColor(0xFF,0xF8,0xE7)

def qr_png(data, scale=20, border=3):
    q = QRCode(None, QRErrorCorrectLevel.M); q.addData(data); q.make()
    n = q.getModuleCount(); size = (n + 2 * border) * scale
    im = Image.new("RGB", (size, size), "white"); d = ImageDraw.Draw(im)
    for r in range(n):
        for c in range(n):
            if q.isDark(r, c):
                x, y = (c + border) * scale, (r + border) * scale
                d.rectangle([x, y, x + scale - 1, y + scale - 1], fill=(14,77,47))
    b = io.BytesIO(); im.save(b, "PNG"); b.seek(0); return b

def background(W=2667, H=1500):
    im = Image.new("RGB", (W, H)); px = im.load()
    for y in range(H):                      # deep green vertical gradient
        t = y / H; c = (int(8 + 10*t), int(60 - 20*t), int(36 - 8*t))
        for x in range(W): px[x, y] = c
    glow = Image.new("RGBA", (W, H), (0,0,0,0)); gd = ImageDraw.Draw(glow)
    gd.ellipse([W*0.55, -H*0.2, W*1.2, H*0.7], fill=(200,30,46,70))      # red glow
    glow = glow.filter(ImageFilter.GaussianBlur(160)); im.paste(glow, (0,0), glow)
    d = ImageDraw.Draw(im, "RGBA")
    for _ in range(170):                    # snow
        x, y, r = random.randint(0,W), random.randint(0,H), random.choice([3,4,5,7,10])
        d.ellipse([x-r, y-r, x+r, y+r], fill=(255,255,255,random.randint(90,220)))
    for _ in range(14):                     # snowflakes
        x, y, L = random.randint(0,W), random.randint(150,H), random.randint(18,40)
        for k in range(6):
            a = k * math.pi / 3
            d.line([x, y, x + L*math.cos(a), y + L*math.sin(a)], fill=(255,255,255,170), width=4)
    # garland swag + lights across the top
    pts = [(x, 40 + 70*math.sin(x / W * math.pi * 6) * 0.5 + 40*math.sin(x / W * math.pi)) for x in range(-20, W+20, 6)]
    d.line(pts, fill=(20,110,60,255), width=26)
    for i in range(0, len(pts), 3):         # needles
        x, y = pts[i]; d.line([x, y-6, x+random.randint(-14,14), y+random.randint(14,28)], fill=(30,140,75,255), width=5)
    cols = [(255,70,70),(255,215,70),(90,200,255),(255,255,255),(120,230,120)]
    for i, k in enumerate(range(40, len(pts)-20, 28)):
        x, y = pts[k]; c = cols[i % len(cols)]
        for rad, a in [(34,40),(24,80)]: d.ellipse([x-rad, y+30-rad, x+rad, y+30+rad], fill=c+(a,))
        d.ellipse([x-12, y+16, x+12, y+50], fill=c+(255,))
    # corner baubles bottom
    for x, y, r, c in [(60,1400,55,(200,30,46)),(150,1440,38,(245,200,66)),(2600,1420,50,(245,200,66)),(2520,1450,36,(200,30,46))]:
        d.ellipse([x-r, y-r, x+r, y+r], fill=c+(255,)); d.ellipse([x-r*.5, y-r*.6, x-r*.1, y-r*.2], fill=(255,255,255,140))
    b = io.BytesIO(); im.save(b, "JPEG", quality=90); b.seek(0); return b

prs = Presentation(); prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
s = prs.slides.add_slide(prs.slide_layouts[6])
s.shapes.add_picture(background(), 0, 0, prs.slide_width, prs.slide_height)

def text(x, y, w, h, t, size, color=CREAM, bold=True, font="Georgia", align=PP_ALIGN.LEFT, rot=0):
    tb = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h)); tb.rotation = rot
    tf = tb.text_frame; tf.word_wrap = True; p = tf.paragraphs[0]; p.alignment = align
    r = p.add_run(); r.text = t; r.font.size = Pt(size); r.font.bold = bold; r.font.name = font; r.font.color.rgb = color
    return tb

text(0.5, 0.85, 8.9, 1.0, "🎄 Arrival game 🎁".replace("🎄 ","").replace(" 🎁",""), 48, GOLD, align=PP_ALIGN.CENTER)
text(0.5, 1.8, 8.9, 0.5, "Whose shoes are these?  Spot your colleague!", 18, CREAM, False, "Georgia", PP_ALIGN.CENTER)

cols, rows = 3, 3
gx, gy, gw, gh, gap = 0.55, 2.35, 8.7, 4.95, 0.2
cw, ch = (gw - gap*(cols-1)) / cols, (gh - gap*(rows-1)) / rows
tilts = [-2.5, 1.5, -1, 2, -1.5, 2.5, 1, -2, 1.5]
for i, f in enumerate(shoes):
    x, y = gx + (i % cols)*(cw+gap), gy + (i // cols)*(ch+gap)
    tilt = tilts[i % len(tilts)]
    card = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(cw), Inches(ch))
    card.rotation = tilt; card.adjustments[0] = 0.06
    card.fill.solid(); card.fill.fore_color.rgb = CREAM
    card.line.color.rgb = GOLD if i % 2 == 0 else RGBColor(0xE0,0x4B,0x55); card.line.width = Pt(4)
    w, h = Image.open(f).size; pad = 0.1
    sc = min((cw-2*pad)/w, (ch-2*pad)/h); pw, ph = w*sc, h*sc
    pic = s.shapes.add_picture(f, Inches(x+(cw-pw)/2), Inches(y+(ch-ph)/2), Inches(pw), Inches(ph)); pic.rotation = tilt
    b = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x-0.12), Inches(y-0.12), Inches(0.62), Inches(0.62))
    b.fill.solid(); b.fill.fore_color.rgb = RED; b.line.color.rgb = GOLD; b.line.width = Pt(3)
    tf = b.text_frame; tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
    r = p.add_run(); r.text = str(i+1); r.font.size = Pt(24); r.font.bold = True; r.font.color.rgb = RGBColor(255,255,255)

# QR "gift tag" panel
qx, qs = 9.85, 2.95
panel = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(qx-0.3), Inches(2.0), Inches(qs+0.6), Inches(4.9))
panel.adjustments[0] = 0.08; panel.fill.solid(); panel.fill.fore_color.rgb = CREAM
panel.line.color.rgb = GOLD; panel.line.width = Pt(5)
rib = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(qx-0.3), Inches(2.0+0.2), Inches(qs+0.6), Inches(0.35))
rib.fill.solid(); rib.fill.fore_color.rgb = RED; rib.line.fill.background()
bow = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(qx+qs/2-0.35), Inches(1.7), Inches(0.7), Inches(0.7))
bow.fill.solid(); bow.fill.fore_color.rgb = RED; bow.line.color.rgb = GOLD; bow.line.width = Pt(3)
s.shapes.add_picture(qr_png(url), Inches(qx), Inches(2.75), Inches(qs), Inches(qs))
text(qx-0.3, 5.85, qs+0.6, 0.6, "Scan to play", 30, GREEN, align=PP_ALIGN.CENTER)
text(qx-0.3, 6.4, qs+0.6, 0.4, "Match the shoes to your colleague", 13, RED, False, align=PP_ALIGN.CENTER)

out = os.path.join(here, "Arrival_game_slide.pptx"); prs.save(out); print("saved", out, "->", url)
