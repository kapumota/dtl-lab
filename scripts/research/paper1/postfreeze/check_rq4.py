"""Recalcula desde cada result.json y coteja medianas, IQR y censura."""
import argparse
import csv
import hashlib
import json
from collections import defaultdict
from decimal import Decimal as D
from pathlib import Path
from statistics import median

def quantile(values,q):
    ordered=sorted(values)
    h=(len(values)-1)*q
    i=int(h)
    return ordered[i]+(h-i)*(ordered[min(i+1,len(values)-1)]-ordered[i])

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("raw",type=Path)
    ap.add_argument("statistics",type=Path)
    ap.add_argument("output",type=Path)
    args=ap.parse_args()
    data=json.loads((args.raw/"raw-manifest.json").read_text())
    files=next(v for v in data.values() if isinstance(v,list) and v and "task_id" in v[0])
    groups=defaultdict(list)
    args.output.mkdir(parents=True,exist_ok=False)
    with (args.output/"task-map.csv").open("w") as f:
        writer=csv.writer(f);writer.writerow(["id","family","case","status","elapsed_s","RSS_KiB","sha256"])
        for row in files:
            src=(args.raw/row["path"]).read_bytes()
            if hashlib.sha256(src).hexdigest()!=row["sha256"]: raise ValueError(row["path"])
            rec=json.loads(src,parse_float=D)
            tid=rec["task_id"]
            if tid!=row["task_id"]: raise ValueError(tid)
            fam,case,seed,kind,rep=tid.split("__")
            if kind!="measured" or not fam.startswith(("RQ1R4-","RQ4-")): continue
            writer.writerow([tid,fam,case,rec["status"],rec["elapsed_seconds"],rec["max_rss_kb"],row["sha256"]])
            groups[(fam,case)].append(rec)
    with args.statistics.open() as f:
        ref={(r["configuration_id"],r["case_id"],r["metric"]):r for r in csv.DictReader(f)}
    if len(files)!=1272 or len(groups)!=46: raise ValueError("Denominador inesperado")
    with (args.output/"cells.csv").open("w") as f:
        w=csv.writer(f);w.writerow(["family","case","metric","n","completed","timeout","median","q1","q3","iqr","bootstrap_lower_regenerated","bootstrap_upper_regenerated"])
        for (fam,case),rows in sorted(groups.items()):
            if len(rows)!=10 or {r["status"] for r in rows}-{"completed","timeout"}: raise ValueError((fam,case))
            for metric in ["elapsed_seconds","max_rss_kb"]:
                x=[D(r[metric]) for r in rows if r["status"]=="completed"]
                stats=[median(x),quantile(x,D(".25")),quantile(x,D(".75"))] if x else [None]*3
                stats.append(stats[2]-stats[1] if x else None)
                r=ref[(fam,case,metric)]
                if len(x)!=int(r["n_observed"]) or 10-len(x)!=int(r["n_censored"]): raise ValueError(r)
                for v,k in zip(stats,("median","q1","q3","iqr")):
                    if (v is None and r[k]) or (v is not None and abs(v-D(r[k]))>D("0.00000001")): raise ValueError((fam,case,k,v,r[k]))
                w.writerow([fam,case,metric,10,len(x),10-len(x),*stats,r["bootstrap_95_lower"],r["bootstrap_95_upper"]])
    print(f"{len(files)} SHA verificados, {len(groups)} celdas, {sum(map(len,groups.values()))} mediciones")
    for fam in sorted({k[0] for k in groups}):
        pool=[r["elapsed_seconds"] for (f,c),rs in groups.items() if fam==f for r in rs if r["status"]=="completed"]
        print(fam,len(pool),median(pool) if pool else "CENSORED")

if __name__=="__main__":main()
