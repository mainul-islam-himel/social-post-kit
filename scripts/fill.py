"""Fill a template with new text, colours and photos and write a new SVG.
  python fill.py job.json out.svg
job.json: {"template":"sale-01",
           "texts":{"1":"Aj o kal","2":"50%"},       # key = data-i from find.py --id; "" removes the text; "\\n" = new line;
                                                          # or {"text":"65","size":0.85,"dx":0,"dy":12}
           "colors":{"#C4202F":"#0A7D4F"},               # exact hex swap across the file
           "images":{"0":"C:/cutout.png"},               # key = n in "images" from find.py --id: swaps a demo photo or cutout;
                                                         # "#0A7D4F" = flat colour, "" = remove. Cutouts need a transparent PNG/WebP.
           "photos":["C:/a.jpg","C:/b.jpg"],             # in slot order; "#55C1AC" = flat colour, null = leave grey
           "remove":["Logo"],                            # drop layers/groups by data-name
           "fonts":{"Kaushan Script":"Lobster"}}
The output is self-contained (all pictures embedded). "fonts" takes any Google font family; the bundled one is in assets/fonts/fonts.json.
Bangla text automatically gets a Bangla typeface, zero letter-spacing and no forced caps."""
import sys,json,re,os,base64,mimetypes,io
from kit import library
from html import escape
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT='Kaushan|Yellowtail|Damion|Lobster|Pacifico|Pinyon|Playball|Caveat|Permanent|Berkshire'
BN=re.compile('[\u0980-\u09FF]')
BNF=set(json.load(open(R+'/assets/fonts/fonts.json',encoding='utf-8')))|{'Anek Bangla','Hind Siliguri','Tiro Bangla','Galada','Baloo Da 2','Noto Sans Bengali','Noto Serif Bengali','Atma','Mina'}
def datauri(p):
    if re.match('(data|https?):',p): return p
    if not os.path.exists(p): sys.exit('photo not found: '+p)
    return f"data:{mimetypes.guess_type(p)[0] or 'image/jpeg'};base64,"+base64.b64encode(open(p,'rb').read()).decode()
def bangla(tag):
    fam=re.search(r'font-family="([^"]*)"',tag); w=int((re.search(r'font-weight="(\d+)"',tag) or [0,400])[1]); f=fam[1] if fam else ''
    if any("'%s'"%b in f for b in BNF): return re.sub(r' letter-spacing="[^"]*"','',tag)      # already a Bangla face
    new="'Galada'" if re.search(SCRIPT,f) else "'Anek Bangla'" if w>=700 else "'Hind Siliguri'"
    tag=re.sub(r'font-family="[^"]*"',f'font-family="{new}"',tag) if fam else tag
    return re.sub(r' letter-spacing="[^"]*"','',tag)
def settext(block,new):
    if isinstance(new,dict):             # {"text":..., "size":0.85, "dx":0, "dy":10}: scale and nudge in canvas pixels
        b=settext(block,new['text']) if 'text' in new else block.replace('<text ','<text data-fit="1" ',1); k=new.get('size',1)
        b=re.sub(r'(font-size|letter-spacing)="(-?[\d.]+)"',lambda m:f'{m[1]}="{float(m[2])*k:.1f}"',b)
        return re.sub(r'transform="matrix\(([^)]*)\)"',lambda m:'transform="matrix(%s)"'%' '.join(str(round(float(v)+(new.get('dx',0) if i==4 else new.get('dy',0) if i==5 else 0),4)) for i,v in enumerate(m[1].split())),b,count=1)
    head=re.match(r'<text [^>]*>',block)[0]; spans=re.findall(r'(<tspan[^>]*>)(.*?)</tspan>',block,re.S)
    pad=re.match(' *',spans[0][1])[0] if spans else ''
    if isinstance(new,str) and pad and new[:1]!=' ': new=pad+new      # leading spaces make room for a separate currency sign
    if isinstance(new,list):             # one string per existing styled run
        out=[(t,new[i] if i<len(new) else '') for i,(t,_) in enumerate(spans)]
    else:
        st=[t for t,_ in spans if ' x="' in t]; ys=[float(re.search(r' y="(-?[\d.]+)"',t)[1]) for t in st]; fs=float(re.search(r'font-size="([\d.]+)"',st[-1]+head)[1]); ld=ys[1]-ys[0] if len(ys)>1 else fs*1.2; ln=new.split('\n'); out=[]
        # keep the block optically centred when the number of lines changes
        sh=(len(st)-len(ln))*ld/2 if len(ln)!=len(st) else 0
        for i,l in enumerate(ln):
            t=st[min(i,len(st)-1)]; y=(ys[i] if i<len(ys) else ys[-1]+ld*(i-len(ys)+1))+sh; out.append((re.sub(r' y="[^"]*"',f' y="{y:.1f}"',t),l))
    if BN.search(''.join(l for _,l in out)): head=bangla(head); out=[(bangla(t),l) for t,l in out]
    head=head.replace('<text ','<text data-fit="1" ',1)
    return head+''.join(t+escape(l,False)+'</tspan>' for t,l in out if l)+'</text>'
def drop(s,name):
    m=re.search(r'<(g|path|image|rect)\b[^>]*data-name="'+re.escape(escape(name))+'"[^>]*?(/?)>',s)
    if not m: print('remove: no layer named',name); return s
    if m[2]: return s[:m.start()]+s[m.end():]
    d=0
    for t in re.finditer(r'<g\b[^>]*?(/?)>|</g>',s[m.start():]):
        d+=-1 if t[0]=='</g>' else (0 if t[1] else 1)
        if d==0: return s[:m.start()]+s[m.start()+t.end():]
    return s
def main():
    j=json.load(open(sys.argv[1],encoding='utf-8')); src=j['template']; p=src if src.endswith('.svg') else next((q for q in(f'{R}/templates/{src}.svg',f'{library()}/templates/{src}.svg') if os.path.exists(q)),None) or sys.exit('no such template: '+src); s=open(p,encoding='utf-8').read()
    for n in j.get('remove',[]): s=drop(s,n)
    for k,v in j.get('texts',{}).items():
        m=re.search(rf'<text class="t"[^>]*data-i="{k}".*?</text>',s,re.S); a=0; hit=False
        while True:                        # the same text can appear twice (clip copy + visible copy)
            m=re.compile(rf'<text class="t"[^>]*data-i="{k}".*?</text>',re.S).search(s,a)
            if not m: break
            hit=True; r='' if v in('',None) else settext(m[0],v); s=s[:m.start()]+r+s[m.end():]; a=m.start()+len(r)
        if not hit: print('text slot not found:',k)
    cm={a.upper():b for a,b in j.get('colors',{}).items()}
    if cm: s=re.sub('#[0-9A-Fa-f]{6}\\b',lambda m:cm.get(m[0].upper(),m[0]),s)
    for a,b in j.get('fonts',{}).items(): s=s.replace(f"'{a}'",f"'{b}'")
    for k,v in j.get('images',{}).items():
        m=re.search(rf'<image [^>]*data-img="{k}"[^>]*?/>',s)
        if not m: print('image slot not found:',k); continue
        t=m[0]; g=lambda a:re.search(rf' {a}="([^"]*)"',t)[1]; box=f'x="{g("x")}" y="{g("y")}" width="{g("width")}" height="{g("height")}"'; cut=g('data-kind')=='cutout'
        if not v: s=s.replace(t,''); continue
        if re.fullmatch('#[0-9A-Fa-f]{6}',v): s=s.replace(t,re.sub(r' (preserveAspectRatio|href)="[^"]*"','',t).replace('<image','<rect').replace('/>',f' fill="{v}"/>')); continue
        if cut:
            from PIL import Image
            im=Image.open(v).convert('RGBA'); a=im.getchannel('A')
            if a.getextrema()[0]>200: print(f'warning: image slot {k} is a cutout but {os.path.basename(v)} has no transparent background; it will show as a rectangle')
            im=im.crop(a.getbbox()); im.thumbnail((2000,2000)); f=io.BytesIO(); im.save(f,'WEBP',quality=88); d='data:image/webp;base64,'+base64.b64encode(f.getvalue()).decode()
        else: d=datauri(v)
        old=f'{box} preserveAspectRatio="none" href="{g("href")}"'      # visible layer and its clip copies
        s=s.replace(old,f'{box} preserveAspectRatio="{"xMidYMax meet" if cut else "xMidYMid slice"}" href="{d}"').replace(f' data-img="{k}"','')
    base=os.path.dirname(p)
    s=re.sub(r'href="(\.\./images/[^"]+)"',lambda m:f'href="{datauri(os.path.normpath(os.path.join(base,m[1])))}"',s)
    ph=j.get('photos',[]); n=0
    def slot(m):
        nonlocal n
        q=ph[n] if n<len(ph) else None; n+=1
        if q and re.fullmatch('#[0-9A-Fa-f]{6}',q): return m[1]+f'<path d="M{m[2]} {m[3]}h{m[4]}v{m[5]}h-{m[4]}z" fill="{q}"/></g>'
        return m[0] if not q else m[1]+f'<image x="{m[2]}" y="{m[3]}" width="{m[4]}" height="{m[5]}" preserveAspectRatio="xMidYMid slice" href="{datauri(q)}"/></g>'
    s=re.sub(r'(<g id="photo\d+" class="photo"[^>]*>)<rect x="(-?\d+)" y="(-?\d+)" width="(\d+)" height="(\d+)"[^>]*/><!--.*?--></g>',slot,s,flags=re.S)
    if len(ph)>n: print(f'warning: {len(ph)} photos given, template has {n} slots')
    open(sys.argv[2],'w',encoding='utf-8').write(s); print('wrote',sys.argv[2],'| photo slots',n)
main()
