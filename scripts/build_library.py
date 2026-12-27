"""Turn a folder of layered PSD/PSB files into your own searchable template library.
  python build_library.py "C:/designs/My pack" [--family offer] [--limit 20] [--force]
Writes to ~/.social-post-kit/library (or $SOCIAL_POST_KIT_LIBRARY): templates/, images/, previews/, sheets/, index.json.
The PSD files are only read. Only convert files you have the right to use, and do not publish the library folder.
Needs: pip install pillow playwright, Google Chrome, and internet access for Google Fonts."""
import sys,os,re,json,argparse,subprocess,io,urllib.parse
from concurrent.futures import ProcessPoolExecutor
from PIL import Image,ImageChops,ImageStat,ImageDraw,ImageFont
from kit import library
H=os.path.dirname(os.path.abspath(__file__)); Image.MAX_IMAGE_PIXELS=None
VW={'Lato':'300;400;700;900','Oswald':'300;400;500;600;700','Hind Siliguri':'300;400;500;600;700','Quicksand':'300;400;500;600;700','Orbitron':'400;500;600;700;800;900','Cinzel':'400;500;600;700;800;900','Playfair Display':'400;500;600;700;800;900','Anek Bangla':'300;400;500;600;700;800','Anek Latin':'300;400;500;600;700;800','Open Sans':'300;400;500;600;700;800','Teko':'300;400;500;600;700','Fredoka':'300;400;500;600;700','Libre Baskerville':'400;700','Lora':'400;500;600;700','Arimo':'400;500;600;700','Tinos':'400;700','Atma':'300;400;500;600;700'}
for f in 'Montserrat|Poppins|Work Sans|Raleway|Roboto|Outfit|Exo 2|Barlow Semi Condensed|Barlow Condensed|Archivo|Big Shoulders Display|Nunito|Unbounded|Montserrat Alternates|Merriweather|Fira Sans'.split('|'): VW.setdefault(f,'300;400;500;600;700;800;900')
NOT_GOOGLE={'Arial','Segoe UI Symbol','FontAwesome'}
# substitute fonts are wider or narrower than the original: measure each text and set the size that gives the original width
FIT="""()=>{let out=[];const S=document.querySelector('svg'),k=S.viewBox.baseVal.width/S.getBoundingClientRect().width;document.querySelectorAll('text.t').forEach(t=>{const m=t.transform.baseVal.consolidate().matrix;let r=1,dx=0,dy=0;
 if(t.dataset.w){const w=+t.dataset.w,B=t.getBBox(),h=Math.hypot(m.a,m.b),co=Math.abs(m.a)/h,si=Math.abs(m.b)/h,b=B.width*h;if(w>=8&&b&&co>.8){const q=(w-(+t.dataset.bh*.8)*si)/(b*co);if(q>.4&&q<2.2)r=q}}
 const g=t.getBoundingClientRect(),W=+t.dataset.bw,H=+t.dataset.bh;if(g.width&&W>4&&!t.dataset.nest&&!t.closest('defs')){const cx=(g.left+g.width/2)*k,cy=(g.top+g.height/2)*k,tx=+t.dataset.bx+W/2,ty=+t.dataset.by+H/2;if(t.dataset.warp||Math.abs(tx-cx)>W*.6||Math.abs(ty-cy)>H*.9+20){dx=tx-cx;dy=ty-cy}}
 out.push([r,dx,dy])});return out}"""
SET='async([s,w,h])=>{document.body.innerHTML=s;const e=document.querySelector("svg");e.setAttribute("width",w);e.setAttribute("height",h);await Promise.all([...new Set([...e.querySelectorAll("image")].map(i=>i.href.baseVal))].map(u=>{const m=new Image();m.src=u;return m.decode().catch(()=>0)}));await document.fonts.ready}'
def preview(a):
    src,dst=a
    try: im=Image.open(src); im=im.convert('RGBA'); bg=Image.new('RGBA',im.size,'white'); bg.alpha_composite(im); im=bg.convert('RGB'); im.thumbnail((600,780)); im.save(dst,quality=82); return True
    except Exception as e: print('no preview for',src,repr(e)[:80]); return False
def fit(a):
    """fit the texts of these templates and score each against the original picture (0 = identical)"""
    lib,ids=a; from playwright.sync_api import sync_playwright
    out={}; fams=set()
    for i in ids:
        for f in re.findall(r'font-family="([^"]*)"',open(f'{lib}/templates/{i}.svg',encoding='utf-8').read()): fams|=set(re.findall(r"'([^']+)'",f)[-1:])
    css=''.join(f'<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family={urllib.parse.quote_plus(f)}{":wght@"+VW[f] if f in VW else ""}&display=block">' for f in sorted(fams-NOT_GOOGLE))
    page=f'{lib}/templates/_fit{os.getpid()}.html'; open(page,'w',encoding='utf-8').write(f'<html><head><meta charset="utf-8">{css}<style>body{{margin:0;background:#fff}}svg{{display:block}}</style></head><body></body></html>')
    try:
        with sync_playwright() as p:
            try: b=p.chromium.launch(channel='chrome')
            except Exception: b=p.chromium.launch()
            pg=b.new_page(viewport=dict(width=600,height=780)); pg.goto('file:///'+page.lstrip('/'),wait_until='load')
            for i in ids:
                try:
                    f=f'{lib}/templates/{i}.svg'; s=open(f,encoding='utf-8').read(); W,Hh=map(int,re.search(r'viewBox="0 0 (\d+) (\d+)"',s).groups()); k=min(600/W,780/Hh); w,h=round(W*k),round(Hh*k); pg.evaluate(SET,[s,w,h]); it=iter(pg.evaluate(FIT))
                    def rp(t):
                        r,dx,dy=next(it); o=t[0]
                        if abs(r-1)>=.03: o=re.sub(r'(font-size|letter-spacing)="(-?[\d.]+)"',lambda z:f'{z[1]}="{float(z[2])*r:.1f}"',o)
                        if dx or dy: o=re.sub(r'transform="matrix\(([^)]*)\)"',lambda z:(lambda v:'transform="matrix(%s)"'%' '.join(v[:4]+['%.1f'%(float(v[4])+dx),'%.1f'%(float(v[5])+dy)]))(z[1].split()),o,count=1)
                        return o
                    s=re.sub(r'<text class="t".*?</text>',rp,s,flags=re.S); open(f,'w',encoding='utf-8',newline='\n').write(s); pg.evaluate(SET,[s,w,h])
                    im=Image.open(io.BytesIO(pg.screenshot(clip=dict(x=0,y=0,width=w,height=h)))).convert('RGB'); pv=f'{lib}/previews/{i}.jpg'
                    if os.path.exists(pv): out[i]=round(sum(ImageStat.Stat(ImageChops.difference(Image.open(pv).convert('RGB').resize((150,150)),im.resize((150,150)))).mean)/3/2.55,1)
                    else: im.save(pv,quality=82); out[i]=None
                except Exception as e: out[i]=None; print('could not check',i,repr(e)[:100])
            b.close()
    finally: os.remove(page)
    return out
def sheets(lib,I):
    try: F=ImageFont.load_default(15)
    except TypeError: F=ImageFont.load_default()
    os.makedirs(lib+'/sheets',exist_ok=True)
    for n in range(0,len(I),20):
        L=[r['id'] for r in I[n:n+20] if os.path.exists(f"{lib}/previews/{r['id']}.jpg")]; T=[]
        for i in L: im=Image.open(f'{lib}/previews/{i}.jpg'); im.thumbnail((300,390)); T.append((i,im))
        if not T: continue
        R=[T[k:k+5] for k in range(0,len(T),5)]; S=Image.new('RGB',(1540,sum(max(i.height for _,i in r)+26 for r in R)),'#222'); d=ImageDraw.Draw(S); y=0
        for r in R:
            for k,(i,im) in enumerate(r): S.paste(im,(k*308+4,y+22)); d.text((k*308+4,y+3),i,fill='white',font=F)
            y+=max(i.height for _,i in r)+26
        S.save(f'{lib}/sheets/sheet-{n//20+1:02d}.jpg',quality=80)
def main():
    a=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter); a.add_argument('folder'); a.add_argument('--family',help='name for all of them; default: the name of the folder each file is in'); a.add_argument('--limit',type=int); a.add_argument('--force',action='store_true',help='convert files again that are already in the library'); a=a.parse_args()
    lib=library(); [os.makedirs(f'{lib}/{d}',exist_ok=True) for d in('templates','previews','images')]; ix=lib+'/index.json'; I=json.load(open(ix,encoding='utf-8')) if os.path.exists(ix) else []
    files=[os.path.join(d,f).replace('\\','/') for d,_,F in os.walk(os.path.abspath(a.folder)) for f in sorted(F) if f.lower().endswith(('.psd','.psb')) and not f.startswith('.')]
    known={r['source']:r['id'] for r in I}; todo=[f for f in files if a.force or f not in known]; skipped=len(files)-len(todo); todo=todo[:a.limit] if a.limit else todo
    print(len(files),'PSD files,',skipped,'already in the library,',len(todo),'to convert')
    if not todo: return
    kit={r['family'] for r in json.load(open(os.path.dirname(H)+'/references/index.json',encoding='utf-8'))}; used={r['id'] for r in I}; J=[]
    for f in todo:
        if f in known: J.append(dict(id=known[f],src=f)); continue
        s=re.sub('[^a-z0-9]+','-',(a.family or os.path.basename(os.path.dirname(f))).lower()).strip('-')[:24].strip('-') or 'design'; s='my-'+s if s in kit else s; n=1
        while f'{s}-{n:03d}' in used: n+=1
        used.add(f'{s}-{n:03d}'); J.append(dict(id=f'{s}-{n:03d}',src=f))
    jf=lib+'/jobs.json'; json.dump(J,open(jf,'w',encoding='utf-8'),ensure_ascii=False)
    c=lib+'/conv.json'; os.path.exists(c) and os.remove(c)
    subprocess.run([sys.executable,H+'/psd_to_svg.py',jf,lib+'/templates'],check=True); C={r['id']:r for r in json.load(open(c,encoding='utf-8'))}; ok=[j for j in J if 'err' not in C[j['id']]]
    with ProcessPoolExecutor(4) as p:
        list(p.map(preview,[(j['src'],f"{lib}/previews/{j['id']}.jpg") for j in ok])); n=min(4,max(1,len(ok)//4)); D={}; [D.update(r) for r in p.map(fit,[(lib,[j['id'] for j in ok[i::n]]) for i in range(n)] if ok else [])]
    new=[]
    for j in ok:
        r=C[j['id']]; x=D.get(j['id']); q=r['w']/r['h']; s=re.sub('<defs>.*?</defs>','',open(f"{lib}/templates/{j['id']}.svg",encoding='utf-8').read(),flags=re.S)
        new.append(dict(id=j['id'],family=j['id'].rsplit('-',1)[0],use='',w=r['w'],h=r['h'],ratio='square' if .9<q<1.12 else 'cover' if q>2.2 else 'landscape' if q>1 else 'portrait',lang='bn' if any(re.search('[\u0980-\u09ff]',t['text']) for t in r['texts']) else 'en',fidelity='unchecked' if x is None else 'high' if x<=5 else 'medium' if x<=11 else 'low',difference=x,photos=[],baked_text=bool(len(r['texts'])<=1 or re.search(r'<image data-name="[^"]*(text|packag|price|heading|headline|title|typo)',s,re.I)),images=r['images'],texts=[dict(i=k,**t) for k,t in enumerate(r['texts'])],fonts=r['fonts'],colors=r['colors'],source=j['src']))
    ids={r['id'] for r in new}; I=sorted([r for r in I if r['id'] not in ids]+new,key=lambda r:r['id']); json.dump(I,open(ix,'w',encoding='utf-8'),ensure_ascii=False,separators=(',',':')); sheets(lib,I); os.remove(jf); os.remove(c)
    print('added',len(new),{k:sum(r['fidelity']==k for r in new) for k in('high','medium','low','unchecked')},'| library now',len(I),'|',lib)
    for j in J:
        if 'err' in C[j['id']]: print('  not converted:',os.path.basename(j['src']),C[j['id']]['err'])
if __name__=='__main__': main()
