"""Search the templates of the kit and of the user's own library (built with build_library.py).
  python find.py                             list everything
  python find.py --use price --lang bn       by purpose and language
  python find.py --family sale --ratio square --text off
  python find.py --id sale-01                full spec: text slots, picture slots, fonts, colours"""
import json,argparse,os,sys
from kit import library
sys.stdout.reconfigure(encoding='utf-8')
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); a=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
for k in('family','ratio','text','fidelity','id','use','lang'): a.add_argument('--'+k)
a.add_argument('--limit',type=int,default=40); a=a.parse_args()
I=[]
for d,where in((R+'/references/index.json','kit'),(library()+'/index.json','library')):
    if os.path.exists(d): I+=[dict(r,where=where) for r in json.load(open(d,encoding='utf-8'))]
if a.id:
    r=next((r for r in I if r['id']==a.id),None); print(json.dumps(r,ensure_ascii=False,indent=1) if r else 'no such id')
else:
    has=lambda q,s:not q or q.lower() in s.lower()
    o=[r for r in I if has(a.family,r['family']) and has(a.use,r.get('use','')+' '+r['family']) and (not a.ratio or r['ratio']==a.ratio) and (not a.lang or r['lang']==a.lang) and (not a.fidelity or r['fidelity']==a.fidelity) and has(a.text,' '.join(t['text'] for t in r['texts']))]
    print(len(o),'match')
    for r in o[:a.limit]: print(f"{r['id']:20} {r['w']}x{r['h']} {r['lang']} pictures={len(r.get('images',[]))} {r['where']}"+('' if r['where']=='kit' else ' fidelity='+r['fidelity'])+(' BAKED-TEXT' if r.get('baked_text') else '')+' | '+(r.get('use') or ' / '.join(t['text'].replace('\n',' ')[:28] for t in r['texts'][:5])))
