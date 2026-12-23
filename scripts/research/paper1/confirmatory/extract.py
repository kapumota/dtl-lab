import csv,re,json,hashlib,random
from pathlib import Path
EX=Path(__import__('sys').argv[1])/'specifications'; P=Path(__file__).resolve().parents[1]/'exploratory/reset_probe'  # uso: extract.py RAIZ_DE_Examples
src=(P/'corpus.py').read_text(); ns={}
exec("import re\nfrom pathlib import Path\n"+src[src.index("def strip"):src.index("def sections")]+src[src.index("def definition"):src.index("def run(")],ns)
D0=ns['definition']
def D(dirp,mod,name,seen=None):
    r=D0(dirp,mod,name)
    if r and r.strip(): return r
    if r is not None:
        m=re.search(rf'^[ \t]*{re.escape(name)}[ \t]*==\s*(INSTANCE.*?)(?=^\S)',strip((dirp/f'{mod}.tla').read_text(errors='replace')),re.S|re.M)
        if m: return m[1].rstrip()
    f=dirp/f'{mod}.tla'; seen=seen or set()
    if not f.exists() or mod in seen: return None
    seen.add(mod); t=strip(f.read_text(errors='replace'))
    m=re.search(rf'^[ \t]*{re.escape(name)}(\([^)\n]*\))[ \t]*==(.*?)(?=^[ \t]*(?:LOCAL[ \t]+)?\w+(?:\([^)\n]*\))?[ \t]*==|^[ \t]*(?:THEOREM|LEMMA|ASSUME|VARIABLES?|CONSTANTS?|INSTANCE)\b|^-{{4,}}|^={{4,}}|\Z)',t,re.S|re.M)
    if m: PAR[(mod,name)]=m[1]; return ' '*(m.start(2)-t.rfind('\n',0,m.start(2))-1)+m[2].rstrip()
    e=re.search(r'EXTENDS\s+(\w+(?:\s*,\s*\w+)*)',t)
    for x in re.findall(r'\w+',e[1]) if e else []:
        r=D(dirp,x,name,seen)
        if r: PAR.setdefault((mod,name),PAR.get((x,name),'')); return r
PAR={}; strip=ns['strip']; kind=ns['kind']; strip=ns['strip']
KW=set("IF THEN ELSE LET IN CASE OTHER EXCEPT DOMAIN UNCHANGED ENABLED SUBSET UNION CHOOSE TRUE FALSE INSTANCE WITH EXTENDS BOOLEAN STRING Nat Int Seq Len Append Head Tail Cardinality WF_ SF_".split())
def find(spec,mod,name):
    files=sorted((EX/spec).rglob(mod+'.tla'))
    for f in files:
        d=D(f.parent,mod,name)
        if d: return f.parent,mod,d
    for f in files:
        for g in sorted(f.parent.glob('*.tla')):
            d=D(g.parent,g.stem,name)
            if d: return g.parent,g.stem,d
def clean(d):
    L=[l.rstrip() for l in d.split('\n')]; L=[l for l in L if l.strip()]
    n=min((len(l)-len(l.lstrip()) for l in L),default=0); return '\n'.join(l[n:] for l in L)
def aux(dirp,mod,d,depth=0,seen=None):
    seen=set() if seen is None else seen; out=[]
    bound=set(x for g in re.findall(r'(?:\\[AE]|CHOOSE|\{|\[)\s*(\w+(?:\s*,\s*\w+)*)\s*\\in',d) for x in re.findall(r'\w+',g))
    for m in re.finditer(r'(?<![\w"])([A-Za-z_]\w*)((?:!\w+)*)',d):
        n,chain=m[1],m[2]
        if chain:
            cur=mod
            for i,p in enumerate([n]+chain[1:].split('!')):
                key=(cur,p)
                x=D(dirp,cur,p)
                if x is None:
                    break
                if key not in seen: seen.add(key); out.append(f"{p}{PAR.get((cur,p),'')} ==  \\* vía INSTANCE\n{clean(x)}")
                q=re.search(r'INSTANCE\s+(\w+)',x)
                if q: cur=q[1]
                elif depth<2: out+=aux(dirp,cur,x,depth+1,seen)
        else:
            if n in KW or n in bound or (mod,n) in seen: continue
            x=D(dirp,mod,n)
            if x and len(clean(x))<1500:
                seen.add((mod,n)); out.append(f"{n}{PAR.get((mod,n),'')} ==\n{clean(x)}")
                if depth<1 : out+=aux(dirp,mod,x,depth+1,seen)
    return out
u={}
for x in csv.DictReader(open(P/'evidence/2026-12-16/corpus_163.csv')):
    if x['status']!='ok': continue
    for p in x['properties'].split():
        dp,m,d=find(x['spec'],x['module'],p); k=(x['spec'],p,re.sub(r'\s+',' ',d).strip())
        if k not in u: u[k]=dict(spec=x['spec'],prop=p,module=m,definition=clean(d),aux='\n\n'.join(aux(dp,m,d)),heuristic=kind(dp,m,p))
L=sorted(u.values(),key=lambda r:(r['spec'],r['prop'],r['definition']))
random.Random(20261216).shuffle(L)
for i,r in enumerate(L,1): r['id']=f'P{i:03d}'
for r in L: r['aux']=re.sub(r'INSTANCE\s+\w+','INSTANCE OtroModulo',r['aux'])
json.dump(L,open('items.json','w'),indent=1,ensure_ascii=False)
import collections; print(len(L),collections.Counter(r['heuristic'] for r in L)); print('aux largos',[(r['id'],len(r['aux'])) for r in L if len(r['aux'])>3000],'sin aux',sum(not r['aux'] for r in L))
