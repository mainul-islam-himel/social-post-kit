"""Render SVG or HTML to PNG/JPG with the right web fonts, shrink filled text that is too wide, and report layout problems.
  python render.py a.svg b.svg [--out DIR] [--scale 2] [--jpg]
  python render.py page.html --size 1200x628
Needs: pip install playwright pillow, plus Google Chrome (or `playwright install chromium`)."""
import sys,re,os,json,argparse,base64,mimetypes,urllib.parse
from playwright.sync_api import sync_playwright
a=argparse.ArgumentParser(); a.add_argument('files',nargs='+'); a.add_argument('--out'); a.add_argument('--scale',type=float,default=1); a.add_argument('--jpg',action='store_true'); a.add_argument('--size'); a=a.parse_args()
V='Montserrat|Poppins|Work Sans|Fira Sans|Open Sans|Oswald|Raleway|Roboto|Nunito|Lato|Outfit|Montserrat Alternates|Playfair Display|Cinzel|Orbitron|Quicksand|Merriweather|Hind Siliguri|Anek Bangla|Noto Sans Bengali|Noto Serif Bengali|Baloo Da 2|Atma|Mina|Bricolage Grotesque'.split('|')
W={'Lato':'300;400;700;900','Oswald':'300;400;500;600;700','Hind Siliguri':'300;400;500;600;700','Quicksand':'300;400;500;600;700','Baloo Da 2':'400;500;600;700;800','Orbitron':'400;500;600;700;800;900','Cinzel':'400;500;600;700;800;900','Playfair Display':'400;500;600;700;800;900','Anek Bangla':'300;400;500;600;700;800','Open Sans':'300;400;500;600;700;800','Atma':'300;400;500;600;700','Mina':'400;700','Bricolage Grotesque':'300;400;500;600;700;800'}
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); LF=json.load(open(R+'/assets/fonts/fonts.json',encoding='utf-8'))      # bundled Bangla fonts
V+='Exo 2|Barlow Semi Condensed|Barlow Condensed|Archivo|Big Shoulders Display|Unbounded|Anek Latin|Teko|Fredoka|Libre Baskerville|Lora|Arimo|Tinos'.split('|')
W.update({'Anek Latin':'300;400;500;600;700;800','Teko':'300;400;500;600;700','Fredoka':'300;400;500;600;700','Libre Baskerville':'400;700','Lora':'400;500;600;700','Arimo':'400;500;600;700','Tinos':'400;700'})
LOCAL={'Arial','Segoe UI Symbol','FontAwesome','sans-serif','serif'}
def faces(s):
    return ''.join(f"@font-face{{font-family:'{n}';font-weight:{f['weight']};src:url(data:font/ttf;base64,{base64.b64encode(open(R+'/assets/fonts/'+f['file'],'rb').read()).decode()})}}" for n,L in LF.items() if f"'{n}'" in s for f in L)
def css(s):
    fams=set()
    for f in re.findall(r'font-family="([^"]*)"',s): fams.add(re.findall(r"'([^']+)'",f)[-1] if "'" in f else f.split(',')[-1].strip())
    return ''.join(f'<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family={urllib.parse.quote_plus(f)}{":wght@"+W.get(f,"300;400;500;600;700;800;900") if f in V else ""}&display=block">' for f in sorted((fams|({'Hind Siliguri'} if fams&set(LF) else set()))-LOCAL-set(LF)))
def inline(s,d):
    def r(m):
        p=urllib.parse.unquote(m[2]).replace('file:///',''); p=p if os.path.isabs(p) else os.path.join(d,p)
        return m[0] if not os.path.isfile(p) else f'{m[1]}"data:{mimetypes.guess_type(p)[0]};base64,{base64.b64encode(open(p,"rb").read()).decode()}"'
    return re.sub(r'(\bhref=)"(?!data:|https?:|#)([^"]+)"',r,s)
FIT='''()=>{const S=document.querySelector('svg'),V=S.viewBox.baseVal,R=S.getBoundingClientRect(),k=V.width/R.width,w=[];
document.querySelectorAll('text[data-fit]').forEach(t=>{const m=t.transform.baseVal.consolidate()?.matrix,s=m?Math.hypot(m.a,m.b):1,co=m?Math.abs(m.a)/s:1,si=m?Math.abs(m.b)/s:0;
 if(co<.8)return; // vertical or steep text: leave alone
 const max=Math.max(+t.dataset.bw*.3,(+t.dataset.bw-(si>.02?+t.dataset.bh*.8*si:0))/co)*1.06;let b=t.getBBox().width*s;
 if(b>max){const r=max/b;[t,...t.querySelectorAll('tspan')].forEach(e=>{for(const p of['font-size','letter-spacing'])if(e.hasAttribute(p))e.setAttribute(p,(parseFloat(e.getAttribute(p))*r).toFixed(1))});if(r<.72)w.push(`text ${t.dataset.i} shrunk to ${Math.round(r*100)}%: "${t.textContent.slice(0,40)}" - shorten it or add a line break`)}});
document.querySelectorAll('svg text').forEach(t=>{if(t.closest('defs'))return;const b=t.getBoundingClientRect();if(b.width&&(b.left<R.left-2||b.right>R.right+2||b.top<R.top-2||b.bottom>R.bottom+2))w.push(`text ${t.dataset.i??''} leaves the canvas: "${t.textContent.slice(0,40)}"`)});
document.querySelectorAll('image[data-img]').forEach(i=>w.push(`image slot ${i.dataset.img} (${i.dataset.name}) still shows the demo picture`));
const n=document.querySelectorAll('g.photo > rect').length;if(n)w.push(n+' photo slot(s) still grey');return w}'''
with sync_playwright() as p:
    try: b=p.chromium.launch(channel='chrome')
    except Exception: b=p.chromium.launch()
    for f in a.files:
        s=open(f,encoding='utf-8').read(); s=re.sub(r"'(%s)'(?=\")"%'|'.join(map(re.escape,LF)),r"'\1', 'Hind Siliguri'",s); d=os.path.dirname(os.path.abspath(f)); svg=f.lower().endswith('.svg'); o=os.path.join(a.out or d,os.path.splitext(os.path.basename(f))[0]+('.jpg' if a.jpg else '.png')); os.makedirs(os.path.dirname(o),exist_ok=True)
        if a.size: w,h=map(int,a.size.split('x'))
        elif svg: w,h=[round(float(x)) for x in re.search(r'viewBox="[\d.-]+ [\d.-]+ ([\d.]+) ([\d.]+)"',s).groups()]
        else: w,h=1200,1200
        pg=b.new_page(viewport=dict(width=w,height=h),device_scale_factor=a.scale); warn=[]
        if svg:
            pg.set_content(f'<html><head>{css(s)}<style>{faces(s)}body{{margin:0}}text[data-fit]{{font-variant-numeric:lining-nums}}svg{{display:block;width:{w}px;height:{h}px}}</style></head><body>{inline(s,d)}</body></html>',wait_until='load')
            miss=pg.evaluate('[...document.querySelectorAll("link")].filter(l=>!l.sheet).map(l=>l.href)'); warn+=['font not loaded: '+m for m in miss]
        else: pg.goto('file:///'+os.path.abspath(f).replace('\\','/'),wait_until='load')
        pg.evaluate('document.fonts.ready.then(()=>1)')
        if svg: warn+=pg.evaluate(FIT)
        pg.screenshot(path=o,clip=dict(x=0,y=0,width=w,height=h),**({'type':'jpeg','quality':92} if a.jpg else {})); pg.close(); print(o,f'{int(w*a.scale)}x{int(h*a.scale)}'); [print('  !',x) for x in warn]
    b.close()
