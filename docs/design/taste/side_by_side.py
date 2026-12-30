# The approved picture beside the built screen, for Alan to compare. Run with python3 -I.
import sys
from PIL import Image, ImageDraw, ImageFont
B = '/tmp/claude-0/s/570414184480/scratchpad/built/'
D = '/home/user/SmartDesign-erp/docs/design/field/'
def font(n, bold=False):
    for f in (['/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'] if bold else []) + ['/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf']:
        try: return ImageFont.truetype(f, n)
        except Exception: pass
    return ImageFont.load_default()
def sheet(approved, box, built, title, out):
    a = Image.open(approved).convert('RGB').crop(box)
    b = Image.open(built).convert('RGB')
    h = 1400
    a = a.resize((round(a.width * h / a.height), h), Image.LANCZOS)
    b = b.resize((round(b.width * h / b.height), h), Image.LANCZOS)
    pad, top = 60, 150
    W = pad * 3 + a.width + b.width
    im = Image.new('RGB', (W, top + h + pad), (221, 221, 216))
    d = ImageDraw.Draw(im)
    d.text((pad, 36), title, fill=(17, 17, 17), font=font(40, True))
    d.text((pad, 100), 'The picture', fill=(60, 60, 60), font=font(26))
    d.text((pad * 2 + a.width, 100), 'The screen as built (the app itself)', fill=(60, 60, 60), font=font(26))
    im.paste(a, (pad, top)); im.paste(b, (pad * 2 + a.width, top))
    im.save(out); print(out, im.size)
# column A of each approved sheet (pixels of the 2580-wide picture)
sheet(D + 'bar_proposed_clock.png', (900, 312, 1686, 2008), B + 'clock_on.png', 'Clock page and bottom menu: approved and built', D + 'clock_built_beside.png')
sheet(D + 'bar_proposed_chats.png', (900, 358, 1686, 2054), B + 'chats.png', 'Bottom menu on Chats: approved and built', D + 'bar_built_beside.png')
