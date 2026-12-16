"""Compose narrowly scoped SVG geometry and verify an exact one-field repair."""
from hashlib import sha256
import json
from decimal import Decimal
import re
import stat
from xml.etree import ElementTree as ET

IDS=("scope","samples","marker")
NAMES=tuple(x+".svg" for x in IDS)
SCHEMA="hephaestus.atlas.v1"
SVG_NS="http://www.w3.org/2000/svg"
HEX=re.compile(r"#[a-fA-F0-9]{6}|#[a-fA-F0-9]{3}")
REAL=r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)"
NUM=re.compile(REAL)
PATH=re.compile(r"[MmLlHhVvCcSsQqTtAaZz]|"+REAL)
ARITY={"M":2,"L":2,"H":1,"V":1,"C":6,"S":4,"Q":4,"T":2,"A":7,"Z":0}
CAP=64*1024
COMMON={"fill","stroke","stroke-width","stroke-linecap","stroke-linejoin","fill-rule",
        "opacity","fill-opacity","stroke-opacity"}
ELEMENT={
    "g":set(),"rect":{"x","y","width","height","rx","ry"},"circle":{"cx","cy","r"},
    "ellipse":{"cx","cy","rx","ry"},"line":{"x1","y1","x2","y2"},
    "path":{"d"},"polyline":{"points"},"polygon":{"points"},
}
REQUIRED={"rect":{"width","height"},"circle":{"r"},"ellipse":{"rx","ry"},
          "line":{"x1","y1","x2","y2"},"path":{"d"},"polygon":{"points"},"polyline":{"points"},"g":set()}


class Refused(ValueError):
    pass


def require(p,m):
    if not p:
        raise Refused(m)


def h(b):
    return sha256(b).hexdigest()


def enc(d):
    return (json.dumps(d,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()


def decode(b):
    def pairs(items):
        d=dict(items)
        require(len(d)==len(items),"duplicate JSON key")
        return d
    def nonfinite(_):
        raise Refused("invalid numeric value")
    return json.loads(b.decode("utf-8-sig"),object_pairs_hook=pairs,parse_constant=nonfinite)


def raw(path,cap=CAP):
    s=path.lstat()
    require(stat.S_ISREG(s.st_mode) and not getattr(s,"st_file_attributes",0)&0x400 and s.st_size<=cap,
            "invalid file type or size")
    with path.open("rb") as f:
        b=f.read(cap+1)
    require(len(b)==s.st_size,"file changed while reading")
    return b


def recipe(b):
    d=decode(b)
    require(isinstance(d,dict) and set(d)=={"schema","revision","provenance","palette"}
            and d["schema"]==SCHEMA and d["provenance"]=="original-authorized"
            and type(d["revision"]) is int and d["revision"] in (1,2),"invalid declared recipe")
    colors=d["palette"]
    require(isinstance(colors,dict) and len(colors)<=16,"invalid palette")
    normalized={}
    for src,dst in colors.items():
        source=color(src)
        target=color(dst)
        require(source!="none" and target!="none" and source not in normalized,"invalid replacement color")
        normalized[source]=target
    return d,normalized


def color(s):
    if isinstance(s,str) and s=="none":
        return s
    require(isinstance(s,str) and HEX.fullmatch(s),"invalid paint")
    s=s.lower()
    return s if len(s)==7 else "#"+"".join(ch*2 for ch in s[1:])


def num(s,low=-256,high=256):
    require(isinstance(s,str) and 1<=len(s)<=24 and NUM.fullmatch(s),"invalid geometry number")
    number=Decimal(s)
    require(low<=number<=high,"geometry number outside declared limits")
    return s


def tokens(s,pattern):
    require(isinstance(s,str) and 1<=len(s)<=4096,"invalid geometry string")
    out=[]
    end=0
    for found in pattern.finditer(s):
        require(not s[end:found.start()].strip(" \t\r\n,"),"unexpected geometry token")
        out.append(found.group())
        end=found.end()
    require(out and len(out)<=512 and not s[end:].strip(" \t\r\n,"),"invalid token stream")
    return out


def path_data(s):
    w=tokens(s,PATH)
    require(w[0] in ("M","m"),"path must start with a move")
    i=0
    while i<len(w):
        command=w[i]
        k=ARITY.get(command.upper())
        require(k is not None,"explicit path command expected")
        j=i+1
        while j<len(w) and not w[j].isalpha():
            j+=1
        args=w[i+1:j]
        require((k==0 and not args) or (k and len(args)>=k and len(args)%k==0),"wrong path arity")
        for n,v in enumerate(args):
            if command.upper()=="A" and n%7 in (3,4):
                require(v in ("0","1"),"invalid arc flag")
            num(v)
        i=j
    return " ".join(w)


def attrs(src,name,palette):
    allowed=COMMON|ELEMENT.get(name,set())
    require(set(src)<=allowed and REQUIRED.get(name,set())<=set(src),"unknown or missing SVG attribute")
    dest={}
    for key,val in sorted(src.items()):
        if key in ("fill","stroke"):
            checked=color(val)
            val=palette.get(checked,checked)
        elif key=="stroke-linecap":
            require(val in ("butt","round","square"),"invalid line cap")
        elif key=="stroke-linejoin":
            require(val in ("miter","round","bevel"),"invalid line join")
        elif key=="fill-rule":
            require(val in ("nonzero","evenodd"),"invalid fill rule")
        elif key in ("opacity","fill-opacity","stroke-opacity"):
            num(val,0,1)
        elif key in ("width","height","r","rx","ry","stroke-width"):
            num(val,0,256)
        elif key=="d":
            val=path_data(val)
        elif key=="points":
            w=tokens(val,NUM)
            require(len(w)%2==0 and len(w)>=(6 if name=="polygon" else 4),"invalid point count")
            val=" ".join(num(x) for x in w)
        else:
            num(val)
        dest[key]=val
    return dest


def local_tag(s):
    prefix="{"+SVG_NS+"}"
    return s[len(prefix):] if s.startswith(prefix) else s


def safe_vector(b,palette):
    text=b.decode("utf-8-sig")
    require("<!" not in text and "<?" not in text and "\0" not in text,"unsupported XML markup")
    tree=ET.fromstring(text)
    root=local_tag(tree.tag)
    props=dict(tree.attrib)
    require(root=="svg" and props.pop("viewBox","").split()==["0","0","24","24"],"expected 24 unit viewBox")
    for k in ("width","height"):
        require(props.pop(k,"24")=="24","source display size must be 24")
    out=ET.Element("g",attrs(props,"g",palette))
    count=0

    def walk(a,z,depth):
        nonlocal count
        require(depth<=10 and not (a.text or "").strip(),"unsupported nesting or SVG text")
        for kid in a:
            name=local_tag(kid.tag)
            require(name in ELEMENT and not (kid.tail or "").strip(),"unsupported SVG element")
            count+=1
            require(count<=128 and (name=="g" or not list(kid)),"too many shapes or illegal container")
            node=ET.SubElement(z,name,attrs(kid.attrib,name,palette))
            walk(kid,node,depth+1)

    walk(tree,out,0)
    require(any(child.tag!="g" for child in out.iter()),"source has no geometric shape")
    return out


def view_manifest(revision):
    frames=[]
    for i,name in enumerate(IDS):
        x=4+28*i+((7 if revision==1 else 0) if name=="samples" else 0)
        frames.append({"id":name,"x":x,"y":4,"w":24,"h":24,"pivot":[12,12]})
    return {"schema":"hephaestus.frames.v1","asset":"atlas.svg","width":88,"height":32,"frames":frames}


def build_image(sources,palette):
    image=ET.Element("svg",{"xmlns":SVG_NS,"width":"88","height":"32","viewBox":"0 0 88 32"})
    defs=ET.SubElement(image,"defs")
    for i,name in enumerate(IDS):
        clip=ET.SubElement(defs,"clipPath",{"id":"kit-clip-"+name})
        ET.SubElement(clip,"rect",{"x":"0","y":"0","width":"24","height":"24"})
        group=ET.SubElement(image,"g",{"transform":f"translate({4+28*i} 4)",
                                      "clip-path":"url(#kit-clip-"+name+")"})
        group.append(safe_vector(sources[name+".svg"],palette))
    return ET.tostring(image,encoding="utf-8")+b"\n"


def compile(sources,b,previous=None):
    data,colors=recipe(b)
    image=build_image(sources,colors)
    meta=view_manifest(data["revision"])
    encoded=enc(meta)
    report={"schema":"hephaestus.receipt.v1","revision":data["revision"],
            "status":"SYNTHETIC_REGION_DEFECT" if data["revision"]==1 else "ATLAS_BUILT",
            "source_sha256":{n:h(sources[n]) for n in NAMES},"recipe_sha256":h(b),
            "output_sha256":{"atlas.svg":h(image),"frames.json":h(encoded)},
            "verification_scope":"LOCAL_BYTES_NOT_RUNTIME_OR_ARTISTIC_QUALITY"}
    if previous is not None:
        old_recipe,_=recipe(previous)
        require(old_recipe["revision"]==1 and data=={**old_recipe,"revision":2},
                "repair must preserve exact recipe meaning except one revision field")
        old_files,old_report=compile(sources,previous)
        require(old_files["atlas.svg"]==image and old_report["source_sha256"]==report["source_sha256"],
                "repair must keep atlas and sources exact")
        changed=[]
        for prior,after in zip(view_manifest(1)["frames"],meta["frames"]):
            for key in prior:
                if prior[key]!=after[key]:
                    changed.append({"id":prior["id"],"field":key,"before":prior[key],"after":after[key]})
        require(changed==[{"id":"samples","field":"x","before":39,"after":32}],"repair exceeds narrow change")
        report["repair"]={"source_receipt_sha256":h(enc(old_report)),"changes":changed,
                          "atlas_unchanged":True,"source_bytes_unchanged":True}
    files={**sources,"recipe.json":b,"atlas.svg":image,"frames.json":encoded}
    if previous is not None:
        files["previous-recipe.json"]=previous
    return files,report


def put(path,b):
    with path.open("xb") as f:
        f.write(b)


def save(folder,files,report):
    data=enc(report)
    folder.mkdir(mode=0o700)
    for name,b in files.items():
        put(folder/name,b)
    put(folder/"receipt.json",data)
    digest=h(data)
    put(folder/"SEALED.sha256",(digest+"\n").encode())
    return digest


def check(folder):
    sources={n:raw(folder/n) for n in NAMES}
    b=raw(folder/"recipe.json")
    p=folder/"previous-recipe.json"
    prev=raw(p) if p.exists() or p.is_symlink() else None
    files,report=compile(sources,b,prev)
    digest=h(enc(report))
    require(raw(folder/"SEALED.sha256",65)==(digest+"\n").encode() and
            raw(folder/"receipt.json")==enc(report),"receipt differs from recomputation")
    for n,data in files.items():
        require(raw(folder/n,1024*1024)==data,"bundle bytes differ from expected")
    return files,report,digest
