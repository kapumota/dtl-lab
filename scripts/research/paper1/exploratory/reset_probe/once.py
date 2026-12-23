# Variante con un unico reinicio. uso: once.py CARPETA_DE_CORRIDA CLASSPATH SALIDA.csv
import re,csv,collections,subprocess,sys
from pathlib import Path
src=open(Path(__file__).with_name('control.py')).read().split('def go(t):')[0]; exec(src)
def go(t):
    i,x=t; w=dirs[i]; m=(w/'RstMut.tla').read_text().replace('MODULE RstMut','MODULE RstOne')
    k=re.search(r'\[\]\[RstNext \\/ RstStep\]_(<<.*?>>|\w+|\([^()]*\))',m,re.S)
    if not k: return i,x,'sin_patron',''
    new='(RstUsed = FALSE /\\ [][(RstNext /\\ UNCHANGED RstUsed) \\/ (~RstUsed /\\ RstStep /\\ RstUsed\' = TRUE)]_<<'+k[1]+', RstUsed>>)'
    m=m[:k.start()]+new+m[k.end():]; m=re.sub(r'(EXTENDS [^\n]*\n)',r'\1VARIABLE RstUsed\n',m,count=1)
    (w/'RstOne.tla').write_text(m); (w/'RstOne.cfg').write_text((w/'RstMut.cfg').read_text())
    try: p=subprocess.run(['java','-Xmx3g','-cp',J,'tlc2.TLC','-metadir',str(w/'mone'),'-config','RstOne.cfg','RstOne'],cwd=w,capture_output=True,text=True,timeout=240)
    except subprocess.TimeoutExpired: return i,x,'timeout',''
    o=p.stdout+p.stderr; (w/'RstOne.log').write_text(o)
    return i,x,p.returncode,' '.join(re.findall(r'^Error: (.*(?:violated|reached).*)$',o,re.M))[:110]
def g(x):
    k=set(x['kinds'].split())
    return 'accion_refinamiento' if k&{'action','refinement','unresolved','other'} else 'vivacidad' if 'liveness' in k else 'invariantes' if int(x['invariants'] or 0) else 'nada'
idx=[(i,x) for i,x in enumerate(rows) if x['status']=='ok' and x['detected']=='yes' and i in dirs]
print('detectados emparejados',len(idx))
with ThreadPoolExecutor(2) as e: res=list(e.map(go,idx))
print(collections.Counter((g(x),rc) for i,x,rc,v in res))
with open(sys.argv[3],'w') as h:
    c=csv.writer(h,lineterminator='\n'); c.writerow('spec config grupo propiedades tipos preexistia rc_unico violada_unico violada_ilimitado'.split())
    for i,x,rc,v in res: c.writerow([x['spec'],x['config'],g(x),x['properties'],x['kinds'],x['reset_preexists'],rc,v,x['violated']]); print(x['spec'][:22],x['config'][:24],g(x)[:9],x['reset_preexists'],rc,v[:80],sep='|')
