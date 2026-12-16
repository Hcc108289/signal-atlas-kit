"""Fictional SVG fixture CLI tests; not actual engine-render evidence."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT=Path(__file__).resolve().parents[1]
IDS=("scope","samples","marker")
WRAP='<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="24" height="24">{}</svg>\n'


class AtlasTest(unittest.TestCase):
    def setUp(self):
        t=TemporaryDirectory(prefix="Hephaestus atlas ")
        self.addCleanup(t.cleanup)
        self.root=Path(t.name)
        self.sources=self.root/"style originals"
        self.sources.mkdir()
        items=('<rect x="2" y="2" width="20" height="20" fill="#071553"/>',
               '<path d="M1 2 L12 18 22 2" fill="none" stroke="#0a7d65" stroke-width="2"/>',
               '<circle cx="12" cy="12" r="9" fill="#9cc57f"/>')
        for i,inner in zip(IDS,items):
            (self.sources/(i+".svg")).write_text(WRAP.format(inner),encoding="utf-8")
        self.recipe=self.root/"recipe.json"
        d={"schema":"hephaestus.atlas.v1","revision":1,"provenance":"original-authorized",
           "palette":{"#071553":"#0a7d65","#0a7d65":"#eeee00"}}
        self.recipe.write_text(json.dumps(d),encoding="utf-8")

    def call(self,*args,rc=0):
        p=subprocess.run([sys.executable,"-B","-S","-m","hephaestus_atlas",*map(str,args)],
                         cwd=ROOT,capture_output=True)
        self.assertEqual(p.returncode,rc,(args,p.stdout,p.stderr))
        if rc==0:
            return json.loads(p.stdout)
        self.assertEqual(p.stdout,b"")

    def test_repair_edits_one_frame_and_preserves_asset_bytes(self):
        legacy=self.root/"intentional legacy"
        r=self.call("build",self.sources,self.recipe,legacy)
        self.assertEqual(r["status"],"SYNTHETIC_REGION_DEFECT")
        raw=(legacy/"atlas.svg").read_bytes()
        self.assertIn(b'fill="#0a7d65"',raw)
        self.assertIn(b'stroke="#eeee00"',raw)
        self.assertEqual(sha256(raw).hexdigest(),r["output_sha256"]["atlas.svg"])
        before={p.name:p.read_bytes() for p in legacy.iterdir()}
        checked=self.call("verify",legacy)
        self.assertTrue(checked["verified"])
        fixed=self.root/"corrected"
        result=self.call("repair",legacy,fixed)
        self.assertEqual(result["repair"]["changes"],[{"id":"samples","field":"x","before":39,"after":32}])
        self.assertEqual((fixed/"atlas.svg").read_bytes(),raw)
        self.assertEqual({p.name:p.read_bytes() for p in legacy.iterdir()},before)
        old_frames=json.loads((legacy/"frames.json").read_bytes())
        new_frames=json.loads((fixed/"frames.json").read_bytes())
        self.assertEqual((new_frames["width"],new_frames["height"]),(88,32))
        for i,(old,new) in enumerate(zip(old_frames["frames"],new_frames["frames"])):
            self.assertEqual(new,{**old,"x":32} if i==1 else old)
        self.assertTrue(self.call("verify",fixed)["verified"])
        copy=self.root/"restore"
        self.call("restore",legacy,copy)
        self.assertEqual((copy/"recipe.json").read_bytes(),self.recipe.read_bytes())
        for name in IDS:
            self.assertEqual((copy/(name+".svg")).read_bytes(),(self.sources/(name+".svg")).read_bytes())
        self.call("restore",legacy,copy,rc=2)
        self.call("repair",fixed,self.root/"double repair",rc=2)
        (fixed/"frames.json").write_bytes(b"altered")
        self.call("verify",fixed,rc=2)
        self.assertTrue(self.call("verify",legacy)["verified"])

    def test_reject_non_geometric_or_malformed_assets(self):
        for i,inner in enumerate(('<text x="1" y="2">unsupported</text>',
                                   '<rect width="10" height="10" fill="url(#local)"/>',
                                   '<g transform="translate(4 4)"><circle r="2"/></g>',
                                   '<path d="M1 2 A10 10 0 2 0 16 14"/>',
                                   '<path d="M0 0 L2"/>',
                                   '<rect width="999" height="6"/>')):
            (self.sources/"samples.svg").write_text(WRAP.format(inner),encoding="utf-8")
            target=self.root/f"refused-{i}"
            self.call("build",self.sources,self.recipe,target,rc=2)
            self.assertFalse(target.exists())


if __name__=="__main__":
    unittest.main()
