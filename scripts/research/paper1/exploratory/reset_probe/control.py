# Control positivo. En cada mutante sobreviviente la transicion de reinicio debe existir.
import csv,subprocess,re,sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
# uso: control.py CARPETA_DE_CORRIDA CLASSPATH
R=Path(sys.argv[1]); J=sys.argv[2]
rows=list(csv.DictReader(open(R/'corpus.csv')))
dirs={}
for i,x in enumerate(rows):
    c=[]
    for p in R.iterdir():
        if p.is_dir() and p.name.split('_',1)[1]==x['module'] and (p/'RstBase.cfg').exists() and (p/x['config']).exists() and (p/'RstBase.cfg').read_text()==(p/x['config']).read_text(errors='replace'):
            n=re.findall(r'([\d,]+) distinct states found',(p/'RstBase.log').read_text()) if (p/'RstBase.log').exists() else []
            if n and n[-1].replace(',','')==x['base_distinct']: c.append(p)
    if len(c)==1: dirs[i]=c[0]
    elif x['status']=='ok': print('ambiguo',x['spec'],x['config'],[q.name for q in c])

def go(t):
    i,x=t; w=dirs[i]
    a=(w/'RstPre.tla').read_text(); m=(w/'RstMut.tla').read_text()
    at=a[a.index('RstAt =='):a.rindex('====')]
    (w/'RstCtl.tla').write_text(m.replace('MODULE RstMut','MODULE RstCtl').rstrip().rstrip('=')+at+'====\n')
    c=(w/'RstPre.cfg').read_text(); c=re.sub(r'(?m)^(SPECIFICATION|INIT|NEXT) .*$','',c)
    (w/'RstCtl.cfg').write_text(c+'\nSPECIFICATION RstSpec\n')
    p=subprocess.run(['java','-Xmx3g','-cp',J,'tlc2.TLC','-metadir',str(w/'mctl'),'-config','RstCtl.cfg','RstCtl'],cwd=w,capture_output=True,text=True,timeout=300)
    (w/'RstCtl.log').write_text(p.stdout+p.stderr)
    return i,x['spec'],x['config'],x['reset_preexists'],p.returncode
idx=[(i,x) for i,x in enumerate(rows) if x['status']=='ok' and x['detected']!='yes']
# la numeracion de carpetas se comprueba por nombre de modulo
idx=[t for t in idx if t[0] in dirs]; print('sobrevivientes emparejados',len(idx))
with ThreadPoolExecutor(4) as e: res=list(e.map(go,idx))
import collections
print(collections.Counter((r[3],r[4]) for r in res))
for r in res:
    if r[4] not in(12,13): print(r)
