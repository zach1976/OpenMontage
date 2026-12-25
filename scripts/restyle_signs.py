"""泰国路牌标志（SVG 重画，泰国样式：警示牌为黄色菱形黑边）。make(name, 底图PIL, 输出jpg)"""
import io
import cairosvg
from PIL import ImageDraw, ImageFont, Image, ImageEnhance, ImageFilter
FONT = str(__import__('pathlib').Path(__file__).resolve().parent.parent / 'remotion-composer/public/zen/fonts/Sarabun-Bold.ttf')
RED, BLUE, YEL, K = '#D8222A', '#1557B0', '#FFC91F', '#15181B'
walker = lambda x, y, s, c=K: f'<g transform="translate({x} {y}) scale({s})" stroke="{c}" stroke-width="22" stroke-linecap="round" stroke-linejoin="round" fill="none"><circle cx="0" cy="-118" r="22" fill="{c}" stroke="none"/><path d="M0 -82 L-6 0 M-6 0 L34 48 L44 104 M-6 0 L-26 52 L-62 100 M0 -74 L44 -36 L66 -4 M0 -74 L-38 -40 L-50 4"/></g>'
ring = lambda inner, fill='#fff', slash=1: f'<circle r="300" fill="#fff"/><circle r="292" fill="{RED}"/><circle r="232" fill="{fill}"/>{inner}' + ('<path d="M-172 -172 L172 172" stroke="%s" stroke-width="56"/>' % RED if slash else '')
diam = lambda inner: f'<rect x="-226" y="-226" width="452" height="452" rx="34" transform="rotate(45)" fill="{YEL}"/><rect x="-206" y="-206" width="412" height="412" rx="24" transform="rotate(45)" fill="none" stroke="{K}" stroke-width="16"/>{inner}'
sq = lambda inner: f'<rect x="-270" y="-270" width="540" height="540" rx="40" fill="{BLUE}"/><rect x="-250" y="-250" width="500" height="500" rx="28" fill="none" stroke="#fff" stroke-width="10"/>{inner}'
turn = lambda c, m=1: f'<g transform="scale({m} 1)"><path d="M-50 160 V10 Q-50 -40 0 -40 H70" stroke="{c}" stroke-width="52" fill="none"/><path d="M60 -120 L165 -40 L60 40 Z" fill="{c}"/></g>'
uturn = lambda c: f'<path d="M-85 170 V-50 Q-85 -135 0 -135 Q85 -135 85 -50 V50" stroke="{c}" stroke-width="50" fill="none"/><path d="M5 40 L165 40 L85 145 Z" fill="{c}"/>'
S = {
'no_park': ring('', BLUE), 'no_stop': ring(f'<path d="M172 -172 L-172 172" stroke="{RED}" stroke-width="56"/>', BLUE),
'park': sq('<path d="M-80 180 V-170 H30 A105 105 0 0 1 30 40 H-80" stroke="#fff" stroke-width="66" fill="none"/>'),
'park_disabled': sq('<g stroke="#fff" stroke-width="34" fill="none" stroke-linecap="round" stroke-linejoin="round"><circle cx="-20" cy="-178" r="30" fill="#fff" stroke="none"/><path d="M-20 -120 V20 H90 L135 150 L175 138 M-20 -55 H75"/><path d="M-72 -22 A112 112 0 1 0 82 118"/></g>'),
'crosswalk': sq('<path d="M0 -215 L225 190 H-225 Z" fill="#fff"/>' + walker(0, 40, .92) + ''.join(f'<rect x="{x}" y="150" width="34" height="26" fill="{K}"/>' for x in (-150, -92, 58, 116))),
'school': diam(walker(-62, 34, 1.15) + walker(92, 62, .85)), 'slow': diam(f'<path d="M-34 -170 H34 L20 50 H-20 Z" fill="{K}"/><circle cy="118" r="36" fill="{K}"/>'),
'pedestrian': diam(walker(0, 26, 1.4)),
'stop': f'<path d="M-121 -292 H121 L292 -121 V121 L121 292 H-121 L-292 121 V-121 Z" fill="#fff"/><path d="M-114 -275 H114 L275 -114 V114 L114 275 H-114 L-275 114 V-114 Z" fill="{RED}"/>',
'no_uturn': ring(uturn(K)), 'uturn': sq(uturn('#fff')), 'no_right': ring(turn(K)), 'no_left': ring(turn(K, -1)),
'oneway': f'<rect x="-330" y="-120" width="660" height="240" rx="26" fill="{BLUE}"/><rect x="-314" y="-104" width="628" height="208" rx="18" fill="none" stroke="#fff" stroke-width="8"/><path d="M-250 0 H150" stroke="#fff" stroke-width="58"/><path d="M130 -85 L262 0 L130 85 Z" fill="#fff"/>'}
def make(name, back, dst):
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="1024" height="1024" viewBox="-400 -400 800 800"><defs><linearGradient id="m"><stop offset="0" stop-color="#8D949B"/><stop offset=".45" stop-color="#F3F5F7"/><stop offset="1" stop-color="#8D949B"/></linearGradient></defs><rect x="-20" y="0" width="40" height="420" fill="url(#m)"/><g transform="translate(0 -30)">{S[name]}</g></svg>'
    fg = Image.open(io.BytesIO(cairosvg.svg2png(bytestring=svg.encode(), output_width=1024))).convert('RGBA')
    if name == 'stop': ImageDraw.Draw(fg).text((512, 474), 'หยุด', font=ImageFont.truetype(FONT, 250), fill='#fff', anchor='mm', stroke_width=5, stroke_fill='#fff')
    q = min(back.size); b = ImageEnhance.Brightness(back.convert('RGB').crop((0, 0, q, q)).resize((1024, 1024)).filter(ImageFilter.GaussianBlur(14))).enhance(1.12).convert('RGBA')
    sh = Image.new('RGBA', b.size, (0, 0, 0, 0)); sh.paste((10, 20, 30, 120), (10, 16), fg.getchannel('A')); b.alpha_composite(sh.filter(ImageFilter.GaussianBlur(12))); b.alpha_composite(fg); b.convert('RGB').save(dst, quality=93)
