"""Interactive campus model: three multi-storey blocks with clickable rooms.
Pure HTML, SVG and JavaScript, so it works offline and needs nothing installed."""
import json

from scenery import scenery

PAGE = """
<style>
 *{box-sizing:border-box} body{margin:0;font-family:"Segoe UI",system-ui,sans-serif;color:#2E2D1D}
 #wrap{display:flex;gap:16px;flex-wrap:wrap;background:linear-gradient(160deg,#F1F2ED,#e4e8d9);
  border:1px solid #A2AC82;border-radius:14px;padding:14px}
 #left{flex:2 1 480px;min-width:300px} #right{flex:1 1 240px;min-width:220px}
 svg{width:100%;height:auto;display:block} #stage{position:relative} #sc{position:absolute;left:0;top:0;height:100%;pointer-events:none}
 .bar{display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin-bottom:8px}
 button{font:inherit;border:1px solid #5B6D49;background:#fff;color:#2E2D1D;border-radius:999px;padding:5px 12px;cursor:pointer}
 button:hover,button.on{background:#5B6D49;color:#fff} button:focus-visible,.w:focus-visible{outline:3px solid #2E2D1D}
 .w{cursor:pointer} .w:hover polygon{stroke:#2E2D1D;stroke-width:2}
 .key{display:flex;gap:12px;flex-wrap:wrap;font-size:13px;margin-top:6px}
 .key i{display:inline-block;width:12px;height:12px;border-radius:3px;border:1px solid #8a8f78;margin-right:5px;vertical-align:-1px}
 #panel{background:#fff;border:1px solid #A2AC82;border-radius:12px;padding:14px;min-height:280px}
 #panel h3{margin:0 0 6px} .pill{display:inline-block;padding:2px 10px;border-radius:999px;font-size:13px;color:#fff}
 table{border-collapse:collapse;width:100%;margin:10px 0;font-size:14px} td{padding:3px 0}
 td:last-child{text-align:right;font-weight:600} p{line-height:1.45;font-size:14px;margin:8px 0 0}
 .sum{font-size:13px;border-top:1px solid #d5dac4;padding-top:8px;margin-top:10px}
 body.night{color:#F1F2ED} body.night #wrap{background:linear-gradient(160deg,#2E2D1D,#16250f);border-color:#5B6D49}
 body.night button{background:#2E2D1D;color:#F1F2ED;border-color:#A2AC82} body.night button:hover,body.night button.on{background:#A2AC82;color:#2E2D1D}
 body.night #panel{background:#2E2D1D;border-color:#5B6D49} body.night .sum{border-color:#5B6D49} body.night .key i{border-color:#A2AC82}
 body.night .w:hover polygon{stroke:#F1F2ED}
 #stage{position:relative} #clouds{position:absolute;left:0;top:0;width:100%;height:100%;pointer-events:none}
 .drift{animation:drift 70s ease-in-out infinite alternate} .drift2{animation:drift 95s ease-in-out infinite alternate-reverse}
 @keyframes drift{from{transform:translateX(-40px)}to{transform:translateX(60px)}}
 @media (prefers-reduced-motion:reduce){.drift,.drift2{animation:none}}
</style>
<div id="wrap"><div id="left">
 <div class="bar"><button onclick="spin(-1)">Rotate left</button><button onclick="spin(1)">Rotate right</button>
  <span style="flex:1"></span><span id="chips"></span></div>
 <div id="stage"><div id="stage"><svg id="map" viewBox="0 0 800 500" role="img" aria-label="Campus model with three blocks"></svg>
 <svg id="sc" viewBox="0 0 800 500" aria-hidden="true">__SCENERY__</svg></div>
 <svg id="clouds" viewBox="0 0 800 500" aria-hidden="true"></svg></div>
 <div class="key" id="key"></div></div>
 <div id="right"><div id="panel"></div></div></div>
<script>
const ROOMS=__DATA__;const NIGHT=__NIGHT__,INK=NIGHT?"#F1F2ED":"#2E2D1D";if(NIGHT)document.body.className="night";
const LOOK={active:["In use","#5B6D49"],protected:["Protected, always on","#0C3C01"],idle:["Idle, normal","#F1F2ED"],
 waste:["Wasting power","#e0a030"],unknown:["Sensor offline","#A2AC82"]};
const BG={"MV Block":[2,0,8,2.2],"Lab Block":[0,4.5,5.5,2.2],"BSN Block":[7,4.5,6.5,2.2]};
const TREES=[[-.5,1],[1,2.9],[5.2,3.3],[11,3.2],[10.6,-.6],[14,3],[.3,7.7],[6.3,7.6],[13.6,7.6],[1,-.6]];
const WALL=NIGHT?"#7a7e6d":"#d3d6c6",FH=.9,C=[6.7,3.8],S=34;let angle=Math.PI/6,sel=null,filt="all";
const svg=document.getElementById("map"),blocks={};
ROOMS.forEach(r=>{const b=blocks[r.block]=blocks[r.block]||{};(b[r.floor]=b[r.floor]||[]).push(r)});
Object.values(blocks).forEach(b=>Object.values(b).forEach(l=>l.sort((a,c)=>a.idx-c.idx)));
function P(x,y,z){const a=x-C[0],b=y-C[1],c=Math.cos(angle),s=Math.sin(angle);
 const rx=a*c-b*s,ry=a*s+b*c;return[400+(rx-ry)*.866*S,285+(rx+ry)*.5*S-z*S,rx,ry]}
function shade(hex,f){const n=parseInt(hex.slice(1),16);
 return"rgb("+[n>>16,(n>>8)&255,n&255].map(v=>Math.round(v*f)).join(",")+")"}
function poly(pts,fill,extra,stroke){return'<polygon points="'+pts.map(p=>p[0].toFixed(1)+","+p[1].toFixed(1)).join(" ")+
 '" fill="'+fill+'" stroke="'+(stroke||(NIGHT?"#2E2D1D":"#8a8f78"))+'" stroke-width="1" '+(extra||"")+'/>'}
function face(ax,fx,a,b,za,zb){return ax=="x"?[P(a,fx,za),P(b,fx,za),P(b,fx,zb),P(a,fx,zb)]:[P(fx,a,za),P(fx,b,za),P(fx,b,zb),P(fx,a,zb)]}
function building(name){
 const[x0,y0,w,d]=BG[name],floors=Object.keys(blocks[name]).map(Number).sort((a,b)=>a-b),nF=floors.length,top=nF*FH;
 const c=Math.cos(angle),s=Math.sin(angle);let h='';
 const sides=[["x",y0,x0,x0+w,0,-1],["x",y0+d,x0,x0+w,0,1],["y",x0,y0,y0+d,-1,0],["y",x0+w,y0,y0+d,1,0]];
 for(const[ax,fx,a,b,nx,ny]of sides){const rx=nx*c-ny*s,ry=nx*s+ny*c;if(rx+ry<=0)continue;
  const f=rx>ry?.97:.8;h+=poly(face(ax,fx,a,b,0,top),shade(WALL,f));
  for(let k=0;k<nF;k++){h+=poly(face(ax,fx,a,b,k*FH,k*FH+.1),shade(NIGHT?"#454838":"#9da08c",f),"","none");
   const rooms=blocks[name][floors[k]];
   if(ax=="x"){const bw=w/rooms.length;rooms.forEach((r,i)=>{const look=LOOK[r.status],dim=filt!="all"&&filt!=r.status;
    h+='<g class="w" tabindex="0" role="button" aria-label="'+r.name+': '+look[0]+'" data-id="'+r.id+'" opacity="'+(dim?.25:1)+'">'+
     poly(face("x",fx,a+i*bw+.15,a+(i+1)*bw-.15,k*FH+.22,k*FH+.72),shade(look[1],f),sel==r.id?'style="stroke:'+INK+';stroke-width:3"':'',"#5B6D49")+'</g>'})}
   else h+=poly(face("y",fx,a+.5,b-.5,k*FH+.22,k*FH+.72),shade(NIGHT?"#3f4a38":"#A2AC82",f),"","#5B6D49")}}
 h+=poly([P(x0,y0,top),P(x0+w,y0,top),P(x0+w,y0+d,top),P(x0,y0+d,top)],NIGHT?"#666a5a":"#b9bdaa");
 const t=P(x0+w/2,y0+d/2,top);
 return h+'<text x="'+t[0]+'" y="'+(t[1]-6)+'" text-anchor="middle" font-size="14" font-weight="700" fill="'+INK+'">'+name+'</text>'}
function tree(x,y){const b=P(x,y,0),t=P(x,y,.8),k=P(x,y,1.2);
 return'<line x1="'+b[0]+'" y1="'+b[1]+'" x2="'+t[0]+'" y2="'+t[1]+'" stroke="#7a5c3a" stroke-width="4"/>'+
 '<circle cx="'+k[0]+'" cy="'+(k[1]+4)+'" r="19" fill="#0C3C01"/><circle cx="'+(k[0]-10)+'" cy="'+(k[1]+9)+'" r="14" fill="#5B6D49"/>'+
 '<circle cx="'+(k[0]+10)+'" cy="'+(k[1]+8)+'" r="15" fill="#A2AC82"/>'}
function skyNight(){
 let h='<defs><linearGradient id="sk" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#2E2D1D"/><stop offset="1" stop-color="#10260b"/></linearGradient>'+
 '<radialGradient id="glow"><stop offset="0" stop-color="#ffffff" stop-opacity=".6"/><stop offset="1" stop-color="#ffffff" stop-opacity="0"/></radialGradient>'+
 '<linearGradient id="beam" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffffff" stop-opacity=".25"/><stop offset="1" stop-color="#ffffff" stop-opacity="0"/></linearGradient></defs>'+
 '<rect width="800" height="500" fill="url(#sk)"/>';
 for(let i=0;i<46;i++)h+='<circle cx="'+((i*97)%800)+'" cy="'+(8+(i*53)%150)+'" r="'+(1+(i%3)*.6)+'" fill="#F1F2ED" opacity="'+(.45+(i%4)*.15)+'"/>';
 h+='<path d="M0 170 Q150 120 300 165 T600 150 T800 160 V260 H0Z" fill="#0C3C01" opacity=".75"/>';
 for(let i=0;i<16;i++){const x=i*52+14,y=158+(i%3)*9,r=20+(i%4)*4;
  h+='<rect x="'+(x-2)+'" y="'+y+'" width="4" height="'+(r+8)+'" fill="#14130c" opacity=".6"/><circle cx="'+x+'" cy="'+y+'" r="'+r+'" fill="'+(i%2?"#0C3C01":"#2f4a26")+'" opacity=".8"/>'}
 for(let k=0;k<7;k++){const a=(100+k*14)*Math.PI/180,L=520,sx=640,sy=70;
  h+='<polygon points="'+sx+","+sy+" "+(sx+Math.cos(a)*L-26)+","+(sy+Math.sin(a)*L)+" "+(sx+Math.cos(a)*L+26)+","+(sy+Math.sin(a)*L)+'" fill="url(#beam)"/>'}
 h+='<circle cx="640" cy="70" r="100" fill="url(#glow)"/><circle cx="640" cy="70" r="32" fill="#F1F2ED"/>'+
  '<circle cx="630" cy="62" r="6" fill="#dcddd2"/><circle cx="652" cy="80" r="8" fill="#dcddd2"/><circle cx="648" cy="56" r="4" fill="#dcddd2"/>';
 for(const[x,y,r]of[[24,462,46],[780,468,52]])
  h+='<rect x="'+(x-4)+'" y="'+y+'" width="8" height="60" fill="#14130c" opacity=".7"/><circle cx="'+x+'" cy="'+y+'" r="'+r+'" fill="#0C3C01" opacity=".85"/>';
 return h}
function sky(){if(NIGHT)return skyNight();
 let h='<defs><linearGradient id="sk" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#bdd6d4"/><stop offset="0.75" stop-color="#F1F2ED"/></linearGradient>'+
 '<radialGradient id="glow"><stop offset="0" stop-color="#f7e6a0" stop-opacity=".9"/><stop offset="1" stop-color="#f7e6a0" stop-opacity="0"/></radialGradient>'+
 '<linearGradient id="beam" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#f3d46b" stop-opacity=".35"/><stop offset="1" stop-color="#f3d46b" stop-opacity="0"/></linearGradient></defs>'+
 '<rect width="800" height="500" fill="url(#sk)"/>';
 h+='<path d="M0 170 Q150 120 300 165 T600 150 T800 160 V260 H0Z" fill="#A2AC82" opacity=".45"/>';
 for(let i=0;i<16;i++){const x=i*52+14,y=158+(i%3)*9,r=20+(i%4)*4;
  h+='<rect x="'+(x-2)+'" y="'+y+'" width="4" height="'+(r+8)+'" fill="#2E2D1D" opacity=".35"/><circle cx="'+x+'" cy="'+y+'" r="'+r+'" fill="'+(i%2?"#5B6D49":"#A2AC82")+'" opacity=".55"/>'}
 for(let k=0;k<7;k++){const a=(100+k*14)*Math.PI/180,L=520,sx=640,sy=70;
  h+='<polygon points="'+sx+","+sy+" "+(sx+Math.cos(a)*L-26)+","+(sy+Math.sin(a)*L)+" "+(sx+Math.cos(a)*L+26)+","+(sy+Math.sin(a)*L)+'" fill="url(#beam)"/>'}
 h+='<circle cx="640" cy="70" r="95" fill="url(#glow)"/><circle cx="640" cy="70" r="34" fill="#f2cf5b"/>';
 for(const[x,y,r]of[[24,462,46],[780,468,52]])
  h+='<rect x="'+(x-4)+'" y="'+y+'" width="8" height="60" fill="#2E2D1D" opacity=".5"/><circle cx="'+x+'" cy="'+y+'" r="'+r+'" fill="#0C3C01" opacity=".55"/><circle cx="'+(x+r*.5)+'" cy="'+(y+10)+'" r="'+(r*.7)+'" fill="#5B6D49" opacity=".55"/>';
 return h}
function draw(){
 const g=[[-1,-1],[14.7,-1],[14.7,8.6],[-1,8.6]];
 let h=sky()+poly(g.map(p=>P(p[0],p[1],0)),NIGHT?"#22381b":"#dfe5cf","",NIGHT?"#5B6D49":"#A2AC82");
 const items=Object.keys(BG).map(n=>{const[x,y,w,d]=BG[n],p=P(x+w/2,y+d/2,0);return{k:p[2]+p[3],h:()=>building(n)}})
  .concat(TREES.map(([x,y])=>{const p=P(x,y,0);return{k:p[2]+p[3],h:()=>tree(x,y)}})).sort((a,b)=>a.k-b.k);
 for(const it of items)h+=it.h();
 svg.innerHTML=h;
 svg.querySelectorAll(".w").forEach(el=>{el.onclick=()=>pick(el.dataset.id);
  el.onkeydown=e=>{if(e.key=="Enter"||e.key==" ")pick(el.dataset.id)}})}
function pick(id){sel=id;draw();show()}
function spin(d){angle+=d*Math.PI/4;draw()}
function show(){const el=document.getElementById("panel"),r=ROOMS.find(x=>x.id==sel);
 if(!r){el.innerHTML="<h3>Select a room</h3><p>Click any window on any block to see who is inside, how much power it uses and what the system recommends.</p>";return}
 const l=LOOK[r.status],f=v=>v==null?"Unknown":v,mates=ROOMS.filter(x=>x.block==r.block),n=k=>mates.filter(x=>x.status==k).length;
 el.innerHTML='<h3>'+r.name+'</h3><span class="pill" style="background:'+(r.status=="idle"?"#5B6D49":l[1])+'">'+l[0]+'</span>'+
 '<table><tr><td>Block, floor</td><td>'+r.block+', '+r.floor+'</td></tr><tr><td>People inside</td><td>'+f(r.people)+'</td></tr>'+
 '<tr><td>Expected</td><td>'+f(r.expected)+' kWh</td></tr><tr><td>Actual</td><td>'+f(r.actual)+' kWh</td></tr>'+
 '<tr><td>Avoidable</td><td>'+f(r.waste)+' kWh</td></tr></table><p>'+r.message+'</p>'+
 '<div class="sum">'+r.block+': '+(n("active")+n("protected"))+' in use, '+n("idle")+' idle, '+n("waste")+' wasting</div>'}
document.getElementById("chips").innerHTML=["all","active","idle","waste"].map(k=>
 '<button data-f="'+k+'" class="'+(k=="all"?"on":"")+'">'+({all:"All",active:"In use",idle:"Idle",waste:"Wasting"})[k]+'</button>').join(" ");
document.querySelectorAll("[data-f]").forEach(b=>b.onclick=()=>{filt=b.dataset.f;
 document.querySelectorAll("[data-f]").forEach(x=>x.classList.toggle("on",x==b));draw()});
document.getElementById("key").innerHTML=Object.values(LOOK).map(v=>'<span><i style="background:'+v[1]+'"></i>'+v[0]+'</span>').join("");
function cloud(x,y,k,o){return'<g transform="translate('+x+' '+y+') scale('+k+')" opacity="'+o+'"><ellipse cx="0" cy="24" rx="72" ry="13" fill="#b9c9c8" opacity=".5"/>'+
 '<g fill="#ffffff"><ellipse cx="0" cy="12" rx="70" ry="16"/><circle cx="-34" cy="3" r="20"/><circle cx="-7" cy="-12" r="29"/><circle cx="25" cy="-3" r="22"/><circle cx="48" cy="8" r="14"/></g></g>'}
function bird(x,y,k){return'<path transform="translate('+x+' '+y+') scale('+k+')" d="M0 0q6-7 12 0q6-7 12 0" fill="none" stroke="#2E2D1D" stroke-width="1.6" opacity=".5"/>'}
if(!NIGHT)document.getElementById("clouds").innerHTML='<g class="drift">'+cloud(120,62,1,.95)+cloud(400,118,.7,.85)+'</g><g class="drift2">'+cloud(560,70,.9,.9)+cloud(250,30,.6,.8)+cloud(730,140,.55,.75)+'</g>'+bird(300,70,1)+bird(325,84,.8)+bird(470,48,.7);
draw();show();
</script>
"""


def campus_html(rooms, night=False):
    """rooms: dicts with id, name, block, floor, idx, status, people, expected, actual, waste, message."""
    return PAGE.replace("__DATA__", json.dumps(rooms)).replace("__NIGHT__", "true" if night else "false").replace("__SCENERY__", scenery(night))
