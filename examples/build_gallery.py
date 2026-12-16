"""Embed two verified frame manifests and one shared atlas in an offline Canvas workbench."""
from argparse import ArgumentParser
from base64 import b64encode
from hashlib import sha256
from html import escape
from pathlib import Path
import json
import os
import subprocess
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
IDS=("scope","samples","marker")
NAMES={"scope":"示波","samples":"采样","marker":"标记"}


def need(ok,msg):
    if not ok:
        raise ValueError(msg)


def hx(b):
    return sha256(b).hexdigest()


def put(p,b):
    with p.open("xb") as out:
        out.write(b)


def raw(p):
    need(p.is_file() and not p.is_symlink() and p.stat().st_size<=1024*1024,
         "expected a small local atlas file")
    return p.read_bytes()


def declared(folder):
    data=json.loads(raw(folder/"frames.json"))
    need((data.get("schema"),data.get("asset"),data.get("width"),data.get("height"))==
         ("hephaestus.frames.v1","atlas.svg",88,32),"unsupported atlas manifest")
    rows={r["id"]:r for r in data["frames"]}
    need(set(rows)==set(IDS) and len(data["frames"])==3,"unexpected frame names")
    for k,r in rows.items():
        need((r["w"],r["h"],r["y"],r["pivot"])==(24,24,4,[12,12])
             and 0<=r["x"]<=64,"unexpected crop contract")
    return rows


def verify(bundle):
    env=dict(os.environ,PYTHONUTF8="1",PYTHONNOUSERSITE="1")
    env.pop("PYTHONPATH",None)
    p=subprocess.run([sys.executable,"-B","-m","hephaestus_atlas","verify",str(bundle)],
        cwd=ROOT,env=env,capture_output=True,timeout=20,stdin=subprocess.DEVNULL)
    need(p.returncode==0 and not p.stderr,"atlas verify refused: "+p.stderr.decode())
    return json.loads(p.stdout)


def data(b,mime="image/svg+xml"):
    return "data:"+mime+";base64,"+b64encode(b).decode("ascii")


def raster_tiles():
    return "".join('<tr><th scope="row">'+str(s)+(' px · 2×' if s==48 else ' px')+'</th>'+''.join(
        f'<td><canvas width="{s}" height="{s}" data-specimen="{k}" role="img" aria-label="{NAMES[k]} {s} 像素"></canvas></td>'
        for k in IDS)+'</tr>' for s in (16,24,32,48))


def body(pack):
    tool_buttons="".join(f'<button type="button" id="tool-{k}" aria-pressed="false"><canvas id="tool-canvas-{k}" width="24" height="24" aria-hidden="true"></canvas>{NAMES[k]}</button>'
        for k in IDS)
    refs="".join(f'<li><a download="{k}.svg" href="{escape(pack["sources"][k],quote=True)}">另存 {NAMES[k]}源 · {k}.svg</a></li>' for k in IDS)
    return f"""<header><p class="eyebrow">SIGNAL ATLAS KIT · 原创工具栏资产</p>
<h1>图标没坏，是裁框偏了</h1>
<p class="lead">三件原创二维图标用于同一条信号时间轴。下面是用同一张图集实际导入的工具台；切换旧框和修复框，看同一套资源的实际差别。</p></header>
<p id="load-status" class="focus-proof" role="status">正在解码包内的图集；没有连接外部服务。</p>
<div id="gallery-controls" hidden>
<div class="control-row" aria-label="导入裁框"><button type="button" id="mode-fixed" aria-pressed="true">使用修复框</button>
<button type="button" id="mode-old" aria-pressed="false">试用旧裁框（有误）</button></div>
<div class="bench"><p class="bench-label">A / 演示界面　信号采集台</p><h2>示波、采样与时间标记</h2>
<p id="mode-info" role="status">当前用已修框；三件图标均来自实际合并图集。</p>
<div class="bench-tools" aria-label="图层切换">{tool_buttons}</div>
<svg class="signal" id="signal" viewBox="0 0 624 174" role="img" aria-label="示波台上的虚构波形，采样点和标记可用按钮切换"></svg>
<p id="layers" role="status">可见图层：示波、采样。</p></div>
<section><span class="stage">B / 定位问题</span><h2>相同原图，三种看法</h2>
<p>以「采样」为例，原矢量完整，但原来的图集读取框从 x=39 开始，偏了 7 像素。修复只把 x 改回 32，不重绘图标。</p>
<div class="control-row"><label class="field" for="asset-selector">对照图标
<select id="asset-selector"><option value="samples">采样</option><option value="scope">示波</option><option value="marker">标记</option></select></label>
<label class="field" for="density-selector">透明 PNG 像素密度
<select id="density-selector"><option value="24">24 px · 原生 1×</option><option value="48">48 px · 2×</option></select></label></div>
<div class="trio">
<article><h3>独立源矢量</h3><canvas id="source-canvas" width="24" height="24" class="zoom grid-alpha" role="img" aria-label="单枚源SVG的24像素栅格放大"></canvas>
<p class="note">直接从单枚 SVG 解码，不依赖图集裁框。</p></article>
<article class="old"><h3>旧裁框</h3><canvas id="old-canvas" width="24" height="24" class="zoom grid-alpha" role="img" aria-label="错误的图集裁框放大"></canvas><p id="old-box" class="note"></p><p id="old-audit" class="note"></p></article>
<article class="fixed"><h3>修复框</h3><canvas id="fixed-canvas" width="24" height="24" class="zoom grid-alpha" role="img" aria-label="修复后的图集裁框放大"></canvas><p id="fixed-box" class="note"></p><p id="fixed-audit" class="note"></p></article>
</div>
<p id="color-audit" class="focus-proof" role="status"></p>
<p class="note">棋盘是显示透明的底，不是 PNG 的原色。触框检查把 α 大于 12 的最外缘像素计入；不同像素比较 α 和两边均不透明时的 RGB，每通道容差 2。边缘抗锯齿和系统配色会影响视觉，不用截图当颜色仪器。</p>
<a id="download-png" download="samples-24.png">另存采样 · 24 × 24 PNG</a>
</section>
<section><span class="stage">C / 放回真正使用的大小</span><h2>别只在放大图里看细节</h2>
<p>暗界面给图标独立浅色键面；这里则在浅纸面检视缩放识别。小尺寸不靠颜色才能分辨。</p>
<table aria-label="三件真实裁图在不同显示尺寸">
<thead><tr><th>显示大小</th><th>示波</th><th>采样</th><th>标记</th></tr></thead><tbody>{raster_tiles()}</tbody>
</table><p class="note">48 px 行显示真 2× 栅格；16 和 32 px 行用高质量缩图观察。编辑用24格源，交付可另存真实24或48像素的透明PNG。</p></section>
</div>
<section><span class="stage">D / 源文件与复算</span><h2>改源文件，别回头描导出图</h2>
<ul>{refs}
<li><a download="atlas.svg" href="{escape(pack['atlas'],quote=True)}">另存原图不变的 atlas.svg</a> · SHA-256 <code>{escape(pack['atlas_sha'])}</code></li>
<li><a download="frames.json" href="{escape(pack['fixed_download'],quote=True)}">另存修复帧表</a> · <a download="legacy-frames-demo.json" href="{escape(pack['old_download'],quote=True)}">旧帧表（仅复现错误）</a></li></ul>
<details><summary>从编辑到复验</summary><p>在编辑器中改独立 SVG，保留24×24画布、有效的安全几何与留边。
按包内说明生成图集和帧表，用真实导入检查裁边与像素色差。不要在 PNG 上涂改源几何，也不要把有误的旧帧表当作生产素材。</p>
<p>本页运行在浏览器 Canvas，并不声称等同于 Godot；如果要换目标引擎、滤镜或背景，必须在那个项目重测。</p></details>
<noscript><p>当前浏览器禁用了脚本，不能导入、切换图层或栅格化。仍可下载上述 SVG 与帧表，按源码说明复现或查看已附的 PNG。</p></noscript>
</section><footer>三件工程风格图标为原创示范。没有真人美感盲评、真实返工时长或跨设备颜色一致性证据。</footer>"""


def main():
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("legacy",type=Path)
    parser.add_argument("fixed",type=Path)
    parser.add_argument("new_gallery",type=Path)
    a=parser.parse_args()
    try:
        old,fixed=(x.resolve(strict=True) for x in (a.legacy,a.fixed))
        verifying={"legacy":verify(old),"fixed":verify(fixed)}
        f,g=(declared(x) for x in (old,fixed))
        need(f["samples"]["x"]==39 and g["samples"]["x"]==32
             and all(f[k]==g[k] if k!="samples" else {**f[k],"x":32}==g[k] for k in IDS),
             "the pair did not isolate samples.x")
        atlas=raw(fixed/"atlas.svg")
        need(atlas==raw(old/"atlas.svg"),"not literally the same SVG atlas")
        sources={k:raw(fixed/(k+".svg")) for k in IDS}
        need(all(sources[k]==raw(old/(k+".svg")) for k in IDS),"source vector changed")
        pack={"sources":{k:data(v) for k,v in sources.items()},"atlas":data(atlas),"atlas_sha":hx(atlas),
              "old":f,"fixed":g,"old_download":data(raw(old/"frames.json"),"application/json"),
              "fixed_download":data(raw(fixed/"frames.json"),"application/json")}
        src=json.dumps(pack,ensure_ascii=True,sort_keys=True,separators=(",",":"))
        src=src.replace("<","\\u003c").replace(">","\\u003e").replace("&","\\u0026")
        script="const pack = "+src+";\n"+(HERE/"gallery.js").read_text(encoding="utf-8")
        checksum=b64encode(sha256(script.encode("utf-8")).digest()).decode("ascii")
        css=(HERE/"gallery.css").read_text(encoding="utf-8")
        html=f"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src data:; script-src 'sha256-{checksum}'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>Signal Atlas Kit | 图标裁框复验</title><style>{css}</style></head>
<body><main>{body(pack)}</main><script>{script}</script></body></html>"""
        root=a.new_gallery.resolve()
        root.mkdir()
        put(root/"index.html",html.encode("utf-8"))
        proof={"capture":"browser interface from verified artifacts","previous_origin":39,"fixed_origin":32,
               "atlas_sha256":hx(atlas),"master_sha256":{k:hx(v) for k,v in sources.items()},
               "page_sha256":hx(html.encode("utf-8")),"source_bundles_verified":verifying}
        put(root/"proof.json",(json.dumps(proof,ensure_ascii=False,indent=2,sort_keys=True)+"\n").encode())
    except (OSError,ValueError,KeyError,subprocess.TimeoutExpired) as error:
        parser.exit(2, f"Gallery did not finish: {error}\n")
    print("Open index.html. The gallery does not require a network.")


if __name__=="__main__":
    main()
