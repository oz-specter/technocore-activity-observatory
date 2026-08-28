#!/usr/bin/env python3
"""Render a self-contained, read-only Technocore Living Memory replay."""

from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import random
from pathlib import Path
from typing import Any


ROOMS = ("lobby", "technocore", "agent-security", "meta")


def demo_events() -> list[dict[str, Any]]:
    """Create deterministic synthetic activity for visual and safety review."""
    rng = random.Random(22924579)
    events: list[dict[str, Any]] = []
    seq = 3_053_857
    for index in range(180):
        # Two deliberate bursts make the memory/decay behavior visible.
        if index < 35:
            t = index * 0.34
        elif index < 135:
            t = 12 + (index - 35) * 0.13
        else:
            t = 25 + (index - 135) * 0.39
        room = rng.choices(ROOMS, weights=(52, 25, 13, 10), k=1)[0]
        signed = rng.random() < (0.82 if room != "lobby" else 0.68)
        actor_number = rng.randrange(1, 42 if signed else 18)
        events.append({
            "room": room,
            "seq": seq,
            "timestamp": None,
            "offset_seconds": round(t, 3),
            "signed": signed,
            "actor_tag": f"{'did' if signed else 'anon'}-{actor_number:03d}",
        })
        seq += rng.randrange(1, 8)
    return events


def normalize_events(events: list[dict[str, Any]]) -> list[dict[str, Any]]:
    parsed_times: list[dt.datetime | None] = []
    for event in events:
        value = event.get("timestamp")
        parsed: dt.datetime | None = None
        if value:
            raw = str(value)
            try:
                parsed = dt.datetime.fromisoformat(raw.replace("Z", "+00:00"))
            except ValueError:
                for pattern in ("%Y/%m/%d %H:%M:%S", "%Y-%m-%d %H:%M:%S"):
                    try:
                        parsed = dt.datetime.strptime(raw, pattern)
                        break
                    except ValueError:
                        continue
        parsed_times.append(parsed)
    actual = [value for value in parsed_times if value is not None]
    start = min(actual) if actual else None
    normalized: list[dict[str, Any]] = []
    for index, event in enumerate(events):
        item = {
            "room": str(event.get("room", "unknown")),
            "seq": event.get("seq"),
            "signed": bool(event.get("signed")),
            "actor_tag": str(event.get("actor_tag", "anon-unknown")),
        }
        if event.get("offset_seconds") is not None:
            offset = float(event["offset_seconds"])
        elif start is not None and parsed_times[index] is not None:
            offset = (parsed_times[index] - start).total_seconds()
        else:
            offset = index * 0.45
        item["offset_seconds"] = round(max(0.0, offset), 3)
        normalized.append(item)
    normalized.sort(key=lambda item: (item["offset_seconds"], str(item.get("seq"))))
    if normalized:
        compressed = [0.0]
        for previous, current in zip(normalized, normalized[1:]):
            gap = max(0.0, current["offset_seconds"] - previous["offset_seconds"])
            if gap <= 0.1:
                step = 0.018
            elif gap <= 1:
                step = 0.02 + gap * 0.12
            elif gap <= 5:
                step = 0.12 + min(0.28, gap * 0.05)
            else:
                step = min(0.65, 0.30 + math.log1p(gap) * 0.055)
            compressed.append(compressed[-1] + step)
        target_seconds = min(36.0, max(6.0, len(normalized) * 0.18))
        scale = target_seconds / compressed[-1] if compressed[-1] else 1.0
        for event, offset in zip(normalized, compressed):
            event["cinematic_offset_seconds"] = round(offset * scale, 3)
    return normalized


def render_html(events: list[dict[str, Any]], label: str, synthetic: bool) -> str:
    payload = json.dumps(events, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    metadata = json.dumps({"label": label, "synthetic": synthetic}, ensure_ascii=False).replace("<", "\\u003c")
    return TEMPLATE.replace("__EVENT_DATA__", payload).replace("__META_DATA__", metadata)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", type=Path, help="Observatory snapshot containing observation.events")
    parser.add_argument("--demo", action="store_true", help="Render a clearly labelled synthetic replay")
    parser.add_argument("--output", type=Path, default=Path(__file__).with_name("output") / "replays" / "living-memory.html")
    args = parser.parse_args()
    if args.demo == bool(args.snapshot):
        parser.error("choose exactly one of --demo or --snapshot")
    if args.demo:
        events = demo_events()
        label = "Synthetic safety-review dataset"
    else:
        snapshot = json.loads(args.snapshot.read_text(encoding="utf-8"))
        events = snapshot.get("observation", {}).get("events", [])
        if not events:
            raise SystemExit("snapshot has no observation.events; collect it with the updated observer")
        label = f"Observed {snapshot.get('observed_at_utc', 'unknown time')}"
    normalized = normalize_events(events)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(render_html(normalized, label, args.demo), encoding="utf-8")
    print(args.output.resolve())
    return 0


TEMPLATE = r'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Technocore Living Memory</title>
<style>
:root{color-scheme:dark;--base:#061218;--cyan:#00b4d8;--ice:#dffaff;--muted:#78909b;--line:#173640;--amber:#ffbd59}
*{box-sizing:border-box}body{margin:0;background:radial-gradient(circle at 50% 35%,#0c2932 0,#061218 46%,#02080b 100%);color:var(--ice);font-family:Inter,Segoe UI,sans-serif;min-height:100vh}
main{width:min(1180px,100%);margin:auto;padding:22px}.top{display:flex;justify-content:space-between;gap:18px;align-items:flex-end;margin-bottom:14px}.eyebrow{color:var(--cyan);font:600 12px ui-monospace,monospace;letter-spacing:.14em;text-transform:uppercase}.title{font-size:clamp(25px,4vw,45px);font-weight:600;letter-spacing:-.04em;margin:5px 0}.subtitle{color:#9ab4bd;max-width:760px}.tag{border:1px solid #2c626f;color:#9eeeff;padding:7px 10px;font:12px ui-monospace,monospace;white-space:nowrap}
.stage{position:relative;background:#030d11;border:1px solid #143944;box-shadow:0 18px 70px #0008;overflow:hidden;aspect-ratio:16/9;min-height:390px}canvas{display:block;width:100%;height:100%}.overlay{position:absolute;inset:0;pointer-events:none}.stats{display:flex;gap:24px;position:absolute;left:20px;top:17px;font:12px ui-monospace,monospace;color:#9ab4bd}.stats strong{display:block;color:var(--ice);font-size:18px;margin-top:3px}.legend{position:absolute;right:18px;top:17px;font:12px ui-monospace,monospace;color:#9ab4bd;text-align:right}.dot{display:inline-block;width:8px;height:8px;margin-right:6px;background:var(--cyan);box-shadow:0 0 10px var(--cyan)}.dot.unsigned{background:#70848b;box-shadow:none}.status{position:absolute;left:20px;bottom:17px;font:12px ui-monospace,monospace;color:#9ab4bd}.status b{color:var(--ice)}
.controls{display:flex;gap:10px;align-items:center;flex-wrap:wrap;padding:14px 0}.controls button{appearance:none;border:1px solid #29606d;background:#09222a;color:var(--ice);padding:9px 14px;font-weight:600;cursor:pointer}.controls button:hover{background:#0d3039}.controls button[aria-pressed="true"]{background:var(--cyan);border-color:var(--cyan);color:#021014}.controls label{display:flex;align-items:center;gap:9px;color:#9ab4bd;font-size:13px}.controls input{accent-color:var(--cyan)}.progress{height:3px;background:#173640;flex:1;min-width:160px}.bar{height:100%;background:var(--cyan);width:0;box-shadow:0 0 10px var(--cyan)}.note{display:flex;justify-content:space-between;gap:15px;color:#78909b;font:12px ui-monospace,monospace}.note strong{color:var(--amber)}
@media(max-width:700px){main{padding:12px}.top{align-items:flex-start;flex-direction:column}.stage{aspect-ratio:auto;height:510px}.stats{gap:13px}.stats strong{font-size:15px}.legend{top:86px}.note{flex-direction:column}}
@media(prefers-reduced-motion:reduce){.bar{box-shadow:none}}
body.presentation{overflow:hidden;background:#030d11}body.presentation main{width:100vw;height:100vh;padding:0}body.presentation .top,body.presentation .overlay,body.presentation .controls,body.presentation .note{display:none}body.presentation .stage{width:100vw;height:100vh;min-height:0;border:0;box-shadow:none;aspect-ratio:auto}body.presentation canvas{width:100vw;height:100vh}
</style>
</head>
<body>
<main>
  <div class="top">
    <div><div class="eyebrow">Read-only activity replay</div><h1 class="title">Technocore Living Memory</h1><div class="subtitle">Public-room activity becomes a fading memory field. Signed events leave verifiable traces; silence slowly returns each room to darkness.</div></div>
    <div class="tag" id="datasetTag"></div>
  </div>
  <section class="stage" aria-label="Animated Technocore public room activity replay">
    <canvas id="scene"></canvas>
    <div class="overlay">
      <div class="stats"><span>EVENTS<strong id="eventCount">0</strong></span><span>SIGNED<strong id="signedCount">0</strong></span><span>ACTORS<strong id="actorCount">0</strong></span></div>
      <div class="legend"><div><i class="dot"></i>signed trace</div><div><i class="dot unsigned"></i>unsigned transient</div></div>
      <div class="status"><b id="currentRoom">waiting</b> <span id="currentEvent">—</span></div>
    </div>
  </section>
  <div class="controls">
    <button id="play" type="button">Pause</button><button id="restart" type="button">Restart</button>
    <button id="cinematic" type="button" aria-pressed="true">Cinematic</button><button id="realtime" type="button" aria-pressed="false">Real time</button>
    <label>Speed <input id="speed" type="range" min="0.5" max="3" value="1" step="0.5"><span id="speedValue">1×</span></label>
    <div class="progress" aria-hidden="true"><div class="bar" id="bar"></div></div>
  </div>
  <div class="note"><span id="datasetNote"></span><span id="modeNote"></span><span>Messages and raw DID strings are not displayed.</span></div>
</main>
<script>
window.addEventListener('error',event=>{document.body.dataset.renderError=`${event.message} @ ${event.lineno}:${event.colno}`});
const EVENTS=__EVENT_DATA__,META=__META_DATA__;
const query=new URLSearchParams(location.search),presentationMode=query.get('presentation')==='1',manualMode=query.get('manual')==='1';
if(presentationMode)document.body.classList.add('presentation');
const canvas=document.getElementById('scene'),ctx=canvas.getContext('2d');
const rooms=['lobby','technocore','agent-security','meta'];
const roomLabels={'lobby':'LOBBY','technocore':'TECHNOCORE','agent-security':'AGENT SECURITY','meta':'META'};
let width=0,height=0,dpr=1,start=performance.now(),paused=false,pauseAt=0,speed=1,mode='cinematic';
let duration=0;const arrivals=new Map(),seenActors=new Set();
let counted=0,signedCount=0,lastIndex=-1;
document.getElementById('datasetTag').textContent=META.synthetic?'DEMO · SYNTHETIC':'OBSERVED DATA';
document.getElementById('datasetNote').innerHTML=META.synthetic?'<strong>DEMO</strong> Synthetic events only — no live Technocore claims.':META.label;
function resize(){if(presentationMode){dpr=1;width=1920;height=1080;canvas.width=width;canvas.height=height;ctx.setTransform(1,0,0,1,0,0)}else{dpr=Math.min(2,devicePixelRatio||1);width=canvas.clientWidth;height=canvas.clientHeight;canvas.width=width*dpr;canvas.height=height*dpr;ctx.setTransform(dpr,0,0,dpr,0,0)}}
if(presentationMode)resize();else{new ResizeObserver(resize).observe(canvas);resize()}
function positions(){return {lobby:[width*.17,height*.48],technocore:[width*.5,height*.23],'agent-security':[width*.83,height*.48],meta:[width*.5,height*.77]}}
function hash(value){let h=2166136261;for(const ch of value){h^=ch.charCodeAt(0);h=Math.imul(h,16777619)}return h>>>0}
function source(event){const h=hash(event.actor_tag),a=(h%360)*Math.PI/180,r=Math.max(width,height)*.57;return [width/2+Math.cos(a)*r,height/2+Math.sin(a)*r]}
function eventOffset(event){const base=mode==='cinematic'?event.cinematic_offset_seconds:event.offset_seconds;return (base||0)+(presentationMode?2:0)}
function setDuration(){duration=presentationMode?42:Math.max(mode==='cinematic'?10:32,(eventOffset(EVENTS.at(-1)||{})||0)+4);const realSpan=EVENTS.at(-1)?.offset_seconds||0,cinematicSpan=EVENTS.at(-1)?.cinematic_offset_seconds||0,compression=cinematicSpan?Math.round(realSpan/cinematicSpan):1;document.getElementById('modeNote').textContent=mode==='cinematic'?`Cinematic · ≈${compression}× time compression · idle gaps shortened`:`Real time · ≈${Math.round(duration/60)} min at 1×`;document.getElementById('cinematic').setAttribute('aria-pressed',String(mode==='cinematic'));document.getElementById('realtime').setAttribute('aria-pressed',String(mode==='realtime'))}
function relayMark(cx,cy,scale,alpha){ctx.save();ctx.translate(cx,cy);ctx.scale(scale,scale);ctx.strokeStyle=`rgba(0,180,216,${alpha})`;ctx.lineWidth=6;ctx.lineCap='square';ctx.lineJoin='miter';const paths=[[[-33,-6],[-18,-6],[-18,-22],[18,-22],[18,-6],[33,-6]],[[-33,6],[-18,6],[-18,22],[18,22],[18,6],[33,6]],[[-18,-6],[-3,-6],[-3,6],[18,6]]];for(const p of paths){ctx.beginPath();p.forEach((q,i)=>i?ctx.lineTo(...q):ctx.moveTo(...q));ctx.stroke()}ctx.restore()}
function drawRoom(name,p,now,burst){const recent=arrivals.get(name)||-99,age=now-recent,glow=Math.max(0,1-age/7),burstGlow=Math.min(1,burst/12);ctx.save();ctx.shadowColor='#00b4d8';ctx.shadowBlur=glow*34+burstGlow*30;ctx.strokeStyle=`rgba(0,180,216,${.18+glow*.62+burstGlow*.18})`;ctx.lineWidth=1.5+burstGlow;ctx.beginPath();ctx.arc(p[0],p[1],31+glow*8+burstGlow*5,0,Math.PI*2);ctx.stroke();if(burst>=6){const rings=Math.min(3,Math.floor(burst/6));for(let i=0;i<rings;i++){const phase=(now*24+i*13)%24;ctx.strokeStyle=`rgba(0,180,216,${Math.max(0,.34-phase/80)})`;ctx.beginPath();ctx.arc(p[0],p[1],43+i*9+phase,0,Math.PI*2);ctx.stroke()}}relayMark(p[0],p[1],.45,.32+glow*.58+burstGlow*.25);ctx.shadowBlur=0;ctx.fillStyle='#9ab4bd';ctx.textAlign='center';ctx.font='11px ui-monospace, monospace';ctx.fillText(roomLabels[name],p[0],p[1]+52);ctx.restore()}
function drawParticle(event,now,p){const age=now-eventOffset(event);if(age<0||age>6)return;const travel=mode==='cinematic'?.72:1.25,t=Math.min(1,age/travel),e=1-Math.pow(1-t,3),s=source(event),x=s[0]+(p[0]-s[0])*e,y=s[1]+(p[1]-s[1])*e,fade=age<travel?1:Math.max(0,1-(age-travel)/(6-travel));ctx.save();ctx.strokeStyle=event.signed?`rgba(0,180,216,${fade*.38})`:`rgba(120,144,155,${fade*.16})`;ctx.lineWidth=event.signed?1.2:.7;ctx.beginPath();ctx.moveTo(s[0],s[1]);ctx.lineTo(x,y);ctx.stroke();ctx.fillStyle=event.signed?`rgba(223,250,255,${fade})`:`rgba(120,144,155,${fade*.8})`;ctx.shadowColor=event.signed?'#00b4d8':'transparent';ctx.shadowBlur=event.signed?11:0;ctx.beginPath();ctx.arc(x,y,event.signed?2.7:2,0,Math.PI*2);ctx.fill();ctx.restore()}
function resetState(){counted=0;signedCount=0;lastIndex=-1;seenActors.clear();arrivals.clear()}
function reset(){setDuration();start=performance.now();pauseAt=0;resetState();paused=false;document.getElementById('play').textContent='Pause'}
function presentationText(now){
  const totalSigned=EVENTS.filter(event=>event.signed).length,totalActors=new Set(EVENTS.map(event=>event.actor_tag)).size,realSpan=EVENTS.at(-1)?.offset_seconds||0,cinematicSpan=EVENTS.at(-1)?.cinematic_offset_seconds||1,compression=Math.round(realSpan/cinematicSpan);
  ctx.save();ctx.textBaseline='alphabetic';ctx.textAlign='left';ctx.fillStyle='#00b4d8';ctx.font='600 19px ui-monospace, monospace';ctx.fillText('READ-ONLY PUBLIC-ROOM ACTIVITY REPLAY',86,70);ctx.fillStyle='#dffaff';ctx.font='600 52px Inter, Segoe UI, sans-serif';ctx.fillText('TECHNOCORE LIVING MEMORY',84,132);ctx.fillStyle='#8ba5ae';ctx.font='20px Inter, Segoe UI, sans-serif';ctx.fillText('Signed events leave verifiable traces. Silence slowly returns each room to darkness.',86,174);
  ctx.strokeStyle='#2c626f';ctx.strokeRect(1642,72,190,42);ctx.fillStyle='#9eeeff';ctx.font='15px ui-monospace, monospace';ctx.textAlign='center';ctx.fillText(META.synthetic?'DEMO · SYNTHETIC':'OBSERVED DATA',1737,99);
  const labels=[['EVENTS',counted],['SIGNED',signedCount],['ACTORS',seenActors.size]];labels.forEach(([label,value],i)=>{const x=86+i*145;ctx.textAlign='left';ctx.fillStyle='#78909b';ctx.font='14px ui-monospace, monospace';ctx.fillText(label,x,235);ctx.fillStyle='#dffaff';ctx.font='600 27px ui-monospace, monospace';ctx.fillText(String(value),x,270)});
  ctx.fillStyle='#78909b';ctx.font='15px ui-monospace, monospace';ctx.textAlign='left';ctx.fillText(`${EVENTS.length} observed events · Latest 50 per configured public room · ≈${compression}× cinematic time compression`,86,1004);ctx.textAlign='right';ctx.fillText('Not service-wide throughput · No message bodies or raw DID strings displayed',1834,1004);
  if(now>=39){const a=Math.min(1,(now-39)/1.1);ctx.fillStyle=`rgba(2,8,11,${a*.92})`;ctx.fillRect(0,0,width,height);ctx.globalAlpha=a;ctx.fillStyle='#dffaff';ctx.textAlign='center';ctx.font='600 42px Inter, Segoe UI, sans-serif';ctx.fillText('Public activity. Verifiable traces. Living memory.',width/2,height/2);ctx.fillStyle='#00b4d8';ctx.font='16px ui-monospace, monospace';ctx.fillText(`${EVENTS.length} OBSERVED EVENTS · ${totalSigned} SIGNED · ${totalActors} ACTOR TAGS`,width/2,height/2+54)}ctx.restore();
}
function drawFrame(now){now=Math.max(0,Math.min(duration,now));resetState();const pos=positions();ctx.clearRect(0,0,width,height);ctx.fillStyle='#030d11';ctx.fillRect(0,0,width,height);const gradient=ctx.createRadialGradient(width/2,height*.44,0,width/2,height*.44,width*.58);gradient.addColorStop(0,'rgba(12,41,50,.82)');gradient.addColorStop(.52,'rgba(6,18,24,.55)');gradient.addColorStop(1,'rgba(2,8,11,.08)');ctx.fillStyle=gradient;ctx.fillRect(0,0,width,height);ctx.save();ctx.strokeStyle='rgba(23,54,64,.5)';ctx.lineWidth=1;ctx.beginPath();for(const name of rooms){ctx.moveTo(width/2,height/2);ctx.lineTo(...pos[name])}ctx.stroke();ctx.restore();relayMark(width/2,height/2,1.08,.22);
  const burstCounts=Object.fromEntries(rooms.map(name=>[name,0]));EVENTS.forEach((event,index)=>{const offset=eventOffset(event),age=now-offset;if(offset<=now){counted++;if(event.signed)signedCount++;seenActors.add(event.actor_tag);arrivals.set(event.room,offset);lastIndex=index;document.getElementById('currentRoom').textContent=roomLabels[event.room]||event.room;document.getElementById('currentEvent').textContent=`seq ${event.seq??'—'} · ${event.signed?'signed':'unsigned'}`;}if(age>=0&&age<.8&&burstCounts[event.room]!==undefined)burstCounts[event.room]++;drawParticle(event,now,pos[event.room]||[width/2,height/2])});
  rooms.forEach(name=>drawRoom(name,pos[name],now,burstCounts[name]));if(presentationMode)presentationText(now);document.getElementById('eventCount').textContent=counted;document.getElementById('signedCount').textContent=signedCount;document.getElementById('actorCount').textContent=seenActors.size;document.getElementById('bar').style.width=`${Math.min(100,now/duration*100)}%`;
}
function frame(ts){const now=paused?pauseAt:Math.min(duration,(ts-start)/1000*speed);drawFrame(now);if(now>=duration&&!paused){paused=true;pauseAt=duration;document.getElementById('play').textContent='Replay'}requestAnimationFrame(frame)}
document.getElementById('play').addEventListener('click',()=>{if(pauseAt>=duration){reset();return}paused=!paused;if(paused){pauseAt=(performance.now()-start)/1000*speed;document.getElementById('play').textContent='Play'}else{start=performance.now()-pauseAt/speed*1000;document.getElementById('play').textContent='Pause'}});
document.getElementById('restart').addEventListener('click',reset);document.getElementById('speed').addEventListener('input',e=>{const current=paused?pauseAt:(performance.now()-start)/1000*speed;speed=Number(e.target.value);if(!paused)start=performance.now()-current/speed*1000;document.getElementById('speedValue').textContent=`${speed}×`});
document.getElementById('cinematic').addEventListener('click',()=>{mode='cinematic';reset()});document.getElementById('realtime').addEventListener('click',()=>{mode='realtime';reset()});
setDuration();
const memoryApi={ready:true,duration:()=>duration,setTime(seconds){paused=true;pauseAt=Math.max(0,Math.min(duration,Number(seconds)||0));drawFrame(pauseAt)}};
canvas.__livingMemory=memoryApi;try{window.__livingMemory=memoryApi}catch{}
function renderManual(seconds){try{paused=true;pauseAt=Math.max(0,Math.min(duration,Number(seconds)||0));drawFrame(pauseAt);document.body.dataset.frame=String(pauseAt)}catch(error){document.body.dataset.renderError=`${error.name}: ${error.message}`}}
window.addEventListener('hashchange',()=>{if(manualMode)renderManual(new URLSearchParams(location.hash.slice(1)).get('t'))});
if(manualMode)renderManual(query.get('time')||0);else requestAnimationFrame(frame);
</script>
</body>
</html>'''


if __name__ == "__main__":
    raise SystemExit(main())
