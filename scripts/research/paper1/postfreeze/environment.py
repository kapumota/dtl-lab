"""Versiones observadas y huellas admitidas.

La campaña congelada usó el JAR de Alloy de Maven Central. Las comprobaciones posteriores usaron
el de la publicación en GitHub. Ambos son Alloy 6.2.0 y la salida registra cuál se usó.
"""
import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path

expected = {"TLC": {"936a262061c914694dfd669a543be24573c45d5aa0ff20a8b96b23d01e050e88": "GitHub, campaña congelada"},
            "Alloy": {"6037cbeee0e8423c1c468447ed10f5fcf2f2743a2ffc39cb1c81f2905c0fdb9d": "Maven Central, campaña congelada",
                      "6b8c1cb5bc93bedfc7c61435c4e1ab6e688a242dc702a394628d9a9801edb78d": "GitHub, comprobaciones posteriores"}}
time_command = os.environ.get("DLT_TIME_COMMAND", "/usr/bin/time")
data = {"time_command": time_command, "platform": platform.platform(), "Python": platform.python_version(), "jars": {}}
for name,flag in [("java","-version"),("javac","-version"),("pdflatex","--version"),("bibtex","--version"),("chktex","--version"),("docker","--version"),("make","--version"),(time_command,"--version")]:
    # La JVM puede anteponer avisos como "Picked up JAVA_TOOL_OPTIONS".
    lines = [line for line in subprocess.run([name,flag],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True).stdout.splitlines() if not line.startswith("Picked up ")] if shutil.which(name) else []
    data[name] = lines[0] if lines else None
for (name,digests),path in zip(expected.items(),map(Path,sys.argv[1:]),strict=True):
    observed = hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None
    data["jars"][name] = dict(path=str(path),expected=sorted(digests),observed=observed,source=digests.get(observed),match=observed in digests)
print(json.dumps(data,indent=2))
sys.exit(0 if all(r["match"] for r in data["jars"].values()) and sys.version_info >= (3, 11) and data["javac"] and data["javac"].startswith("javac 17.") and data["java"] and 'version "17.' in data["java"] else 2)
