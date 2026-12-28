#!/usr/bin/env python3
"""Builds src/ui/fonts.css (base64 WOFF) and src/ui/wordmark.js.
 * "Oder Yonma" - our own capitals, drawn here: solid stone slabs opened only by pointed chisel cuts.
 * Fira Sans (SIL OFL 1.1), subset to Azerbaijani Latin.
Run: python3 tools/ui/make_fonts.py   (needs fonttools, shapely)"""
import base64, io, os, sys
from shapely.geometry import Polygon
from shapely.ops import unary_union
from shapely.geometry.polygon import orient
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools import subset
from fontTools.ttLib import TTFont

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
OUT = os.path.join(ROOT, 'src', 'ui')
H = 700
P = Polygon

def slab(w, tl=0, tr=0, br=0, bl=0):
    """Block w wide; each corner value is the width of a steep dressing cut (2.1 times as tall)."""
    k=2.1
    pts=[(bl,0),(w-br,0),(w,br*k),(w,H-tr*k),(w-tr,H),(tl,H),(0,H-tl*k),(0,bl*k)]
    out=[]
    for p in pts:
        if not out or out[-1]!=p: out.append(p)
    return P(out)
CW=62                                 # mouth of a chisel cut
def sv(x,y0,y1,w=CW):                # closed upright cut: widest in the middle, pointed at both ends
    m=(y0+y1)/2; q=(y1-y0)*.05
    return P([(x,y0),(x+w/2,m-q),(x+w/2,m+q),(x,y1),(x-w/2,m+q),(x-w/2,m-q)])
def sh(y,x0,x1,h=CW):
    m=(x0+x1)/2; q=(x1-x0)*.04
    return P([(x0,y),(m-q,y+h/2),(m+q,y+h/2),(x1,y),(m+q,y-h/2),(m-q,y-h/2)])
def fr(w,y,x,h=CW,d=0): return P([(w+9,y+h/2+d),(x,y),(w+9,y-h/2+d)])
def fl(y,x,h=CW,d=0): return P([(-9,y+h/2+d),(x,y),(-9,y-h/2+d)])
def ft(x,y,w=CW): return P([(x-w/2,H+9),(x,y),(x+w/2,H+9)])
def fb(x,y,w=CW): return P([(x-w/2,-9),(x,y),(x+w/2,-9)])
def cut(a,*bs):
    for b in bs: a=a.difference(b)
    return a
def add(*a): return unary_union(a)
def dia(x,y=806,r=50): return P([(x,y-r*1.25),(x+r*.8,y),(x,y+r*1.25),(x-r*.8,y)])
def cedil(x): return P([(x-34,-34),(x+44,-34),(x-20,-190)])
def breve(x): return P([(x-105,866),(x,742),(x+105,866),(x+50,866),(x,806),(x-50,866)])

G={}
C=62                                  # corner dressing
G['O']=(400,cut(slab(400,C,C,C,C),sv(200,96,604)))
G['D']=(390,cut(slab(390,0,C+16,C+16,0),sv(190,96,604)))
G['Ə']=(390,cut(slab(390,C,C,C,C),sh(214,92,298),fl(428,300,66)))
G['R']=(390,cut(slab(390,0,C,0,0),sh(500,112,290),fb(204,286,72),fr(390,330,286,86)))
G['A']=(420,cut(P([(0,0),(112,H),(308,H),(420,0)]),fb(210,208,84),sv(210,286,612,46)))
G['B']=(380,cut(slab(380,0,C,C,0),sh(518,110,276),sh(200,110,280),fr(380,362,296,80)))
G['C']=(370,cut(slab(370,C,C,C,C),fr(370,350,130,120)))
G['E']=(330,cut(slab(330),fr(330,476,130,66),fr(330,224,130,66)))
G['F']=(320,cut(slab(320),fr(320,476,130,66),P([(166,268),(329,300),(329,-9),(166,-9)])))
G['G']=(390,cut(slab(390,C,C,0,C),fr(390,462,146,72),P([(200,372),(224,250),(200,110),(176,250)])))
G['H']=(420,cut(slab(420),P([(140,709),(182,424),(238,424),(280,709)]),P([(140,-9),(182,282),(238,282),(280,-9)])))
G['X']=(420,cut(slab(420),ft(210,430,170),fb(210,270,170),fl(350,132,330),fr(420,350,288,330)))
G['I']=(170,slab(170))
G['J']=(300,cut(slab(300,0,0,C,C),P([(-9,709),(-9,214),(112,250),(130,230),(130,709)])))
G['K']=(410,cut(slab(410),ft(214,388,96),fb(214,312,96),fr(410,350,282,320)))
G['Q']=(400,add(G['O'][1],P([(236,70),(330,70),(420,-120),(326,-120)])))
G['L']=(320,cut(slab(320),P([(168,709),(168,168),(329,196),(329,709)])))
G['M']=(520,cut(slab(520),ft(260,360,190),fb(168,480,44),fb(352,480,44)))
G['N']=(420,cut(slab(420),ft(262,300,76),fb(158,400,76)))
G['P']=(380,cut(slab(380,0,C,0,0),sh(478,112,282),P([(168,206),(320,232),(389,330),(389,-9),(168,-9)])))
G['S']=(370,cut(slab(370,C,0,C,0),fr(370,478,112,66),fl(226,258,66)))
G['T']=(380,cut(slab(380),P([(-9,520),(105,548),(105,-9),(-9,-9)]),P([(389,520),(275,548),(275,-9),(389,-9)])))
G['U']=(400,cut(slab(400,0,0,C,C),ft(200,120,66)))
G['V']=(420,cut(P([(0,H),(420,H),(300,0),(120,0)]),ft(210,190,84)))
G['W']=(600,cut(P([(0,H),(600,H),(500,0),(100,0)]),ft(204,190,66),ft(396,190,66),fb(300,440,50)))
G['Y']=(410,cut(slab(410),ft(205,410,96),P([(-9,470),(120,250),(120,-9),(-9,-9)]),P([(419,470),(290,250),(290,-9),(419,-9)])))
G['Z']=(370,cut(slab(370),P([(-9,540),(214,540),(-9,120)]),P([(379,580),(156,160),(379,160)])))
for k,b in (('Ö','O'),('Ü','U')):
    w=G[b][0]; G[k]=(w,add(G[b][1],dia(w/2-80),dia(w/2+80)))
G['İ']=(170,add(G['I'][1],dia(85,812,58)))
G['Ğ']=(390,add(G['G'][1],breve(195)))
for k,b in (('Ç','C'),('Ş','S')):
    w=G[b][0]; G[k]=(w,add(G[b][1],cedil(w/2)))
G['-']=(200,sh(350,0,200,84)); G['.']=(90,dia(45,60,48)); G["'"]=(90,P([(0,700),(90,700),(45,480)])); G['’']=G["'"]
SB=22
KERN={'AV':-70,'VA':-70,'AT':-60,'TA':-60,'AY':-50,'YA':-50,'LT':-60,'LV':-40,'PA':-60,'FA':-50,'LY':-40,'ƏV':-20,'VƏ':-20}

def rings(g):
    gs=[g] if g.geom_type=='Polygon' else [q for q in g.geoms if q.geom_type=='Polygon' and q.area>20]
    for q in gs:
        q=orient(q,-1.0)               # TrueType: outer clockwise
        yield list(q.exterior.coords)[:-1]
        for i in q.interiors: yield list(i.coords)[:-1]

def yonma():
    names={'.notdef':None}; cmap={}; order=['.notdef','space']; glyphs={}; met={'.notdef':(400,0),'space':(190,0)}
    glyphs['.notdef']=TTGlyphPen(None).glyph(); glyphs['space']=TTGlyphPen(None).glyph(); cmap[32]=cmap[160]='space'
    low={'İ':'i','I':'ı'}
    for ch,(w,g) in G.items():
        n='u%04X'%ord(ch); order.append(n); pen=TTGlyphPen(None); xs=[]
        for r in rings(g):
            pts=[(round(x+SB),round(y)) for x,y in r]; xs+=[p[0] for p in pts]
            pen.moveTo(pts[0]); [pen.lineTo(p) for p in pts[1:]]; pen.closePath()
        glyphs[n]=pen.glyph(); met[n]=(w+2*SB,min(xs)); cmap[ord(ch)]=n
        l=low.get(ch,ch.lower())       # lower case maps to the right capital: i -> İ, ı -> I
        if len(l)==1: cmap[ord(l)]=n
    fb_=FontBuilder(1000,isTTF=True); fb_.setupGlyphOrder(order); fb_.setupCharacterMap(cmap); fb_.setupGlyf(glyphs)
    fb_.setupHorizontalMetrics(met); fb_.setupHorizontalHeader(ascent=900,descent=-200)
    fb_.setupNameTable({'familyName':'Oder Yonma','styleName':'Regular'}); fb_.setupOS2(sTypoAscender=900,sTypoDescender=-200,usWinAscent=900,usWinDescent=200); fb_.setupPost()
    fea='feature kern {\n'+''.join('pos u%04X u%04X %d;\n'%(ord(a[0]),ord(a[1]),v) for a,v in KERN.items() if v)+'} kern;'
    fb_.addOpenTypeFeatures(fea)
    return fb_.font

def b64(f):
    f.flavor='woff'; b=io.BytesIO(); f.save(b); return base64.b64encode(b.getvalue()).decode()

def fira(w):
    f=TTFont('/usr/share/fonts/truetype/google-fonts/ofl/firasans/FiraSans-%s.ttf'%w)
    o=subset.Options(); o.layout_features=['kern','liga','tnum','lnum','mark','ccmp']; o.hinting=False; o.name_IDs=[0,1,2,13,14]
    s=subset.Subsetter(o)
    s.populate(text=''.join(map(chr,range(32,127)))+'ƏəĞğİıÖöŞşÜüÇç–—’‘“”«»…°×−\u00a0'); s.subset(f); return f

def main():
    css='/* Generated by tools/ui/make_fonts.py. Fira Sans: (c) The Mozilla Foundation, SIL Open Font License 1.1. Oder Yonma: drawn for this game. */\n'
    for fam,wt,f in (('Oder Yonma',400,yonma()),('Oder Fira',400,fira('Regular')),('Oder Fira',500,fira('Medium'))):
        d=b64(f); print(fam,wt,len(d)//1024,'KB')
        css+="@font-face{font-family:'%s';font-weight:%d;font-display:block;src:url(data:font/woff;base64,%s) format('woff')}\n"%(fam,wt,d)
    open(os.path.join(OUT,'fonts.css'),'w').write(css)
    x=0; d=''
    for ch in 'ODƏR':
        w,g=G[ch]
        for r in rings(g): d+='M'+'L'.join('%g %g'%(round(px+x,1),round(H-py,1)) for px,py in r)+'Z'
        x+=w+36
    open(os.path.join(OUT,'wordmark.js'),'w').write("// Generated by tools/ui/make_fonts.py: the ODƏR wordmark, four slabs opened by chisel cuts.\nexport const WORDMARK_W = %d, WORDMARK_H = %d;\nexport const WORDMARK_PATH = '%s';\n"%(x-36,H,d))
main()
