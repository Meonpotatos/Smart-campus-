"""Clickable flowchart of how the project works. Pure HTML, SVG and JavaScript (works offline)."""

PAGE = """
<style>
 *{box-sizing:border-box} body{margin:0;font-family:"Segoe UI",system-ui,sans-serif;color:#2E2D1D}
 #wrap{display:flex;gap:16px;flex-wrap:wrap;background:linear-gradient(160deg,#F1F2ED,#e4e8d9);border:1px solid #A2AC82;border-radius:14px;padding:14px}
 #left{flex:2 1 500px;min-width:300px} #right{flex:1 1 230px;min-width:220px}
 svg{width:100%;height:auto;display:block} .bar{display:flex;gap:8px;margin-bottom:8px;align-items:center;flex-wrap:wrap}
 button{font:inherit;border:1px solid #5B6D49;background:#F1F2ED;color:#2E2D1D;border-radius:999px;padding:5px 14px;cursor:pointer}
 button:hover{background:#5B6D49;color:#F1F2ED} button:focus-visible,.n:focus-visible{outline:3px solid #0C3C01}
 .n{cursor:pointer} .n:hover .s{stroke-width:3}
 #panel{background:#F1F2ED;border:1px solid #A2AC82;border-radius:12px;padding:14px;min-height:240px}
 #panel h3{margin:0 0 6px} p{line-height:1.5;font-size:14px;margin:8px 0} code{background:#e4e8d9;padding:1px 6px;border-radius:4px}
 body.night{color:#F1F2ED} body.night #wrap{background:linear-gradient(160deg,#2E2D1D,#16250f);border-color:#5B6D49}
 body.night button{background:#2E2D1D;color:#F1F2ED;border-color:#A2AC82} body.night button:hover{background:#A2AC82;color:#2E2D1D}
 body.night #panel{background:#2E2D1D;border-color:#5B6D49} body.night code{background:#0C3C01}
</style>
<div id="wrap"><div id="left"><div class="bar"><button onclick="step(1)">Walk through: next step</button>
 <button onclick="step(0)">Reset</button><span id="count" style="font-size:13px"></span></div>
 <svg id="f" viewBox="0 0 800 780" role="img" aria-label="Flowchart of how the project works"></svg></div>
 <div id="right"><div id="panel"></div></div></div>
<script>
const NIGHT=__NIGHT__;if(NIGHT)document.body.className="night";const LINE=NIGHT?"#F1F2ED":"#2E2D1D";
const KIND={in:["#A2AC82","#2E2D1D","#5B6D49"],proc:["#5B6D49","#F1F2ED","#0C3C01"],dec:["#F1F2ED","#0C3C01","#0C3C01"],
 stop:["#2E2D1D","#F1F2ED","#2E2D1D"],ok:["#0C3C01","#F1F2ED","#0C3C01"],side:["#e4e8d9","#2E2D1D","#5B6D49"]};
const N={
 t:{k:"in",x:20,y:15,w:140,h:50,t:"Timetable\\nclass, exam",d:"Is a class or exam scheduled in this room right now?",f:"table in the dashboard"},
 o:{k:"in",x:175,y:15,w:140,h:50,t:"Room occupancy\\npeople inside",d:"How many people are in the room. If the sensor is offline this stays unknown and is never treated as zero.",f:"calculator.py"},
 c:{k:"in",x:330,y:15,w:140,h:50,t:"Campus occupancy\\npeople on campus",d:"A busy campus raises the expected use of every room.",f:"input"},
 m:{k:"in",x:485,y:15,w:140,h:50,t:"Meter reading\\nactual kWh",d:"The electricity the room is really using.",f:"input"},
 w:{k:"in",x:640,y:15,w:140,h:50,t:"Weather\\nOpen-Meteo",d:"Live temperature and humidity. If the internet is down, safe default values are used and the page says so.",f:"3_predict_and_explain.py"},
 cl:{k:"proc",x:290,y:105,w:220,h:46,t:"Clean the data",d:"Turns text and blanks into numbers. Anything missing stays unknown, so a broken sensor can never cause a shutdown.",f:"calculator.py"},
 nn:{k:"proc",x:250,y:185,w:300,h:46,t:"Neural network predicts expected kWh",d:"A small PyTorch network (7 inputs, 32 and 16 hidden units, 1 output) trained on synthetic data. It runs on this laptop with no outside AI service.",f:"2_train_brain.py"},
 wa:{k:"proc",x:270,y:265,w:260,h:46,t:"Avoidable use = actual - expected",d:"The difference between what the room used and what it should have used. Never below zero.",f:"calculator.py"},
 d1:{k:"dec",x:400,y:395,w:250,h:84,t:"Safe to act?\\nclass, exam, people, server",s:"d",d:"Fixed if/else rules that the AI cannot override. Any class, exam, person inside, server room or missing reading blocks the action.",f:"safety.py"},
 bl:{k:"stop",x:30,y:370,w:200,h:50,t:"Blocked\\nreason shown",d:"The dashboard says exactly why nothing will be shut down.",f:"safety.py"},
 d2:{k:"dec",x:400,y:520,w:250,h:84,t:"Above 0.5 kWh?",s:"d",d:"Small differences are normal noise in the prediction, so only real waste goes forward.",f:"3_predict_and_explain.py"},
 no:{k:"stop",x:30,y:495,w:200,h:50,t:"Normal\\nnothing to do",d:"Usage is close to what was expected.",f:""},
 lm:{k:"proc",x:250,y:635,w:300,h:46,t:"Local language model writes the alert",d:"A small trigram model trained on alert sentences. It writes the words; the numbers always come from the calculator, so it cannot invent figures.",f:"campus_lm.json"},
 d3:{k:"dec",x:400,y:725,w:250,h:84,t:"Person approves?",s:"d",d:"Nothing happens without a human decision.",f:"dashboard"},
 ap:{k:"ok",x:690,y:725,w:190,h:56,t:"Shutdown (simulated)\\nlog Rs and CO2 saved",d:"Rupees use 8 per kWh and CO2 uses 0.82 kg per kWh. The shutdown is simulated in this prototype.",f:"calculator.py"},
 rj:{k:"stop",x:110,y:725,w:190,h:56,t:"No action\\ndecision logged",d:"The rejection is recorded.",f:"dashboard"},
 wt:{k:"side",x:690,y:150,w:180,h:56,t:"Washroom water data\\nflow with nobody inside?",d:"If water keeps flowing for 3 hours or more in an empty washroom, a possible leak is reported.",f:"resources.py"},
 lk:{k:"side",x:690,y:240,w:180,h:50,t:"Leak alert\\nsend maintenance",d:"Maintenance is sent to check. Water is never shut off automatically.",f:"resources.py"},
 so:{k:"side",x:690,y:340,w:180,h:56,t:"Always-on load\\nbest roof for solar",d:"Sizes panels to offset each block's always-on electricity and ranks the roofs by yearly saving.",f:"resources.py"}};
const E=[["t","b","cl","t"],["o","b","cl","t"],["c","b","cl","t"],["m","b","cl","t"],["w","b","cl","t"],["cl","b","nn","t"],["nn","b","wa","t"],
 ["wa","b","d1","t"],["d1","l","bl","r","No"],["d1","b","d2","t","Yes"],["d2","l","no","r","No"],["d2","b","lm","t","Yes"],["lm","b","d3","t"],
 ["d3","r","ap","l","Yes"],["d3","l","rj","r","No"],["wt","b","lk","t"]];
const ORDER=["t","cl","nn","wa","d1","d2","lm","d3","ap"];let at=-1;const svg=document.getElementById("f");
function A(id,s){const n=N[id],cx=n.x+(n.k=="in"||n.k=="side"?n.w/2:0),cy=n.y;
 const box=(n.k=="in"||n.k=="side"||n.x<100&&false);
 // x,y is the centre for wide nodes except inputs and side boxes, which use top-left
 const c=(n.k=="in"||n.k=="side")?[n.x+n.w/2,n.y+n.h/2]:[n.x,n.y+n.h/2];
 return s=="t"?[c[0],c[1]-n.h/2]:s=="b"?[c[0],c[1]+n.h/2]:s=="l"?[c[0]-n.w/2,c[1]]:[c[0]+n.w/2,c[1]]}
function pos(n){return(n.k=="in"||n.k=="side")?[n.x+n.w/2,n.y+n.h/2]:[n.x,n.y+n.h/2]}
function draw(){let h='<defs><marker id="ar" markerWidth="9" markerHeight="9" refX="8" refY="4.5" orient="auto"><path d="M0 0L9 4.5L0 9z" fill="'+LINE+'"/></marker></defs>';
 for(const[a,sa,b,sb,l]of E){const p=A(a,sa),q=A(b,sb),on=at>=0&&ORDER.indexOf(b)<=at&&ORDER.indexOf(b)>=0;
  h+='<line x1="'+p[0]+'" y1="'+p[1]+'" x2="'+q[0]+'" y2="'+q[1]+'" stroke="'+(on?(NIGHT?"#e0a030":"#0C3C01"):LINE)+'" stroke-width="'+(on?3:1.6)+'" marker-end="url(#ar)"/>';
  if(l)h+='<text x="'+((p[0]+q[0])/2)+'" y="'+((p[1]+q[1])/2-6)+'" font-size="13" font-weight="700" text-anchor="middle" fill="'+(NIGHT?"#A2AC82":"#0C3C01")+'">'+l+'</text>'}
 for(const id in N){const n=N[id],k=KIND[n.k],c=pos(n),hot=at>=0&&ORDER[at]==id,lines=n.t.split("\\n");
  let shape=n.s=="d"?'<polygon class="s" points="'+c[0]+","+(c[1]-n.h/2)+" "+(c[0]+n.w/2)+","+c[1]+" "+c[0]+","+(c[1]+n.h/2)+" "+(c[0]-n.w/2)+","+c[1]+'" '
   :'<rect class="s" x="'+(c[0]-n.w/2)+'" y="'+(c[1]-n.h/2)+'" width="'+n.w+'" height="'+n.h+'" rx="10" ';
  shape+='fill="'+k[0]+'" stroke="'+(hot?"#e0a030":k[2])+'" stroke-width="'+(hot?5:1.5)+'"/>';
  const y0=c[1]-(lines.length-1)*8+4;
  h+='<g class="n" tabindex="0" role="button" aria-label="'+lines[0]+'" data-id="'+id+'">'+shape+lines.map((t,i)=>'<text x="'+c[0]+'" y="'+(y0+i*16)+'" font-size="'+(i?11:13)+'" font-weight="'+(i?400:700)+'" text-anchor="middle" fill="'+k[1]+'">'+t+'</text>').join("")+'</g>'}
 svg.innerHTML=h;svg.querySelectorAll(".n").forEach(e=>{e.onclick=()=>show(e.dataset.id);e.onkeydown=ev=>{if(ev.key=="Enter"||ev.key==" ")show(e.dataset.id)}})}
function show(id){const n=N[id];document.getElementById("panel").innerHTML='<h3>'+n.t.replace("\\n"," - ")+'</h3><p>'+n.d+'</p>'+(n.f?'<p>File: <code>'+n.f+'</code></p>':"")}
function step(d){at=d?Math.min(at+1,ORDER.length-1):-1;draw();if(at>=0)show(ORDER[at]);else document.getElementById("panel").innerHTML="<h3>Click any box</h3><p>See what each part does and which file it lives in, or press Walk through.</p>";
 document.getElementById("count").textContent=at>=0?"Step "+(at+1)+" of "+ORDER.length:""}
step(0);
</script>
"""


def flowchart_html(night=False):
    return PAGE.replace("__NIGHT__", "true" if night else "false")
