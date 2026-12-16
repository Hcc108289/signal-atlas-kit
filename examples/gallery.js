"use strict";
const ids=["scope","samples","marker"];
const names={scope:"示波",samples:"采样",marker:"标记"};
const NS="http://www.w3.org/2000/svg";
const el=id=>document.getElementById(id);
const msg=(id,s)=>{el(id).textContent=s;};
const buffers={};
const sources={};
const toggled={scope:true,samples:true,marker:false};
let mode="fixed";
let current="samples";
let density=24;

function image(data) {
  return new Promise((resolve,reject)=>{
    const img=new Image();
    img.onload=()=>resolve(img);
    img.onerror=()=>reject(new Error("本地图像未能解码"));
    img.src=data;
  });
}
function canvas(w,h) {
  const box=document.createElement("canvas");
  box.width=w;box.height=h;
  return box;
}
function output(raw,x,y,w,h,ratio=1) {
  const target=canvas(w*ratio,h*ratio);
  const g=target.getContext("2d");
  g.imageSmoothingEnabled=false;
  g.drawImage(raw,x*ratio,y*ratio,w*ratio,h*ratio,0,0,w*ratio,h*ratio);
  return target;
}
function region(asset,variant,ratio=1) {
  const f=pack[variant][asset];
  return output(buffers[ratio],f.x,f.y,f.w,f.h,ratio);
}
function reference(asset,ratio=1) {
  const target=canvas(24*ratio,24*ratio);
  target.getContext("2d").drawImage(sources[asset],0,0,target.width,target.height);
  return target;
}
function display(target, tile, smooth=false) {
  const g=target.getContext("2d");
  g.clearRect(0,0,target.width,target.height);
  g.imageSmoothingEnabled=smooth;
  if(smooth) g.imageSmoothingQuality="high";
  g.drawImage(tile,0,0,target.width,target.height);
}
function pixels(c) {
  return c.getContext("2d").getImageData(0,0,c.width,c.height).data;
}
function stats(a,b) {
  const one=pixels(a);
  const two=pixels(b);
  let edge=0, rgbaDiff=0, opaqueRGB=0, maxAlpha=0, bounds=[a.width,a.height,-1,-1], ink=0;
  for(let i=0;i<one.length;i+=4) {
    const x=(i/4)%a.width;
    const y=Math.floor((i/4)/a.width);
    const alpha=one[i+3];
    const beta=two[i+3];
    if(alpha>12){
      ink++;
      bounds=[Math.min(bounds[0],x),Math.min(bounds[1],y),Math.max(bounds[2],x),Math.max(bounds[3],y)];
      if(x===0||y===0||x===a.width-1||y===a.height-1)edge++;
    }
    const d=Math.abs(alpha-beta);
    maxAlpha=Math.max(maxAlpha,d);
    let local=0;
    if(alpha>=250&&beta>=250){
      for(let k=0;k<3;k++)local=Math.max(local,Math.abs(one[i+k]-two[i+k]));
      opaqueRGB=Math.max(opaqueRGB,local);
    }
    if(d>2||local>2)rgbaDiff++;
  }
  return {bounds,ink,edge,rgbaDiff,opaqueRGB,maxAlpha,w:a.width,h:a.height};
}
function pushSvg(parent,tag,attrs) {
  const n=document.createElementNS(NS,tag);
  for(const [k,v] of Object.entries(attrs))n.setAttribute(k,v);
  parent.appendChild(n);
  return n;
}
function wave() {
  const svg=el("signal");
  svg.replaceChildren();
  const y=t=>87-45*Math.cos(2*Math.PI*1.7*t);
  for(let x=52;x<=572;x+=52)pushSvg(svg,"line",{x1:x,x2:x,y1:20,y2:152,class:"graticule"});
  for(let yv=30;yv<=150;yv+=30)pushSvg(svg,"line",{x1:27,x2:600,y1:yv,y2:yv,class:"graticule"});
  if(toggled.scope){
    let p=[];
    for(let i=0;i<=260;i++){
      const t=i/260;
      p.push((i?"L":"M")+(29+560*t).toFixed(2)+" "+y(t).toFixed(2));
    }
    pushSvg(svg,"path",{d:p.join(" "),class:"signal-line"});
  }
  if(toggled.samples){
    for(let i=0;i<=10;i++){
      const t=i/10;
      const x=29+560*t;
      pushSvg(svg,"line",{x1:x,x2:x,y1:y(t),y2:148,class:"sample-stem"});
      pushSvg(svg,"circle",{cx:x,cy:y(t),r:4.3,class:"sample-dot"});
    }
  }
  if(toggled.marker){
    const t=.40,x=29+560*t;
    pushSvg(svg,"line",{x1:x,x2:x,y1:24,y2:152,class:"marker-line"});
    pushSvg(svg,"path",{d:"M"+(x-5)+" "+y(t)+"l5-5 5 5-5 5z",class:"marker-dot"});
  }
  msg("layers","可见图层："+(ids.filter(k=>toggled[k]).map(k=>names[k]).join("、")||"无")+"。");
}
function drawTools(){
  for(const id of ids){
    display(el("tool-canvas-"+id),region(id,mode));
    el("tool-"+id).setAttribute("aria-pressed",String(toggled[id]));
  }
  wave();
}
function drawComparisons(){
  const orig=reference(current);
  const old=region(current,"old");
  const fixed=region(current,"fixed");
  display(el("source-canvas"),orig);
  display(el("old-canvas"),old);
  display(el("fixed-canvas"),fixed);
  const a=stats(old,orig), b=stats(fixed,orig);
  const previous=pack.old[current], next=pack.fixed[current];
  msg("old-box","源框 ("+previous.x+", "+previous.y+") · "+previous.w+" × "+previous.h);
  msg("fixed-box","源框 ("+next.x+", "+next.y+") · "+next.w+" × "+next.h);
  msg("old-audit","透明边：触框像素 "+a.edge+"；与源颜色或透明度不同 "+a.rgbaDiff+" 像素。");
  msg("fixed-audit","透明边：触框像素 "+b.edge+"；与源颜色或透明度不同 "+b.rgbaDiff+" 像素。");
  msg("color-audit","正确裁框与独立源矢量相比，重合不透明区 RGB 通道最大差 "+b.opaqueRGB+
    "；α 通道最大差 "+b.maxAlpha+"（0–255）。全透明 RGB 不计；这里是同一浏览器，不是跨平台色准。");
  const densityChoice=density/24;
  const dl=el("download-png");
  dl.download=current+"-"+density+".png";
  dl.href=region(current,"fixed",densityChoice).toDataURL("image/png");
  msg("download-png","另存 "+names[current]+" · "+density+" × "+density+" PNG");
}
async function start(){
  try{
    const atlas=await image(pack.atlas);
    if(atlas.naturalWidth!==88||atlas.naturalHeight!==32)throw new Error("图集尺寸与合约不符");
    for(const ratio of [1,2]){
      const off=canvas(88*ratio,32*ratio);
      off.getContext("2d").drawImage(atlas,0,0,off.width,off.height);
      buffers[ratio]=off;
    }
    for(const id of ids) sources[id]=await image(pack.sources[id]);
    for(const c of document.querySelectorAll("canvas[data-specimen]")){
      const ratio=c.width>=32?2:1;
      const tile=region(c.dataset.specimen,"fixed",ratio);
      display(c,tile,tile.width!==c.width);
    }
    for(const id of ids){
      el("tool-"+id).addEventListener("click",()=>{
        toggled[id]=!toggled[id];
        drawTools();
      });
    }
    for(const id of ["fixed","old"]){
      el("mode-"+id).addEventListener("click",()=>{
        mode=id;
        el("mode-fixed").setAttribute("aria-pressed",String(mode==="fixed"));
        el("mode-old").setAttribute("aria-pressed",String(mode==="old"));
        msg("mode-info",mode==="old"?"界面正在用旧框。看中间的采样图标，波形与图集原件没变。":
            "当前用已修框；三件图标均来自实际合并图集。");
        drawTools();
      });
    }
    el("asset-selector").addEventListener("change",e=>{
      current=e.target.value;
      drawComparisons();
    });
    el("density-selector").addEventListener("change",e=>{
      density=Number(e.target.value);
      drawComparisons();
    });
    drawTools();
    drawComparisons();
    // Expose only deterministic authored-fixture observations to offline verification.
    window.signalAtlasEvidence={
      diagnostics:()=>Object.fromEntries(ids.map(id=>[id,{old:stats(region(id,"old"),reference(id)),
                                                            fixed:stats(region(id,"fixed"),reference(id))}])),
      png:(id,size)=>ids.includes(id)&&[24,48].includes(size)
        ?region(id,"fixed",size/24).toDataURL("image/png"):null
    };
    el("gallery-controls").hidden=false;
    msg("load-status","本地图集已解码并导入 Canvas：88 × 32，三件 24 × 24 区域。");
    document.documentElement.dataset.ready="true";
  }catch(error){
    msg("load-status","未能完成本地导入，先保留原资产。"+error.message);
    document.documentElement.dataset.ready="failed";
  }
}
start();
