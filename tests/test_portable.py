"""Exercise the installed atlas builder and exact single-frame repair."""
from pathlib import Path
import json
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT=Path(__file__).resolve().parents[1]


class Portable(unittest.TestCase):
    def test_build_repair_restore(self):
        with TemporaryDirectory(prefix="original icons 中文 ") as td:
            p=Path(td)
            def run(*args,rc=0):
                a=subprocess.run([sys.executable,"-B",*map(str,args)],cwd=p,capture_output=True,timeout=35)
                self.assertEqual(a.returncode,rc,a.stderr.decode(errors="replace"))
                return a.stdout
            setup=ROOT/"tools/portable.py"
            src=p/"reviewed.pyz"; other=p/"repeat.pyz"; local=p/"actual app"
            dg=run(setup,"build",ROOT,src).decode().strip()
            self.assertEqual(run(setup,"build",ROOT,other).decode().strip(),dg)
            self.assertEqual(src.read_bytes(),other.read_bytes())
            run(setup,"install",src,"0"*64,local,rc=2)
            self.assertFalse(local.exists())
            run(setup,"install",src,dg,local)
            run(setup,"install",src,dg,local,rc=2)
            a=local/"Hephaestus.pyz"
            v=p/"version one"
            fixed=p/"locally repaired"
            restore=p/"original design"
            recipe=p/"recipe.json"
            recipe.write_text(json.dumps({"schema":"hephaestus.atlas.v1","revision":1,
               "provenance":"original-authorized","palette":{}}),encoding="utf-8")
            srcdir=ROOT/"assets/svg"
            originals={f.name:f.read_bytes() for f in srcdir.glob("*.svg")}
            self.assertEqual(set(originals),{"scope.svg","samples.svg","marker.svg"})
            run(a,"build",srcdir,recipe,v)
            prior={f.name:f.read_bytes() for f in v.iterdir()}
            run(a,"verify",v)
            run(a,"repair",v,fixed)
            run(a,"verify",fixed)
            old=json.loads((v/"frames.json").read_bytes())
            frames={f["id"]:f for f in old["frames"]}
            self.assertEqual(frames["samples"]["x"],39)
            frames["samples"]["x"]=32
            self.assertEqual(old,json.loads((fixed/"frames.json").read_bytes()))
            self.assertEqual((v/"atlas.svg").read_bytes(),(fixed/"atlas.svg").read_bytes())
            run(a,"restore",fixed,restore)
            self.assertEqual({k:(restore/k).read_bytes() for k in originals},originals)
            run(a,"repair",v,fixed,rc=2)
            self.assertEqual({f.name:f.read_bytes() for f in v.iterdir()},prior)
            note=local/"keep"
            note.write_bytes(b"untouched")
            run(setup,"uninstall",local,dg,rc=2)
            self.assertEqual(note.read_bytes(),b"untouched")
            note.unlink()
            run(setup,"uninstall",local,dg)
            self.assertTrue(v.is_dir() and fixed.is_dir() and restore.is_dir())
