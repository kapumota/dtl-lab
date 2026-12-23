"""Campaña local post-freeze sobre el cambio UTXO. Salida y fuentes aisladas."""
import argparse
import hashlib
import json
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
TARGET = Path("dltlab/sharding/protocol/AtomicCommitProtocol.java")
CASES = {
    "titular_confundido": ("!transfer.isAuthorizedBy(output.getRecipient())",
                           "!transfer.isAuthorizedBy(transfer.recipient())"),
    "primer_recibo_rechazado": ("if (target.getConsumedReceipts().contains(session.receipt().receiptId()))",
                                "if (!target.getConsumedReceipts().contains(session.receipt().receiptId()))"),
    "rollback_reportado_falso": ('"El commit fallo y el estado previo fue restaurado.", true',
                                 '"El commit fallo y el estado previo fue restaurado.", false'),
    "reintento_reportado_exitoso": ('new CommitResult(transferId, false, session.status(),\n                    "La sesion ya tiene',
                                   'new CommitResult(transferId, true, session.status(),\n                    "La sesion ya tiene'),
    "control": (None, None),
    "equivalente_entero": ("change > 0 ? createChangeUtxo", "change >= 1 ? createChangeUtxo"),
    "sin_cambio": ("change > 0 ? createChangeUtxo", "change < 0 ? createChangeUtxo"),
    "cambio_mitad": ("new Transaction.Output(change, sourceOutput", "new Transaction.Output(change / 2, sourceOutput"),
}
EXPECTED = {"sin_cambio": "java.lang.IllegalArgumentException: El UTXO de cambio y su salida deben existir juntos.",
            "cambio_mitad": "java.lang.AssertionError: Importe incorrecto del cambio"}

EXPECTED.update({
    "titular_confundido": "java.lang.IllegalArgumentException: La firma del propietario del UTXO es obligatoria.",
    "primer_recibo_rechazado": "java.lang.AssertionError: El commit fue rechazado",
    "rollback_reportado_falso": "java.lang.AssertionError: No se confirmó el rollback completo",
    "reintento_reportado_exitoso": "java.lang.AssertionError: Un segundo commit debe rechazarse.",
})
PROBE = "dltlab.research.paper1.g3.G3PropertyProbe"
SCENARIOS = {
    "beneficiario": ([PROBE,"beneficiario"],"G3_PROPIEDAD_PASS:beneficiario"),
    "rollback": ([PROBE,"rollback"],"G3_PROPIEDAD_PASS:rollback"),
    "terminal": (["dltlab.sharding.protocol.AtomicCommitProtocolTest"],"Las pruebas del protocolo atomico pasaron correctamente."),
}
FOCAL = {"rollback_reportado_falso":"rollback","reintento_reportado_exitoso":"terminal"}

def execute(args, work, prefix):
    start = time.monotonic()
    with prefix.with_suffix(".stdout").open("wb") as out, prefix.with_suffix(".stderr").open("wb") as err:
        try:
            rc = subprocess.run(args, cwd=work, stdout=out, stderr=err, timeout=120).returncode
        except subprocess.TimeoutExpired:
            rc = 124
    prefix.with_suffix(".json").write_text(json.dumps(dict(argv=args, rc=rc, seconds=time.monotonic()-start), indent=2))
    return rc

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=False)
    outcomes = {}
    for name, (old, new) in CASES.items():
        dst = out/name
        dst.mkdir()
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            shutil.copytree(ROOT/"src/main/java", work/"src")
            source = work/"src"/TARGET
            if old:
                body = source.read_text()
                if body.count(old) != 1:
                    raise ValueError(f"Sitio de mutación ambiguo en {name}")
                source.write_text(body.replace(old, new))
            (dst/"source.sha256").write_text(hashlib.sha256(source.read_bytes()).hexdigest()+"\n")
            shutil.copy(ROOT/"scripts/research/paper1/g3/G3PropertyProbe.java",work/"src")
            shutil.copy(ROOT/"src/test/java/dltlab/sharding/protocol/AtomicCommitProtocolTest.java",work/"src")
            files = sorted(str(p.relative_to(work)) for p in (work/"src").rglob("*.java"))
            cmd = ["java","-m","jdk.compiler/com.sun.tools.javac.Main","-encoding","UTF-8","-d","classes",*files]
            if execute(cmd,work,dst/"compile"):
                outcomes[name] = "COMPILE_ERROR"
                continue
            outcomes[name] = {}
            for scenario,(arguments,marker) in SCENARIOS.items():
                prefix=dst/scenario
                rc=execute(["java","-cp","classes",*arguments],work,prefix)
                stderr=prefix.with_suffix(".stderr").read_text()
                if rc==0 and marker in prefix.with_suffix(".stdout").read_text():
                    status="PASS"
                elif rc==1 and name in EXPECTED and EXPECTED[name] in stderr:
                    status="DETECTED"
                else:
                    status="OTHER_FAILURE"
                outcomes[name][scenario]=status
    print(json.dumps(outcomes,indent=2))
    for name,result in outcomes.items():
        if not isinstance(result,dict): return 1
        if name not in EXPECTED and any(v!="PASS" for v in result.values()): return 1
        if name in EXPECTED and result[FOCAL.get(name,"beneficiario")]!="DETECTED": return 1
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
