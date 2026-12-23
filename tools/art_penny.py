"""Penny vs Black Flies. Late sun over the pond, drawn from scratch.
BG2: sky and clouds, the far shore, the water, and the grass up front.
BG1: the shed, the lawn, the gravel, her house and the chairs.
One sun, low on the left: lit sides face it, shadows fall to the right and go
violet; every material is a five step ramp shared by everything made of it.
Then Penny, the friends and every kind of bug."""
import itertools
import math
import os
import random
import struct
import numpy as np
from PIL import Image, ImageDraw
from snes import TileSet, map_bytes, pal_bytes, hexrgb, out, preview
from paint import render as render_bg
from figure import Figure, pal

W, H = 512, 224
FG_Y = 200

# ramps: shade -> light. Shadows go to plum, violet and teal; lights go to cream.
SKY=((96,168,216),(128,192,224),(168,212,224),(208,224,212),(240,228,192),(252,232,176))
CLOUD=((176,196,216),(208,224,212),(252,240,216),(252,252,240))
FARW=((144,184,200),(160,196,200))
MIDT=((88,136,152),(112,160,152),(152,184,144),(180,200,148))
WATER=((112,160,176),(152,196,208),(192,216,212),(236,232,196),(252,248,224))
GRASS=((32,72,80),(48,104,80),(88,148,72),(136,184,72),(192,212,88),(240,232,128))
CED=((24,40,64),)+GRASS[:5]
# the yard's own spruces stand back in the evening haze: Penny is the darkest thing
# up there, so their deepest shade is still well lighter than her coat
SPR=((48,88,104),(64,112,104),(88,140,104),(136,176,104),(136,176,104))
CREAM=((120,104,136),(168,140,160),(212,192,180),(244,228,192),(252,248,224))
ROOF=((48,36,72),(84,72,108),CREAM[0],(168,144,156))
DIRT=(CREAM[0],(168,128,128),(208,168,136),(232,200,156),CREAM[3],CREAM[4])
WOOD=((72,40,64),(112,68,76),(160,104,84),(208,152,104),(248,216,152))
REDR=((88,20,56),(152,32,64),(216,56,68),(248,112,88),(240,184,136))
BLUR=((16,48,88),(24,92,144),(56,144,200),(120,200,224),(192,240,224))
YEL=((112,68,76),(192,112,40),(240,176,56),GRASS[5],CREAM[4])
PINK=((224,80,120),(248,136,152))
# the bulbs on the string have colours of their own, so that they can be switched on
LAMP=((224,152,48),(200,56,80),(56,128,192),(120,168,72),(240,224,200))
LIT=((255,216,96),(255,112,96),(120,216,255),(184,240,104),(255,255,240))
DARK=ROOF[0]

class Cv:
    loop=False                               # True: what leaves by one side comes in by the other
    def __init__(s,w=W,h=H): s.a=np.zeros((h,w,4),np.uint8); s.w=w; s.h=h
    def px(s,x,y,c):
        if s.loop: x%=s.w
        if 0<=x<s.w and 0<=y<s.h and c is not None: s.a[y,x,:3]=c; s.a[y,x,3]=255
    def rect(s,x0,y0,x1,y1,c):   # inclusive-exclusive
        x0,y0=max(0,x0),max(0,y0); s.a[y0:y1,x0:x1,:3]=c; s.a[y0:y1,x0:x1,3]=255
    def hl(s,x0,x1,y,c): s.rect(x0,y,x1,y+1,c)
    def vl(s,x,y0,y1,c): s.rect(x,y0,x+1,y1,c)
    def poly(s,pts,c):
        m=Image.new('1',(s.w,s.h)); ImageDraw.Draw(m).polygon([tuple(p) for p in pts],fill=1)
        m=np.asarray(m); s.a[m,:3]=c; s.a[m,3]=255
    def line(s,pts,c,w=1):
        m=Image.new('1',(s.w,s.h)); ImageDraw.Draw(m).line([tuple(p) for p in pts],fill=1,width=w)
        m=np.asarray(m); s.a[m,:3]=c; s.a[m,3]=255
    def ell(s,x,y,rx,ry,c):
        m=Image.new('1',(s.w,s.h)); ImageDraw.Draw(m).ellipse([x-rx,y-ry,x+rx,y+ry],fill=1)
        m=np.asarray(m); s.a[m,:3]=c; s.a[m,3]=255
    def stamp(s,art,x,y,ramp,shift=0,flip=False,wrap=None):
        """digits index the ramp (1 = darkest); shift darkens or lightens"""
        rows=art if isinstance(art,list) else art.strip('\n').split('\n')
        w=max(map(len,rows))
        for j,r in enumerate(rows):
            for i,ch in enumerate(r):
                if ch in '. ': continue
                k=min(len(ramp)-1,max(0,int(ch)-1+shift))
                xx=x+(w-1-i if flip else i)
                if wrap: xx%=wrap
                s.px(xx,y+j,ramp[k])
    def swap(s,mask_poly,table):
        """what lies in the shape takes its shade colour (cast shadows)"""
        m=Image.new('1',(s.w,s.h)); d=ImageDraw.Draw(m)
        for kind,q in mask_poly:
            if kind=='p': d.polygon([tuple(p) for p in q],fill=1)
            else: x,y,rx,ry=q; d.ellipse([x-rx,y-ry,x+rx,y+ry],fill=1)
        m=np.asarray(m); src=s.a.copy()
        for a,b in table.items():
            t=m&(src[...,0]==a[0])&(src[...,1]==a[1])&(src[...,2]==a[2])&(src[...,3]>0)
            s.a[t,:3]=b
    def img(s): return Image.fromarray(s.a)

SPRAY=['''
......45.........
...4555443.......
.345544443332....
34444433333222...
.3343332332222.2.
2.33322222222221.
..2.22212221.11..
....21..121......
.....1...1.......''','''
.......55..
...4.5544..
.3455444332
34444333322
.433332222.
2.332222.21
...22.21...
...2...1...''','''
....45.....
.34555443..
344443333.2
2.33322222.
..2222.121.
...2....1..''','''
...45..
.45443.
3444332
.33222.
..2.21.
...1...''']
TIP=['''
...4...
...43..
..454..
..4432.
.34332.
.433322
3.33221
..322..
...2.1.''']
def cedar(cv,x,base,h,prof,seed,ramp=CED,wrap=None):
    """prof: half widths from the foot to the tip. A dark mass, then boughs laid
    from the ground up so each one shades the next below; sun from the left"""
    r=random.Random(seed); n=len(prof)
    hw=lambda t: np.interp(t*(n-1),range(n),prof)
    top=base-h
    for y in range(top+6,base):
        t=(base-y)/h; a=hw(t)-2+1.6*math.sin(y*.9+seed)
        for xx in range(int(x-a),int(x+a)+1): cv.px(xx%wrap if wrap else xx,y,ramp[0])
    y=base-5; row=0
    while y>top+5:
        t=(base-y)/h; a=hw(t)
        big=0 if a>15 else 1 if a>9 else 2 if a>5 else 3
        st=SPRAY[big].strip('\n').split('\n'); w=max(map(len,st))
        step=w*.72; k=max(1,int(round(2*a/step)))
        for j in ([0] if k==1 else range(k+1)):
            u=0 if k==1 else -1+2*j/k
            if row%2 and k>1: u+=1/k
            if u>1.05: continue
            if r.random()<.17 and abs(u)<.8: continue      # a hole
            cx=x+u*(a-w*.32)+r.uniform(-1.6,1.6); cy=y+abs(u)*3.4+r.uniform(-1.5,1.5)
            shift=0 if u<-.05 else -1 if u<.72 else -2
            if r.random()<.18: shift-=1
            if u>.3 and r.random()<.3: shift+=1
            s2=st if r.random()<.7 else SPRAY[min(3,big+1)].strip('\n').split('\n')
            cv.stamp(s2,int(cx-w/2),int(cy-len(s2)/2),ramp,shift,flip=u>.35,wrap=wrap)
        y-=(5.2 if big==0 else 4.6 if big==1 else 4); row+=1
    cv.stamp(TIP[0],int(x-3),top,ramp,0,wrap=wrap)

# ---------------------------------------------------------------- BG2: 384 wide
def dash(cv,y,x0,x1,c,wrap=None):
    for x in range(x0,x1): cv.px(x%wrap if wrap else x,y,c)

def band_edge(cv,y,c,seed,w,lo=10,hi=46,rows=4,wrap=None):
    """long dashes of the colour below reaching up into the band above"""
    r=random.Random(seed)
    for k in range(rows):
        x=r.randrange(0,30)
        while x<w:
            n=int(r.uniform(lo,hi)*(1-k/(rows+1)))
            dash(cv,y-1-k,x,x+n,c,wrap); x+=n+int(r.uniform(lo,hi)*(.5+.9*k))

CUM=["""
......................3333..............................
....................3444443.33..........................
.........333.......3444444434443........................
.......3344443...33444443344444433......................
......344444443.344444443333444443......33..............
....33444433444344444443322333444433.33443..............
...3444443333444444443322222233344444344443......333....
.334444433222333344333221112222233344433333...3334433...
344444332222222233333221111112222223333322223344443333..
.3333322211112222222211111111111112222222222233333222233
...22211111111111111111...111111111111111111112222211111
......1111111111...............1111111..111111111111....""","""
.........333.......................
.......334443...333................
...33.344444433344443..............
.33443344433334443333....333.......
344433332222333322222.334443333....
.33222211112222211112223333222233..
...2111111111111111111112211111111.
......11111.....111111111111......."""]
def wisps(cv,pts,c):
    for x,y,n in pts:
        dash(cv,y,x,x+n,c); dash(cv,y+1,x+n//5,x+n-n//4,c)

FT=['''
....1....
...11....
...111...
..1111...
..1111.1.
.11111...
..11111..
.111111..
.1111111.
111111111''','''
...1...
...1...
..111..
..11...
.1111..
..1111.
.11111.
1111111''','''
...11111....
..11111111..
.1111111111.
111111111111''','''
..1..
..1..
.111.
.11..
.1111
11111''']
def far_trees(cv,y0,base,col,seed,w,dens=1.0):
    r=random.Random(seed); x=-4
    while x<w+4:
        st=FT[r.choice((0,0,1,1,2,3,3))]; n=len(st.strip('\n').split('\n'))
        g=r.choice((0,0,1,2,3)) if r.random()<.8 else -3
        cv.stamp(st,x,y0-n+3+g,[col],0,r.random()<.5,wrap=w)
        x+=int(r.uniform(4,9)/dens)
    cv.rect(0,y0+2,w,base,col)

ROUND=["""
.....444.....
...4455443...
..445544333..
.44443333322.
.44333332222.
3433332222221
.332222222211
..2222212111.
...22.1111...""","""
...44...
.445443.
44443332
.3333222
33222221
.2222111
..2.11.."""]
def mid_trees(cv):
    """over on the far shore, sun on their left shoulders"""
    r=random.Random(12); w=256
    far=[(8,24,0),(22,32,1),(37,26,1),(50,20,0),(66,17,2),(84,26,1),(97,36,1),(110,29,0),(124,19,2),(142,15,2),(158,22,1),(170,30,0),(184,24,1),(197,17,2),(214,14,2),(232,20,1),(244,33,1),(257,27,0),(270,21,1),(286,16,2),(303,24,0),(316,37,1),(329,30,1),(343,23,0),(358,18,2),(374,28,1)]
    for x,h,k in far:
        if k==2:
            for q in range(3):
                cv.stamp(ROUND[0],x-12+q*6+r.randrange(-1,2),97-h+q%2*3+(q!=1)*3,MIDT,-1 if q<2 else -2,wrap=w)
            cv.rect(max(0,x-10),97-h+9,min(w,x+13),99,MIDT[0])
        else:
            prof=[6,8,8,7,5,3,1.5] if k else [7,9,8,6,5,3,1]
            cedar(cv,x,99,h,prof,x,MIDT,wrap=w)
    # the bank they stand on, and its shade on the water
    for x in range(w):
        y=97+int(1.2*math.sin(x*.07)+.8*math.sin(x*.19+1))
        cv.rect(x,y,x+1,101,MIDT[2]); cv.px(x,y,MIDT[3]); cv.rect(x,100,x+1,103,MIDT[0])

def pond(cv):
    w=256; y0,y1=102,130
    base=cv.a[:102].copy()
    cv.rect(0,y0,w,y1,WATER[2])
    # what stands on the shore stands on its head in the water, squashed
    dark=np.zeros((y1-y0,w),bool)
    mt=[np.array(c) for c in MIDT]
    for y in range(y0,y1):
        sy=99-int((y-y0)*1.75)
        if sy<0: continue
        for x in range(w):
            c=base[sy,x,:3]
            if any((c==m).all() for m in mt): dark[y-y0,x]=1
    for y in range(y1-y0):
        off=[0,0,1,0,-1,-1,0,1,1,0,-1,0][y%12]*(1+y//10)
        row=np.roll(dark[y],off); cv.a[y0+y,row,:3]=WATER[0]
    r=random.Random(5)
    # broken by long ripples, wider as they come nearer
    for y in range(y0+1,y1):
        d=(y-y0)/(y1-y0)
        for _ in range(3 if y%2 else 2):
            x=r.randrange(w); n=int(r.uniform(6,14)+22*d*r.random())
            dash(cv,y,x,x+n,WATER[1],w)
    for y in range(y0+3,y1,3):
        d=(y-y0)/(y1-y0)
        for _ in range(2):
            x=r.randrange(w); n=int(r.uniform(4,10)+18*d)
            dash(cv,y,x,x+n,WATER[3],w)
            if r.random()<.6: dash(cv,y,x+n//4,x+n//4+n//2,WATER[4],w)
    # the sun's road
    for y in range(y0+2,y1):
        d=(y-y0)/(y1-y0); a=int(5+15*d)
        for _ in range(2):
            x=76+r.randrange(-a,a+1); n=int(3+9*d*r.random())
            dash(cv,y,x-n//2,x+n//2+1,WATER[4],w)

TUFT=["""
......1.......
.1....1...1...
.1....11..1...
..1...11.11..1
..1.1..1.11.1.
..11.1.1.1111.
...111111111..
...111111111..
...111111111..""","""
...1......
...1...1..
1..11..1..
1..11.11..
.1..1.11.1
.11.1.1.11
..1111111.
..1111111."""]
def fore():
    """dark grass up front: 128 px, repeated"""
    g=Cv(128,24); r=random.Random(9)
    prof=lambda x: 9+3.5*math.sin(x/128*math.tau+.6)+2.2*math.sin(x/128*math.tau*3)
    for lay,(col,dy) in enumerate(((GRASS[1],-3),(GRASS[0],1))):
        x=-6
        while x<124:
            st=TUFT[r.randrange(2)]; n=len(st.strip('\n').split('\n'))
            y=int(24-prof(x+6)-n+4+dy)
            g.stamp(st,x,y,[col],0,r.random()<.5,wrap=128); x+=r.randrange(5,9)
        for x in range(128):
            y=int(24-prof(x)+3+dy); g.rect(x,max(0,y),x+1,24,col)
    for x in (9,17,38,61,70,96,118):
        h=r.randrange(6,11); y=int(24-prof(x))-5; k=r.choice((-1,1))
        for q in range(h): g.px((x+(k if q>h*.6 else 0))%128,y+h-q,GRASS[2] if q<h*.7 else GRASS[3])
    for x,dy in ((27,-7),(33,-4),(84,-7),(109,-5)):
        y=int(24-prof(x))+dy
        for q in range(1,9): g.px(x+1,y+q+1,GRASS[2])
        g.stamp("""
.45.
4555
3444
.33.""",x-1,y-2,(YEL[0],YEL[0],YEL[1],YEL[2],YEL[3]))
    return g

GAZ=((136,112,136),(176,140,136),(212,176,148),(240,220,180))
def gazebo(cv):
    """over on the point, where it is: screened, brown roofed, somebody's book still in it"""
    cv.stamp("""
.............4.............
............343............
...........34332...........
..........3443322..........
........344433322..........
......33444333322211.......
....334443333332222111.....
..3344443333333322221111...
333333333333222222222211111
..1..1..1..11..1..1..1..1..
..4..........3........2.1..
..4..........3........2.1..
..4..........3........2.1..
..4..........3........2.1..
..4..........3........2.1..
..444444433333333322222.1..
..4.4.4.4.3.3.3.3.2.2.2.1..
..4.4.4.4.3.3.3.3.2.2.2.1..
..444444433333333322222.1..
..11111111111111111111111..""",188,79,GAZ)
    for y,x,n,c in ((104,192,20,GAZ[1]),(106,190,9,GAZ[2]),(107,203,9,GAZ[1]),(109,193,14,GAZ[1]),(112,197,8,GAZ[1])): dash(cv,y,x,x+n,c)

def back():
    """256 wide, twice over: at half scroll the seam never shares a screen with itself"""
    w=256; cv=Cv(w,H)
    ys=(0,26,44,57,67,75)
    for i,y in enumerate(ys): cv.rect(0,y,w,130,SKY[i])
    for i,y in enumerate(ys[1:]): band_edge(cv,y,SKY[i+1],i+3,w,wrap=w,rows=4 if i<3 else 2)
    cv.stamp(CUM[0],34,29,CLOUD); cv.stamp(CUM[1],146,44,CLOUD); cv.stamp(CUM[1],206,31,CLOUD)
    wisps(cv,((104,33,40),(112,37,22),(10,50,34),(196,51,30)),CLOUD[1])
    for x in range(w):
        y=70+int(3.5*math.sin(x/w*math.tau+1)+2*math.sin(x/w*math.tau*3))
        cv.rect(x,y,x+1,100,FARW[0])
    far_trees(cv,80,102,FARW[1],8,w)
    mid_trees(cv); pond(cv); gazebo(cv)
    full=Cv()
    for x in (0,256): full.a[:130,x:x+w]=cv.a[:130]
    g=fore()
    for x in range(0,512,128): full.a[200:224,x:x+128]=g.a
    return full

# ---------------------------------------------------------------- BG1: 512 wide
SS=4
def boil(big):
    a=np.asarray(big.convert('RGBA')); h,w=a.shape[0]//SS,a.shape[1]//SS
    b=a.reshape(h,SS,w,SS,4).swapaxes(1,2).reshape(h,w,SS*SS,4).astype(np.int64)
    key=(b[...,0]<<24)|(b[...,1]<<16)|(b[...,2]<<8)|b[...,3]; key.sort(-1)
    best=np.zeros((h,w),np.int64); bc=np.zeros((h,w),int); run=np.ones((h,w),int)
    for i in range(1,SS*SS):
        run=np.where(key[...,i]==key[...,i-1],run+1,1); t=run>bc
        best,bc=np.where(t,key[...,i],best),np.where(t,run,bc)
    o=np.stack([best>>24&255,best>>16&255,best>>8&255,best&255],-1).astype(np.uint8)
    o[...,3]=np.where(o[...,3]>127,255,0); return o
class Pen:
    def __init__(s,w,h): s.im=Image.new('RGBA',(w*SS,h*SS),(0,0,0,0)); s.d=ImageDraw.Draw(s.im)
    def poly(s,pts,c,ink=None,w=1.1):
        p=[(x*SS,y*SS) for x,y in pts]; s.d.polygon(p,fill=c)
        if ink: s.d.line(p+p[:2],fill=ink,width=int(w*SS),joint='curve')
    def ell(s,x,y,rx,ry,c,ink=None,w=1): s.d.ellipse([(x-rx)*SS,(y-ry)*SS,(x+rx)*SS,(y+ry)*SS],fill=c,outline=ink,width=int(w*SS))
    def rect(s,x0,y0,x1,y1,c,ink=None,w=1): s.d.rectangle([x0*SS,y0*SS,x1*SS-1,y1*SS-1],fill=c,outline=ink,width=int(w*SS))
    def line(s,pts,c,w=1): s.d.line([(x*SS,y*SS) for x,y in pts],fill=c,width=max(1,int(w*SS)),joint='curve')
    def onto(s,cv):
        o=boil(s.im); m=o[...,3]>0; cv.a[m]=o[m]

def pick(cv,pts):
    m=Image.new('1',(cv.w,cv.h)); ImageDraw.Draw(m).polygon([tuple(p) for p in pts],fill=1); return np.array(m)
def ramp_down(*ramps):
    """what each colour becomes in a cast shadow: one step down its own ramp"""
    return {r[i]:r[i-1] for r in ramps for i in range(1,len(r))}
def cast(cv,m,table,times=1):
    """a shadow falls on whatever is there. Every step at once, so nothing slides twice"""
    for _ in range(times):
        src=cv.a.copy(); code=(src[...,0].astype(int)<<16)|(src[...,1].astype(int)<<8)|src[...,2]
        for a,b in table.items():
            cv.a[m&(code==(a[0]<<16|a[1]<<8|a[2]))&(src[...,3]>0),:3]=b

def boards(cv,pts,x0,x1,step,ramp,base,seed,lean=0,grain=1.0,tones=(0,0,-1,0,1,0,-1,0,0,1,-1),gap=1):
    """upright planks: each has its own tone, a dark joint, a lit edge, a few long
    grain marks and now and then a knot. lean: how far a joint moves over 60 px"""
    m=pick(cv,pts); r=random.Random(seed); ys,xs=np.nonzero(m); y0,y1=ys.min(),ys.max()+1
    K=len(ramp)-1; T=lambda i: ramp[max(0,min(K,i))]
    n=0; x=x0
    while x<x1:
        w=step+(n*7+seed)%3-1; t=base+tones[(n*5+seed)%len(tones)]
        for y in range(y0,y1):
            o=int(round(lean*(y-y0)/60.))
            for k in range(w):
                xx=x+k+o
                if 0<=xx<cv.w and m[y,xx]: cv.px(xx,y,T(min(base,t)-gap-(n%4==2)) if k==w-1 else T(t+1) if k==0 and n%2==0 else T(t))
        for _ in range(int(round((y1-y0)/22.*grain))):
            gx=x+1+r.randrange(max(1,w-2)); gy=r.randrange(y0,y1); gl=r.randrange(5,17)
            for q in range(gl):
                xx=gx+int(round(lean*(gy+q-y0)/60.))
                if gy+q<y1 and 0<=xx<cv.w and m[gy+q,xx]: cv.px(xx,gy+q,T(t-1))
        if w>=5 and r.random()<.34*grain:
            gx,gy=x+w//2-1,r.randrange(y0+4,max(y0+5,y1-6))
            if gx+2<cv.w and m[gy,gx] and m[gy+2,gx+1]:
                for a,b,c in ((0,0,-1),(1,0,-1),(-1,1,-1),(0,1,-2),(1,1,-2),(2,1,-1),(0,2,-1),(1,2,-1)):
                    cv.px(gx+a,gy+b,T(t+c))
        x+=w; n+=1

def shingles(cv,A,B,C,D,rows,ramp,base,seed,wide=8):
    """courses on a slope: A-B is the ridge, D-C the eave (A over D). Butts throw a
    dark line; every fourth or fifth slate has weathered lighter or darker"""
    r=random.Random(seed); m=pick(cv,(A,B,C,D)); K=len(ramp)-1; T=lambda i: ramp[max(0,min(K,i))]
    cv.a[m,:3]=T(base); cv.a[m,3]=255
    P=lambda u,v:(A[0]+(D[0]-A[0])*v+((B[0]-A[0])+((C[0]-D[0])-(B[0]-A[0]))*v)*u, A[1]+(D[1]-A[1])*v+((B[1]-A[1])+((C[1]-D[1])-(B[1]-A[1]))*v)*u)
    L=math.hypot(C[0]-D[0],C[1]-D[1])
    for k in range(rows):
        v0,v1=k/rows,(k+1)/rows; n=int(L/wide)
        cuts=[max(0,min(1,(i+(k%2)*.5+r.uniform(-.12,.12))/n)) for i in range(-1,n+2)]
        for a,b in zip(cuts,cuts[1:]):
            q=r.random(); t=base+(1 if q<.17 else -1 if q>.86 else 0)
            t2=pick(cv,(P(a,v0),P(b,v0),P(b,v1),P(a,v1)))&m
            cv.a[t2,:3]=T(t)
            if q<.17: cv.line((P(a+.02,v0+.16/rows),P(b-.03,v0+.16/rows)),T(t+1))
        for a in cuts[1:-1]:
            x,y=P(a,v0); X,Y=P(a,v1); cv.line(((x,y+1),(X,Y)),T(base-1))
        cv.line((P(0,v1-.5/rows*.4),P(1,v1-.5/rows*.4)),T(base-1))
    return m

TUFTY='''
.1...1...
.1.1.11.1
..11.11.1
.1111111.'''
WEED=["""
..3..........
..3...4...3..
.32..43..32..
.32.432.332.4
..32432.32.43
4.3232233232.
.43222222322.
..2221122221.""","""
...4.....
.3.4..3..
.32.3.3.4
..323322.
.322322..
..22122..""","""
.4....
.43.3.
..323.
.3222.
..211."""]
FERN="""
......44.......
...44.33.44....
..4334.334334..
.43.33333.334..
43..3433343..4.
3..433.3.334.3.
..43...3...33..
..3....2....3..
.......2......."""

WEA=WOOD[:4]+(REDR[4],WOOD[4])
SHN=(ROOF[0],(88,64,88),(124,92,104),(168,132,132),CREAM[2])
TEAL=(BLUR[0],BLUR[1],(32,160,160),(104,212,192),BLUR[4])
def shed(cv):
    """the grey board shed: a gable end to the sun, its long side falling away in shade"""
    B=WEA; R=SHN
    G=134                                                     # its foot
    # ---- long side, in shade: under a deep eave
    side=((84,72),(125,66),(125,131),(84,G+2))
    boards(cv,side,84,126,5,B,1,5,grain=.8,tones=(0,0,1,0,0,1,0,0))
    cast(cv,pick(cv,((84,70),(126,64),(126,76),(84,84))),ramp_down(B))
    # ---- the roof over it
    shingles(cv,(51,25),(99,21),(133,66),(90,75),8,R,1,11,8)
    for x,y,n in ((66,37,9),(88,48,12),(104,43,7),(101,60,10),(74,52,6)):       # moss, where the wet sits
        dash(cv,y,x,x+n,GRASS[1]); dash(cv,y-1,x+1,x+n-2,GRASS[2]); dash(cv,y-2,x+3,x+n-4,GRASS[3])
    cv.line(((51,24),(99,20)),R[4]); cv.line(((52,25),(99,21)),R[3])            # ridge catches the sun
    cv.line(((90,76),(133,67)),R[0]); cv.line(((91,75),(133,66)),R[2])
    # ---- the gable end
    front=((14,68),(50,26),(87,70),(85,G+2),(14,G+2))
    boards(cv,front,14,86,6,B,3,3)
    # a beam across, where the wall boards meet the gable's
    cv.rect(14,75,85,78,B[2]); cv.hl(14,85,75,B[5]); cv.hl(14,85,78,B[1])
    # the loft hatch
    cv.rect(43,48,58,64,B[1]); boards(cv,((44,49),(56,49),(56,62),(44,62)),44,58,4,B,4,1,grain=0); cv.line(((45,61),(55,50)),B[2]); cv.hl(44,57,49,B[5])
    cv.rect(41,52,44,53,R[0]); cv.rect(41,59,44,60,R[0])
    # eave shadow slants down the wall, away from the sun
    cast(cv,pick(cv,((50,31),(85,73),(85,86),(50,42)))&pick(cv,front),ramp_down(B))
    cast(cv,pick(cv,((50,31),(50,37),(14,80),(14,74))),ramp_down(B))
    # corner boards, sill, damp foot
    cv.rect(14,79,17,G+2,B[4]); cv.vl(17,79,G+2,B[1]); cv.rect(82,76,85,G+2,B[3]); cv.vl(82,76,G+2,B[1]); cv.vl(85,76,G+2,B[0])
    r=random.Random(8)
    for x in range(14,125):
        h=int(3+2*math.sin(x*.5)+r.random()*2); y1=G+2 if x<85 else int(G+2-(x-85)*.12)
        cast(cv,pick(cv,((x,y1-h),(x,y1),(x,y1))),ramp_down(B))
    # ---- double doors, shut: long strap hinges, a cross on each, a peg through the hasp
    X0,X1,Y0=27,69,88
    cv.rect(X0-3,Y0-4,X1+3,Y0,B[4]); cv.hl(X0-3,X1+3,Y0-4,B[5]); cv.hl(X0-3,X1+3,Y0,B[1])
    cv.rect(X0-3,Y0,X0,G,B[4]); cv.vl(X0-3,Y0,G,B[5]); cv.vl(X0-1,Y0,G,B[1]); cv.rect(X1,Y0,X1+3,G,B[3]); cv.vl(X1+2,Y0,G,B[1])
    for x0,x1,s in ((X0,48,3),(48,X1,9)):
        boards(cv,((x0,Y0+1),(x1-1,Y0+1),(x1-1,G),(x0,G)),x0,x1,5,B,3,s,tones=(0,0,1,0,0),grain=1.2)
        for y in (Y0+5,G-10):
            cv.rect(x0,y,x1-1,y+4,B[4]); cv.hl(x0,x1-1,y,B[5]); cv.hl(x0,x1-1,y+4,B[1])
        a,b=(x0+1,G-11),(x1-3,Y0+10)
        for o,c in ((0,B[4]),(1,B[4]),(2,B[3]),(3,B[1])): cv.line(((a[0],a[1]+o),(b[0],b[1]+o)),c)
    cv.vl(47,Y0,G,B[0]); cv.hl(X0,X1,Y0+1,B[1]); cv.hl(X0,X1,Y0+2,B[2])
    for y in (Y0+6,G-9):
        for x0,x1 in ((X0,X0+8),(X1-9,X1-1)): cv.rect(x0,y,x1,y+2,R[0]); cv.hl(x0,x1,y,R[2])
    cv.rect(44,110,52,113,R[0]); cv.hl(44,52,110,R[3]); cv.rect(47,108,49,116,WOOD[2]); cv.vl(47,108,116,WOOD[4])
    # ---- what hangs on it: the pond ring, a paddle
    ring="""
...44443...
..4555443..
.455443333.
4544...3332
454.....332
443.....332
443.....332
4333...3322
.333333322.
..3333222..
...22222..."""
    cast(cv,pick(cv,((74,82),(81,82),(83,92),(83,96),(76,96),(73,92))),ramp_down(B))
    cv.stamp(ring,71,82,(None,BLUR[1],BLUR[2],BLUR[3],BLUR[4]))
    for x,y in ((75,82),(71,87),(81,88),(76,92)): cv.rect(x,y,x+2,y+2,CREAM[4])
    # a paddle leans by the door, blade up
    cast(cv,pick(cv,((21,95),(25,95),(26,G+1),(23,G+1))),ramp_down(B))
    cv.stamp("""
..44..
.4332.
433332
433332
433332
455552
433332
433322
.3332.
.3322.
..32..""",18,87,REDR[:4]+(CREAM[4],))
    cv.vl(20,98,G,WOOD[4]); cv.vl(21,98,G,WOOD[2]); cv.rect(19,G-3,23,G-1,WOOD[3])
    # ---- rake boards over it all
    for k in range(48):                                        # 6 px down for every 5 across
        y=24+int(round(k*1.2))
        for x,cs in ((50-k,(R[4],R[4],R[3],R[2],R[2],R[0])),(51+k,(R[3],R[2],R[2],R[1],R[1],R[0]))):
            if x>50 and k>41: continue
            for o,c in enumerate(cs): cv.px(x,y+o,c)
    # ---- the bird feeder off the eave, as it is on the real one
    cv.vl(9,80,88,B[0]); cv.poly(((3,92),(9,87),(16,92)),R[2]); cv.line(((3,92),(9,87)),R[4]); cv.rect(5,92,14,101,CREAM[2]); cv.vl(5,92,101,CREAM[4]); cv.vl(13,92,101,CREAM[0]); cv.rect(7,96,13,101,YEL[1]); cv.hl(7,13,96,YEL[2])
    cv.rect(3,101,17,103,R[1]); cv.hl(3,17,101,R[3])
    # ---- the winter's last splits, stacked in the lee
    L="""
..2333..
.244443.
24433442
24344342
13443421
.133321.
..1111.."""
    cast(cv,pick(cv,((86,110),(120,108),(125,126),(125,131),(86,G+1))),ramp_down(B))
    for row,(y,x0,n) in enumerate(((127,86,5),(121,90,4),(115,94,3),(109,98,2))):
        for i in range(n):
            cv.stamp(L,x0+i*8,y-i,(WOOD[0],WOOD[1],WOOD[2],WOOD[3] if (i+row*2)%3 else WOOD[4]))
    # ---- weeds against the walls
    for x,y,k,g in ((10,129,0,0),(22,131,1,0),(38,133,2,0),(60,132,2,0),(76,130,1,0),(90,129,2,-1),(104,127,1,-1),(118,125,2,-1)):
        cv.stamp(WEED[k],x,y,GRASS,g,x%2==0)

SHADE={}      # what each ground colour becomes in shadow
for q in (GRASS,):
    for i in range(2,6): SHADE[q[i]]=q[max(1,i-(1 if i<4 else 2))]
for i in range(2,6): SHADE[DIRT[i]]=DIRT[1]
SHADE[DIRT[2]]=DIRT[0] if 0 else DIRT[1]

def ramp_up(*ramps):
    return {r[i]:r[i+1] for r in ramps for i in range(len(r)-1)}
def pools(cv,spots,table,seed,wrap=False):
    """light through leaves: flat ovals laid in long strokes, each stroke a little off its neighbour"""
    r=random.Random(seed); m=np.zeros((cv.h,cv.w),bool)
    for x,y,rx,ry in spots:
        for j in range(-ry,ry+1):
            a=rx*math.sqrt(max(0,1-(j/(ry+.6))**2)); o=r.randrange(-3,4); a0=x-a+o; a1=x+a*r.uniform(.8,1.05)+o
            for xx in range(int(a0),int(a1)):
                if wrap or 0<=xx<cv.w:
                    if 0<=y+j<cv.h: m[y+j,xx%cv.w]=1
    cast(cv,m,table); return m

FANS=["""
..5...5..
5.45.4..5
.4.4.45.4
.44344.4.
..33.343.
...222...""","""
.5..5.
.4.54.
5.44.4
.4344.
..232.""","""
..5.
5.4.
.44.
.32."""]
def lawn(cv):
    W_=cv.w
    top=lambda x: 125+int(1.6*math.sin(x/256*math.tau+.5)+1.0*math.sin(x/256*math.tau*4))
    for x in range(W_): cv.rect(x,top(x),x+1,H,GRASS[4])
    band_edge(cv,139,GRASS[3],21,W_,16,64,4); cv.rect(0,139,W_,H,GRASS[3])
    band_edge(cv,157,GRASS[2],22,W_,12,50,3); cv.rect(0,157,W_,H,GRASS[2])
    # the sun comes through somewhere: long pale pools, and the cool between them
    pools(cv,((36,131,30,1),(120,134,40,1),(214,130,34,1),(196,144,34,2),(20,146,26,1),(92,149,30,1)),ramp_up(GRASS),5,True)
    pools(cv,((70,140,30,1),(160,150,36,2),(240,152,34,1),(24,153,30,1),(120,143,22,1)),ramp_down(GRASS),6,True)
    # tufts stand in drifts: a dark foot, lit tips, bigger as they come toward us
    r=random.Random(31)
    for cx,cy,n,k,up in ((152,137,3,2,1),(224,135,4,2,1),(60,134,3,2,1),(16,141,3,2,1),(108,140,3,2,1),(186,140,3,2,1),(36,149,3,1,0),(130,148,3,1,0),(206,151,3,1,0),(82,145,2,1,0),(172,157,3,0,0),(244,157,2,0,0),(58,157,3,0,0),(110,158,2,0,0),(8,158,2,0,0)):
        for q in range(n):
            x=cx+(q-n//2)*(8+4*(2-k))+r.randrange(-3,4); y=cy+r.randrange(-2,3)
            cv.stamp(FANS[k],x,y,GRASS,up-(0 if k==2 else 1),r.random()<.5,wrap=W_)
    # dandelions, open to the last of it
    for x,y in ((44,143),(52,146),(139,139),(147,142),(181,152),(217,146),(224,149),(88,154),(248,142)):
        cv.px(x,y+2,GRASS[1]); cv.px(x,y+1,GRASS[2]); cv.px(x-1,y,YEL[2]); cv.px(x,y,YEL[3]); cv.px(x+1,y,YEL[1]); cv.px(x,y-1,YEL[3])
    # the far edge: light on the bank, reeds and cattails standing in the shallows
    for x in range(W_): cv.px(x,top(x),GRASS[5] if (x//7)%3 else GRASS[4])
    R=["""
......1....
......1....
.1....1..1.
.1..1.1..1.
..1.1.1.1..
..1.1.1.1..
..11.11.1..
...1.111...
...11111...""","""
..2......
..2...2..
..1...2..
1.1...1..
1.1.1.1.1
.11.1.1.1
.11.1111.
..11111.."""]
    for x,k in ((166,0),(173,1),(182,0),(14,1),(21,0),(30,0),(37,1),(96,0),(104,1),(236,0)):
        n=len(R[k].strip('\n').split('\n'))
        cv.stamp(R[k],x,top(x+4)-n+4,[GRASS[1],WOOD[1]],0,x%2==0)
        cv.stamp(R[k],x-3,top(x+4)-n+6,[GRASS[2],WOOD[2]],0,x%3==0)

def gravel(cv):
    r=random.Random(41); W_=cv.w; D=DIRT
    edge=lambda x: 165+int(2.6*math.sin(x/256*math.tau+1)+1.8*math.sin(x/256*math.tau*4)+1.0*math.sin(x/256*math.tau*11))
    for x in range(W_):
        y=edge(x); cv.rect(x,y-2,x+1,y,GRASS[1]); cv.rect(x,y,x+1,H,D[3]); cv.px(x,y,D[1]); cv.px(x,y+1,D[2])
    # worn pale where feet go, darker toward us
    pools(cv,((40,176,44,1),(150,179,60,2),(236,175,36,1),(80,190,70,2),(214,193,58,2),(8,195,40,1)),ramp_up(D[2:]),7,True)
    band_edge(cv,204,D[2],42,W_,10,40,4,wrap=W_); cv.rect(0,204,W_,H,D[2])
    band_edge(cv,212,D[1],43,W_,8,30,4,wrap=W_); cv.rect(0,212,W_,H,D[1])
    pools(cv,((60,207,26,1),(170,208,30,1),(232,206,16,1)),ramp_up(D),9,True)
    # stones in families: a couple of good ones, their little ones beside them
    S=["""
.4544.
554433
443332
.2222.
..11..""","""
.454.
54433
.332.
.111.""","""
45.
433
.21""","""
54
32
.1""","""
4.
21"""]
    rr=(D[0],D[1],D[2],D[4],D[5])
    for cx,cy,a in ((18,196,0),(66,184,1),(96,200,0),(150,188,1),(190,202,0),(228,184,1),(126,207,1),(44,206,1),(246,198,1),(108,178,1),(200,173,1),(24,173,1)):
        cv.stamp(S[a],cx,cy,rr,wrap=W_)
        for k in range(5):
            x=cx+r.choice((-1,1))*r.randrange(5,24); cv.stamp(S[r.choice((2,3,3,4,4))],x,cy+r.randrange(-4,5),rr,wrap=W_)
    # grass hangs over the edge, and a few clumps have crept out on their own
    E=["""
333333333
3222.3223
.2.2..22.
.1....2..""","""
3333333
.22.222
.2...1."""]
    x=0
    while x<W_:
        k=r.randrange(2); cv.stamp(E[k],x,edge((x+4)%W_)-2,GRASS,0,r.random()<.5,wrap=W_)
        x+=r.randrange(4,9)
    for x,y,k in ((30,171,2),(98,172,1),(184,173,2),(222,171,1)): cv.stamp(WEED[k],x,y-5,GRASS,0,x%4==0,wrap=W_)

def tarp(cv):
    B=BLUR; w=WOOD
    # split logs, ends to us
    L="""
..2333..
.244443.
24433442
24344342
13443421
.133321.
..1111.."""
    for row,(y,xs) in enumerate(((132,(424,433,442,451,460,469,478,487,496,505)),(125,(429,438,447,456,465,474,483,492,501)))):
        for i,x in enumerate(xs):
            cv.stamp(L,x,y,(w[0],w[1],w[2],w[4] if i%3 else w[3]))
    cv.rect(424,139,512,141,GRASS[1])
    # its shade on the top row
    m={w[4]:w[2],w[3]:w[1],w[2]:w[1],w[1]:w[0]}
    cv.swap([('p',((420,124),(512,122),(512,130),(496,132),(470,129),(446,132),(426,131)))],m)
    # the famous blue tarp, slumped over the lot
    out=((414,128),(420,117),(430,107),(446,101),(462,103),(478,97),(496,99),(512,104),(512,127),(503,124),(494,129),(484,123),(470,127),(458,122),(446,129),(434,123),(424,130))
    cv.poly(out,B[2])
    cv.poly(((420,117),(430,107),(446,101),(440,112),(428,120),(424,130),(414,128)),B[3])
    cv.poly(((462,103),(478,97),(488,98),(476,108),(466,121),(458,122)),B[3])
    # folds: each one runs from the ridge down to a corner that's weighted, and opens on the way
    for (ax,ay),(bx,by),wd in (((447,101),(433,123),7),((461,103),(446,128),9),((463,103),(470,127),8),((480,97),(484,123),7),((494,99),(503,124),8),((508,103),(512,120),5)):
        cv.poly(((ax,ay),(bx+wd//2+1,by-3),(bx,by)),B[1])
        cv.poly(((ax,ay),(bx,by),(bx-wd//2,by-2)),B[3])
    cv.line(((431,107),(445,101)),B[4]); cv.line(((464,103),(478,97)),B[4]); cv.line(((479,97),(488,98)),B[4])
    for a,b in zip(out[8:],out[9:]): cv.line((a,b),B[0])

def post(cv,x,y0,y1):
    cv.rect(x-1,y0,x+3,y1,WOOD[1]); cv.vl(x-1,y0,y1,WOOD[3]); cv.vl(x,y0,y1,WOOD[2]); cv.vl(x+2,y0,y1,WOOD[0]); cv.hl(x-1,x+3,y0,WOOD[4])
def sag(x0,y0,x1,y1,d):
    n=x1-x0; return [(x0+i,int(round(y0+(y1-y0)*i/n+d*(1-(2*i/n-1)**2)))) for i in range(n+1)]
BULBS=[]
def lights(cv):
    B="""
.1.
232
322
222
.2."""
    k=0; BULBS.clear()
    for q in ((128,62,262,50,14),(262,50,447,62,14)):
        p=sag(*q)
        for x,y in p: cv.px(x,y,CED[0])
        for i in range(9,len(p)-5,17):
            x,y=p[i]; c=LAMP[k%4]; k+=1; BULBS.append((x,y+4))
            cv.stamp(B,x-1,y+1,(CED[0],c,LAMP[4]))

def kennel(cv):
    """her house: a gable to the sun, one side in shade, her name over the door"""
    R=REDR; S=SHN; C=CREAM; hx=144; G=167
    O=cv; cv=Cv()
    side=((159,143),(175,139),(175,G-4),(159,G+1))
    cv.poly(side,R[1])
    for y in range(140,G,5): cv.line(((159,y+4),(175,y)),R[0])
    cast(cv,pick(cv,((159,141),(177,136),(177,144),(159,150))),ramp_down(R)); cv.vl(175,139,G-4,R[0])
    shingles(cv,(146,120),(163,117),(181,138),(165,145),5,S,1,5,6)
    cv.line(((145,119),(162,116)),S[4]); cv.line(((166,145),(181,139)),S[0]); cv.line(((166,144),(181,138)),S[2])
    front=((129,144),(144,121),(160,144),(160,G+1),(129,G+1)); m=pick(cv,front); cv.a[m,:3]=R[2]; cv.a[m,3]=255
    for y in range(127,G,5):                                   # clapboards: lit on top, a dark lap under
        for x in range(129,161):
            if m[y+4,x]: cv.px(x,y+4,R[1])
            if y+5<=G and m[min(G,y+5),x] and (x*7+y)%23>2: cv.px(x,y+5,R[3] if x<152 else R[2])
    cv.vl(129,144,G+1,R[4]); cv.vl(130,144,G+1,R[3]); cv.vl(159,144,G+1,R[1]); cv.vl(160,144,G+1,R[0])
    cast(cv,pick(cv,((144,122),(161,146),(161,152),(144,130)))&m,ramp_down(R)); cast(cv,pick(cv,((144,122),(144,127),(129,150),(129,145)))&m,ramp_down(R))
    # the door: bare boards in there (no black hole for a black dog to pass), her blanket
    for y in range(20):
        a=8 if y>6 else int(round(math.sqrt(max(0,64-(7-y)**2)))); yy=G-19+y
        cv.rect(hx-a,yy,hx+a+1,yy+1,WOOD[1]); cv.rect(hx-a,yy,hx-a+(4 if y>4 else 9),yy+1,WOOD[0]); cv.px(hx-a-1,yy,C[4]); cv.px(hx-a-2,yy,C[3]); cv.px(hx+a+1,yy,C[2]); cv.px(hx+a+2,yy,C[1])
        if y<3: cv.rect(hx-a,yy,hx+a+1,yy+1,WOOD[0])
    cv.hl(hx-4,hx+5,G-21,C[4]); cv.hl(hx-6,hx+7,G-20,C[3])
    for x in (hx-1,hx+4): cv.vl(x,G-13,G,WOOD[0])
    cv.stamp("""
.....33.........
...334444333....
.33444333443333.
3444332233322232
4333221122211122""",hx-7,G-4,(R[1],R[2],R[3],R[4]))
    # white rakes, thick, the left one in full sun
    for k in range(23):
        y=117+int(round(k*1.36))
        for t in range(5):
            cv.px(144-k,y+t,C[4] if t<2 else C[3] if t<4 else S[0]); cv.px(145-k,y+t,C[4] if t<2 else C[3] if t<4 else S[0])
            if k<21: cv.px(145+k,y+t,C[3] if t<1 else C[2] if t<3 else C[1] if t<4 else S[0]); cv.px(146+k,y+t,C[3] if t<1 else C[2] if t<3 else C[1] if t<4 else S[0])
    # her name, on a board you can read from the couch
    F={'P':'###.#..####.#...#...','E':'###.#...###.#...###.','N':'#..###.##.###..##..#','Y':'#.#.#.#..#...#...#..'}
    w={'P':5,'E':4,'N':5,'Y':3}; x=hx-11
    cv.rect(hx-13,135,hx+14,144,C[4]); cv.hl(hx-13,hx+14,143,C[2]); cv.vl(hx+13,135,144,C[2]); cv.hl(hx-13,hx+14,144,R[0]); cv.px(hx-12,136,C[1]); cv.px(hx+12,136,C[1])
    for ch in 'PENNY':
        for k,c in enumerate(F[ch]):
            if c=='#': cv.px(x+k%4,137+k//4,R[0] if ch=='N' and 0 else R[1])
        x+=w[ch]
    # her bowl
    cv.stamp("""
..444444..
.45555543.
3222222221
.33333221.
.22222211.""",177,G-3,(BLUR[0],BLUR[1],BLUR[2],BLUR[3],BLUR[4]))
    for x,y,k in ((123,160,1),): cv.stamp(WEED[k],x,y,GRASS,0,x%2==0)
    m=cv.a[...,3]>0; m=m[:,8:]; O.a[:,:-8][m]=cv.a[:,8:][m]

STUMP="""
...4444444444...
.44555555555544.
4555443333445554
4554355555534554
.44555443555544.
3224444444444212
3322222222221211
3232232222222111
3232222212221211
3222232212212111
3322222222211111
.33222222221111.
..112211121111.."""
AXE="""
...........34.
..........343.
..........33..
.........343..
.........33...
........343...
........33....
......1343....
.....2113.....
....45211.....
...555421.....
..5554........
...44........."""
def firepit(cv):
    """the ring is the rim of a truck wheel, forty years of rust on it"""
    fx,fy=394,158; w=WOOD; C=CREAM
    # flat stones set round its foot
    for x,y,a in ((-31,14,9),(-21,17,10),(-6,19,11),(9,18,10),(22,15,10),(31,12,7)):
        cv.ell(fx+x,fy+y,a,2,C[0]); cv.ell(fx+x-1,fy+y-1,a-1,2,C[2]); cv.hl(fx+x-a+3,fx+x+a-4,fy+y-2,C[3])
    # the wall of it: sun on the left shoulder, soot under the lip
    for x in range(-25,26):
        u=x/25.; yb=fy+13+int(round(3.4*math.sqrt(1-u*u))); yt=fy
        k=3 if u<-.62 else 2 if u<.05 else 1 if u<.72 else 0
        if (x*5)%13<3: k=max(0,k-1)
        cv.vl(fx+x,yt,yb,w[k]); cv.px(fx+x,yb-1,w[0])
        cv.vl(fx+x,yt,yt+7+(x*7)%3,w[max(0,k-1)])
    for x,y,n in ((-19,9,5),(-7,12,7),(6,10,6),(-13,13,4)): dash(cv,fy+y,fx+x,fx+x+n,w[2] if x>0 else w[4] if x<-15 else w[3])
    # the lip, and the glow inside
    cv.ell(fx,fy,28,6,w[0]); cv.ell(fx,fy-1,27,5,w[2]); cv.ell(fx-3,fy-1,24,5,w[3]); cv.ell(fx+1,fy-1,23,4,w[1]); cv.ell(fx+1,fy,21,3,REDR[0])
    dash(cv,fy-6,fx-14,fx+10,w[4]); dash(cv,fy+4,fx-17,fx-3,w[4]); dash(cv,fy-3,fx-10,fx+12,REDR[2]); dash(cv,fy-4,fx-6,fx+8,YEL[1])
    for x,y in ((-15,0),(-9,2),(12,1),(5,2),(16,0)): dash(cv,fy+y,fx+x,fx+x+3,REDR[3]); cv.px(fx+x+1,fy+y,YEL[2])
    # two logs crossed in it, ends out in the air
    for a,b in (((fx-17,fy-5),(fx+8,fy+1)),((fx+18,fy-6),(fx-7,fy+1))):
        cv.line((a,b),w[0],5); cv.line((a,b),w[1],3); cv.line(((a[0],a[1]-1),(b[0],b[1]-1)),w[2],1)
    for x in (-20,15): cv.stamp('.33.\n3443\n2332\n.22.',fx+x,fy-8,w)
    cv.stamp(STUMP,427,163,(w[0],w[1],w[2],w[3],w[4])); cv.stamp(AXE,435,151,(ROOF[0],CREAM[1],YEL[1],YEL[2],CREAM[4]))

def chair(p,x,y,R,f=1):
    """an Adirondack, three-quarter: five slats fanned like a hand, wide flat arms.
    (x, y) = the sitter's feet. Sun from the left"""
    P=lambda pts:[(x+f*a,y+b) for a,b in pts]
    ink,sh,col,hi,wh=R
    slab=lambda pts,c,w=1.1: p.poly(P(pts),c,ink,w)
    slab([(6,-17),(10,-17),(11,-4),(7,-4)],sh)                                    # far front leg
    slab([(-13,-22),(13,-20),(14,-17),(-12,-18)],sh)                              # far arm
    base=[(-17.6,-8.6),(-14.4,-9.4),(-11.2,-10.2),(-8,-11),(-4.6,-11.8)]
    tops=[(-31,-42.6),(-27.6,-49.8),(-21.4,-54),(-14.6,-53.4),(-8.4,-48.4)]
    p.line(P([(-26,-27),(-6,-31)]),ink,5); p.line(P([(-26,-27),(-6,-31)]),sh,3)  # the rail behind them
    for i,((bx,by),(tx,ty)) in enumerate(zip(base,tops)):
        w0,w1=1.35,3.05
        q=[(bx-w0,by),(tx-w1,ty+1),(tx-w1*.72,ty-1.5),(tx,ty-2.6),(tx+w1*.72,ty-1.7),(tx+w1,ty+.8),(bx+w0,by)]
        p.line(P(q+q[:1]),ink,2.1); p.poly(P(q),col)
        l=-1 if f>0 else 1
        p.line(P([(bx+l*(w0-.4),by-3),(tx+l*(w1-.6),ty+1.2)]),hi,1.0)
        p.line(P([(bx-l*(w0-.4),by-3),(tx-l*(w1-.6),ty+1.4)]),sh,1.1)
        p.line(P([(tx-1.4,ty-1.6),(tx+1.2,ty-1.8)]),wh,1.0)
    slab([(-18,-8),(-2,-12),(13,-12),(9,-6)],col); p.line(P([(-10,-8.5),(11,-10.2)]),hi,1.1)
    slab([(-17,-10),(-12,-10),(-18,0),(-23,0)],sh)
    slab([(5,-13),(10,-13),(11,0),(6,0)],col); p.line(P([(6.6 if f>0 else 9.2,-12),(7.6 if f>0 else 10,-1)]),hi,1)

SEATS=((206,176,TEAL,1),(306,178,REDR,1),(476,176,(WEA[0],WEA[2],WEA[3],WEA[4],WEA[5]),-1))
def props(cv):
    p=Pen(W,H)
    for x,y,R,f in SEATS: chair(p,x,y,R,f)
    # the white round table: legs, underside, rim, top
    C=CREAM; tx,ty=254,180
    for (a,b,c,d),k in (((-9,-6,20,20),1),((9,7,20,20),0)): p.poly([(tx+a-1,ty-19),(tx+a+2,ty-19),(tx+b+1.4,ty-3),(tx+b-1,ty-3)],C[k],C[0],1)
    for a,b,l in ((-14,-16,1),(13,15,0)):
        p.poly([(tx+a-1.6,ty-20),(tx+a+2.6,ty-20),(tx+b+2,ty),(tx+b-1.6,ty)],C[3] if l else C[2],C[0],1.1); p.line([(tx+a-.6,ty-19),(tx+b-.6,ty-1)],C[4] if l else C[3],1)
    p.ell(tx,ty-21.6,20.4,5.8,C[1],C[0],1.1); p.ell(tx,ty-23.4,20.4,5.6,C[2],C[0],1.1); p.ell(tx,ty-24,19,4.7,C[3]); p.ell(tx-2.4,ty-24.6,15,3.4,C[4])
    p.onto(cv)
    for q in (-13,-6,1,8,14): cv.px(tx+q,ty-18+(abs(q)<9),C[0])
    # ketchup, mustard
    for x,(a,b,c) in ((237,(REDR[1],REDR[2],REDR[3])),(242,(YEL[1],YEL[2],YEL[3]))):
        cv.stamp("""
.33.
.22.
2332
3221
3221
3221
3221
2211""",x,ty-33+(x>240)*2,(a,b,c))
    # the cooler: a proper one, lid ajar on the cold ones
    B=BLUR; x,y=333,176
    cv.rect(x,y-13,x+22,y,B[2]); cv.rect(x,y-13,x+3,y,B[3]); cv.poly(((x+22,y-13),(x+28,y-15),(x+28,y-3),(x+22,y)),B[1]); cv.hl(x,x+22,y-1,B[1]); cv.hl(x+1,x+21,y,B[0]); cv.line(((x+22,y),(x+28,y-3)),B[0])
    cv.hl(x,x+22,y-13,B[1]); cv.hl(x,x+22,y-12,B[1]); cv.rect(x+7,y-9,x+15,y-6,C[4]); cv.hl(x+7,x+15,y-6,C[1]); cv.vl(x+5,y-8,y-3,B[3]); cv.px(x+17,y-4,B[4]); cv.px(x+18,y-8,B[3])
    cv.poly(((x-1,y-18),(x+5,y-21),(x+30,y-21),(x+23,y-18)),C[4]); cv.rect(x-1,y-18,x+24,y-13,C[3]); cv.hl(x-1,x+24,y-18,C[4]); cv.hl(x-1,x+24,y-14,C[1]); cv.poly(((x+24,y-18),(x+30,y-21),(x+30,y-17),(x+24,y-14)),C[1]); cv.vl(x-1,y-18,y-13,C[4])
    cv.line(((x+4,y-20),(x+28,y-20)),C[3])

GNOME="""
.....4.....
.....43....
....443....
....4432...
...44332...
...444322..
..4444322..
..4433322..
.443333222.
.333332222.
..77778.8..
..76776.8..
..7bb778...
.55555556..
.565555666.
.a55555669.
aa9555699a.
aa99559999.
.ac999cc9..
.accccccc9.
..aaaaaaa..
..aaa.999..
.1111.111.."""
FLAM="""
.......3332..
......344332.
......34.332.
.....11..332.
.....1..332..
.......332...
......332....
......332....
......3332...
.4433334332..
4444333333321
.4433333332221
..33333322221.
...3332222211.
.....2221.....
.....1..1.....
.....1..1.....
.....1..1.....
....1...1.....
.....1..1.....
.....1..1.....
.....1..1.....
.....1..1.....
....11.11....."""
def trinkets(cv):
    g={'1':DARK,'2':REDR[1],'3':REDR[2],'4':REDR[3],'5':CREAM[4],'6':CREAM[2],'7':WOOD[4],'8':WOOD[2],'b':DARK,'a':BLUR[2],'9':BLUR[1],'c':YEL[2]}
    for (art,x,y,m) in ((GNOME,99,139,g),(FLAM,338,130,{'1':REDR[0],'2':PINK[0],'3':PINK[1],'4':REDR[4]})):
        for j,r in enumerate(art.strip('\n').split('\n')):
            for i,ch in enumerate(r):
                if ch in m: cv.px(x+i,y+j,m[ch])

def shadows(cv):
    """everything throws one, long, to the right and a little toward us"""
    S=[]; T={**ramp_down(GRASS[1:]),DIRT[5]:DIRT[2],DIRT[4]:DIRT[1],DIRT[3]:DIRT[1],DIRT[2]:DIRT[0],DIRT[1]:DIRT[0]}
    m=np.zeros((cv.h,cv.w),bool)
    P=lambda *p: m.__ior__(pick(cv,p))
    P((14,136),(124,131),(214,141),(230,146),(204,150),(150,150),(60,146),(14,140))              # the shed's lies right across the lawn
    P((0,134),(10,134),(22,142),(8,144),(0,143))
    P((152,162),(166,160),(214,163),(222,166),(196,171),(152,170))                                 # her house
    for x,y,l in ((206,176,0),(306,178,0),(476,177,-6)):
        P((x-24+l,y),(x-12+l,y-3),(x+36+l,y-6),(x+46+l,y-3),(x+38+l,y+2),(x+14+l,y+5),(x-16+l,y+4))
    P((236,180),(250,177),(284,175),(294,177),(284,181),(262,184),(242,183))                       # the table
    P((334,176),(360,172),(384,172),(388,175),(368,179),(340,178))                                 # the cooler
    P((370,172),(420,164),(440,168),(438,174),(420,179),(384,178)); P((430,175),(444,170),(462,171),(464,174),(446,178),(432,178))
    P((103,160),(110,159),(122,161),(120,163),(106,164)); P((262,132),(266,131),(300,137),(299,139)); P((343,154),(350,153),(362,155),(352,157))
    P((416,138),(512,136),(512,148),(486,150),(440,147),(420,143))                                 # the woodpile
    cast(cv,m,T); cv.shade=m
    # leaf shade from the big trees comes in at both ends
    for sp,sd in ((((14,154,22,2),(40,160,18,1),(6,166,18,2),(30,174,24,2),(8,186,20,2),(52,190,18,1),(20,202,26,2)),3),(((500,156,20,2),(474,162,16,1),(504,168,16,2),(490,184,26,2),(508,194,18,3),(462,196,18,1),(488,206,24,1)),4)):
        n=np.zeros_like(m); keep=cv.a.copy(); q=pools(cv,sp,T,sd); cv.a[q&m]=keep[q&m]

def yard():
    cv=Cv()
    # cedars crowd the yard at both ends, and one leans on the shed
    cedar(cv,14,132,122,[20,24,24,22,18,14,9,5,2],2,SPR)
    cedar(cv,60,130,112,[20,24,22,20,17,12,7,2],4,SPR)
    cedar(cv,486,130,128,[24,30,30,27,24,20,14,8,3],6,SPR)
    cedar(cv,132,132,92,[12,17,18,16,14,11,7,3],8,SPR)
    cedar(cv,452,130,84,[14,18,18,16,13,10,6,3],10,SPR)
    cedar(cv,512,134,108,[22,24,24,21,17,13,8,4],11,SPR)
    # the ground comes round every 256 px; what stands on it doesn't
    g=Cv(256,H); g.loop=True; lawn(g); gravel(g)
    m=g.a[...,3]>0
    for x in (0,256): cv.a[:,x:x+256][m]=g.a[m]
    post(cv,262,48,134); cv.stamp(WEED[1],256,127,GRASS); cv.stamp(WEED[2],264,129,GRASS)
    shadows(cv)
    shed(cv); lights(cv); tarp(cv); kennel(cv); firepit(cv); trinkets(cv); props(cv)
    return cv



# ---- the evening. The turn starts in late afternoon and ends with the sun on the
# water and the string of lights lit: the same picture through NSTAGE palettes
NSTAGE = 18
def ramp_key(src, dst):
    return {tuple(v >> 3 << 3 for v in a): b for a, b in zip(src, dst)}
GOLDEN = {**ramp_key(SKY, ((104,156,212),(148,180,212),(212,200,184),(248,212,160),(255,208,136),(255,220,152))),
        **ramp_key(CLOUD, ((188,164,188),(240,196,168),(255,228,176),(255,248,216))),
        **ramp_key(FARW, ((176,168,184),(196,184,176))),
        **ramp_key(MIDT, ((104,116,140),(136,144,136),(184,176,120),(224,200,120))),
        **ramp_key(WATER, ((136,152,172),(188,184,180),(240,208,168),(255,228,160),(255,248,208)))}
DUSK = {**ramp_key(SKY, ((104,96,176),(160,120,184),(228,144,168),(255,176,136),(255,204,120),(255,224,136))),
        **ramp_key(CLOUD, ((168,104,152),(228,120,136),(255,168,120),(255,224,160))),
        **ramp_key(FARW, ((168,120,168),(200,140,160))),
        **ramp_key(MIDT, ((88,76,128),(120,92,132),(184,112,112),(236,152,104))),
        **ramp_key(WATER, ((136,104,168),(192,128,168),(244,160,152),(255,204,128),(255,244,192)))}
def light(c, t, own=True):
    """colour c at t: 0 afternoon, 1 golden, 2 the sun going down"""
    k = tuple(v >> 3 << 3 for v in c)
    y = .3 * c[0] + .55 * c[1] + .15 * c[2]
    gold = (c[0] * 1.03 + 8, c[1] * .93 + 1, c[2] * .76)
    lit = min(1, y / 200.)                               # what's in the light turns copper, what isn't turns violet
    dusk = (c[0] * (.80 + .16 * lit) + 10 + 10 * lit, c[1] * (.64 + .12 * lit) + 4, c[2] * (.92 - .24 * lit) + 20 - 6 * lit)
    if own:
        gold, dusk = GOLDEN.get(k, gold), DUSK.get(k, dusk)
    a, b, f = (c, gold, t) if t < 1 else (gold, dusk, t - 1)
    return tuple(int(max(0, min(255, a[i] + (b[i] - a[i]) * f))) for i in range(3))


def evening(pals, i):
    """the same palettes at stage i"""
    t = 2 * i / (NSTAGE - 1)
    on = {tuple(v >> 3 << 3 for v in a): b for a, b in zip(LAMP, LIT)} if i >= NSTAGE - 1 else {}
    return [[p[0]] + [on.get(tuple(c)) or light(c, t) for c in p[1:]] for p in pals]


# ---- the yard and the far shore share six palettes. They were found by a long search (`python3 tools/art_penny.py fit 600` goes on
# from here, and prints what's better), then fixed: the first holds the bulbs' own colours, that nothing else may wear
PALS = [[(0, 0, 0), (24, 40, 64), (72, 40, 64), (200, 56, 80), (56, 128, 192), (120, 168, 72), (96, 168, 216), (224, 152, 48), (128, 192, 224), (152, 192, 208), (176, 192, 216), (168, 208, 224), (208, 224, 208), (240, 224, 200), (248, 240, 216), (248, 248, 240)],
        [(0, 0, 0), (48, 32, 72), (88, 64, 88), (24, 88, 144), (48, 88, 104), (64, 112, 104), (120, 88, 104), (88, 136, 104), (160, 104, 80), (56, 144, 200), (168, 128, 128), (136, 176, 104), (208, 152, 104), (120, 200, 224), (208, 192, 176), (232, 232, 192)],
        [(0, 0, 0), (72, 40, 64), (32, 72, 80), (112, 64, 72), (48, 104, 80), (88, 144, 72), (160, 104, 80), (192, 112, 40), (56, 144, 200), (136, 184, 72), (208, 152, 104), (240, 176, 56), (192, 208, 88), (240, 184, 136), (248, 216, 152), (248, 248, 224)],
        [(0, 0, 0), (136, 112, 136), (88, 136, 152), (168, 128, 128), (112, 160, 152), (112, 160, 176), (152, 184, 144), (144, 184, 200), (208, 168, 136), (160, 192, 200), (176, 200, 144), (232, 200, 152), (192, 216, 208), (208, 224, 208), (240, 224, 192), (248, 248, 224)],
        [(0, 0, 0), (16, 48, 88), (72, 40, 64), (24, 88, 144), (48, 104, 80), (120, 104, 136), (88, 144, 72), (32, 160, 160), (168, 128, 128), (136, 184, 72), (104, 208, 192), (192, 208, 88), (208, 192, 176), (232, 200, 152), (240, 232, 128), (240, 224, 192)],
        [(0, 0, 0), (88, 16, 56), (72, 40, 64), (152, 32, 64), (112, 64, 72), (48, 104, 80), (216, 56, 64), (88, 144, 72), (168, 128, 128), (248, 112, 88), (136, 184, 72), (248, 136, 152), (192, 208, 88), (232, 200, 152), (240, 224, 192), (248, 248, 224)]]
AIR = (150, 190, 210)                                # what's behind a hole
SPOTS = (((8, 10, 10, 12), 6), ((2, 10, 3, 12), 3), ((14, 14, 22, 21), 2), ((12, 17, 14, 21), 2.5), ((16, 17, 19, 21), 2), ((21, 14, 28, 22), 1.3),     # ring, mitt,
         ((1, 5, 3, 14), 2), ((45, 18, 53, 22), 5), ((41, 18, 46, 22), 2.8), ((22, 15, 28, 22), 1.6), ((29, 17, 32, 22), 1.6),   # her house, the
         ((52, 17, 56, 22), 1.6), ((53, 21, 64, 24), 2), ((32, 4, 34, 9), 2), ((58, 8, 64, 13), 1.5), ((26, 14, 28, 21), 1.5),                          # gnome, chairs, pit,
         ((0, 28, 32, 44), 1.3), ((23, 37, 28, 43), 4), ((0, 31, 32, 35), 1.4))                                                  # cooler; the gazebo


def moods(cols):
    """colours as the eye compares them, by day and with the sun going down: a change of hue shows more than one of brightness"""
    c = np.array(cols, float).reshape(-1, 3)
    d = np.array([light(tuple(int(v) for v in q), 2) for q in c], float)
    o = [np.concatenate([q * (.55, .8, .4), ((q[:, 0] - q[:, 1]) * .5)[:, None], ((q[:, 0] + q[:, 1]) * .175 - q[:, 2] * .35)[:, None]], 1) for q in (c, d)]
    return np.concatenate(o, 1) * .5 ** .5


def tiled(a):
    return a.reshape(a.shape[0] // 8, 8, a.shape[1] // 8, 8, *a.shape[2:]).swapaxes(1, 2).reshape(-1, 8, 8, *a.shape[2:])


def assign(a, pals):
    """each tile takes the palette it looks best in"""
    h, w = a.shape[:2]
    u, inv = np.unique((a[..., :3] >> 3 << 3).reshape(-1, 3), axis=0, return_inverse=True)
    V, inv = moods(u), inv.reshape(h, w)
    lamp = {tuple(int(v) >> 3 << 3 for v in c) for c in LAMP}
    E, I = [], []
    for q in pals:
        D = ((V[:, None] - moods(q[1:])[None]) ** 2).sum(-1)
        D += 9e4 * np.array([[tuple(c) in lamp and tuple(int(v) for v in x) != tuple(c) for c in q[1:]] for x in u])
        E.append(D.min(1)[inv]); I.append(D.argmin(1)[inv] + 1)
    solid = a[..., 3] > 127
    E = np.array(E) * solid * np.where(np.array([tuple(int(v) for v in x) in lamp for x in u])[inv], 12, 1)      # (a bulb's colour matters more than what's behind it)
    L = E.reshape(len(pals), h // 8, 8, w // 8, 8).mean((2, 4)).argmin(0)
    ix = np.take_along_axis(np.array(I), np.kron(L, np.ones((8, 8), int))[None], 0)[0] * solid
    return ix.astype(np.uint8), L


def misfit(a, ix, lab, pals):
    """how far each tile is from the painting"""
    r = np.asarray(render_bg(ix, lab, pals)).astype(int)
    d = ((moods(a[..., :3] >> 3 << 3) - moods(r[..., :3])) ** 2).sum(1).reshape(ix.shape) * (a[..., 3] > 127)
    d += 8000 * ((a[..., 3] > 127) != (r[..., 3] > 127))
    return tiled(d).mean((1, 2)).reshape(lab.shape) ** .5


def turned(b):
    return b, b[:, ::-1], b[::-1], b[::-1, ::-1]


def feel(t):
    """a tile's 64 pixels, then the tile as a whole: a patch gone the wrong colour shows far more than a few pixels moved, and leaves mustn't go flat"""
    c = t[..., :-1]
    q = c.reshape(len(t), 8, 8, -1)[..., :3]
    rough = np.stack([np.abs(np.diff(q, axis=k)).mean((1, 2, 3)) for k in (1, 2)], 1)
    return np.concatenate([t.reshape(len(t), -1), c.mean(1) * 192 ** .5, rough * 20], 1).astype(np.float32)


class Thin:
    """`a` in no more than `budget` drawings. The one that's missed least goes first, whoever used it moving to the next best: any
    drawing, any way round, in any palette, as compared with the painting"""
    def __init__(s, a, ix, lab, pals):
        s.ix, s.lab = ix, lab
        s.pats = [np.frombuffer(k, np.uint8).reshape(8, 8) for k in dict.fromkeys(min(f.tobytes() for f in turned(b)) for b in tiled(ix))]
        lut = np.zeros((len(pals), 16, 11))
        for k, q in enumerate(pals):
            lut[k, :, :-1] = moods(q); lut[k, 0, :-1] = moods([AIR]); lut[k, 0, -1] = 100
        T = tiled(a).reshape(-1, 64, 4)
        u, inv = np.unique(T.reshape(len(T), -1), axis=0, return_inverse=True)
        u = u.reshape(-1, 64, 4); s.inv = inv.reshape(-1)
        X = np.zeros((len(u), 64, 11)); hole = u[..., 3] < 128
        X[..., :-1] = moods(u[..., :3] >> 3 << 3).reshape(len(u), 64, 10)
        X[hole] = np.append(moods([AIR])[0], 100)
        X = feel(X); xx = (X ** 2).sum(1)[:, None]
        lamp = [tuple(v >> 3 << 3 for v in c) for c in LAMP]
        plain = ~np.any([(u[..., :3] >> 3 << 3 == np.array(c)).all(-1).any(1) for c in lamp], 0)
        s.C = np.full((len(u), len(s.pats)), 1e18, np.float32); s.how = np.zeros(s.C.shape, int)
        for k in range(len(pals)):
            glows = np.array([tuple(c) in lamp for c in pals[k]])
            glows = np.array([glows[q].any() for q in s.pats])
            for f in range(4):
                F = feel(lut[k][np.array([turned(q)[f].reshape(-1) for q in s.pats])])
                c = xx + (F ** 2).sum(1)[None] - 2 * X @ F.T
                c[np.ix_(plain, glows)] += 1e7       # (or a bit of lawn would come on with the bulbs)
                m = c < s.C; s.C[m] = c[m]; s.how[m] = k * 4 + f

    def to(s, budget, care):
        C = (np.maximum(s.C, 0) / 64) ** 1.5 * np.bincount(s.inv, weights=care.reshape(-1))[:, None]
        on, r = np.array([q.any() for q in s.pats]), np.arange(len(C))
        spare = ~on                                  # (the empty one stays)
        while (on | spare).sum() > budget:
            o = np.argpartition(C, 1, 1)[:, :2]; v = C[r[:, None], o]; b = v.argmin(1)
            loss = np.bincount(o[r, b], weights=v[r, 1 - b] - v[r, b], minlength=len(on))
            loss[~on] = 1e30
            k = int(loss.argmin()); on[k] = False; C[:, k] = 1e30
        ix, lab, best = s.ix.copy(), s.lab.copy(), C.argmin(1)
        for i, v in enumerate(s.inv):
            ty, tx = divmod(i, lab.shape[1]); j = s.how[v, best[v]]
            lab[ty, tx] = j // 4; ix[ty * 8:ty * 8 + 8, tx * 8:tx * 8 + 8] = turned(s.pats[best[v]])[j % 4]
        return ix, lab


def care_of(a):
    """where a slip would be noticed, by tile: the yard's 28 rows, then the far shore's (its second half is its first)"""
    has = lambda cs, r: tiled(np.any([(abs(a[..., :3] - np.array(c)).sum(-1) < r) & (a[..., 3] > 0) for c in cs], 0)).mean((1, 2)).reshape(56, 64)
    care = 1 - .2 * has(SPR, 8)
    for y0, y1, k in ((22, 26, .7), (26, 27, .35), (27, 28, .2), (53, 55, .6), (55, 56, .3)): care[y0:y1] *= k
    care[28:44, 32:] = 0
    for (x0, y0, x1, y1), k in SPOTS: care[y0:y1, x0:x1] *= k
    care[:28][has(LAMP, 1)[:28] > 0] *= 15
    return care


def fit_bg():
    y, b = yard().img(), back().img()
    a = np.concatenate([np.asarray(q.convert('RGBA')) for q in (y, b)], 0).astype(int)
    ix, lab = assign(a, PALS)
    before, care, thin, best = misfit(a, ix, lab, PALS), care_of(a), Thin(a, ix, lab, PALS), None
    seen = np.where(care > 0, 1., 0.); seen[22:25] *= .7; seen[25:28] *= .4; seen[28:] *= .8
    for _ in range(4):                               # each time round it leans on what the last one spoiled
        i, l = thin.to(BG1_TILES + BG2_MORE - 1, care)
        e = misfit(a, i, l, PALS); s = (seen * np.minimum(e, 60) ** 3).sum()
        if best is None or s < best[0]:
            best = s, i, l
        care = care * np.clip((e + 4) / np.maximum(before + 4, 9), .8, 2.5) ** .8
    return best[1], best[2], len(thin.pats)


def better(secs):
    """six palettes' worth of patience: one colour swapped at a time, as long as the picture gains by it"""
    import time
    a = np.concatenate([np.asarray(q.convert('RGBA')) for q in (yard().img(), back().img())], 0).astype(int)
    seen = np.where(care_of(a) > 0, 1., 0.); seen[22:28] *= .5; seen[18:22, 45:53] *= 2
    cost = lambda p: (seen * misfit(a, *assign(a, p), p) ** 3).sum()
    u, n = np.unique((a[a[..., 3] > 127] >> 3 << 3)[:, :3], axis=0, return_counts=True)
    lamp = {tuple(v >> 3 << 3 for v in c) for c in LAMP}
    U = [c for c in (tuple(int(v) for v in q) for q, k in zip(u, n) if k > 11) if c not in lamp]
    p, r, end = [list(q) for q in PALS], random.Random(), time.time() + secs
    was = cost(p)
    while time.time() < end:
        k, i, c = r.randrange(6), r.randrange(1, 16), r.choice(U)
        if p[k][i] in lamp or c in p[k]:
            continue
        q = [list(t) for t in p]; q[k][i] = c; now = cost(q)
        if now < was:
            print('%d -> %d: %d, %s -> %s' % (was, now, k, p[k][i], c)); p, was = q, now
    print(p)


# VRAM: the yard (BG1) sees tiles 0-1023; the far shore (BG2) counts from $3000, so it sees the last 256 of those as its own 0-255,
# and as 704-767 the 64 that lie where the second half of its map would be, which it has no use for
BG1_TILES, BG2_AT, BG2_MORE, MORE_AT = 1024, 768, 64, 704


def build_bg():
    ix, lab, n = fit_bg()
    r = render_bg(ix, lab, PALS)
    key = lambda b: min(f.tobytes() for f in turned(b))
    T, L = tiled(ix), lab.reshape(-1)
    K = [key(b) for b in T]
    far = [k for k in dict.fromkeys(K[28 * 64:]) if any(k)]
    near = [k for k in dict.fromkeys(K[:28 * 64]) if any(k)]
    only = [k for k in far if k not in set(near)]
    far = only[:BG2_MORE] + [k for k in far if k not in only[:BG2_MORE]]
    slot = {k: BG1_TILES + i for i, k in enumerate(only[:BG2_MORE])}
    for i, k in enumerate(far[len(slot):]): slot[k] = BG1_TILES - 1 - i
    assert BG1_TILES - len(far) + BG2_MORE > BG2_AT, 'the far shore has %d tiles' % len(far)
    free = iter(i for i in range(1, BG1_TILES) if i != BG2_AT and i not in set(slot.values()))
    for k in near:
        if k not in slot: slot[k] = next(free)
    ts = TileSet(4, reserve_blank=False)
    ts.tiles = [(0,) * 64] * (BG1_TILES + BG2_MORE)
    for k, i in slot.items(): ts.tiles[i] = tuple(k)
    words = []
    for i, (b, k) in enumerate(zip(T, K)):
        f = next(f for f, t in enumerate(turned(np.frombuffer(k, np.uint8).reshape(8, 8))) if (t == b).all())
        s = slot.get(k, 0)
        if i >= 28 * 64 and s: s = s - BG2_AT if s < BG1_TILES else s - BG1_TILES + MORE_AT
        words.append(s | (int(L[i]) + 2 << 10 | f << 14 if s or k in slot else 0))
    rows = [words[i:i + 64] for i in range(0, len(words), 64)]
    m1, m2 = rows[:28], rows[28:]
    for q in m2[FG_Y // 8:]:
        for x in range(64): q[x] |= 0x2000
    im = lambda y: Image.fromarray(np.asarray(r)[y:y + 224])
    return im(0), im(224), ts, m1, m2, PALS, n


def scene(r1, r2, cam):
    im = Image.new('RGBA', (256, 224), (0, 0, 0, 255))
    im.alpha_composite(r2.crop((cam // 2, 0, cam // 2 + 256, 136)), (0, 0))
    im.alpha_composite(r1.crop((cam, 0, cam + 256, 224)))
    fg = r2.crop((0, FG_Y, 512, 224))
    im.alpha_composite(fg.crop((cam % 128, 0, cam % 128 + 256, 24)), (0, FG_Y))
    return im


# ---------------------------------------------------------------------- Penny
# A posable dog, drawn at 8x and boiled down. Head and body are separate cells,
# so she can run with her mouth open, jump looking up, or beg with any face.
# Units are pixels; x right, y down, the ground at y = 0. She faces right.
PENNY = ['#000000', '#180c20', '#382c48', '#705878', '#241830', '#e09040', '#a05838', '#f8c880',
         '#f03040', '#a01830', '#f8f8f8', '#f88098', '#b83858', '#f8d838', '#f8a0a8', '#90a0d0']
INK, COAT, SHEEN, FAR, TAN, TANSH, TANHI, RED, REDSH, WHITE, TONGUE, MOUTH, GOLD, SWELL, RIM = range(1, 16)
DS = 8


class Dog:
    def __init__(self, w, h, ox, oy):
        self.w, self.h, self.ox, self.oy = w, h, ox, oy
        self.img = Image.new('P', (w * DS, h * DS), 0)
        self.d = ImageDraw.Draw(self.img)
        self.stamps = []
        self.rot, self.piv = 0, (0, 0)

    def T(self, x, y):
        if self.rot:
            a = math.radians(-self.rot)
            px, py = self.piv
            x, y = px + (x - px) * math.cos(a) - (y - py) * math.sin(a), py + (x - px) * math.sin(a) + (y - py) * math.cos(a)
        return x + self.ox, y + self.oy

    def poly(self, pts, c):
        self.d.polygon([(a * DS, b * DS) for a, b in (self.T(*p) for p in pts)], fill=c)

    def ell(self, x, y, rx, ry, c, rot=0):
        pts = []
        for i in range(28):
            t = i * math.tau / 28
            ex, ey = rx * math.cos(t), ry * math.sin(t)
            r = math.radians(-rot)
            pts.append((x + ex * math.cos(r) - ey * math.sin(r), y + ex * math.sin(r) + ey * math.cos(r)))
        self.poly(pts, c)

    def limb(self, x0, y0, x1, y1, w0, w1, c):
        dx, dy = x1 - x0, y1 - y0
        n = math.hypot(dx, dy) or 1
        nx, ny = -dy / n, dx / n
        self.poly([(x0 + nx * w0 / 2, y0 + ny * w0 / 2), (x1 + nx * w1 / 2, y1 + ny * w1 / 2),
                   (x1 - nx * w1 / 2, y1 - ny * w1 / 2), (x0 - nx * w0 / 2, y0 - ny * w0 / 2)], c)
        self.ell(x0, y0, w0 / 2, w0 / 2, c)
        self.ell(x1, y1, w1 / 2, w1 / 2, c)

    def stamp(self, x, y, rows):
        """exact pixels, placed after the boil-down; '.' keeps what's there"""
        self.stamps.append((*self.T(x, y), rows))

    def cell(self):
        a = np.asarray(self.img, np.uint8)
        b = a.reshape(self.h, DS, self.w, DS).swapaxes(1, 2).reshape(self.h, self.w, DS * DS)
        cnt = np.stack([(b == c).sum(-1) for c in range(16)], -1).astype(float)
        solid = cnt[..., 1:].sum(-1) >= DS * DS * .5
        wt = np.array([0, 1.4, 1, 1.1, 1, 1, 1.05, 1.1, 1.25, 1.2, 1.3, 1.1, 1, 1.4, 1, 1])
        o = np.where(solid, (cnt * wt)[..., 1:].argmax(-1) + 1, 0).astype(np.uint8)
        m = o > 0
        n = np.zeros_like(m)
        n[1:] |= m[:-1]; n[:-1] |= m[1:]; n[:, 1:] |= m[:, :-1]; n[:, :-1] |= m[:, 1:]
        o[n & ~m] = INK
        key = {'k': INK, 'w': WHITE, 't': TAN, 'h': TANHI, 'c': COAT, 's': SHEEN, 'r': RED, 'g': GOLD, 'x': 0, 'p': SWELL, 'm': MOUTH}
        for x, y, rows in self.stamps:
            hh, ww = len(rows), len(rows[0])
            x0, y0 = int(round(x - ww / 2)), int(round(y - hh / 2))
            for j, r in enumerate(rows):
                for i, ch in enumerate(r):
                    if ch != '.' and 0 <= x0 + i < self.w and 0 <= y0 + j < self.h:
                        o[y0 + j, x0 + i] = key[ch]
        return o


def rim(c):
    """the sky on her back: the first dark pixel under an outline that has only air
    above it. A black dog needs it to stand off a shed door or a spruce; on the
    lake and the grass it's just light. Runs of three or more, never crumbs."""
    h, w = c.shape
    m = np.zeros((h, w), bool)
    for x in range(w):
        for y in range(h - 1):
            if c[y, x] == INK and (y == 0 or c[y - 1, x] == 0) and c[y + 1, x] in (COAT, SHEEN, FAR):
                m[y + 1, x] = True
    o = c.copy()
    seen = np.zeros_like(m)
    for y0, x0 in zip(*np.nonzero(m)):
        if seen[y0, x0]:
            continue
        run, todo = [], [(y0, x0)]
        seen[y0, x0] = True
        while todo:
            y, x = todo.pop()
            run.append((y, x))
            for j in (-1, 0, 1):
                for i in (-1, 1):
                    if 0 <= y + j < h and 0 <= x + i < w and m[y + j, x + i] and not seen[y + j, x + i]:
                        seen[y + j, x + i] = True
                        todo.append((y + j, x + i))
        if len(run) > 2:
            for y, x in run:
                o[y, x] = RIM
    return o


EYES = {
    'open': ['www.', 'wkkw', 'wkkw', '.ww.'],
    'look': ['.ww.', 'wwkk', 'wwkk', '.ww.'],
    'up': ['wkk.', 'wkkw', 'wwww', '.ww.'],
    'fierce': ['kk..', 'wwkk', 'wkkw', '.ww.'],
    'happy': ['.www.', 'wkkkw', 'kkkkk'],
    'shut': ['ccccc', 'hkkkh', 'khhhk'],
    'ouch': ['wkkkk', 'kwwkk', 'kkkww', 'kwwkk', 'wkkkk'],
    'half': ['kkkk', 'wkkw', '.ww.'],
    'star': ['..g..', '.gwg.', 'gwwwg', '.gwg.', '..g..'],
}


def head(tilt=0, ear=0, jaw=0, eye='open', tongue=0, swell=False, brow=0, puff=False):
    """48x48 cell, neck joint at (22, 32)"""
    g = Dog(48, 48, 22 + 3.6, 32 - 5.6)
    g.rot, g.piv = tilt, (-3.6, 5.6)
    ear2 = ear + 6
    ear = ear if ear > 30 or ear < 0 else 22 + ear * .3

    def earpts(bx, by, e, ln, w):
        a = math.radians(-90 - 12 - e)
        nx, ny = math.cos(a), math.sin(a)
        tx, ty = bx + nx * ln, by + ny * ln
        px, py = -ny, nx
        return (tx, ty), [(bx - px * w, by - py * w), (bx - px * w * .75 + nx * ln * .5, by - py * w * .75 + ny * ln * .5), (tx, ty),
                          (bx + px * w * .85 + nx * ln * .45, by + py * w * .85 + ny * ln * .45), (bx + px * w, by + py * w)]
    # far ear
    fe = ear2 - 14 if ear > 30 else ear * .5 - 40
    _, pts = earpts(2.0, -4.6, fe, 10.0, 3.0)
    g.poly(pts, FAR)
    up, dn = jaw * .38, jaw * .62

    def R(pts, ang, c=(2.5, 2.4)):
        a = math.radians(-ang)
        return [(c[0] + (x - c[0]) * math.cos(a) - (y - c[1]) * math.sin(a), c[1] + (x - c[0]) * math.sin(a) + (y - c[1]) * math.cos(a)) for x, y in pts]
    # lower jaw, then the mouth behind the teeth
    big = jaw > 30
    q = 1.18 if big else 1.0
    jl = R([(1, 3.6), (4, 3.0), (11.0 * q, 2.7), (12 * q, 3.9), (10.5 * q, 5.5), (4, 7.2), (0, 6.6)], -dn)
    if jaw > 6:
        ut, lt = R([(12.0 * q, 2.6)], up)[0], R([(11.2 * q, 3.0)], -dn)[0]
        g.poly([(0.5, 2.4), ut, ((ut[0] + lt[0]) / 2 - (3.6 if big else 2.2), (ut[1] + lt[1]) / 2), lt], MOUTH if not big else REDSH)
        g.poly(R([(2, 3.4), (6, .4 if big else 1.4), (9.6 * q, .8 if big else 2.0), (9.4 * q, 3.4), (3, 4.2)], -dn), TONGUE)
    g.poly(jl, TANSH)
    # skull and cheek
    g.ell(0, 0, 8.0, 7.3, COAT)
    g.ell(-1.6, -3.4, 4.8, 2.6, SHEEN, 12)
    g.ell(-.4, -2.0, 6.0, 3.6, COAT)
    if big:
        g.ell(1.8, 3.0, 3.4, 3.4, TAN)
    else:
        g.ell(3.6, 3.2, 4.8, 3.6, TAN)
    # muzzle: tan sides, dark bridge
    mz = R([(2, -2.6), (8, -1.8), (12.6 * q, -.8), (13.6 * q, 1.0), (12.8 * q, 3.0), (6, 3.2 if big else 4.2), (2, 3.0 if big else 4.0)], up)
    g.poly(mz, TAN)
    if not big:
        g.poly(R([(3.5, 2.2), (12.4, 1.7), (12.6, 3.0), (6, 4.2), (3, 4.0)], up), TANHI)
    g.poly(R([(0, -4.0), (7, -3.0), (12.8 * q, -1.6), (13 * q, .1), (8, -.6), (3, -.2)], up), COAT)
    nx, ny = R([(13.0 * q, -.7)], up)[0]
    g.ell(nx, ny, 2.0, 1.75, INK)
    if jaw <= 6:
        g.poly(R([(5, 3.5), (12, 2.8), (12, 3.6), (5, 4.5)], up), TANSH)
    if tongue:                                       # panting: it hangs off the side
        g.poly([(6.4, 4.2), (10.2, 3.8), (10.4, 5.8 + tongue), (8.6, 7.4 + tongue), (6.8, 6.0 + tongue)], TONGUE)
    if swell:                                        # that was not a fly
        g.ell(11.4, .8, 5.0, 4.6, SWELL)
        g.ell(13.6, -1.0, 1.9, 1.5, INK)
        g.ell(10.4, -1.6, 1.6, 1.1, WHITE)
        g.poly([(8, 4.6), (13, 4.9), (13, 5.7), (8, 5.6)], RED)
    if puff:
        g.ell(7.0, 3.6, 4.6, 3.8, TANHI)
    # near ear over the skull
    tip, pts = earpts(-3.4, -4.6, ear, 11.6, 3.7)
    g.poly(pts, COAT)
    _, inn = earpts(-3.0, -5.0, ear, 8.6, 2.0)
    g.poly(inn, TANSH)
    if big:                                          # teeth!
        for x, l in ((11.6, 3.4), (8.6, 2.2), (6.0, 1.8)):
            g.poly(R([(x, 2.6), (x + 2.4, 2.4), (x + 1.4, 2.8 + l)], up), WHITE)
        for x, l in ((10.6, 3.0), (7.8, 2.0)):
            g.poly(R([(x, 3.4), (x + 2.3, 3.4), (x + 1.2, 3.2 - l)], -dn), WHITE)
    g.stamp(4.8, -5.0 - brow, ['.tt', 'tt.'])
    g.stamp(3.4, -1.3, EYES[eye])
    c = g.cell()
    # nose glint
    gx, gy = g.T(nx, ny)
    gx, gy = int(gx - .6), int(gy - .8)
    if 0 <= gx < 48 and 0 <= gy < 48 and c[gy, gx] == INK:
        c[gy, gx] = SHEEN
    return c


def body(x=0, y=0, pitch=0, ln=1.0, fat=1.0, legs=((0, 0), (0, 0), (0, 0), (0, 0)), neck=30, tag=0, lift=0):
    """64x48 cell, feet centre at (30, 44). legs = near front, far front, near
    rear, far rear: (upper, lower) degrees from straight down, + = forward.
    Returns (cell, head joint, tail root), both from the feet centre."""
    g = Dog(64, 48, 30, 44)
    a = math.radians(pitch)
    cx, cy = x, -14.4 + y

    def B(u, v):
        return cx + u * ln * math.cos(a) + v * math.sin(a), cy - u * ln * math.sin(a) + v * math.cos(a)
    fs, rs = B(7.0, 1.6), B(-8.0, 1.0)

    def leg(hip, ang, near, rear):
        up, lo = ang
        c = COAT if near else FAR
        kx, ky = hip[0] + math.sin(math.radians(up)) * 6.2, hip[1] + math.cos(math.radians(up)) * 6.2
        fx, fy = kx + math.sin(math.radians(lo)) * 5.4, ky + math.cos(math.radians(lo)) * 5.4
        fy = min(fy, -1.2 - lift)
        g.limb(*hip, kx, ky, 6.6 if rear else 5.2, 4.0, c)
        t = TAN if near else TANSH
        mx_, my_ = kx + (fx - kx) * .5, ky + (fy - ky) * .5        # black to the hock, tan stockings below
        g.limb(kx, ky, mx_, my_, 4.2, 3.6, c)
        g.limb(mx_, my_, fx, fy, 3.5, 3.0, t)
        if rear:
            g.ell(mx_ - 1.0, my_ + .3, 1.5, 1.5, t)
        g.ell(fx + 1.1, fy + .1, 2.6, 1.5, t)
        return fx, fy
    leg((fs[0] + 1.6, fs[1]), legs[1], False, False)
    leg((rs[0] + 2.0, rs[1]), legs[3], False, True)
    # barrel: deep chest, tucked waist
    ch, hp = B(5.6, -.4), B(-7.0, -.2)
    g.poly([B(-7.4, -5.9 * fat), B(0, -5.6 * fat), B(6, -6.6 * fat), B(8, 6.6 * fat), B(0, 4.6 * fat), B(-7, 5.4 * fat)], COAT)
    g.ell(*ch, 7.2 * min(ln, 1.1), 7.0 * fat, COAT, pitch)
    g.ell(*hp, 6.6, 6.1 * fat, COAT, pitch)
    g.poly([B(-9, -4.8 * fat), B(-2, -4.9 * fat), B(4, -5.4 * fat), B(3, -3.4 * fat), B(-3, -3.2 * fat), B(-9, -3.0 * fat)], SHEEN)
    # the underside falls into shade
    g.poly([B(-6, 5.6 * fat), B(-2.4, 3.2 * fat), B(2.4, 3.0 * fat), B(6, 5.0 * fat), B(6.4, 7.4 * fat), B(0, 5.4 * fat)], FAR)
    # neck
    na = math.radians(neck + pitch * .5)
    sx, sy = B(8.2, -3.6)
    hx, hy = sx + math.cos(na) * 5.4, sy - math.sin(na) * 5.4
    g.limb(*B(6.0, -1.5), hx, hy, 9.6, 7.6, COAT)
    # chest: the tan bib
    g.ell(*B(10.6, 1.6), 2.6, 3.8, TAN, pitch)
    g.ell(*B(11.0, 0.2), 1.6, 2.0, TANHI, pitch)
    # collar across the neck, with her tag
    mx, my = sx + math.cos(na) * 2.6, sy - math.sin(na) * 2.6
    px, py = math.sin(na), math.cos(na)
    g.limb(mx - px * 3.9, my - py * 3.9, mx + px * 3.9, my + py * 3.9, 3.0, 3.0, RED)
    g.limb(mx + px * 1.4 - .4, my + py * 1.4 + .6, mx + px * 3.9 - .4, my + py * 3.9 + .6, 1.4, 1.4, REDSH)
    leg((rs[0], rs[1]), legs[2], True, True)
    up_ = math.radians(legs[2][0])                   # the round of her thigh catches the sun
    tx_, ty_ = rs[0] + math.sin(up_) * 1.6, rs[1] + math.cos(up_) * 1.6 - 1
    g.limb(tx_ - 2.2, ty_ - 1.6, tx_ - .2, ty_ - 3.0, 1.3, 1.3, SHEEN)
    leg(fs, legs[0], True, False)
    g.stamp(mx + px * 5.4 + tag, my + py * 5.4 + .4, ['gg', 'gk'])
    tr = B(-12.2, -3.6)
    return g.cell(), (hx, hy), tr


def tail(ang, curl=26, ln=11):
    """24x24 -> 16x16 cell, root at (12, 13)"""
    g = Dog(16, 16, 11, 13)
    x, y, a = 0, 0, ang
    n = 6
    for i in range(n):
        nx, ny = x - math.sin(math.radians(a)) * ln / n, y - math.cos(math.radians(a)) * ln / n
        g.limb(x, y, nx, ny, 4.4 - i * .35, 4.1 - i * .35, COAT if i < 5 else TAN)
        x, y, a = nx, ny, a - curl / n * 1.4
    return rim(g.cell())


def comp(bcell, hj, tr, hcell, tcell, w=64, h=56):
    """assemble for previews: feet centre at (30, h-4)"""
    out_ = np.zeros((h, w), np.uint8)

    def put(c, x, y):
        for j in range(c.shape[0]):
            for i in range(c.shape[1]):
                if c[j, i] and 0 <= y + j < h and 0 <= x + i < w:
                    out_[y + j, x + i] = c[j, i]
    fx, fy = 28, h - 3
    if tcell is not None:
        put(tcell, round(fx + tr[0]) - 11, round(fy + tr[1]) - 13)
    put(bcell, fx - 30, fy - 44)
    if hcell is not None:
        put(hcell, round(fx + hj[0]) - 22, round(fy + hj[1]) - 32)
    return out_


def rgb_of(ix, palette):
    p = np.array([hexrgb(c) for c in palette], np.uint8)
    return Image.fromarray(np.dstack([p[ix], np.where(ix, 255, 0).astype(np.uint8)]))


STAND = ((3, 2), (-4, -4), (-14, 14), (-4, 18))
BODIES = {
    'stand0': dict(legs=STAND),
    'stand1': dict(legs=STAND, y=.8, fat=1.05),
    # a rotary gallop: gather, push, fly, reach, land, roll through
    'run0': dict(legs=((-46, -30), (-32, -10), (48, 26), (38, 8)), pitch=-5, ln=.86, y=-1.5, fat=1.06),
    'run1': dict(legs=((-10, -66), (-30, -60), (22, 10), (34, 20)), pitch=0, ln=.95, y=0),
    'run2': dict(legs=((38, -40), (14, -56), (-12, -8), (2, 4)), pitch=7, ln=1.06, y=.5, fat=.97),
    'run3': dict(legs=((66, 40), (50, 10), (-44, -30), (-30, -16)), pitch=6, ln=1.16, y=-1, fat=.93),
    'run4': dict(legs=((74, 70), (62, 56), (-68, -72), (-58, -60)), pitch=0, ln=1.2, y=-3.4, fat=.9),
    'run5': dict(legs=((44, 34), (60, 54), (-60, -96), (-70, -86)), pitch=-5, ln=1.14, y=-2, fat=.94),
    'run6': dict(legs=((14, 6), (32, 22), (-24, -84), (-44, -92)), pitch=-8, ln=1.02, y=0),
    'run7': dict(legs=((-20, -10), (-4, -2), (24, -28), (4, -50)), pitch=-8, ln=.92, y=.6, fat=1.04),
    'skid': dict(legs=((46, 38), (38, 28), (34, 52), (26, 44)), pitch=9, ln=.94, x=-2, y=2.6, neck=48),
    'jump': dict(legs=((34, -30), (18, -44), (-34, -20), (-24, -8)), pitch=24, ln=1.06, y=-3, neck=26),
    'apex': dict(legs=((48, -34), (34, -48), (40, -60), (26, -70)), pitch=4, ln=.92, y=-4, fat=1.04),
    'fall': dict(legs=((40, 26), (28, 10), (-30, -64), (-42, -70)), pitch=-16, ln=1.02, y=-4, neck=44),
    'land': dict(legs=((40, -34), (30, -40), (44, -40), (30, -36)), pitch=-3, y=4.4, fat=.9, ln=1.1),
    'lunge': dict(legs=((58, 44), (44, 30), (-42, -36), (-52, -48)), pitch=4, ln=1.22, y=1, fat=.92, neck=14),
    'airlunge': dict(legs=((62, 50), (46, 30), (-52, -60), (-64, -76)), pitch=6, ln=1.2, y=-4, fat=.92, neck=16),
    'crouch': dict(legs=((8, -10), (-2, -14), (24, -24), (34, -14)), pitch=12, ln=.88, y=2.2, neck=60),
    'reach': dict(legs=((40, -20), (24, -34), (-8, 4), (0, 10)), pitch=40, ln=1.08, y=-4, neck=50),
    'airreach': dict(legs=((26, -30), (10, -40), (-20, -10), (-30, -20)), pitch=48, ln=1.1, y=-5, neck=46),
    'sit': dict(legs=((4, -2), (-4, -8), (62, 70), (54, 66)), pitch=38, ln=.9, y=1.4, x=-1, neck=48),
    'beg0': dict(legs=((74, 10), (62, -6), (58, 72), (50, 66)), pitch=64, ln=.94, y=-1.4, x=-2, neck=30),
    'beg1': dict(legs=((92, 40), (80, 26), (58, 72), (50, 66)), pitch=66, ln=.96, y=-2.2, x=-2, neck=30),
    'scr0': dict(legs=((8, 2), (0, -6), (100, 128), (54, 66)), pitch=30, ln=.9, y=1.8, x=-1, neck=36),
    'scr1': dict(legs=((8, 2), (0, -6), (112, 156), (54, 66)), pitch=28, ln=.9, y=2.2, x=-1, neck=36),
    'yelp': dict(legs=((50, 60), (34, 44), (-40, -60), (-20, -40)), pitch=18, ln=.9, y=-5, fat=1.06, neck=70),
}
HEADS = {
    'idle': dict(tilt=4, eye='open'),
    'pant0': dict(tilt=5, eye='open', tongue=1.0, jaw=12),
    'pant1': dict(tilt=3, eye='open', tongue=2.6, jaw=16, ear=4),
    'run0': dict(tilt=2, eye='look', ear=34, jaw=8, tongue=.6),
    'run1': dict(tilt=-3, eye='look', ear=48, jaw=12, tongue=1.4),
    'open': dict(tilt=8, eye='fierce', ear=62, jaw=62),
    'snap': dict(tilt=-3, eye='happy', ear=16, puff=False),
    'chew': dict(tilt=4, eye='happy', ear=30, puff=True),
    'uopen': dict(tilt=52, eye='up', ear=54, jaw=60),
    'usnap': dict(tilt=44, eye='happy', ear=24),
    'up': dict(tilt=26, eye='up', ear=20),
    'down': dict(tilt=-16, eye='look', ear=-18),
    'bark': dict(tilt=22, eye='shut', ear=26, jaw=46),
    'ouch': dict(tilt=16, eye='ouch', ear=70, swell=True),
    'swell': dict(tilt=6, eye='half', ear=58, swell=True),
    'joy': dict(tilt=16, eye='happy', ear=10, jaw=22, tongue=1.6),
    'zoom': dict(tilt=2, eye='star', ear=72, jaw=26, tongue=2),
    'sleep': dict(tilt=4, eye='shut', ear=40),
}
TAILS = [8, 36, 66, 98]


def front(view='front', arms=0):
    """whole-dog front / back view for the happy spin: 64x48, feet at (30, 44)"""
    g = Dog(64, 48, 30, 44)
    bk = view == 'back'
    for s in (-1, 1):                                # hind legs peek out, then front legs
        g.ell(s * 6.4, -4.2, 3.0, 4.0, FAR)
        g.ell(s * 6.8, -1.3, 2.6, 1.5, TANSH)
    g.ell(0, -11.5, 7.6, 7.6, COAT)
    for s in (-1, 1):
        g.limb(s * 3.6, -9, s * 3.8, -4.4, 4.6, 3.8, COAT)
        g.limb(s * 3.8, -5, s * 3.9, -1.8, 3.6, 3.2, TAN if not bk else TANSH)
        g.ell(s * 4.0, -1.3, 2.4, 1.4, TAN if not bk else TANSH)
    if not bk:
        for s in (-1, 1):
            g.ell(s * 2.6, -12.0, 2.2, 2.6, TAN)
    g.limb(-5.4, -17.4, 5.4, -17.4, 3.2, 3.2, RED)
    # head
    hy = -25.5
    for s in (-1, 1):
        g.poly([(s * 2.0, hy - 5.6), (s * 13.4, hy - 13.6), (s * 8.6, hy - 1.5)], COAT)
        if not bk:
            g.poly([(s * 5.0, hy - 5.6), (s * 11.4, hy - 11.6), (s * 8.0, hy - 3.4)], TANSH)
    g.ell(0, hy, 8.8, 7.6, COAT)
    if bk:
        g.ell(0, hy - 2.4, 5.0, 2.6, SHEEN)
        g.ell(0, hy - .8, 6.0, 3.0, COAT)
        g.limb(0, -11, 3.5 + arms, -20, 3.4, 3.0, COAT)
        g.ell(3.9 + arms, -20.6, 1.7, 1.7, TAN)
    else:
        for s in (-1, 1):
            g.ell(s * 4.4, hy + 3.4, 3.8, 3.0, TAN)
        g.ell(0, hy + 3.4, 3.7, 3.4, TANHI)
        g.ell(0, hy + 5.4, 2.0, 2.7, TONGUE)
        g.ell(0, hy + 1.3, 2.1, 1.5, INK)
        for s in (-1, 1):
            g.stamp(s * 3.9, hy - 1.6, ['.www', 'wkkw', 'wkkw'] if s > 0 else ['www.', 'wkkw', 'wkkw'])
            g.stamp(s * 3.6, hy - 4.8, ['tt', 'tt'])
        g.stamp(0, -14.8, ['gg', 'gg'])
    return g.cell(), None, None


BODIES['lie'] = dict(legs=((84, 90), (76, 88), (74, 92), (66, 90)), y=7.4, ln=1.08, fat=.92, neck=8)


def roll(k):
    """on her back, all four feet in the air"""
    legs = (((30, -40), (-10, -50), (24, 60), (-16, 34)), ((4, -56), (24, -30), (-6, 46), (26, 64)))[k]
    c, hj, tr = body(legs=legs, y=2.0, ln=1.06, neck=6, fat=1.0)
    c = c[::-1]
    ys = np.nonzero(c.any(1))[0]
    s = 44 - ys.max()                                 # rest it on the ground
    c = np.roll(c, s, 0)
    flip = lambda p: (p[0], (47 - (p[1] + 44)) + s - 44)
    h, tq = flip(hj), flip(tr)
    q, pv = roll_head()
    low = np.nonzero(q.any(1))[0].max() - pv[1]
    return c, (h[0] - 1, -low - k), tq


def all_bodies():
    o = {n: body(**k) for n, k in BODIES.items()}
    o['roll0'], o['roll1'] = roll(0), roll(1)
    o['front'], o['back'] = front('front'), front('back')
    return {n: (rim(c), hj, tr) for n, (c, hj, tr) in o.items()}


HP = (22, 32)


def roll_head():
    return head(tilt=-16, eye='happy', ear=64, jaw=16, tongue=2)[::-1], (22, 47 - 32)


def all_heads():
    o = {n: (head(**k), HP) for n, k in HEADS.items()}
    o['sleep'] = (o['sleep'][0], (HP[0] - 1, HP[1] - 5))    # chin on her paws
    o['roll'] = roll_head()
    return {n: (rim(c), pv) for n, (c, pv) in o.items()}


def cover(c, ox, oy, most):
    """16x16 blocks that cover every pixel of a cell, as few as possible, in rows
    or in columns: [(dx, dy, pixels)], offsets from (ox, oy)"""
    pad = np.zeros((c.shape[0] + 32, c.shape[1] + 32), np.uint8)
    pad[16:-16, 16:-16] = c

    def rows(q):
        ys = np.nonzero(q.any(1))[0]
        best = None
        for off in range(16):
            y = ys.min() - off
            bl = []
            while y <= ys.max():
                x = -99
                for k in np.nonzero(q[max(0, y):y + 16].any(0))[0]:
                    if k >= x + 16:
                        x = min(k, q.shape[1] - 16)
                        bl.append((x, max(0, y)))
                y += 16
            if best is None or len(bl) < len(best):
                best = bl
        return best
    a, b = rows(pad), [(x, y) for y, x in rows(pad.T)]
    best = b if len(b) < len(a) else a
    if len(best) > most:                                # no grid does it: loose blocks, outermost pixels first
        r = random.Random(3)
        for _ in range(400):
            m, bl = pad > 0, []
            while m.any() and len(bl) < len(best):
                ys, xs = np.nonzero(m)
                k = r.choice((np.argmin(ys), np.argmax(ys), np.argmin(xs), np.argmax(xs)))
                y, x = int(ys[k]), int(xs[k])
                y, x = max(((y - r.randrange(16), x - r.randrange(16)) for _ in range(24)), key=lambda q: m[max(0, q[0]):q[0] + 16, max(0, q[1]):q[1] + 16].sum())
                y, x = min(max(0, y), pad.shape[0] - 16), min(max(0, x), pad.shape[1] - 16)
                m[y:y + 16, x:x + 16] = False
                bl.append((x, y))
            if not m.any() and len(bl) < len(best):
                best = bl
    assert len(best) <= most, len(best)
    return [(x - 16 - ox, y - 16 - oy, pad[y:y + 16, x:x + 16]) for x, y in best]


# ------------------------------------------------------------------- friends
# Drawn like Penny, at 8x. Colours keep the athlete layout, so whoever's turn it
# is sits there in their own skin and jersey, with their own head on (tools/heads.py) in their own colours.
SK, SKS, HR, TOP, TOPS, ACC, PT, PTS, WHT, SHO, YE, YES, LG, GR = range(2, 16)
MKEY = {'k': 1, 's': SK, 'S': SKS, 'h': HR, 't': TOP, 'T': TOPS, 'a': ACC, 'p': PT, 'P': PTS, 'w': WHT, 'o': SHO, 'y': YE, 'Y': YES, 'l': LG, 'g': GR, 'x': 0}


class Man(Dog):
    def cell(self):
        a = np.asarray(self.img, np.uint8)
        b = a.reshape(self.h, DS, self.w, DS).swapaxes(1, 2).reshape(self.h, self.w, DS * DS)
        cnt = np.stack([(b == c).sum(-1) for c in range(16)], -1).astype(float)
        solid = cnt[..., 1:].sum(-1) >= DS * DS * .5
        o = np.where(solid, cnt[..., 1:].argmax(-1) + 1, 0).astype(np.uint8)
        m = o > 0
        n = np.zeros_like(m)
        n[1:] |= m[:-1]; n[:-1] |= m[1:]; n[:, 1:] |= m[:, :-1]; n[:, :-1] |= m[:, 1:]
        o[n & ~m] = 1
        for x, y, rows in self.stamps:
            x0, y0 = int(round(x)), int(round(y))
            for j, r in enumerate(rows):
                for i, ch in enumerate(r):
                    if ch != '.' and 0 <= x0 + i < self.w and 0 <= y0 + j < self.h:
                        o[y0 + j, x0 + i] = MKEY[ch]
        return o


CAN = ['kkkkk', 'klwlk', 'kyyYk', 'kywYk', 'kwwlk', 'kyyYk', 'kyyYk', 'kkkkk']
# hands are drawn a pixel at a time: round a can, tipping one, waving, reaching
GRIP = ['.kkkkk.', '.klwlk.', '.kyyYk.', 'kkywYk.', 'kssssk.', 'kSsssSk', 'kssssk.', 'kSsssSk', '.kkkkk.']
SIPS = ['..kkk....', '.kylkkk..', 'kywylssk.', 'kyywsssSk', '.kyyssssk', '..kysssSk', '...kSSSk.', '....kkk..']
WAVE = ['..k.k.k..', '.ksksksk.', '.ksksksk.', '.ksksksk.', 'kkssssSk.', 'ksssssSk.', '.kssssSk.', '..kssSk..']
REACH = ['....kkkk..', '.kkksssskk', 'kssssskssk', 'ksssssskk.', 'ksssssssk.', 'kSSssskkk.', '.kkSSsssk.', '...kkkkk..']
TOAST = ['.kkkkk.', '.klwlk.', '.kyyYk.', 'kkywYk.', 'kssssk.', 'kSsssSk', 'kssssSk', '.kSSSk.', '..kkk..']
MW, MH, MX, MY = 64, 64, 28, 62


def legs(f):
    g = Man(MW, MH, MX, MY)
    p, ps = PT, PTS
    # far leg, then the near one: thigh along the seat, shin hanging
    if f == 1:                                         # ankle on knee
        g.limb(-4, -12, 11, -15, 7.6, 6.2, ps); g.limb(11, -15, 12, -5, 3.6, 3.0, SKS); g.ell(14.2, -2.0, 4.0, 2.0, SHO)
        g.limb(-4, -13, 10, -17.5, 8.0, 6.0, p); g.poly([(-6, -10.5), (4, -12.6), (10, -15.6), (10, -14.4), (3, -10), (-6, -8.6)], ps)
        g.limb(11, -18, 17, -13.4, 3.6, 3.0, SK); g.ell(19, -12.6, 2.4, 3.4, SHO, 20)
        g.stamp(16.4, -14.0, ['w', 'w'])
        return g.cell()
    if f == 0:                                         # feet out in front of him, one over the other
        g.limb(-3, -12, 10, -14, 7.4, 6.0, ps); g.limb(10, -14, 18, -5, 3.8, 3.2, SKS); g.limb(16.4, -6.4, 18.6, -4.4, 3.4, 3.2, LG); g.ell(20.6, -3.0, 3.4, 2.4, SHO, 10)
        g.limb(-5, -12.6, 11, -16, 8.4, 6.8, p); g.poly([(-7, -9.6), (4, -11.4), (13, -14.4), (13, -12.6), (4, -8.8), (-6, -8)], ps)
        g.limb(11.6, -15, 21, -5.4, 4.2, 3.4, SK); g.poly([(10.8, -12.6), (12.4, -13), (20, -4.4), (18.6, -3.8)], SKS)
        g.limb(19, -7.4, 21.4, -5.0, 3.8, 3.6, WHT); g.poly([(20.6, -6.6), (24, -8.0), (26, -6.6), (25.6, -1.6), (23.2, -.6), (20.8, -2.8)], SHO)
        g.stamp(23.0, -7.0, ['w.', '.w'])
        return g.cell()
    g.limb(-3, -12, 10, -15, 7.6, 6.2, ps); g.limb(10, -15, 10, -4, 3.6, 3.0, SKS); g.ell(12.4, -2.2, 3.8, 2.0, SHO)
    g.limb(-5, -12.4, 12.5, -14.6, 8.4, 6.8, p); g.poly([(-7, -9.4), (4, -11.0), (14, -13.0), (14, -11.0), (4, -8.4), (-6, -7.8)], ps)
    g.limb(13.4, -13.4, 14.4, -4.4, 3.9, 3.2, SK)
    g.poly([(14.6, -12), (16.2, -12), (16.2, -4), (14.9, -4)], SKS)
    g.ell(17.0, -2.3, 4.4, 2.1, SHO, 0)
    g.limb(12.6, -5.2, 16.2, -5.0, 1.6, 1.6, WHT)
    return g.cell()


def upper(f, pose):
    """from the lap up. S the shoulder, H the hip: she or he lies along the slats and
    every pose bends from there"""
    g = Man(MW, MH, MX, MY)
    t, ts = TOP, TOPS
    S = {'idle': (-12.6, -30.4), 'sip': (-13.4, -30.2), 'swat0': (-12.4, -30.6), 'swat1': (-7.6, -31.6), 'cheer0': (-9.0, -33.0)}[pose]
    H = (-4.2, -12.6)
    L = math.hypot(H[0] - S[0], H[1] - S[1]); u = ((H[0] - S[0]) / L, (H[1] - S[1]) / L); n = (-u[1] * -1, -u[0])
    P = lambda a, b: (S[0] + u[0] * a + n[0] * b, S[1] + u[1] * a + n[1] * b)      # a down the back, b out in front
    wd = (4.7, 4.2, 4.0)[f]; belly = (1.0, .8, .6)[f]
    # ---- the far arm
    if pose == 'cheer0':
        a, b, c = P(0, 1), (S[0] - 6.4, S[1] - 7), (S[0] - 6.8, S[1] - 14)
        g.limb(*a, *b, 5.0, 4.2, SKS if f == 1 else ts); g.limb(*b, *c, 3.4, 3.0, SKS); g.stamp(c[0] - 4, c[1] - 7, WAVE[:6])
    else:                                              # hand on the lap
        a, b, c = P(2, 4), P(11, 8), (7.0, -18.6)
        g.limb(*a, *b, 4.4, 4.0, SKS if f == 1 else ts); g.limb(*b, *c, 3.4, 2.8, SKS)
    # ---- neck, then the shirt
    N = P(-3.4, 1.6); hx, hy = N[0] + 2.4, N[1] - 7.8
    if pose == 'sip': hx -= 1
    g.limb(*P(1, 1.4), hx - 1, hy + 4, 5.2, 4.8, SKS)
    edge = [P(-2.6, -2.6), P(-3.2, 1.0), P(-1.4, wd - .4), P(4, wd + 1.6), P(9.5, wd + 2 + belly * .8), P(15, wd + 1.6 + belly), P(20.6, wd + .4 + belly * .4), P(22.4, -1), P(21, -5.6), P(12, -5.8), P(3, -wd - .4)]
    g.poly(edge, t); g.ell(*P(1.2, -1.2), 4.6, 4.2, t)
    # shade gathers under the chest, down the front and in the folds at the waist
    g.poly([P(3, wd - 1.2), P(4, wd + 1.6), P(9.5, wd + 2 + belly * .8), P(15, wd + 1.6 + belly), P(20.6, wd + .4 + belly * .4), P(22.4, -1), P(21, -5.6), P(19.2, -4), P(18.6, 1), P(14.6, wd - .8 + belly * .5), P(9, wd - 1.6 + belly * .3)], ts)
    g.limb(*P(16.4, -4.4), *P(17.2, 1.4), 1.0, .8, ts); g.limb(*P(13.2, -4.6), *P(14, -1), .9, .7, ts)
    if f == 1:                                         # a tank top: one strap over a bare shoulder
        g.ell(*P(.4, -1.6), 3.6, 3.4, SK); g.poly([P(-3, 2.2), P(-2.4, 4.4), P(4, 5.0), P(3.4, 1.8)], t); g.poly([P(-3, -.4), P(-3, 1.8), P(3, 1.6), P(2, -.6)], SK)
    if f == 2:                                         # stripes round her
        for q in (3.4, 8.6, 13.8):
            g.poly([P(q, -6.6), P(q + .5, wd + 2), P(q + 2.3, wd + 2.4), P(q + 1.9, -6.6)], ACC)
    if f == 0:                                         # collar
        g.limb(*P(-3.0, -1.6), *P(-1.0, wd - 1.0), 1.5, 1.5, ACC)
    # ---- head: the good chair's is a sprite of its own, pinned to the top of the neck
    up = {'swat0': 8, 'cheer0': 16, 'sip': 13, 'swat1': -5, 'idle': 2}[pose]
    pin = int(round(hx - 1 + MX)), int(round(hy + 5 + MY)), up
    if f:
        g.rot, g.piv = up, (hx - 1, hy + 5)
        if f == 1:                                         # long hair behind
            g.poly([(hx - 7.4, hy - 5), (hx - 1, hy - 7), (hx + .6, hy + 4), (hx - 1.6, hy + 13), (hx - 5, hy + 14.6), (hx - 8.8, hy + 12), (hx - 9, hy + 3)], HR)
        if f == 2:
            g.ell(hx - 7.6, hy + 1.6, 3.6, 3.8, HR)       # a bun, low
        # skull, cheek, chin; the nose breaks the outline
        g.ell(hx - .8, hy - .6, 6.3, 6.5, SK)
        g.poly([(hx - 3, hy + 1), (hx + 5.2, hy - 1.4), (hx + 5.4, hy + 4.6), (hx + 3.0, hy + 7.0), (hx - 1.6, hy + 6.4)], SK)
        g.poly([(hx + 4.4, hy - 1.6), (hx + 8.0, hy + 1.6), (hx + 7.4, hy + 2.8), (hx + 4.8, hy + 2.8)], SK)
        g.poly([(hx - 5.6, hy + 1.6), (hx - 2, hy + 4.8), (hx + 3, hy + 6.4), (hx + 1, hy + 7.4), (hx - 3.4, hy + 6.4)], SKS)
        yell = pose in ('swat0', 'cheer0')
        if f == 1:
            g.poly([(hx - 6.4, hy + 1), (hx - 6, hy - 5), (hx + 3, hy - 5.4), (hx + 5.0, hy - 3), (hx - .6, hy - 2.4), (hx - 3.0, hy + 1.6), (hx - 3.6, hy + 5)], HR)
            g.poly([(hx - 5.4, hy - 4), (hx - 4.6, hy - 9.6), (hx + .4, hy - 11.4), (hx + 4.6, hy - 9), (hx + 5, hy - 4)], YE)     # straw hat
            g.poly([(hx + 1.6, hy - 10.8), (hx + 4.6, hy - 9), (hx + 5, hy - 4), (hx + 2, hy - 4)], YES)
            g.poly([(hx - 5.4, hy - 6), (hx + 5, hy - 6), (hx + 5, hy - 4), (hx - 5.4, hy - 4)], PT)
            g.ell(hx - .2, hy - 3.4, 11.6, 1.8, YE); g.poly([(hx - 10, hy - 2.8), (hx + 10.6, hy - 2.8), (hx + 6, hy - 1.6), (hx - 6, hy - 1.6)], YES)
        if f == 2:
            g.poly([(hx - 6.6, hy + 1.6), (hx - 6.6, hy - 3), (hx - 2.6, hy - 3), (hx - 3, hy + 3)], HR)
            g.poly([(hx - 7.2, hy - 3), (hx - 6, hy - 8), (hx - 1, hy - 10.6), (hx + 4, hy - 8.6), (hx + 6.0, hy - 3)], t)       # toque
            g.poly([(hx + 1.4, hy - 9.6), (hx + 4, hy - 8.6), (hx + 6.0, hy - 3), (hx + 3, hy - 3)], ts)
            g.limb(hx - 6.6, hy - 3.2, hx + 5.2, hy - 3.2, 3.0, 3.0, ACC)
            g.ell(hx - 1.6, hy - 11.6, 2.7, 2.6, ACC)
        # faces, pixel by pixel: brow, eye with a glint, cheek
        ex, ey = hx + .8, hy - 1.8
        if f == 2:
            g.stamp(hx - 1.6, ey, ['kkkkkkkk', '.klkkklk', '.kkk.kk.'])
        elif pose == 'swat0':                              # eyes screwed up
            g.stamp(ex, ey, ['kk..k', '.kkk.', 'kk..k'])
        elif pose == 'cheer0':
            g.stamp(ex, ey + 1, ['.kk.kk', 'k..k..'])
        elif pose == 'sip':
            g.stamp(ex, ey + 1, ['kkk.kk'])
        else:
            g.stamp(ex, ey - 1, ['kkk.kk', 'wkk.kk', 'wkk.wk'] if pose == 'idle' else ['kk..kk', 'wwk.wk', 'wwk.wk'])
        if f == 1 and pose != 'swat0': g.stamp(hx - .4, hy + 2.0, ['aa'])
        if yell:
            g.stamp(hx + 1.6, hy + 3.0, ['kkkkk', 'kwwwk', 'kSSSk', '.kkk.'])
        elif pose == 'swat1':
            g.stamp(hx + 2.4, hy + 4.0, ['kkkk'])
        elif pose == 'sip':
            g.stamp(hx + 4.0, hy + 3.4, ['kk'])
        else:
            g.stamp(hx + 1.6, hy + 3.4, ['k...k', '.kkk.'])
        g.rot = 0
    # ---- the near arm, from the shoulder; where it crosses the shirt it throws a shadow
    A = P(.8, -.8)
    E, D = {'idle': ((-6.0, -20.8), (6.6, -21.6)), 'sip': ((-2.4, -23.6), (hx + 6.4, hy + 9.4)), 'swat0': ((1.4, -33.6), (4.0, -43.6)),
            'swat1': ((3.0, -29.4), (12.4 if f == 2 else 14.4, -31.6 if f == 2 else -32.6)), 'cheer0': ((2.6, -36.6), (5.4, -45.6))}[pose]
    if pose[:4] == 'swat':                             # it's parked on the armrest meanwhile
        g.stamp(6.0, -29.6, CAN)
    was = np.array(g.img); before = len(g.stamps)
    g.limb(A[0] + .6, A[1] + 1.4, *E, 8.6, 7.6, ts); g.limb(E[0], E[1] + .4, D[0], D[1] + .6, 6.0, 5.0, ts)
    now = np.array(g.img)
    g.img.paste(Image.fromarray(np.where((was == t) | (was == ts), now, was).astype(np.uint8)))
    g.limb(*E, *D, 4.4, 3.4, SK)                       # forearm: thick at the elbow, thin at the wrist
    g.limb(E[0] + .4, E[1] + 1.5, D[0], D[1] + 1.2, 1.5, 1.0, SKS)
    if f == 1:
        g.ell(*A, 3.2, 3.0, SK); g.limb(*A, *E, 5.0, 4.0, SK); g.limb(A[0] - 1.2, A[1] + 1.8, E[0] - .6, E[1] + 1.4, 1.2, 1.2, SKS)
    else:
        m = (A[0] + (E[0] - A[0]) * .8, A[1] + (E[1] - A[1]) * .8)
        g.limb(*A, *E, 4.8, 4.4, SK); g.ell(A[0], A[1], 4.2, 4.0, t); g.limb(*A, *m, 7.0, 6.2, t)
        if f == 0:                                     # a cuff, square to the arm
            l_ = math.hypot(E[0] - A[0], E[1] - A[1]); v = ((E[0] - A[0]) / l_, (E[1] - A[1]) / l_); w = (-v[1] * 3.3, v[0] * 3.3)
            g.poly([(m[0] + v[0] * 1.4 + w[0], m[1] + v[1] * 1.4 + w[1]), (m[0] + v[0] * 3.0 + w[0], m[1] + v[1] * 3.0 + w[1]), (m[0] + v[0] * 3.0 - w[0], m[1] + v[1] * 3.0 - w[1]), (m[0] + v[0] * 1.4 - w[0], m[1] + v[1] * 1.4 - w[1])], ACC)
        dx, dy = E[0] - A[0], E[1] - A[1]; l = math.hypot(dx, dy); k = (-dy / l, dx / l) if dx > 0 and -dy < 1e9 else (0, 1)
        k = k if k[1] > 0 else (-k[0], -k[1])
        g.limb(A[0] + k[0] * 2.4, A[1] + k[1] * 2.4, m[0] + k[0] * 2.2, m[1] + k[1] * 2.2, 1.6, 1.4, ts)
    # ---- the hand
    if pose == 'idle': g.stamp(D[0] - 1.6, D[1] - 5.4, GRIP)
    elif pose == 'sip': g.stamp(D[0] - 3.4, D[1] - 5.4, SIPS)
    elif pose == 'swat0': g.stamp(D[0] - 4, D[1] - 6.6, WAVE)
    elif pose == 'swat1': g.stamp(D[0] - 2, D[1] - 4.2, REACH)
    else: g.stamp(D[0] - 3, D[1] - 7.4, TOAST)
    if f: return g.cell()
    # what's nearer than the head: the arm (as a cell of its own, for its shape) and what it holds
    arm = Man(MW, MH, MX, MY)
    arm.limb(*A, *E, 7.0, 4.4, SK); arm.limb(*E, *D, 4.4, 3.4, SK); arm.stamps = g.stamps[before:]
    return g.cell(), arm.cell() > 0, pin


FNAMES = ['idle', 'sip', 'swat0', 'swat1', 'cheer0']
# One palette between the three of them, so that the head in the good chair can have one to itself. Whoever's
# up: 2, 3 their skin, 5 6 7 their jersey (player_palette). The rest is everybody's
FRIENDS = ['#000000', '#281830', '#f8c090', '#c87860', '#b87050', '#e02818', '#901010', '#f8f8f8', '#2888a8', '#184868', '#f8f0d8',
           '#e84870', '#f8c848', '#c86828', '#d0d8e0', '#904058']
FPAL = [hexrgb(c) for c in FRIENDS]
#        -  ink sk sks hr top tops acc pt pts wht sho ye yes lg gr
FMAP = [[0, 1, 2, 3, 1, 5, 6, 7, 8, 9, 10, 9, 12, 13, 14, 9],
        [0, 1, 4, 15, 1, 10, 14, 10, 11, 15, 10, 12, 12, 13, 14, 9],
        [0, 1, 2, 3, 13, 8, 9, 10, 10, 14, 10, 15, 12, 13, 14, 9]]
# their heads, by pose
_H = dict(s=7.4, sun=(-.55, .66, .52))
LOOKS = {'idle': dict(yaw=44), 'sip': dict(yaw=58, face='happy'), 'swat0': dict(yaw=40, face='yell'), 'swat1': dict(yaw=52, face='gulp'), 'cheer0': dict(yaw=40, face='laugh')}
HEAD_AT = 480                       # OBJ tiles: eight blocks


def head_pose(n):
    from heads import Pose
    return Pose(turn=-upper(0, n)[2][2], size=48, **LOOKS[n], **_H)


def layers(a, f, h):
    """A line only holds so many sprites. So the blocks in front of the head bring along whatever else is in them that
    next to nobody's head comes near, they sit where that leaves the fewest behind it, and a last few pixels aren't worth
    a block of their own: under most people's chins they go, or they come to the front as well"""
    at = [(x, y) for x, y, _ in cover(f, 0, 0, 3)]
    best = None
    for move in itertools.product(itertools.product(range(-3, 4), repeat=2), repeat=len(at)):
        box = np.zeros(f.shape, bool)
        for (x, y), (dx, dy) in zip(at, move):
            box[max(0, y + dy):y + dy + 16, max(0, x + dx):x + dx + 16] = True
        if (f > 0)[~box].any():
            continue
        g = np.where(box & (h <= 4) & (a > 0), a, f)
        b = np.where(g > 0, 0, a)
        for x, y, q in cover(b, 0, 0, 8) if b.any() else ():
            k = np.zeros(f.shape, bool)
            k[max(0, y):y + 16, max(0, x):x + 16] = True
            k &= b > 0
            if k.sum() < 60:
                v = k & (h < 18) & box                           # (two or three pixels of an outline aren't, either)
                if (k & (h < 18) & ~box).sum() <= 2:
                    g[v], b[k] = b[v], 0
        bl = [y for _, y, _ in cover(b, 0, 0, 8)] if b.any() else []
        fr = [y for _, y, _ in cover(g, 0, 0, 3)]
        n = [sum(y <= l < y + 16 for y in bl + fr) for l in range(MH)]
        cost = max(n), sum(v * v for v in n), len(bl), sum(abs(v) for q in move for v in q)
        if best is None or cost < best[0]:
            best = cost, b, g
    return best[1:]


def seat_cells():
    """the good chair, by pose: what's behind the head, what's in front of it, where the neck's pin is; everybody's heads"""
    import heads
    m = np.array(FMAP[0], np.uint8)
    faces = heads.render([(i, head_pose(n)) for i in range(heads.N) for n in FNAMES])
    r = {}
    for n in FNAMES:
        c, arm, (px, py, _) = upper(0, n)
        h = np.zeros((MH + 48, MW + 48), int)                    # how many people's heads get here
        h[py:py + 48, px:px + 48] = sum(faces[i, head_pose(n)] > 0 for i in range(heads.N))
        h = h[24:-24, 24:-24]
        f = np.where(arm & (h > 0), m[c], 0)
        a, f = layers(np.where((f > 0) | (h == heads.N), 0, m[c]), f, h)
        r[n] = a, f, (px, py)
    return r, faces


def friend_cells():
    """[friend][pose] -> 64x64 cells facing right, feet centre at (MX, MY): what's in front of a loose head, the rest, the legs"""
    good, faces = seat_cells()
    m = [np.array(q, np.uint8) for q in FMAP]
    return [[[good[n][1], good[n][0], m[0][legs(0)]] for n in FNAMES]] + [
        [[np.zeros((MH, MW), np.uint8), m[f][upper(f, n)], m[f][legs(f)]] for n in FNAMES] for f in (1, 2)], good, faces


# ------------------------------------------------------------------ bugs, bits
FX = ['#000000', '#281830', '#30b0a0', '#c0e0f0', '#f8f8f0', '#f8c048', '#c07028', '#f8e070', '#e03048',
      '#f87840', '#88c848', '#3890c8', '#f88898', '#983048', '#e8c89c', '#b89078']
KEY = {'k': 1, 'd': 2, 'w': 3, 'W': 4, 'g': 5, 'G': 6, 'y': 7, 'r': 8, 'o': 9, 'n': 10, 'b': 11, 'p': 12, 'B': 13, 't': 14, 'e': 14, 'q': 15}
# the ones too far off to eat: a speck and a flicker
FLY = [['........', '...ww...', '..wWw...', '..kk....', '.kkkk...', '..kk....', '........', '........'],
       ['........', '........', '........', '.wkkw...', 'wkkkkw..', '..kk....', '........', '........']]
NUMS = {k: v.split() for k, v in {
    '0': '.###. ##.## ##.## ##.## ##.## .###.',
    '1': '.##.. ###.. .##.. .##.. .##.. ####.',
    '2': '####. ...## ..##. .##.. ##... #####',
    '3': '####. ...## .###. ...## ...## ####.',
    '4': '##.## ##.## ##### ...## ...## ...##',
    '5': '##### ##... ####. ...## ...## ####.',
    '6': '.###. ##... ####. ##.## ##.## .###.',
    '7': '##### ...## ..##. ..##. .##.. .##..',
    '8': '.###. ##.## .###. ##.## ##.## .###.',
    '9': '.###. ##.## ##.## .#### ...## .###.'}.items()}
HEART8 = ['.kk.kk..', 'krrkrrk.', 'krWrrrk.', 'krrrrrk.', '.krrrk..', '..krk...', '...k....', '........']
ZZ = ['........', 'kkkkkk..', 'kWWWWk..', 'kkkWkk..', '.kWkkk..', 'kWWWWk..', 'kkkkkk..', '........']
NOTE = ['...kkk..', '...kbbk.', '...kbkbk', '...kbk..', '.kkkbk..', 'kbbbbk..', 'kbbbk...', '.kkk....']
BANG = ['..kkk...', '..kWk...', '..kWk...', '..kWk...', '..kkk...', '..kWk...', '..kkk...', '........']
ARROW = ['...kk...', '..kok...', '.kook...', 'kooooook', 'kooooook', '.kook...', '..kok...', '...kk...']
HOTDOG = ['................', '...kkkkkkkkkk...', '..kttttttttttk..', '.kkrryrryrryrkk.', 'krrryrryrryrrrrk', '.kkkkkkkkkkkkkk.', '..kttttttttttk..', '...kkkkkkkkkk...']
LETS = {'C': ['.###', '#...', '#...', '#...', '.###'], 'H': ['#..#', '#..#', '####', '#..#', '#..#'], 'O': ['.##.', '#..#', '#..#', '#..#', '.##.'],
        'M': ['#...#', '##.##', '#.#.#', '#...#', '#...#'], 'P': ['###.', '#..#', '###.', '#...', '#...'], '!': ['#', '#', '#', '.', '#']}


FLX, FLY_ = 386, 131                                 # where the fire's 16 x 24 stands in the yard
NFLAME = 7


def campfire():
    """a small evening fire: NFLAME frames that come round without a seam. It stands behind the two logs, so its foot is
    whatever their top edges leave of it (no flat bottom), and a shred or two gets away from the tips"""
    n, w, h = NFLAME, 16, 24
    c = Cv(); fx, fy = 394, 158
    for a, b in (((fx - 17, fy - 5), (fx + 8, fy + 1)), ((fx + 18, fy - 6), (fx - 7, fy + 1))): c.line((a, b), WOOD[0], 5)
    wood = c.a[FLY_:FLY_ + h, FLX:FLX + w, 3] > 0
    front = np.logical_or.accumulate(wood, 0)                           # a log, and all that's below it
    g = np.random.default_rng(4); t1, t2 = g.uniform(0, 1, (8, 12)), g.uniform(0, 1, (12, 16))
    yy, xx = np.mgrid[0:h, 0:w].astype(float)

    def noise(t, x, y, cx, cy):
        u, v = x / cx, y / cy; x0, y0 = np.floor(u).astype(int), np.floor(v).astype(int); fu, fv = u - x0, v - y0
        fu, fv = fu * fu * (3 - 2 * fu), fv * fv * (3 - 2 * fv); q = lambda a, b: t[a % t.shape[0], b % t.shape[1]]
        return (q(y0, x0) * (1 - fu) + q(y0, x0 + 1) * fu) * (1 - fv) + (q(y0 + 1, x0) * (1 - fu) + q(y0 + 1, x0 + 1) * fu) * fv
    o = []
    for k in range(n):
        up = 27 - yy; ph = math.tau * k / n
        nz = noise(t1, xx + 44, yy + 2 + k * 48 / n, 5, 6) * .6 + noise(t2, xx + 84, yy + 2 + 2 * k * 48 / n, 3.2, 8) * .4
        heat = np.zeros((h, w))
        for tx, wide, tall, p, sp in ((0, 6.4, 23, 0, 1), (-4.9, 3.5, 15, 2.1, 2), (5.0, 3.4, 16, 4.2, 1), (1.6, 4.4, 19, 1.2, 2)):
            t = np.clip(up / (tall * (1 + .14 * math.sin(ph * sp + p))), 0, 1.3)       # each tongue in its own time
            dx = np.abs(xx - 7.5 - tx - np.sin(ph + up / 7 + p) * 2.6 * t ** 1.3) / (wide * np.clip(1 - t, 0, 1) ** .7 * (1 + .3 * np.sin(np.clip(t, 0, 1) * math.pi)) + .01)
            heat = np.maximum(heat, np.where((t < 1) & (dx < 1.25), 1.24 - .9 * dx ** 1.6 - t * .62 + (nz - .5) * (.3 + .9 * t), 0))
        f = np.zeros((h, w), np.uint8)
        for lim, c in ((.30, 8), (.52, 9), (.72, 5), (.90, 7), (1.10, 4)): f[heat > lim] = c
        f[front] = 0
        m = f > 0; nb = sum(np.roll(np.roll(m, a, 0), b, 1).astype(int) for a in (-1, 0, 1) for b in (-1, 0, 1)) - m
        f[m & (nb < 2)] = 0
        o.append(f)
    return o


def fire_block(f):
    """a frame as its 24 x 16 of tiles: the lower 16 x 16, then the two tips above it"""
    o = np.zeros((16, 24), np.uint8)
    o[:, :16] = f[8:]; o[:8, 16:] = f[:8, :8]; o[8:, 16:] = f[:8, 8:]
    return o


def firelight():
    """its light: beside the flames, and a row lower between the logs. The left half of each (they're put up mirrored), in three
    steps that let go of a pixel at a time. (No wider than this: these are the busiest lines in the game)"""
    q = np.zeros((8, 16), np.uint8)
    for y in range(8):
        for x in range(8):
            odd = (x + y) % 2
            r = math.hypot((x - 15.5) / 16, (y - 6.5) / 7.5)
            q[y, x] = 3 if r < .62 or r < .70 and odd else 4 if r < .84 or r < 1 and odd else 0
            r = math.hypot((x - 7.5) / 8.5, y / 7.5)
            q[y, x + 8] = 3 if r < .3 or r < .5 and odd else 4 if r < .7 or r < .95 and odd else 0
    return q


def fx_sheet():
    """128x48 of 8x8 and 16x16 sprites; returns (index image, {name: (tile, size)})"""
    im = Image.new('P', (128, 48), 0)
    d = ImageDraw.Draw(im)
    at = {}

    def put(rows, x, y):
        for j, r in enumerate(rows):
            for i, c in enumerate(r):
                if c in KEY:
                    im.putpixel((x + i, y + j), KEY[c])

    def name(n, x, y, s):
        at[n] = (y // 8 * 16 + x // 8, s)

    def outl(x, y, w, h):
        a = np.array(im.crop((x, y, x + w, y + h)))
        m = a > 0
        n = np.zeros_like(m)
        n[1:] |= m[:-1]; n[:-1] |= m[1:]; n[:, 1:] |= m[:, :-1]; n[:, :-1] |= m[:, 1:]
        a[n & ~m] = 1
        t = Image.new('P', (w, h)); t.putdata(a.reshape(-1).tolist()); im.paste(t, (x, y))
    # row 0-1: 16x16
    # clack: a star that pops where the teeth meet
    for i, (r0, r1, c) in enumerate(((2, 7.5, (4, 7)), (4.5, 7.8, (7, 9)))):
        x, y = 64 + i * 16 + 7.5, 7.5
        for k in range(8):
            t = k * math.tau / 8 + .2
            rr = r1 if k % 2 == 0 else r1 * .72
            p = [(x + math.cos(t - .22) * r0, y + math.sin(t - .22) * r0), (x + math.cos(t) * rr, y + math.sin(t) * rr), (x + math.cos(t + .22) * r0, y + math.sin(t + .22) * r0)]
            d.polygon(p, fill=c[0] if k % 2 == 0 else c[1])
        if i == 0:
            d.ellipse([x - 2.5, y - 2.5, x + 2.5, y + 2.5], fill=4)
        name('clack%d' % i, 64 + i * 16, 0, 1)
    for i in range(2):                                   # frisbee, wobbling
        x, y = 96 + i * 16, 0
        d.ellipse([x + 1, y + 4 + i, x + 14, y + 10 - i], fill=8, outline=1)
        d.ellipse([x + 4, y + 5 + i, x + 11, y + 7], fill=9 if i == 0 else 4)
        name('fris%d' % i, x, y, 1)
    # row 2-3: the fire's place (its first frame; the rest are sent up as they come), its light, hot dogs, CHOMP!
    im.paste(Image.fromarray(fire_block(campfire()[0]), 'P'), (0, 16))
    at['fire'] = 32, 1
    d.ellipse([48, 22, 63, 29], fill=4, outline=1)
    d.line([51, 27, 60, 27], fill=3)
    put(HOTDOG[1:], 48, 17)
    name('plate', 48, 16, 1)
    put(HOTDOG, 64, 16)
    name('dog', 64, 16, 1)
    x = 81
    for ch in 'CHOMP!':
        for j, r in enumerate(LETS[ch]):
            for i, c in enumerate(r):
                if c == '#':
                    y = 18 + j * 2 + (1 if ch in 'HMP' else 0)
                    d.rectangle([x + i * 1.5, y, x + i * 1.5 + 1, y + 1], fill=7 if j < 2 else 9 if j < 4 else 8)
        x += int(len(LETS[ch][0]) * 1.5) + 2
    outl(80, 16, 48, 16)
    for i in range(3):
        name('chomp%d' % i, 80 + i * 16, 16, 1)
    # row 4: 8x8s
    for i, (n, r) in enumerate([('fly0', FLY[0]), ('fly1', FLY[1]), ('heart', HEART8), ('zz', ZZ), ('note', NOTE), ('bang', BANG), ('arrow', ARROW)]):
        put(r, i * 8, 32); name(n, i * 8, 32, 0)
    for i, r in enumerate((['..WWW...', '.WWWWe..', 'WWWWee.W', 'WWWeeeWW', '.eeeeWWe', '..qqqeeq', '...qqq..', '........'],
                           ['...We...', '.W..eee.', 'WWe..e..', '.eq...We', '......eq', '..We.qq.', '..eq....', '........'],
                           ['........', '..e.....', '.....e..', '........', '.e....q.', '...q....', '........', '........'])):   # dust
        put(r, 56 + i * 8, 32); name('dust%d' % i, 56 + i * 8, 32, 0)
    for i, (n, r) in enumerate((('spark0', ['...y....', '...y....', '..yWy...', 'yyWWWyy.', '..yWy...', '...y....', '...y....']),
                                ('spark1', ['........', '........', '...y....', '..yWy...', '...y....']),
                                ('wing', ['........', '..wk....', '.wWwk...', '..w.....']), ('crumb', ['........', '...k....', '..kdk...', '...k....']),
                                ('drop', ['...b....', '..bwb...', '.bwbbb..', '.bbbbb..', '..bbb...']),
                                ('buzz', ['........', '.y...y..', '..y.y...', '........', '..y.y...', '.y...y..']))):
        put(r, 80 + i * 8, 32); name(n, 80 + i * 8, 32, 0)
    # row 5: digits, +, confetti
    for i in range(10):
        x = i * 8
        for j, r in enumerate(NUMS[str(i)]):
            for k, c in enumerate(r):
                if c == '#':
                    im.putpixel((x + 1 + k, 41 + j), 4 if j < 3 else 7 if j < 5 else 5)
        outl(x, 40, 8, 8)
        name('num%d' % i, x, 40, 0)
    put(['...W....', '...W....', '.WWWWW..', '...y....', '...y....'], 80, 41); outl(80, 40, 8, 8); name('plus', 80, 40, 0)
    for i, c in enumerate((8, 7, 11, 10)):
        d.rectangle([98 + i * 8, 42, 100 + i * 8, 45], fill=c); name('conf%d' % i, 96 + i * 8, 40, 0)
    return im, at

# ---- the bugs. Four of them, and no two share an outline: the black fly is a small black
# hump with pale wings, the skeeter all legs and nose, the deer fly a gold arrowhead,
# and the wasp is twice as long as any of them, pinched in the middle, tail down.
# (black on a black dog: it's the wings, and the glint on its back, you chomp at)
BFLY = ["""
................
................
...wWWw.........
...wWWWWw.......
....wWWWWw......
.....wwWWwkk....
.......wwkwkk...
....kkkkkkkkkk..
...kkwkkkkkkkrr.
...kkkkkkkkkkrr.
....kkkkkkkkkk..
......kk.k.kk...
.....k..k...k...
................
................
................""", """
................
................
................
................
................
..........kk....
..wwwwww.kwkk...
.wWWWWWWwkkkkk..
..wwWWWwkkkkkrr.
...kkkkkkkkkkrr.
....kkkkkkkkkk..
......kk.k.kk...
......k..k..k...
................
................
................""", """
................
................
................
.....k..k..k....
......k.k.k.....
....kkkkkkkkk...
...kkkkkkkkkkrk.
...kkwkkkkkkkkr.
....kkkkkkkkkrk.
.......kkwkkk...
.wwwww..kkk.....
wWWWWWWww.......
.wwwwwww........
................
................
................"""]
SKEET = ["""
................
.wwww...........
..wWWww.........
...wWWWww.......
....wwWWWw......
......wwWwkk....
..kk...kkBBBk...
.k..kkkBBkkBkrr.
k...kBBkk..kkrWk
...kBBk.k.k.k.kk
..kBBk.k..k..k.k
.kBkk..k...k..kk
.kkk..k....k...k
......k....k...k
.......k..k.....
................""", """
................
................
................
................
wwwwww..........
.wWWWWwww.kk....
..wwWWWWWkBBk...
.kkkwwwwBBkBkrr.
k...kBBkk..kkrWk
...kBBk.k.k.k.kk
..kBBk.k..k..k.k
.kBkk.k...k..kk.
.kkk..k....k...k
.....k.....k...k
......k...k.....
................"""]
# bottle green with gold eyes: nothing on her is yellow and black
DEERF = ["""
................
.wWWk...........
.wWWWkk.........
..WWWWkkW.......
..wWWWWkkWk.....
...WkkWWWkWWk...
...wWkkkWWWWkk..
....wWWkkWWknnk.
.kkkkkwWWkknnnny
kbnnbkkkkknnnnyy
kbbnkbnnknnnnyyW
.kkbkkbbkkbnnyyy
...kkkkkkkkbkkyk
......k.kk.kk...
.....k..k..k....
................""", """
................
................
................
................
................
.wWWWkkkkk......
wWWWWWWkkkWkk...
wWWkkkWWWWkWnkk.
.kkkkkkkkWWknnny
kbnnbkkkkknnnnyy
kbbnkbnnknnnnyyW
.kkbkkbbkkbnnyyy
...kkkkkkkkbkkyk
......k.kk.kk...
......k.k...k...
................"""]
# 32 wide: abdomen left, head right
WASP = ["""
.........wwww...................
.......wwWWWWww.................
......wWWWWWWWWww...............
.......wwWWWWWWWWww.............
.........wwWWWWWWWww....kk..kk..
............wwWWWWwwkk.k..kk....
...............wwwkkkkkkk.......
...kkkkk.........kkggkkyykk.....
..kyykkyyk......kkgggkkkkyyk....
.kkyykkyyykk..kkkkkgkkkWkkyk....
kGkkyykkyykkkkkk.kkkkkkkkkyyk...
kkGkkgykkgyk......kGk.kkGyyGk...
.kkkGkkgGkk.......k.k..kkkkk....
kk.kkkkkk........k..k.k..k......
k................k..k.k..k......
..................k.k..k........""", """
................................
................................
................................
..wwwwwwww......................
.wWWWWWWWWWwww..........kk..kk..
..wwwWWWWWWWWWwww...kk.k..kk....
.....wwwWWWWWWWWwwkkkkkkk.......
...kkkkkwwwwwwwwwkkggkkyykk.....
..kyykkyyk......kkgggkkkkyyk....
.kkyykkyyykk..kkkkkgkkkWkkyk....
kGkkyykkyykkkkkk.kkkkkkkkkyyk...
kkGkkgykkgyk......kGk.kkGyyGk...
.kkkGkkgGkk.......k.k..kkkkk....
kk.kkkkkk........k..k.k..k......
k................k..k.k..k......
.................k..k..k........"""]


def boss(wing):
    """the mother of them all: 48 x 32, drawn like Penny and boiled down"""
    g = Man(48, 32, 24, 17)
    K, D, LW, WH, RD, OR, PK, BR = 1, 2, 3, 4, 8, 9, 12, 13
    # wings first
    if wing == 0:
        g.poly([(2, -7), (-6, -14), (-15, -16), (-19, -13), (-15, -8), (-6, -5)], LW)
        g.poly([(0, -8), (-6, -13), (-13, -14.4), (-15, -12), (-11, -9), (-5, -7)], WH)
        g.limb(1, -7, -14, -12, .7, .7, LW)
    else:
        g.poly([(3, -7), (-8, -11), (-19, -9), (-23, -5), (-18, -2), (-6, -3)], LW)
        g.poly([(0, -7), (-8, -9.4), (-17, -7.6), (-19, -5), (-14, -4), (-5, -5)], WH)
        g.limb(1, -6, -18, -6, .7, .7, LW)
    # legs, hairy ones
    for a, b, c, d, e in ((-6, 6, -9, 11, -7), (0, 6, -1, 12, 2), (7, 5, 9, 11, 12)):
        g.limb(a, b, c, d - 1, 1.6, 1.3, K); g.limb(c, d - 1, e, 14, 1.2, 1, K)
    # abdomen: fat, banded, a sheen along the top
    g.ell(-10.5, 2.4, 11.4, 7.4, K, 8)
    g.ell(-11.4, -.8, 8.6, 3.2, D, 10)
    for x in (-16.4, -11.4, -6.4): g.poly([(x, -6), (x + 1.7, -6), (x + .9, 3), (x - .9, 3)], K)
    for x in (-13.8, -8.8): g.limb(x, -2.9, x + .9, -3.0, 1.1, 1.1, LW)
    # thorax: the hump
    g.ell(3, -1.6, 8.8, 8.2, K); g.ell(1.6, -4.4, 5.6, 3.6, D, 14); g.limb(-1.6, -6.6, 2.4, -7.2, 1.2, 1.2, LW)
    # head: mostly eye
    g.ell(13.4, 1.6, 6.4, 7.0, K); g.ell(14.2, .2, 5.4, 5.6, RD, -14)
    g.ell(13, 3.6, 3.9, 1.9, 13, -14); g.ell(15.4, -2.2, 2.7, 2.0, OR); g.ell(16.4, -2.8, 1.2, 1.0, WH)
    g.limb(14.6, 7.6, 16.8, 12.6, 2.2, 1.2, K); g.limb(12.4, -5.8, 17, -9, .8, .7, K)
    c = g.cell()
    # brows: she's not happy
    for x, y in ((34, 11), (35, 11), (36, 12), (37, 12), (38, 13), (39, 13)): c[y, x] = 1
    return c


def bug_sheet():
    """128x96: OBJ tiles 320 up. Returns (index array, {name: tile})"""
    a = np.zeros((96, 128), np.uint8)
    at = {}

    def art(rows):
        r = rows.strip('\n').split('\n')
        assert len({len(q) for q in r}) == 1, r
        return np.array([[KEY.get(c, 0) for c in q] for q in r], np.uint8)

    def put(n, cx, cy, b):
        a[cy * 16:cy * 16 + b.shape[0], cx * 16:cx * 16 + b.shape[1]] = b
        at[n] = cy * 32 + cx * 2
    for i, r in enumerate(BFLY): put('bfly%d' % i, i, 0, art(r))
    for i, r in enumerate(SKEET): put('skeet%d' % i, 3 + i, 0, art(r))
    for i, r in enumerate(DEERF): put('deerf%d' % i, 5 + i, 0, art(r))
    for i, r in enumerate(WASP): put('wasp%d' % i, i * 2, 1, art(r))
    for i in range(2): put('boss%d' % i, i * 3, 2, boss(i))
    # the bite, a quarter of it at a time (the other three are this one turned over)
    for i in range(3):
        q = np.zeros((16, 16), np.uint8)
        for y in range(16):
            for x in range(16):
                dx, dy = 15.5 - x, 15.5 - y; r = math.hypot(dx, dy); t = math.atan2(dy, dx) / (math.pi / 2)
                ray = abs((t * 3 + .5) % 1 - .5) * 2     # 0 on a ray
                if i == 0:
                    e = 5.5 + 8.5 * (1 - ray) ** 2
                    if r < e: q[y, x] = 4 if r < e * .62 else 7 if r < e * .84 else 9
                elif i == 1:
                    e = 8 + 7.6 * (1 - ray) ** 2; f = 6 + 2.5 * (1 - ray)
                    if f < r < e: q[y, x] = 4 if ray < .22 else 7 if r > e - 2.2 else 9
                elif 11 + 1.5 * ray < r < 15.4 and ray < .34: q[y, x] = 7 if r > 13 else 9
        put('bite%d' % i, 4 + i, 1, q)
    # the fire's light, light round a bulb, and the sign that says something's coming
    put('glow', 7, 1, firelight())
    q = np.zeros((8, 8), np.uint8)
    for y in range(8):
        for x in range(8):
            r = math.hypot(x - 3.5, y - 3.5)
            q[y, x] = 1 if r < 2.2 else 2 if r < 4.2 else 0
    a[72:80, 0:8] = q
    at['halo'] = 144
    put('sign', 6, 2, art("""
.....kkkkkk.....
....kkyyyykk....
....kyyyyygk....
...kkyykkygkk...
...kyyykkyygk...
..kkyyykkyygkk..
..kyyyykkyyygk..
.kkyyyykkyyygkk.
.kyyyyykkyyyygk.
kkyyyyykkyyyygkk
kyyyyyyyyyyyyygk
kyyyyyykkyyyyygk
kyyyyyykkyyyyygk
kggggggggggggGGk
kkGGGGGGGGGGGGkk
.kkkkkkkkkkkkkk."""))
    # which way the next swarm is: big enough to see without looking for it
    put('point', 7, 0, art("""
.......kkk......
.......kykk.....
.......kyykk....
.......kyyykk...
.kkkkkkkyyyykk..
kkyyyyyyyyyyykk.
kyooooooooooookk
kooooooooooooork
koooooooooooorrk
krrrrrrrrrrrrrkk
kkrrrrrrrrrrrkk.
.kkkkkkkrrrrkk..
.......krrrkk...
.......krrkk....
.......krkk.....
.......kkk......"""))
    # what's lost: white on a red tab, so it reads on the sunset, the chairs and the dog alike. A
    # digit is six wide and they sit edge to edge; '-' has the tab's left end, '|' is its right
    for i, ch in enumerate('0123456789-|'):
        im = np.zeros((8, 8), np.uint8)
        im[0:7, 0:6] = 8
        im[7, 0:6] = 13
        if ch == '|':
            im[:, 1:] = 0
            im[1:7, 1] = 1
        elif ch == '-':
            im[:, 0] = 0
            im[1:7, 0] = 1
            im[3:5, 2:5] = 4
        else:
            for j, r in enumerate(NUMS[ch]):
                for k, c in enumerate(r):
                    if c == '#': im[1 + j, 1 + k] = 4
        a[64 + i // 16 * 8:72 + i // 16 * 8, i * 8:i * 8 + 8] = im
        at['red%d' % i] = 128 + i
    return a, at


# ------------------------------------------------------------------- export
T_FX, T_FRIEND, T_BUG = 64, 160, 320                 # OBJ tile numbers (0-63: Penny, streamed, and her tail)


def planar(a):
    """[h, w] index image (multiples of 8) -> 4bpp tiles, row major"""
    from snes import tile_bytes
    o = bytearray()
    for y in range(0, a.shape[0], 8):
        for x in range(0, a.shape[1], 8):
            o += tile_bytes([int(v) for v in a[y:y + 8, x:x + 8].reshape(-1)], 4)
    return bytes(o)


def s8(v):
    v = int(round(v))
    assert -128 <= v < 128, v
    return '$%02X' % (v & 255)


def recs(bl):
    """a sprite block: x, x when she faces left, y, tile"""
    return ['    .word %d, %d, %d, %d' % (dx & 0xFFFF, (-dx - 16) & 0xFFFF, dy & 0xFFFF, t) for dx, dy, t in bl]


def pack_penny():
    """every pose as 16x16 blocks: top halves then bottom halves, so two DMAs
    fill two rows of OBJ tiles. Tables: data address, blocks, anchors, offsets"""
    data = bytearray()
    asm = []

    def blocks(bl):
        a = len(data)
        data.extend(planar(np.concatenate([b[2] for b in bl], 1)))
        return a
    B, Hd = all_bodies(), all_heads()
    asm.append('; body frames: .addr data, .byte blocks, head x, y, tail x, y (from her feet), then x, mirrored x, y, tile a block')
    asm.append('bf_table: .addr ' + ', '.join('bf_' + n for n in B))
    for i, (n, (c, hj, tr)) in enumerate(B.items()):
        bl = cover(c, 30, 44, 8)
        a = blocks(bl)
        hj, tr = hj or (0, 0), tr or (-128, 0)       # tail x $80: no tail, no head
        asm.append('BF_%s = %d' % (n.upper(), i * 2))
        asm.append('bf_%s: .addr penny_frames+%d\n    .byte %d, %s, %s, %s, %s' % (n, a, len(bl), s8(hj[0]), s8(hj[1]), s8(tr[0]), s8(tr[1])))
        asm += recs((b[0], b[1], k * 2) for k, b in enumerate(bl))
    asm.append('; head frames: .addr data, .byte blocks, mouth x, y (from the neck joint), then blocks')
    asm.append('hf_table: .addr ' + ', '.join('hf_' + n for n in Hd))
    for i, (n, (c, pv)) in enumerate(Hd.items()):
        bl = cover(c, pv[0], pv[1], 4)
        a = blocks(bl)
        t = math.radians(HEADS[n].get('tilt', 0)) if n in HEADS else 0
        mx, my = 14 * math.cos(t) + 3.6, -14 * math.sin(t) - 3.0
        asm.append('HF_%s = %d' % (n.upper(), i * 2))
        asm.append('hf_%s: .addr penny_frames+%d\n    .byte %d, %s, %s' % (n, a, len(bl), s8(mx), s8(my)))
        asm += recs((b[0], b[1], 32 + k * 2) for k, b in enumerate(bl))
    return bytes(data), asm


def pack_friends():
    """head and arms are streamed like Penny's frames, one row of OBJ tiles a
    friend; the legs stay put on the row after (the last blocks in the slots left over)"""
    data, asm, names = bytearray(), [], []
    row = np.zeros((16, 128), np.uint8)
    spare = [np.zeros((16, 16), np.uint8)]               # (the good chair's row is full)
    lg = []
    cells, good, faces = friend_cells()
    front = []
    for f, poses in enumerate(cells):
        for n, layers in zip(FNAMES, poses):
            nr = cover(layers[0], MX, MY, 3) if layers[0].any() else []
            bl = nr + cover(layers[1], MX, MY, (7 if f else 8) - len(nr))
            front.append(len(nr))
            names.append('fr_%d_%s' % (f, n))
            asm.append('%s: .addr FR_WRAM+%d\n    .word %d' % (names[-1], len(data), len(bl)))
            data.extend(planar(np.concatenate([b[2] for b in bl], 1)))
            asm += recs((x, y, k * 2) for k, (x, y, _) in enumerate(bl))
        pc = []
        for x, y, b in cover(poses[0][2], MX, MY, 4):
            k = sum(map(len, lg)) + len(pc)
            if k < 8:
                row[:, k * 16:k * 16 + 16] = b
                pc.append((x, y, T_FRIEND + 96 + k * 2))
            else:
                pc.append((x, y, T_FRIEND + 14 + 32 * len(spare)))
                spare.append(b)
                assert len(spare) < 4
        lg.append(pc)
    asm.insert(0, '; friends: .addr data, .word blocks, then x, mirrored x, y, tile (from their row). Five poses each: idle, sip, swat, swat, cheer')
    asm.insert(1, 'fr_table: .addr ' + ', '.join(names))
    asm.append('fl_table: .addr fl_0, fl_1, fl_2')
    asm.append('; the good chair, by pose: blocks in front of the head, and the pin of the neck from their feet')
    asm.append('fr_front: .word ' + ', '.join(map(str, front[:5])))
    asm.append('fr_pinx: .word ' + ', '.join(str(good[n][2][0] - MX & 0xFFFF) for n in FNAMES))
    asm.append('fr_piny: .word ' + ', '.join(str(good[n][2][1] - MY & 0xFFFF) for n in FNAMES))
    asm += pack_heads(faces)
    for f, pc in enumerate(lg):
        asm.append('fl_%d: .word %d' % (f, len(pc)))
        asm += recs(pc)
    # her shadow: long on the ground, short when she's up
    sh = np.zeros((16, 64), np.uint8)
    for x0, rx, ry in ((16, 14.5, 3.4), (48, 9, 2.4)):
        for y in range(16):
            for x in range(-16, 16):
                if ((x + .5) / rx) ** 2 + ((y - 7.5) / ry) ** 2 <= 1:
                    sh[y, x0 + x] = 1
    # her wake in zoomies, thick to thin: three pieces laid along the way she came
    wake = np.zeros((16, 48), np.uint8)
    for x in range(48):
        u = x / 47                                      # 1 at her rump
        for y0, w, c, c2, cut in ((3.6, 3.6, 9, 5, .30), (8.2, 6.0, 5, 7, 0), (12.6, 3.4, 9, 5, .46)):
            h = w * max(0, (u - cut) / (1 - cut)) ** .62 * min(1, (1.03 - u) * 5) ** .5   # round at her end
            yc = y0 + 1.1 * math.sin(x * .19 + y0)
            for y in range(16):
                if abs(y - yc) < h / 2 and not (u < .42 and (x + int(y0) * 3) % 11 < 2):
                    wake[y, x] = 4 if h > 4.6 and abs(y - yc + .4) < .8 and u > .7 else c2 if y < yc + .2 else c
    sh = np.concatenate([sh, wake], 1)
    return bytes(data), planar(row) + b''.join(planar(b) for b in (spare + [np.zeros((16, 16), np.uint8)] * 3)[:3]) + planar(sh), asm, len(data) // 128


def pack_heads(faces):
    """everybody's heads for the good chair, straight from ROM: how many blocks, where each goes (off the pin), the top halves, the bottoms"""
    blobs = []
    for i in range(len(faces) // len(FNAMES)):
        for k, n in enumerate(FNAMES):
            bl = cover(faces[i, head_pose(n)], 24, 24, 7)
            blobs.append((bytes([len(bl)]) + bytes(int(v) & 255 for x, y, _ in bl for v in (x, y)) + planar(np.concatenate([b for _, _, b in bl], 1)), i * len(FNAMES) + k))
    bins, where = [b'', b''], {}
    for d, k in sorted(blobs, key=lambda q: -len(q[0])):
        j = next(j for j in (0, 1) if len(bins[j]) + len(d) <= 32768)
        where[k] = j, len(bins[j])
        bins[j] += d
    for j, d in enumerate(bins):
        out('penny_heads%d.bin' % j, d)
    print('   penny: heads %d + %d bytes' % tuple(map(len, bins)))
    return ['HEAD_AT = %d' % HEAD_AT, 'fr_heads: .faraddr ' + ', '.join('penny_heads%d+%d' % where[k] for k in sorted(where))]


def build():
    r1, r2, ts, m1, m2, pals, n1 = build_bg()
    from art_badm import lz
    pk = lambda n, d: (out(n, lz(d)), len(d))[1]
    size = {'BGT': pk('penny_tiles.lz', ts.data())}
    b1, b2 = map_bytes(m1), map_bytes(m2)
    last = [v ^ 0x8000 for v in struct.unpack('<32H', b2[27 * 64:28 * 64])]     # line 224 mirrors line 223
    pk('penny_maps.lz', b1[:28 * 64] + b1[2048:2048 + 28 * 64] + b2[:17 * 64] + b2[25 * 64:28 * 64] + struct.pack('<32H', *last))
    out('penny_eve.bin', b''.join(bytes(pal_bytes(p, 16)) for i in range(NSTAGE) for p in evening(pals, i)))
    fr, asm = pack_penny()
    out('penny_frames.bin', fr)
    out('penny_tails.bin', planar(np.concatenate([tail(a) for a in TAILS], 1)))
    fx, at = fx_sheet()
    bugs, at2 = bug_sheet()
    fd, legs_, asm2, nf = pack_friends()
    size['FRT'] = pk('penny_friends.lz', fd)
    pk('penny_fx.lz', planar(np.array(fx)) + planar(bugs) + legs_)
    out('penny_fire.bin', planar(np.concatenate([fire_block(f) for f in campfire()], 0)))
    ghost = [(0, 0, 0)] + [tuple(min(248, int(c * .4 + g)) for c, g in zip(hexrgb(p), (190, 130, 60))) for p in PENNY[1:]]
    shade = [(0, 0, 0)] + [(72, 40, 80)] * 15
    warm = [(0, 0, 0), (255, 240, 168), (255, 200, 96), (255, 160, 72)] + [(232, 104, 56)] * 12
    cool = [(0, 0, 0), (216, 240, 255), (168, 184, 255)] + [(168, 184, 255)] * 13
    sp = [[hexrgb(c) for c in PENNY], [hexrgb(c) for c in FX], FPAL, FPAL, ghost, shade, warm, cool]
    out('penny_spr_pal.bin', b''.join(bytes(pal_bytes(p, 16)) for p in sp))
    asm = ['; made by tools/art_penny.py'] + asm + asm2
    for n, (t, s) in at.items():
        asm.append('FX_%s = %d' % (n.upper(), T_FX + t))
    for n, t in at2.items():
        asm.append('FX_%s = %d' % (n.upper(), T_BUG + t))
    asm.append('NSTAGE = %d\nBGT_SIZE = %d\nFRT_SIZE = %d' % (NSTAGE, size['BGT'], size['FRT']))
    asm.append('FIRE_X = %d\nFIRE_Y = %d\nNFLAME = %d' % (FLX, FLY_, NFLAME))
    asm.append('N_BULB = %d\nbulb_x: .word %s\nbulb_y: .word %s' % (len(BULBS), ', '.join(str(x) for x, y in BULBS), ', '.join(str(y) for x, y in BULBS)))
    for i, (x, y, _, f) in enumerate(SEATS):
        asm.append('FR%d_X = %d\nFR%d_Y = %d\nFR%d_L = %d' % (i, x - 8 * f, i, y + 1, i, f < 0))
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'build', 'penny_art.inc'), 'w') as fh:
        fh.write('\n'.join(asm) + '\n')
    # preview: the whole yard, STRAW HAT in the good chair
    import heads
    cells, good, faces = friend_cells()
    v = Image.new('RGBA', (520, 224))
    for k, cam in enumerate((0, 256)):
        im = scene(r1, r2, cam)
        for i, (x, y, _, f) in enumerate(SEATS):
            n = FNAMES[k * 4]
            col = ['#%02x%02x%02x' % tuple(q) for q in FPAL]
            lay = [(c, col, 0, 0) for c in cells[i][k * 4]]
            if i == 0:
                px, py = good[n][2]
                lay.insert(1, (faces[0, head_pose(n)], ['#%02x%02x%02x' % tuple(q) for q in heads.colours(0)], px - 24, py - 24))
            for c, col, dx, dy in reversed(lay):
                c = rgb_of(c, col)
                if f < 0:
                    c = c.transpose(Image.FLIP_LEFT_RIGHT)
                im.paste(c, (x - 8 * f - (MX if f > 0 else 64 - MX) - cam + dx, y + 1 - MY + dy), c)
        v.paste(im, (k * 264, 0))
    preview(v, 'penny_bg.png', 3)
    return '%d of %d bg tiles, Penny %d bytes, friends %d blocks, packed %s' % (len(ts), n1, len(fr), nf, ' '.join('%s %d' % (n, os.path.getsize(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'build', 'penny_%s.lz' % n))) for n in ('tiles', 'maps', 'friends', 'fx')))


if __name__ == '__main__':
    import sys
    print(better(float(sys.argv[2])) if sys.argv[1:2] == ['fit'] else build())
