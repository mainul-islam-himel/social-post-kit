"""Convert layered PSD files to self-contained editable SVG. Needs only Pillow.  usage: psd_to_svg.py jobs.json outdir
jobs.json: [{"id":"new-01","src":"C:/x.psd"}]. Pictures go to an "images" folder beside outdir. To convert a whole folder use build_library.py."""
import struct,re,sys,os,json,io,base64,zlib,math,mmap,hashlib
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from bijoy import conv as bijoy
from html import escape
from multiprocessing import Pool
from PIL import Image,ImageChops
U=struct.unpack
# ---------- descriptor ----------
class D:
    def __init__(s,b,o=0): s.b=b;s.o=o
    def n(s,f):
        z=struct.calcsize(f); v=U(f,s.b[s.o:s.o+z]); s.o+=z; return v[0]
    def take(s,k): v=s.b[s.o:s.o+k]; s.o+=k; return v
    def id(s): k=s.n('>I'); return s.take(k or 4).decode('latin1').strip()
    def us(s): k=s.n('>I'); return s.take(2*k).decode('utf-16-be','replace').rstrip('\0')
    def desc(s):
        s.us(); r={'_c':s.id()}
        for _ in range(s.n('>I')): k=s.id(); r[k]=s.val()
        return r
    def val(s,t=None):
        t=t or s.take(4)
        if t in(b'Objc',b'GlbO'): return s.desc()
        if t==b'VlLs': return [s.val() for _ in range(s.n('>I'))]
        if t==b'doub': return s.n('>d')
        if t==b'UntF': s.o+=4; return s.n('>d')
        if t==b'TEXT': return s.us()
        if t==b'enum': s.id(); return s.id()
        if t==b'long': return s.n('>i')
        if t==b'comp': return s.n('>q')
        if t==b'bool': return bool(s.n('>B'))
        if t in(b'type',b'GlbC'): s.us(); return s.id()
        if t in(b'alis',b'tdta',b'Pth '): return s.take(s.n('>I'))
        if t==b'UnFl': s.o+=4; return [s.n('>d') for _ in range(s.n('>I'))]
        if t==b'ObAr':
            s.o+=4; s.us(); s.id(); r={}
            for _ in range(s.n('>I')): k=s.id(); r[k]=s.val()
            return r
        raise ValueError(t)
def desc(b,skip): return D(b,skip).desc()
def col(c):
    if not isinstance(c,dict): return None
    if 'Rd' in c: v=[c['Rd'],c['Grn'],c['Bl']]
    elif 'Cyn' in c: k=1-c['Blck']/100; v=[255*(1-c[x]/100)*k for x in('Cyn','Mgnt','Ylw')]
    elif 'Gry' in c: v=[255*(1-c['Gry']/100)]*3
    elif 'Strt' in c and 'H' in c:
        import colorsys; v=[255*x for x in colorsys.hsv_to_rgb(c['H']/360,c['Strt']/100,c['Brgh']/100)]
    else: return None
    return '#%02X%02X%02X'%tuple(max(0,min(255,round(x))) for x in v)
# ---------- engine data ----------
TK=re.compile(rb'\s*(<<|>>|\[|\]|/[A-Za-z0-9_]+|\((?:\\.|[^\\)])*\)|[^\s\[\]<>()/]+)',re.S)
def engine(b):
    st=[];cur=None;key=None;root=None
    def put(v):
        nonlocal key
        if isinstance(cur,list): cur.append(v)
        elif isinstance(cur,dict): cur[key]=v
    for m in TK.finditer(b):
        t=m.group(1)
        if t in(b'<<',b'['):
            v={} if t==b'<<' else []
            if cur is None: root=v
            else: put(v)
            st.append((cur,key)); cur=v
        elif t in(b'>>',b']'):
            cur,key=st.pop()
            if cur is None: return root
        elif t[:1]==b'/': 
            if isinstance(cur,dict): key=t[1:].decode()
            else: put(t[1:].decode())
        elif t[:1]==b'(':
            s=re.sub(rb'\\([()\\])',rb'\1',t[1:-1]); put(s[2:].decode('utf-16-be','replace') if s[:2]==b'\xfe\xff' else s.decode('latin1'))
        else:
            try: put(float(t))
            except: put(t.decode('latin1')=='true')
    return root
def gt(d,*ks):
    for k in ks:
        try: d=d[k]
        except (KeyError,IndexError,TypeError): return None
    return d
# ---------- fonts ----------
FB=json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'fontmap.json')))
WT=[('extralight',200),('ultralight',200),('thin',100),('semibold',600),('demibold',600),('extrabold',800),('light',300),('medium',500),('black',900),('heavy',900),('bold',700)]
def font(ps):
    base=ps.split('-')[0]; low=ps.lower(); w=next((v for k,v in WT if k in low),400); it='italic' in low or 'oblique' in low
    if low=='poppins': w=700          # early Poppins releases: the bare PostScript name is the bold cut
    if low.startswith('nexa'): w=600
    for k,(orig,sub) in FB.items():
        if low.startswith(k): return orig,sub,w,it
    return base,'Poppins',w,it
MD={'Mltp':'multiply','Scrn':'screen','Ovrl':'overlay','SftL':'soft-light','HrdL':'hard-light','CBrn':'color-burn','linearBurn':'multiply','CDdg':'color-dodge','linearDodge':'screen','linearLight':'hard-light','vividLight':'hard-light','Lghn':'lighten','Drkn':'darken','Clr':'color','Lmns':'luminosity'}
CAPS=('stencil','badgrunge','hey-august','captureit','gobold','heavitas','tusker','aapemount','headlines','bison','intro','feastofflesh','phosphate','hominis','americancaptain','hacked','masterofbreak','charter','nashville','thegoldsmith','woodwarrior','diner')
# ---------- psd ----------
BL={'dkCl':'darken','lgCl':'lighten','hMix':'hard-light','smud':'exclusion','mul':'multiply','scrn':'screen','over':'overlay','sLit':'soft-light','hLit':'hard-light','lddg':'plus-lighter','div':'color-dodge','idiv':'color-burn','lbrn':'multiply','diff':'difference','colr':'color','lum':'luminosity','hue':'hue','sat':'saturation','dark':'darken','lite':'lighten','lLit':'hard-light','vLit':'hard-light','pLit':'hard-light'}
class Lazy(dict):
    def __init__(s,b,d): super().__init__(d); s.b=b
    def __getitem__(s,k): o,z=super().__getitem__(k); return s.b[o:o+z]
BIG={'LMsk','Lr16','Lr32','Layr','Mt16','Mt32','Mtrn','Alph','FMsk','lnk2','FEid','FXid','PxSD'}
def read(p):
    if isinstance(p,str): F_=open(p,'rb'); b=mmap.mmap(F_.fileno(),0,access=mmap.ACCESS_READ)
    else: b=p
    big=U('>H',b[4:6])[0]==2; LN,LZ=('>Q',8) if big else ('>I',4); ln=lambda o:U(LN,b[o:o+LZ])[0]
    mode,depth=U('>H',b[24:26])[0],U('>H',b[22:24])[0]; W,H=U('>I',b[18:22])[0],U('>I',b[14:18])[0]; o=26
    o+=4+U('>I',b[o:o+4])[0]; rl=U('>I',b[o:o+4])[0]; o+=4+rl; read.mode,read.depth,read.res,read.links=mode,depth,72,{}
    tot=ln(o); o+=LZ; end=o+tot
    if not tot: return W,H,[]
    ll=ln(o); o+=LZ; after=o+ll; recs=[]
    if ll:
        n=abs(U('>h',b[o:o+2])[0]); o+=2; cz=2+LZ
        for _ in range(n):
            t,l,bt,r,nc=U('>iiiiH',b[o:o+18]); o+=18; ch=[]
            for _ in range(nc): ch.append((U('>h',b[o:o+2])[0],ln(o+2))); o+=cz
            L=dict(t=t,l=l,b=bt,r=r,ch=ch,big=big,mode=mode,blend=b[o+4:o+8].decode('latin1').strip(),op=b[o+8]/255,clip=b[o+9],vis=not b[o+10]&2,x={})
            o+=12; x=U('>I',b[o:o+4])[0]; o+=4; e=b[o:o+x]; o+=x
            ml=U('>I',e[:4])[0]; m=e[4:4+ml]; q=4+ml
            if ml>=18: mt,mlf,mb,mr=U('>iiii',m[:16]); L['mask']=(mlf,mt,mr,mb,m[16],m[17])
            q+=4+U('>I',e[q:q+4])[0]; nl=e[q]; L['name']=e[q+1:q+1+nl].decode('latin1'); q+=(nl+4)//4*4
            while q+12<=len(e) and e[q:q+4] in(b'8BIM',b'8B64'):
                k=e[q+4:q+8].decode('latin1'); w8=big and k in BIG; z=U('>Q' if w8 else '>I',e[q+8:q+(16 if w8 else 12)])[0]; q+=16 if w8 else 12; L['x'][k]=e[q:q+z]; q+=z+(z&1)
            if 'luni' in L['x']: L['name']=D(L['x']['luni']).us()
            recs.append(L)
        for L in recs:
            d=[]
            for c,z in L['ch']: d.append((c,(o,z))); o+=z
            L['cd']=Lazy(b,d)
    o=after+(after&1 if False else 0)
    try:      # global blocks: embedded smart-object files
        o+=4+U('>I',b[o:o+4])[0]; o+=0; lk={}
        while o+12<=end:
            if b[o:o+4] not in(b'8BIM',b'8B64'):
                o+=1; continue
            k=b[o+4:o+8].decode('latin1'); w8=big and k in BIG; z=U('>Q' if w8 else '>I',b[o+8:o+(16 if w8 else 12)])[0]; o+=16 if w8 else 12
            if k in('lnk2','lnk3','lnkD'):
                q=o
                while q+20<o+z:
                    il=U('>Q',b[q:q+8])[0]; r=q+8; typ=b[r:r+4]; r+=8; pl=b[r]; uid=b[r+1:r+1+pl].decode('latin1'); r+=1+pl; ul=U('>I',b[r:r+4])[0]; r+=4+2*ul; r+=8; dl=U('>Q',b[r:r+8])[0]; r+=8; hd=b[r]; r+=1
                    if hd: dd=D(b[r:r+20000]); dd.o=4; dd.desc(); r+=dd.o
                    if typ==b'liFD' and b[r:r+4]==b'8BPS': lk[uid]=(r,dl)
                    q+=8+(il+3)//4*4
            o+=(z+3)//4*4
        read.links={u:(b,a,z) for u,(a,z) in lk.items()}
    except Exception: pass
    return W,H,recs
def chan(d,w,h,big=False):
    if w<=0 or h<=0 or len(d)<3: return None
    c=U('>H',d[:2])[0]
    if c==0: return Image.frombytes('L',(w,h),d[2:2+w*h].ljust(w*h,b'\0'))
    if c==1: return Image.frombytes('L',(w,h),d[2+(4 if big else 2)*h:],'packbits','L')
    raw=zlib.decompress(d[2:])
    if c==3:
        a=bytearray(raw)
        for y in range(h):
            for i in range(y*w+1,(y+1)*w): a[i]=(a[i]+a[i-1])&255
        raw=bytes(a)
    return Image.frombytes('L',(w,h),raw)
OUT=None; DIM=1350
def uri(im,mx=900,q=72,k=None):
    if OUT:
        k=k or 1; w,h=im.size
        if k<1 and max(w,h)>40: im=im.resize((max(1,round(w*k)),max(1,round(h*k))),Image.Resampling.LANCZOS)
        n=hashlib.md5(im.tobytes()+str(im.size).encode()).hexdigest()[:12]; f=f'{OUT}/{n}.webp'
        if not os.path.exists(f): t=f+str(os.getpid()); im.save(t,'WEBP',quality=76,method=3); os.replace(t,f)
        return '../images/'+n+'.webp'
    if max(im.size)>mx: im=im.copy(); im.thumbnail((mx,mx))
    f=io.BytesIO(); im.save(f,'WEBP',quality=q,method=4); return 'data:image/webp;base64,'+base64.b64encode(f.getvalue()).decode()
def raster(L):
    w,h=L['r']-L['l'],L['b']-L['t']; c=L['cd']
    if w<=0 or h<=0 or w*h>60e6 or 0 not in c: return None
    g=[chan(c[i],w,h,L.get('big')) for i in(0,1,2) if i in c]
    if len(g)<3: g=[g[0]]*3
    if None in g: return None
    if L.get('mode')==4 and 3 in c:
        K=chan(c[3],w,h,L.get('big')); g=[ImageChops.multiply(x,K) for x in g]
    a=chan(c[-1],w,h,L.get('big')) if -1 in c else None
    return Image.merge('RGBA',g+[a or Image.new('L',(w,h),255)])
def mean(L):
    x=L['x']
    if 'PtFl' not in x and x.get('vscg',b'')[:4]!=b'PtFl': return None
    im=raster(L)
    if not im: return '#2A2A2A'
    from PIL import ImageStat
    return '#%02X%02X%02X'%tuple(round(v) for v in ImageStat.Stat(im.convert('RGB'),im.getchannel('A')).mean)
f1=lambda v:('%.1f'%v).rstrip('0').rstrip('.') if '.' in '%.1f'%v else '%.1f'%v
def path(d,W,H):
    out=[];q=8;eo=False;kn=[];cl=True
    def flush():
        if not kn: return
        s='M%s %s'%(f1(kn[0][1][0]),f1(kn[0][1][1]))
        seq=list(zip(kn,kn[1:]))+([(kn[-1],kn[0])] if cl else [])
        for a,b in seq:
            if a[1]==a[2] and b[0]==b[1]: s+='L%s %s'%(f1(b[1][0]),f1(b[1][1]))
            else: s+='C'+' '.join(f1(v) for p in(a[2],b[0],b[1]) for v in p)
        out.append(s+('Z' if cl else ''))
    while q+26<=len(d):
        s=U('>H',d[q:q+2])[0]
        if s in(0,3): flush(); kn=[]; cl=s==0; op=U('>h',d[q+4:q+6])[0]; eo|=op in(0,2)
        elif s in(1,2,4,5):
            v=[x/16777216 for x in U('>6i',d[q+2:q+26])]; kn.append([(v[i+1]*W,v[i]*H) for i in(0,2,4)])
        q+=26
    flush(); return ''.join(out),eo
def wrp(d,q):
    try: return D(d,q.o+6).desc()
    except Exception: return {}
class SVG:
    def __init__(s,W,H): s.W=W;s.H=H;s.defs=[];s.k=0;s.over=[];s.meta=dict(texts=[],photos=[],fonts=set(),colors={},fx=set())
    def nid(s,p): s.k+=1; return f'{p}{s.k}'
    def grad(s,g,box):
        gr=g.get('Grad',{}); cs=gr.get('Clrs') or []
        if not cs: return None
        st=[(c['Lctn']/4096,col(c.get('Clr')) or '#000000') for c in cs]; tr=[(t['Lctn']/4096,t['Opct']/100) for t in gr.get('Trns',[])] or [(0,1)]
        if g.get('Rvrs'): st=[(1-a,c) for a,c in st][::-1]; tr=[(1-a,c) for a,c in tr][::-1]
        def al(p):
            if p<=tr[0][0]: return tr[0][1]
            for (a,x),(b,y) in zip(tr,tr[1:]):
                if a<=p<=b: return x+(y-x)*((p-a)/(b-a) if b>a else 0)
            return tr[-1][1]
        cs2=dict(st)
        def cc(p):
            if p in cs2: return cs2[p]
            for (a,x),(b,y) in zip(st,st[1:]):
                if a<=p<=b:
                    t=(p-a)/(b-a) if b>a else 0; h=lambda z:[int(z[i:i+2],16) for i in(1,3,5)]; return '#%02X%02X%02X'%tuple(round(i+(j-i)*t) for i,j in zip(h(x),h(y)))
            return st[0][1] if p<st[0][0] else st[-1][1]
        ps=sorted({a for a,_ in st}|{a for a,_ in tr}); i=s.nid('g'); x0,y0,x1,y1=box; w,h=x1-x0,y1-y0; cx,cy=x0+w/2,y0+h/2; A=math.radians(g.get('Angl',90)); sc=g.get('Scl',100)/100
        stops=''.join(f'<stop offset="{f1(p*100)}%" stop-color="{cc(p)}"'+(f' stop-opacity="{al(p):.2f}"' if al(p)<1 else '')+'/>' for p in ps)
        for _,c in st: s.meta['colors'][c]=s.meta['colors'].get(c,0)+1
        if g.get('Type')=='Rdl': s.defs.append(f'<radialGradient id="{i}" gradientUnits="userSpaceOnUse" cx="{f1(cx)}" cy="{f1(cy)}" r="{f1(max(w,h)/2*sc)}">{stops}</radialGradient>')
        else:
            ca,sa=math.cos(A),math.sin(A); r=min(w/2/abs(ca) if abs(ca)>1e-6 else 1e9,h/2/abs(sa) if abs(sa)>1e-6 else 1e9)*sc
            s.defs.append(f'<linearGradient id="{i}" gradientUnits="userSpaceOnUse" x1="{f1(cx-ca*r)}" y1="{f1(cy+sa*r)}" x2="{f1(cx+ca*r)}" y2="{f1(cy-sa*r)}">{stops}</linearGradient>')
        s.meta['fx'].add('gradient'); return f'url(#{i})'
    def look(s,L,box,base=None,scale=1):
        """returns (fill, fillopacity, extra attrs)"""
        x=L['x']; fill=base; fo=1; at=''; fx={}
        try:
            if 'SoCo' in x: fill=col(desc(x['SoCo'],4).get('Clr'))
            if 'vscg' in x and x['vscg'][:4]==b'SoCo': fill=col(desc(x['vscg'],8).get('Clr'))
            g=x.get('GdFl') and desc(x['GdFl'],4) or (x.get('vscg',b'')[:4]==b'GdFl' and desc(x['vscg'],8))
            if g: fill=s.grad(g,box) or fill
        except Exception: pass
        if 'iOpa' in x: fo=x['iOpa'][0]/255
        try: fx=desc(x['lfx2'],8) if 'lfx2' in x else {}
        except Exception: fx={}
        if 'lmfx' in x:
            try:
                fx={**fx,**desc(x['lmfx'],8)}
                for k1,k2 in(('DrSh','dropShadowMulti'),('SoFi','solidFillMulti'),('GrFl','gradientFillMulti'),('FrFX','frameFXMulti')):
                    q=[e for e in fx.get(k2) or [] if isinstance(e,dict) and e.get('enab')]
                    if q: fx[k1]=q[0] if k1!='FrFX' else min(q,key=lambda e:e.get('Sz',1))
            except Exception: pass
        if fx.get('masterFXSwitch') is False: fx={}
        on=lambda k: isinstance(fx.get(k),dict) and fx[k].get('enab')
        s.over=[]; s.inside=False; vs=None
        try: vs=desc(x['vstk'],4) if 'vstk' in x else None
        except Exception: pass
        nofill=bool(vs and vs.get('strokeEnabled') and (vs.get('fillEnabled') is False)); sp=None
        for k in('SoFi','GrFl'):
            if not on(k): continue
            e=fx[k]; p=col(e.get('Clr')) if k=='SoFi' else s.grad(e,box); q=e.get('Opct',100)/100; md=MD.get(e.get('Md'))
            if not p: continue
            if nofill: sp=p; continue
            if (md is None and q>.95) or fill is None: fill=p; fo=q; s.over=[]
            else: s.over.append((p,q,md))
        if on('patternFill') and not s.over and base not in('img','txt') and (box[2]-box[0])*(box[3]-box[1])<.12*s.W*s.H and fx['patternFill'].get('Opct',100)>95: fo=min(fo,.35); fill='#8A8A8A'
        if fill in('img','txt'): fill=None

        if 'vstk' in x:
            try:
                v=desc(x['vstk'],4)
                if v.get('fillEnabled') is False: fill='none'
                if v.get('strokeEnabled'):
                    ct=v.get('strokeStyleContent',{}); c=col(ct.get('Clr')) or (s.grad(ct,box) if 'Grad' in ct else None) or '#000'
                    dash=v.get('strokeStyleLineDashSet') or []; lw=v.get('strokeStyleLineWidth',1); c=sp or c
                    if 'Inside' in str(v.get('strokeStyleLineAlignment')) and not dash: lw*=2; s.inside=True
                    at+=f' stroke="{c}" stroke-width="{f1(lw)}"'+(f' stroke-dasharray="{" ".join(f1(z*lw) for z in dash)}"' if dash else '')
            except Exception: pass
        if on('FrFX') and base!='img':
            e=fx['FrFX']; c=col(e.get('Clr')) or (s.grad(e,box) if 'Grad' in e else None)
            if c: at+=f' stroke="{c}" stroke-width="{f1(e.get("Sz",1)*(1 if e.get("Styl")=="CtrF" else 2))}" paint-order="stroke" stroke-linejoin="round"'
        n=1/scale; prim=[]
        multi=[]
        try: multi=desc(x['lmfx'],8) if 'lmfx' in x else {}
        except Exception: multi={}
        st=[e for e in (multi.get('frameFXMulti') or []) if isinstance(e,dict) and e.get('enab')] if multi else []
        if base=='img' and not st and on('FrFX'): st=[fx['FrFX']]
        elif base!='img': st=sorted(st,key=lambda e:e.get('Sz',1))[1:]
        acc=0; src='SourceGraphic'
        for e in sorted(st,key=lambda e:e.get('Sz',1)):
            c=col(e.get('Clr')) or (col((((e.get('Grad') or {}).get('Clrs') or [{}])[0]).get('Clr')))
            if not c or e.get('Styl')=='InsF': continue
            prim.append(f'<feMorphology in="SourceAlpha" operator="dilate" radius="{f1(e.get("Sz",1)*n)}" result="d{acc}"/><feFlood flood-color="{c}" flood-opacity="{e.get("Opct",100)/100:.2f}"/><feComposite in2="d{acc}" operator="in" result="k{acc}"/><feMerge result="m{acc}"><feMergeNode in="k{acc}"/><feMergeNode in="{src}"/></feMerge>'); src=f'm{acc}'; acc+=1
        for key in('OrGl','DrSh'):
            if on(key):
                e=fx[key]; a=math.radians(e.get('lagl',120)); d=e.get('Dstn',0) if key=='DrSh' else 0; c=col(e.get('Clr')) or '#000'
                prim.append(f'<feDropShadow in="{src}" dx="{f1(-math.cos(a)*d*n)}" dy="{f1(math.sin(a)*d*n)}" stdDeviation="{f1(e.get("blur",0)/2.6*n)}" flood-color="{c}" flood-opacity="{e.get("Opct",75)/100:.2f}" result="o{acc}"/>'); src=f'o{acc}'; acc+=1; s.meta['fx'].add('shadow')
        if prim:
            i=s.nid('s'); s.defs.append(f'<filter id="{i}" x="-30%" y="-30%" width="160%" height="160%" color-interpolation-filters="sRGB">'+''.join(prim)+'</filter>'); at+=f' filter="url(#{i})"'
        if fill and fill[0]=='#': s.meta['colors'][fill]=s.meta['colors'].get(fill,0)+1
        return fill,fo,at
    def text(s,L):
        d=L['x']['TySh']; tr=U('>6d',d[2:50]); q=D(d,56); td=q.desc(); E=engine(td['EngineData']); ed=E['EngineDict']; res=E.get('ResourceDict') or E.get('DocumentResources') or {}
        fs=[f.get('Name','') for f in res.get('FontSet',[])]; raw=ed['Editor']['Text']; df=gt(res,'StyleSheetSet',int(res.get('TheNormalStyleSheet',0) or 0),'StyleSheetData') or {}
        runs=[]; p=0
        for r,n in zip(ed['StyleRun']['RunArray'],ed['StyleRun']['RunLengthArray']):
            y={**df,**(gt(r,'StyleSheet','StyleSheetData') or {})}; runs.append([p,p+int(n),y]); p+=int(n)
        SK=('Font','FontSize','FauxBold','FauxItalic','Leading','AutoLeading','Tracking','BaselineShift','FontCaps','FillColor','Underline')
        mg=[runs[0]]
        for r in runs[1:]:
            if all(mg[-1][2].get(k)==r[2].get(k) for k in SK) or not raw[r[0]:r[1]].strip('\r\n\x03'): mg[-1][1]=r[1]
            else: mg.append(r)
        runs=mg
        def joins(i):      # never split a Bangla cluster between two styled runs
            return 0<i<len(raw) and (raw[i] in '\u200c\u200d' or '\u09bc'<=raw[i]<='\u09cd' and raw[i]!='\u09bd' or raw[i] in '\u0981\u0982\u0983\u09d7' or raw[i-1]=='\u09cd')
        cut=[r[0] for r in runs[1:]]
        for k,c in enumerate(cut):
            while c<runs[-1][1] and joins(c): c+=1
            runs[k][1]=c; runs[k+1][0]=c
        runs=[r for r in runs if r[0]<r[1]]
        ju=gt(ed,'ParagraphRun','RunArray',0,'ParagraphSheet','Properties','Justification')
        if ju is None: ju=gt(res,'ParagraphSheetSet',0,'Properties','Justification') or 0
        ju=int(ju); shp=gt(ed,'Rendered','Shapes','Children',0,'Cookie','Photoshop') or {}; bb=shp.get('BoxBounds') if shp.get('ShapeType')==1 else None
        sc=math.hypot(tr[2],tr[3]) or 1; size=lambda y:y.get('FontSize',12) or 12
        def ub(t,yy):
            nm=fs[int(yy.get('Font',0))] if int(yy.get('Font',0))<len(fs) else ''
            return bijoy(t) if re.search('ANSI|MJ$',nm) and not re.search('[\u0980-\u09ff]',t) and 'OMJ' not in nm else t
        lines=[];a=0; body=raw.rstrip('\r\x03\n ')
        for ln in re.split('[\r\n\x03]',body): lines.append((a,a+len(ln))); a+=len(ln)+1
        y0=runs[0][2]; lead=lambda y:(y.get('Leading') if y.get('AutoLeading') is False and y.get('Leading') else size(y)*1.2)
        if bb:   # soft-wrap box text into the number of lines the original occupied
            up=abs(tr[1])<.01; hh=(L['b']-L['t'])/sc if up else 0; n=max(len(lines),min(round((hh-size(y0)*.75)/max(lead(y0),size(y0)*.9))+1,sum(max(1,math.ceil((e-b)*(.45 if re.search('[\u0980-\u09ff]',body) else .6)*size(y0)/max(1,bb[2]-bb[0]))) for b,e in lines))) if hh and (td.get('warp') or {}).get('warpStyle') in(None,'warpNone') and (gt(wrp(d,q),'warpStyle') in(None,'warpNone')) else len(lines)
            if n>len(lines):
                tot=sum(e-b for b,e in lines); W2=max(8,tot/n)
                for k in(1.0,1.05,1.1,1.16,1.24,1.35,1.5,1.8,2.5):
                    nl=[]
                    for b,e in lines:
                        i=b
                        while e-i>W2*k:
                            j=body.rfind(' ',i,int(i+W2*k)+1)
                            if j<=i: j=body.find(' ',i)
                            if j<0 or j>=e: break
                            nl.append((i,j)); i=j+1
                        nl.append((i,e))
                    if len(nl)<=n: break
                lines=nl
        anc={0:'start',1:'end',2:'middle'}.get(ju,'start'); x0=0 if not bb else {0:bb[0],1:bb[2],2:(bb[0]+bb[2])/2}.get(ju,bb[0]); y=(bb[1]+size(y0)*.76) if bb else 0
        box=(L['l'],L['t'],L['r'],L['b']); c0=None; T=[]; first=True; warped=(td.get('warp') or wrp(d,q)).get('warpStyle') not in(None,'warpNone')
        def style(yy):
            nm=fs[int(yy.get('Font',0))] if int(yy.get('Font',0))<len(fs) else 'Poppins'; o,sub,w,it=font(nm); s.meta['fonts'].add(nm)
            if yy.get('FauxBold'): w=max(w,700)
            v=gt(yy,'FillColor','Values') or [1,0,0,0]
            if len(v)==5: k=1-v[4]; v=[1]+[(1-z)*k for z in v[1:4]]
            c='#%02X%02X%02X'%tuple(max(0,min(255,round(z*255))) for z in v[1:4]) if len(v)>=4 else '#000000'
            r={'font-family':f"'{o}', '{sub}'" if o!=sub else f"'{o}'",'font-weight':w,'font-size':f1(size(yy))}
            if it or yy.get('FauxItalic'): r['font-style']='italic'
            if yy.get('Tracking'): r['letter-spacing']=f1(yy['Tracking']/1000*size(yy))
            if yy.get('Underline'): r['text-decoration']='underline'
            return r,c,yy.get('FontCaps') in(1,2) or nm.lower().startswith(CAPS)
        for b,e in lines:
            parts=[]
            for (p,z,yy) in runs:
                u,v=max(b,p),min(e,z)
                if u<v: parts.append((ub(body[u:v],yy),yy))
            if not parts: y+=lead(y0); continue
            if not first: y+=max(lead(yy) for _,yy in parts)
            first=False
            for i,(tx,yy) in enumerate(parts):
                r,c,cap=style(yy); c0=c0 or c; T.append((x0 if i==0 else None,y,tx.upper() if cap else tx,r,c,yy.get('BaselineShift') or 0))
        if not T: return ''
        fill,fo,at=s.look(L,box,'txt',sc); m0=T[0][3]; base=fill or c0
        # gradients are in page space; text sits in its own matrix, so counter-transform
        inv=''
        big=[p for p,q_,m_ in s.over if q_>.45]
        if big: fill=big[-1]; fo=1; base=fill
        if fill and fill.startswith('url'):
            a_,b_,c_,d_,e_,f_=tr; det=a_*d_-b_*c_
            if det:
                M=(d_/det,-b_/det,-c_/det,a_/det,(c_*f_-d_*e_)/det,(b_*e_-a_*f_)/det); gid=fill[5:-1]
                s.defs=[z.replace(f'id="{gid}"',f'id="{gid}" gradientTransform="matrix({" ".join("%.4f"%v for v in M)})"') for z in s.defs]
        for *_,c,_bs in T: s.meta['colors'][c]=s.meta['colors'].get(c,0)+1
        if 'stroke-width' in at: at=re.sub(r'stroke-width="([\d.]+)"',lambda m:f'stroke-width="{f1(float(m.group(1))/sc)}"',at)
        subd=any(',' in t[3]['font-family'] for t in T) and not any(t[2][:1]==' ' for t in T)
        o=f'<text class="t"'+(f' data-w="{L["r"]-L["l"]}"' if subd else '')+f' data-i="{len(s.meta["texts"])}" data-bw="{L["r"]-L["l"]}" data-bh="{L["b"]-L["t"]}" data-bx="{L["l"]}" data-by="{L["t"]}"'+(' data-warp="1"' if warped else '')+f' xml:space="preserve" transform="matrix({" ".join(("%.4f"%v).rstrip("0").rstrip(".") for v in tr)})" text-anchor="{anc}" fill="{base}"'+(f' fill-opacity="{fo:.2f}"' if fo<1 else '')+''.join(f' {k}="{escape(str(v),False)}"' for k,v in m0.items())+at
        wp=td.get('warp') or {}; o+= f'{s.wrap(L)}>'
        cur=0
        for x,yy,tx,r,c,bs in T:
            if x is not None: cur=0
            dy=cur-bs; cur=bs
            o+='<tspan'+(f' x="{f1(x)}" y="{f1(yy)}"' if x is not None else '')+(f' dy="{f1(dy)}"' if dy else '')+''.join(f' {k}="{escape(str(v),False)}"' for k,v in r.items() if m0.get(k)!=v)+(f' fill="{c}"' if not fill and c!=base else '')+f'>{escape(clean(tx))}</tspan>'
        s.meta['texts'].append(dict(text=clean(''.join(ub(body[p:z],yy) for p,z,yy in runs).replace('\r','\n').replace('\x03','\n')) or clean(body),box=[L['l'],L['t'],L['r']-L['l'],L['b']-L['t']],px=round(size(y0)*sc,1),font=fs[int(y0.get('Font',0))] if fs else '',color=c0,align=anc)); return o+'</text>'
    def wrap(s,L):
        a=''
        if L['op']<.995: a+=f' opacity="{L["op"]:.2f}"'
        if L['blend'] in BL: a+=f' style="mix-blend-mode:{BL[L["blend"]]}"'
        return a
def clean(t): return re.sub('[\x00-\x08\x0b-\x1f\ufffe\uffff]',' ',t)
PH=re.compile(r'image|picture|photo|your|here|img|pic|place|model|background|shot|mockup|screen',re.I)
# ---------- adjustment layers -> SVG filters ----------
def table(fn,op=1): return ' '.join('%.3f'%max(0,min(1,(i/16)*(1-op)+fn(i/16)*op)) for i in range(17))
def comp(fr,fg=None,fb=None): return '<feComponentTransfer>'+''.join(f'<feFunc{c} type="table" tableValues="{t}"/>' for c,t in zip('RGB',(fr,fg or fr,fb or fr)))+'</feComponentTransfer>'
def interp(p):
    p=sorted(p)
    def f(x):
        x*=255
        if x<=p[0][0]: return p[0][1]/255
        for (a,u),(b,v) in zip(p,p[1:]):
            if a<=x<=b: t=(x-a)/(b-a) if b>a else 0; t=t*t*(3-2*t)*.35+t*.65; return (u+(v-u)*t)/255
        return p[-1][1]/255
    return f
def adjust(L):
    x=L['x']; op=L['op']; out=''
    if L['blend']!='norm' : return ''
    try:
        if 'CgEd' in x or 'brit' in x:
            if 'CgEd' in x: d=desc(x['CgEd'],4); br,ct=d.get('Brgh',0),d.get('Cntr',0)
            else: br,ct=U('>hh',x['brit'][:4])
            k=1+ct/100*(.6 if ct>0 else .5); out+=comp(table(lambda v:(((v+br/255*(.9 if br>0 else .7))-.5)*k+.5),op))
        if 'levl' in x:
            b=x['levl']; fs=[]
            for i in range(4):
                ib,iw,ob,ow,g=U('>5H',b[2+10*i:12+10*i]); fs.append(lambda v,ib=ib,iw=iw,ob=ob,ow=ow,g=g:(ob+(ow-ob)*max(0,min(1,(v*255-ib)/max(1,iw-ib)))**(100/max(1,g)))/255)
            out+=comp(*[table(lambda v,f=f:fs[0](f(v)),op) for f in fs[1:]])
        if 'curv' in x:
            b=x['curv']; m=U('>I',b[3:7])[0]; q=7; C={}
            for i in range(32):
                if m>>i&1 and q+2<=len(b):
                    n=U('>H',b[q:q+2])[0]; q+=2; C[i]=[U('>HH',b[q+4*j:q+4+4*j])[::-1] for j in range(n)]; q+=4*n
            I=lambda v:v; ma=interp(C[0]) if len(C.get(0,[]))>1 else I; ch=[interp(C[i]) if len(C.get(i,[]))>1 else I for i in(1,2,3)]
            out+=comp(*[table(lambda v,f=f:ma(f(v)),op) for f in ch])
        if 'hue2' in x:
            b=x['hue2']; cz=b[2]; h,sa,li=U('>3h',b[4:10] if cz else b[10:16]); 
            if cz: out+='<feColorMatrix type="saturate" values="%.2f"/>'%(1-op*.9)
            else:
                if h: out+=f'<feColorMatrix type="hueRotate" values="{h*op:.0f}"/>'
                if sa: out+='<feColorMatrix type="saturate" values="%.2f"/>'%(1+(sa/100 if sa<0 else sa/60)*op)
            if li: out+=comp(table(lambda v:v+(1-v)*li/100 if li>0 else v*(1+li/100),op))
        if 'vibA' in x: d=desc(x['vibA'],4); out+='<feColorMatrix type="saturate" values="%.2f"/>'%(1+(d.get('vibrance',0)/200+d.get('Strt',0)/80)*op)
        if 'blwh' in x: out+='<feColorMatrix type="saturate" values="%.2f"/>'%(1-op)
        if 'blnc' in x:
            v=U('>9h',x['blnc'][:18]); out+=comp(*[table(lambda t,i=i:t+(v[i]*(1-t)**2+v[3+i]*4*t*(1-t)*.6+v[6+i]*t*t)/100*.25,op) for i in range(3)])
    except Exception: return ''
    return out
def dedupe(svg):      # an element may collect the same attribute twice (shape stroke + stroke effect): the later one wins
    def f(m):
        seen={}
        for a in re.finditer(r'\s([\w:-]+)="([^"]*)"',m[2]): seen[a[1]]=a[2]
        n=len(re.findall(r'\s[\w:-]+="',m[2])); return m[0] if len(seen)==n else '<'+m[1]+''.join(f' {k}="{v}"' for k,v in seen.items())+m[3]+'>'
    return re.sub(r'<([a-zA-Z]+)((?:\s[\w:-]+="[^"]*")+)\s*(/?)>',f,svg)
ADJ=('CgEd','brit','levl','curv','hue2','vibA','blwh','blnc'); ADJX=ADJ+('phfl','selc','clrL','grdm','expA','mixr','nvrt','post','thrs')
def has_text(recs):
    hid=[]
    for L in reversed(recs):
        sec=U('>I',(L['x'].get('lsct') or L['x'].get('lsdk') or b'\0\0\0\0')[:4])[0]
        if sec in(1,2): hid.append(not L['vis'])
        elif sec==3 and hid: hid.pop()
        elif 'TySh' in L['x'] and L['vis'] and not any(hid): return True
    return False
def nested(s,L,links,K,depth):
    """live content of an embedded smart object, if it holds text and is placed without warp or perspective"""
    x=L['x']; d=x.get('SoLd') or x.get('SoLE')
    if not d or depth>2: return None
    try:
        q=desc(d,12); u=q.get('Idnt'); 
        if u not in links or (q.get('warp') or {}).get('warpStyle') not in(None,'warpNone') or q.get('filterFX',{}).get('enab') and q['filterFX'].get('filterFXList'): return None
        b,a,z=links[u]; w,h,recs=read(b[a:a+z]); lk=read.links or links
        if read.depth!=8 or not recs: return None
        t=q['Trnf']; ax,ay,bx,by,cx,cy,dx,dy=t
        if abs(ax+cx-bx-dx)>2 or abs(ay+cy-by-dy)>2 or not w or not h: return None
        deep=has_text(recs) or any(k in r['x'] for r in recs for k in('SoLd','SoLE') if r['vis'])
        if not deep: return None
        n0,i0,e0,d0=len(s.meta['texts']),len(s.imgs),s.embed,len(s.defs); M=((bx-ax)/w,(by-ay)/w,(dx-ax)/h,(dy-ay)/h,ax,ay); W0,H0=s.W,s.H; s.W,s.H=w,h
        try: body=build(s,recs,w,h,lk,min(1,K*max(math.hypot(M[0],M[1]),.05)),depth+1)
        finally: s.W,s.H=W0,H0
        if len(s.meta['texts'])==n0: del s.imgs[i0:],s.defs[d0:]; return None
        sc=math.hypot(M[0],M[1])
        def tr(B): 
            P=[(M[0]*X+M[2]*Y+M[4],M[1]*X+M[3]*Y+M[5]) for X in(B[0],B[0]+B[2]) for Y in(B[1],B[1]+B[3])]; X=[p[0] for p in P]; Y=[p[1] for p in P]; return [round(min(X)),round(min(Y)),round(max(X)-min(X)),round(max(Y)-min(Y))]
        for t_ in s.meta['texts'][n0:]: t_['box']=tr(t_['box']); t_['px']=round(t_['px']*sc,1)
        for t_ in s.imgs[i0:]: t_['box']=tr(t_['box'])
        k=s.nid('c'); s.defs.append(f'<clipPath id="{k}"><rect width="{w}" height="{h}"/></clipPath>')
        return f'<g transform="matrix({" ".join("%.5f"%v for v in M)})"><g clip-path="url(#{k})">\n'+re.sub(r'(<text class="t" )(?!data-nest)',r'\1data-nest="1" ',body)+'</g></g>'
    except Exception as ex: s.meta.setdefault('warn',[]).append('nested '+repr(ex)[:50]); return None
def build(s,recs,W,H,links,K,depth):
    stack=[[]]; base=None
    painted=False; hid=[]     # effective visibility (top -> bottom walk)
    for L in reversed(recs):
        sec=U('>I',(L['x'].get('lsct') or L['x'].get('lsdk') or b'\0\0\0\0')[:4])[0]; L['sec']=sec
        L['show']=L['vis'] and not any(hid)
        if sec in(1,2): hid.append(not L['vis'])
        elif sec==3 and hid: hid.pop()
    def around(el,attr,L):     # wrapper groups isolate blending, so the blend mode has to move outwards
        m=re.search(r' style="mix-blend-mode:[a-z-]+"',el[:el.find('>',0)+1] if not el.startswith('<text') else el[:el.find('>')+1]); st=''
        if m and m[0] in el: el=el.replace(m[0],'',1); st=m[0]
        return f'<g{attr}{st}>{el}</g>'
    def mask(L):
        mk=L.get('mask')
        if not(mk and -2 in L['cd'] and not mk[5]&2 and mk[2]>mk[0] and mk[3]>mk[1]): return None
        m=chan(L['cd'][-2],mk[2]-mk[0],mk[3]-mk[1],L.get('big'))
        if not m or not(m.getextrema()[0]<250 or mk[4]<250): return None
        v=(max(0,mk[0]),max(0,mk[1]),min(W,mk[2]),min(H,mk[3]))
        if v[2]<=v[0] or v[3]<=v[1]: return None if mk[4] else 'none'
        m=m.crop((v[0]-mk[0],v[1]-mk[1],v[2]-mk[0],v[3]-mk[1])); k=s.nid('m'); hole=f'<path fill="#fff" fill-rule="evenodd" d="M0 0H{W}V{H}H0ZM{v[0]} {v[1]}H{v[2]}V{v[3]}H{v[0]}Z"/>' if mk[4] else ''
        s.defs.append(f'<mask id="{k}" maskUnits="userSpaceOnUse" x="0" y="0" width="{W}" height="{H}">{hole}<image x="{v[0]}" y="{v[1]}" width="{v[2]-v[0]}" height="{v[3]-v[1]}" preserveAspectRatio="none" href="{uri(Image.merge("RGB",[m]*3),700,60,min(K,.6))}"/></mask>'); return k
    for L in recs:   # bottom -> top
        x=L['x']; sec=L['sec']
        if sec==3: stack.append([]); base=None; continue
        vm=x.get('vmsk') or x.get('vsms'); P=path(vm,W,H) if vm else None
        if sec in(1,2):
            kids=stack.pop() if len(stack)>1 else []; base='hide' if not L['show'] else None
            if L['show'] and kids:
                at=s.wrap(L); gid=s.nid('G')
                if P and P[0]: i=s.nid('c'); s.defs.append(f'<clipPath id="{i}"><path d="{P[0]}"/></clipPath>'); at+=f' clip-path="url(#{i})"'
                m=mask(L); g=f'<g id="{gid}" data-name="{escape(clean(L["name"]))}"{at}>\n'+''.join(kids)+'</g>\n'
                if m=='none': continue
                if m: g=around(g,f' mask="url(#{m})"',L)+'\n'
                if L['clip'] and base and base!='hide': pass
                stack[-1].append(g); i=s.nid('m'); s.defs.append(f'<mask id="{i}" style="mask-type:alpha" maskUnits="userSpaceOnUse" x="0" y="0" width="{W}" height="{H}"><use href="#{gid}"/></mask>'); base='mask="url(#%s)"'%i
            continue
        box=(L['l'],L['t'],L['r'],L['b']); w,h=box[2]-box[0],box[3]-box[1]
        if not L['clip']: base=None
        el=''; cp=None; nm=escape(clean(L['name']))
        if L['show'] and any(k in x for k in ADJX):
            f=adjust(L); m=L.get('mask'); masked=m and -2 in L['cd'] and not m[5]&2 and m[2]>m[0] and mask(L)
            if f and not masked and stack[-1] and not L['clip'] and len(stack)>1 and 'mix-blend-mode' in ''.join(stack[-1]): s.drop+=1
            elif f and not masked and stack[-1]:
                i=s.nid('s'); s.defs.append(f'<filter id="{i}" x="0" y="0" width="100%" height="100%" color-interpolation-filters="sRGB">{f}</filter>')
                if L['clip']: 
                    if base!='hide': stack[-1][-1]=around(stack[-1][-1].strip(),f' data-name="{nm}" filter="url(#{i})"',L)+'\n'
                else: stack[-1]=[f'<g data-name="{nm}" filter="url(#{i})">\n'+''.join(stack[-1])+'</g>\n']
            elif not f or masked: s.drop+=1
            if not L['clip']: base='hide'
            continue
        if L['show']:
            if 'TySh' in x:
                try: el=s.text(L); cp=re.sub(r' (filter|opacity|style|fill-opacity|stroke|stroke-width)="[^"]*"','',el)
                except Exception as ex: s.meta.setdefault('warn',[]).append('text '+repr(ex)[:60])
            elif P and P[0] and ('vscg' in x or 'SoCo' in x or 'GdFl' in x or 'PtFl' in x):
                fill,fo,at=s.look(L,box,mean(L)); cp=f'<path d="{P[0]}"/>'
                if s.inside: k=s.nid('c'); s.defs.append(f'<clipPath id="{k}"><path d="{P[0]}"'+(' clip-rule="evenodd"' if P[1] else '')+'/></clipPath>'); at+=f' clip-path="url(#{k})"'
                el=f'<path data-name="{nm}" d="{P[0]}" fill="{fill or "none"}"'+(' fill-rule="evenodd"' if P[1] else '')+(f' fill-opacity="{fo:.2f}"' if fo<1 else '')+at+s.wrap(L)+'/>'+''.join(f'<path d="{P[0]}" fill="{p}" fill-opacity="{q:.2f}"'+(' fill-rule="evenodd"' if P[1] else '')+(f' style="mix-blend-mode:{m}"' if m else '')+'/>' for p,q,m in s.over)
            elif 'PtFl' in x or 'SoCo' in x or 'GdFl' in x:
                fill,fo,at=s.look(L,(0,0,W,H),mean(L)); el=f'<rect data-name="{nm}" width="{W}" height="{H}" fill="{fill or "none"}"'+(f' fill-opacity="{fo:.2f}"' if fo<1 else '')+s.wrap(L)+'/>'; cp=f'<rect width="{W}" height="{H}"/>'
            elif w>0 and h>0:
                v=(max(0,box[0]),max(0,box[1]),min(W,box[2]),min(H,box[3])); live=nested(s,L,links,K,depth) if v[2]>v[0] and v[3]>v[1] else None
                if live:
                    fill,fo,at=s.look(L,box,'img'); at=re.sub(r' (stroke|stroke-width|paint-order|stroke-linejoin)="[^"]*"','',at); el=f'<g data-name="{nm}"{at}{s.wrap(L)}>{live}</g>'; cp=f'<rect x="{box[0]}" y="{box[1]}" width="{w}" height="{h}"/>'
                im=None if live else raster(L) if v[2]>v[0] and v[3]>v[1] else None
                if im:
                    im=im.crop((v[0]-box[0],v[1]-box[1],v[2]-box[0],v[3]-box[1])); ex=im.getextrema()
                    if ex[3][1]>=6:
                        fill,fo,at=s.look(L,box,'img'); at=re.sub(r' (stroke|stroke-width|paint-order|stroke-linejoin)="[^"]*"','',at); s.embed+=1
                        for p,q2,md in s.over:
                            if p[0]!='#': continue
                            rgb=im.convert('RGB'); flat=Image.new('RGB',im.size,p)
                            rs=ImageChops.multiply(rgb,flat) if md=='multiply' else ImageChops.screen(rgb,flat) if md=='screen' else ImageChops.overlay(rgb,flat) if md in('overlay','soft-light','hard-light') else flat
                            im=Image.merge('RGBA',Image.blend(rgb,rs,q2).split()+(im.getchannel('A'),))
                        if fill and fill[0]=='#' and fo>.95: im=Image.merge('RGBA',Image.new('RGB',im.size,fill).split()+(im.getchannel('A'),))
                        small=im.resize((48,48)); al=small.getchannel('A').tobytes(); cov=sum(al)/len(al)/255; area=(v[2]-v[0])*(v[3]-v[1])/W/H
                        rgb=[small.getchannel(c).tobytes() for c in 'RGB']; op_=[i for i,a_ in enumerate(al) if a_>200]; flat=bool(op_) and all(max(c[i] for i in op_)-min(c[i] for i in op_)<14 for c in rgb)
                        kind='cutout' if cov<.93 else 'photo'
                        hr=uri(im if cov<.999 else im.convert('RGB'),0,0,K); vw,vh=v[2]-v[0],v[3]-v[1]; ia=f'x="{v[0]}" y="{v[1]}" width="{vw}" height="{vh}"'
                        slot=area*cov>.03 and L['blend'] in('norm','pass') and not(flat and not any(k in x for k in('SoLd','SoLE','PlLd')))
                        cid=''
                        if slot:
                            n=len(s.imgs); s.imgs.append(dict(n=n,name=clean(L['name'])[:40],kind='empty' if flat else kind,box=[v[0],v[1],vw,vh])); cid=f' data-img="{n}" data-kind="{kind}"'
                        el=f'<image data-name="{nm}"{cid} {ia} preserveAspectRatio="none" href="{hr}"'+(f' opacity="{fo:.2f}"' if fo<1 and L["op"]>.995 else '')+at+s.wrap(L)+'/>'
                        if fill and fill.startswith('url') and fo>.95:      # opaque gradient overlay replaces the pixels
                            el=f'<rect data-name="{nm}" {ia} fill="{fill}"'+at+s.wrap(L)+'/>'
                            if cov<.995: k=s.nid('m'); s.defs.append(f'<mask id="{k}" style="mask-type:alpha" maskUnits="userSpaceOnUse" x="0" y="0" width="{W}" height="{H}"><image {ia} preserveAspectRatio="none" href="{hr}"/></mask>'); el=around(el,f' mask="url(#{k})"',L)
                            if slot: s.imgs.pop()
                        if P and P[0]: k=s.nid('c'); s.defs.append(f'<clipPath id="{k}"><path d="{P[0]}"/></clipPath>'); el=around(el,f' clip-path="url(#{k})"',L)
                        cp=f'<rect {ia}/>' if kind=='photo' and not P else ('IMG',f'<image {ia} preserveAspectRatio="none" href="{hr}"/>')
            if el:
                m=mask(L)
                if m=='none': el=''
                elif m: el=around(el,f' mask="url(#{m})"',L); mid=m
        if el and not painted: el=re.sub(r' style="mix-blend-mode:[a-z-]+"','',el,count=1); painted=True      # nothing below to blend with
        if L['clip'] and base and el: el=around(el,' '+base,L) if base!='hide' else ''
        if not L['clip']:
            if not L['show'] or not el: base='hide'
            elif cp:
                i=s.nid('c')
                if isinstance(cp,tuple): s.defs.append(f'<mask id="{i}" style="mask-type:alpha" maskUnits="userSpaceOnUse" x="0" y="0" width="{W}" height="{H}">{cp[1]}</mask>'); base=f'mask="url(#{i})"'
                else: s.defs.append(f'<clipPath id="{i}">{cp}</clipPath>'); base=f'clip-path="url(#{i})"'
        if el: stack[-1].append(el+'\n')
    while len(stack)>1: k=stack.pop(); stack[-1]+=k
    return ''.join(stack[0])
def conv(a):
    src,dst,title=a
    try:
        W,H,recs=read(src); links=read.links; s=SVG(W,H); s.imgs=[]; s.drop=0; s.embed=0
        if read.depth!=8: return dict(id=title,err='depth %d'%read.depth,tb='')
        body=build(s,recs,W,H,links,min(1,DIM/max(W,H)),0); imgs=s.imgs; drop=s.drop; embed=s.embed
        used=set(re.findall(r'#([a-zA-Z]+\d+)',body)); 
        D={re.search(r'id="([^"]+)"',z)[1]:z for z in s.defs}
        while True:
            more={r for u in used if u in D for r in re.findall(r'#([a-zA-Z]+\d+)',D[u])}-used
            if not more: break
            used|=more
        defs='\n'.join(z for k,z in D.items() if k in used); body=re.sub(r' id="(G\d+)"',lambda m:m[0] if m[1] in used else '',body)
        out=f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">\n<title>{escape(title)}</title>\n<defs>\n{defs}\n</defs>\n{body}</svg>\n'
        out=dedupe(out); open(dst,'w',encoding='utf-8').write(out); m=s.meta
        return dict(id=title,w=W,h=H,kb=len(out)//1024,embedded=embed,texts=m['texts'],photos=[],images=imgs,fonts=sorted(m['fonts']),colors=[c for c,_ in sorted(m['colors'].items(),key=lambda z:-z[1])][:8],fx=sorted(m['fx']),warn=m.get('warn',[]),dropped_adjustments=drop)
    except Exception as ex:
        import traceback; return dict(id=title,err=repr(ex),tb=traceback.format_exc()[-500:])
def setup(o): globals()['OUT']=o
if __name__=='__main__':
    import time
    J=json.load(open(sys.argv[1],encoding='utf-8')); out=sys.argv[2]; only=set(sys.argv[3:]); J=[j for j in J if not only or j['id'] in only]; os.makedirs(out,exist_ok=True); im=os.path.join(os.path.dirname(os.path.abspath(out)),'images').replace('\\','/'); os.makedirs(im,exist_ok=True); t=time.time()
    J.sort(key=lambda j:-os.path.getsize(j['src'])); R=[]
    with Pool(5,setup,(im,)) as p:
        for r in p.imap_unordered(conv,[(j['src'],f"{out}/{j['id']}.svg",j['id']) for j in J],chunksize=1):
            R.append(r)
            if len(R)%40==0: print(len(R),round(time.time()-t),'s',flush=True)
    cj=os.path.join(os.path.dirname(os.path.abspath(out)),'conv.json'); old={r['id']:r for r in json.load(open(cj,encoding='utf-8'))} if only and os.path.exists(cj) else {}; old.update({r['id']:r for r in R}); json.dump(list(old.values()),open(cj,'w',encoding='utf-8'),ensure_ascii=False)
    print(len(R),'ok',sum('err' not in r for r in R),'sec',round(time.time()-t))
    for r in R:
        if 'err' in r: print(r['id'],r['err'],r['tb'][-200:])
    import collections; print(collections.Counter(w for r in R for w in r.get('warn',[])).most_common(8))
