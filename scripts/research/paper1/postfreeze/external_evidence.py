"""Valida integridad y referencias relativas del paquete de un segundo sistema."""
import csv
import hashlib
import re
import sys
from pathlib import Path

def validate(path):
    root=path.resolve().parent
    with path.open(newline="") as f:
        rows=list(csv.DictReader(f))
    if not rows: raise ValueError("Faltan observaciones externas")
    seen=set()
    for row in rows:
        ident=row["claim_id"]
        if not ident or ident in seen: raise ValueError("ID vacío o duplicado")
        seen.add(ident)
        if not re.fullmatch("[0-9a-f]{40}",row["commit"]) or not row["repository"].startswith("https://"):
            raise ValueError("Procedencia incompleta")
        for key in ["scenario","claim","projection","expected","observed","limit"]:
            if not row[key].strip(): raise ValueError(key)
        for key in ["trace","oracle"]:
            file=(root/row[key]).resolve()
            if not file.is_relative_to(root) or not file.is_file(): raise ValueError(key)
            if hashlib.sha256(file.read_bytes()).hexdigest()!=row[key+"_sha256"]: raise ValueError(key+"_sha256")
    return len(rows)

if __name__=="__main__":
    print(validate(Path(sys.argv[1])), "observaciones con archivos íntegros")
