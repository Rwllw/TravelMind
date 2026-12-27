"""Offline end-to-end checks. Bundled evidence is read-only during these tests."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from shutil import copy2, copytree

ROOT = Path(__file__).resolve().parent

def rows(p):
    return [json.loads(x) for x in p.read_text(encoding="utf8").splitlines()]

def main():
    if not __debug__:
        raise RuntimeError("Run without Python optimization for assertions")
    with tempfile.TemporaryDirectory(prefix="travelmind-") as tmp:
        dest=Path(tmp)
        for folder in ("agents","algorithms","data","tests","experiments"):
            copytree(ROOT/folder,dest/folder)
        for name in ("app","planner","exporter","verify","benchmark","evaluate","ui_check"):
            copy2(ROOT/(name+".py"),dest)
        def execute(*args):
            subprocess.run([sys.executable,"-B",*args],cwd=dest,check=True)
        execute("verify.py")
        actual=rows(dest/"tests/tests.jsonl")
        reference=rows(ROOT/"tests/tests.jsonl")
        assert len(actual)==100 and all(r["passed"] for r in actual)
        assert [(r["test"],r["run"]["status"]) for r in actual]==[(r["test"],r["run"]["status"]) for r in reference]
        execute("evaluate.py")
        def keys(path):
            return [(r["case"],r["group"],r["passed"]) for r in rows(path/"experiments/online.jsonl")]
        assert len(keys(dest))==30 and keys(dest)==keys(ROOT)
        execute("ui_check.py")
        execute("-c","import pymupdf, json, exporter; from pathlib import Path; x=json.loads(Path('experiments/online.jsonl').read_text(encoding='utf8').splitlines()[2]); doc=pymupdf.open(stream=exporter.pdf(x),filetype='pdf'); assert len(doc)==1 and '840' in doc[0].get_text()")
        print("PASS | 100 regression cases | 30 paired records | 8 pages | PDF export")

if __name__=="__main__":
    main()
