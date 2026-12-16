"""Build, verify, repair or restore an original local icon atlas."""
from argparse import ArgumentParser
from pathlib import Path
import sys
from xml.etree.ElementTree import ParseError
from . import __version__,core as c


def main(argv=None):
    p=ArgumentParser(description=__doc__)
    p.add_argument("--version",action="version",version=__version__)
    sub=p.add_subparsers(dest="action",required=True)
    for name,args in (("build",("sources","recipe","destination")),("verify",("bundle",)),
                      ("repair",("bundle","destination")),("restore",("bundle","destination"))):
        a=sub.add_parser(name)
        for arg in args:
            a.add_argument(arg,type=Path)
    a=p.parse_args(argv)
    try:
        if a.action=="build":
            files,r=c.compile({n:c.raw(a.sources/n) for n in c.NAMES},c.raw(a.recipe))
            out={**r,"receipt_sha256":c.save(a.destination,files,r)}
        else:
            files,r,h=c.check(a.bundle)
            if a.action=="verify":
                out={**r,"verified":True,"receipt_sha256":h}
            elif a.action=="repair":
                old=files["recipe.json"]
                recipe,_=c.recipe(old)
                sources={n:files[n] for n in c.NAMES}
                files,r=c.compile(sources,c.enc({**recipe,"revision":2}),old)
                out={**r,"receipt_sha256":c.save(a.destination,files,r)}
            else:
                a.destination.mkdir(mode=0o700)
                for n in (*c.NAMES,"recipe.json"):
                    c.put(a.destination/n,files[n])
                out={"status":"SOURCE_EXPORTED","source_sha256":r["source_sha256"],
                     "recipe_sha256":r["recipe_sha256"]}
    except c.Refused as e:
        print(str(e),file=sys.stderr)
        return 2
    except (OSError,ValueError,RecursionError,KeyError,TypeError,ParseError):
        print("Local atlas operation could not complete.",file=sys.stderr)
        return 2
    sys.stdout.buffer.write(c.enc(out))
    return 0


if __name__=="__main__":
    raise SystemExit(main())
