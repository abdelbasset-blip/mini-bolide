"""Tests: difficulty, saving, GPU memory, leaderboard, languages, daily challenge, mini-boss, first run, sharing, offline, garage skins, hidden worlds, friends race. Usage: python3 tests/test_difficulty.py
The game is driven through window.__mb.
Browser: CHROME_PATH if set, else the installed google-chrome, else Playwright's own Chromium."""
import json, http.server, mimetypes, os, pathlib, re, shutil, sys, threading
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = (ROOT / "index.html").read_text()

JS = r"""
window.H = {
  start(sea){ localStorage.setItem('mb2_tuto','1'); document.querySelectorAll('#seaSel button')[sea].click(); __mb.startRun(); __mb.manual(); },
  // one frame; obstacles are neutralised so that no hit changes the speed
  step(keep){ __mb.give(3); for(const t of __mb.things) if(t!==keep && t.type!=='deco') t.done=true; __mb.update(1/60); },
  collect(){ __mb.give(3); for(const t of __mb.things) if(t.type==='block'||t.type==='gap') t.done=true; __mb.update(1/60); },
  until(sec){ while(__mb.s.runT<sec) this.step(); },
  virus(){ // follow one virus from 70 m away until it reaches the car
    __mb.fn.addVirus(__mb.s.traveled+70, Math.random()<.5?0:1);
    const v=__mb.things[__mb.things.length-1], p=[];
    for(let i=0;i<900;i++){ this.step(v); v.done=true; const s=__mb.s; p.push([(v.d-s.traveled)/s.speed, v.x]); if(s.traveled>=v.d) break; }
    return p; },
  boss(){ const seen=new Set(), out=[]; let n=0;
    while((!__mb.boss||__mb.boss.mini) && n++<9000) this.step();
    while(__mb.boss && !__mb.boss.out && n++<9000){ this.step(); const t=__mb.s.runT;
      for(const b of __mb.things) if((b.kind==='bomb'||b.kind==='drone') && !seen.has(b)){ seen.add(b); out.push([t,b.x,b.d]); } }
    return out; }
};
"""

def serve(route):  # everything the game needs is in the repo; anything else is refused
    f = ROOT / (re.sub(r"[?#].*", "", route.request.url.removeprefix("http://game.test/")) or "index.html")
    if route.request.url.startswith("http://game.test/") and f.is_file():
        return route.fulfill(body=f.read_bytes(), content_type="text/javascript" if f.suffix == ".js" else mimetypes.guess_type(f.name)[0] or "text/plain")
    route.abort()

def peak(path):  # fastest sideways move, m/s
    return max(abs(b[1]-a[1])*60 for a, b in zip(path, path[1:]))

results = []
def check(name, ok, info=""):
    results.append(ok); print("PASS" if ok else "FAIL", "|", name, "|", info)

with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get("CHROME_PATH") or shutil.which("google-chrome"),
        args=["--no-sandbox", "--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader",
        "--no-proxy-server", "--host-resolver-rules=MAP * ~NOTFOUND , EXCLUDE localhost"])  # no test may ever reach the real leaderboard
    pg = b.new_page(viewport={"width": 320, "height": 480}, locale="fr-FR"); pg.set_default_timeout(120000)
    errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.route("**/*", serve); pg.goto("http://game.test/")
    pg.wait_for_function("window.__mb && !document.getElementById('play').disabled")
    pg.evaluate(JS)

    pg.evaluate("H.start(0)"); pg.evaluate("H.until(10)")
    early = [pg.evaluate("H.virus()") for _ in range(4)]
    sp = {}
    for s in (60, 120, 240, 290, 400):
        pg.evaluate("s=>H.until(s)", s); sp[s] = round(pg.evaluate("__mb.s.speed"), 1)
    late = [pg.evaluate("H.virus()") for _ in range(10)]

    check("speed keeps rising", sp[60] < sp[120] < sp[240] < sp[400], sp)
    check("speed is clearly higher late, and capped", 28 <= sp[400] <= 34, sp[400])
    e, l = max(map(peak, early)), sum(map(peak, late))/len(late)
    check("late viruses move at least twice as fast", l >= 2*e, f"early {e:.1f} m/s, late {l:.1f} m/s")
    spans = {tuple(round(x) for _, x in q[::20]) for q in late}
    lanes = [len({round(x/1.6) for _, x in q}) for q in late]
    check("late viruses can cross all three lanes", max(lanes) == 3, lanes)
    check("late viruses do not repeat one path", len(spans) >= 8, f"{len(spans)}/10 different")
    drift = max(max(x for t, x in q if t < .45)-min(x for t, x in q if t < .45) for q in late)
    check("fair: a virus holds its place for the last 0.45 s", drift < .25, f"{drift:.2f} m")

    # oncoming viruses: later and later faster, announced, avoidable, and a last-moment dodge pays
    o = pg.evaluate("""()=>{ const M=__mb, out={first:0,rows:0,blocked:0,k:[],race:0}; H.start(0); const seen=new Set(), rows={}; let n=0;
      while(M.s.runT<260&&n++<20000){ H.step(); for(const t of M.things) if(t.on&&!seen.has(t)){ seen.add(t); out.first=out.first||M.s.runT; out.k.push(t.on); (rows[Math.round(t.d)]??=new Set()).add(t.x); } }
      out.rows=Object.keys(rows).length; out.blocked=Math.max(...Object.values(rows).map(q=>q.size));
      const red=()=>M.scene.children.filter(m=>m.visible&&m.material&&m.material.color&&m.material.color.getHex()===0xff2a1a).map(m=>m.position.x);
      const run=(fps,when)=>{ while(M.s.lane!==1) M.move(1-M.s.lane); for(let i=0;i<40;i++) H.step(); for(const t of M.things) if(t.type!=='deco'&&t.d<M.s.traveled+260) t.obj.visible=!(t.done=true);
        const v0=M.near, d=M.s.traveled+120; M.fn.addOnc(d,1,.9); const v=M.things[M.things.length-1]; let warn=0, moved=false, lives;
        while(M.s.traveled<d+4){ M.give(3); for(const t of M.things) if(t!==v&&t.type!=='deco') t.done=true; const ttc=(d-M.s.traveled)/M.s.speed; if(!moved&&ttc<when){ moved=true; M.move(1); }
          M.update(1/fps); if(!warn&&red().includes(0)) warn=ttc; if(v.done&&!v.fly) break; }
        return {hit:!!v.fly||!!v.bad,near:M.near-v0,warn:+warn.toFixed(2)}; };
      out.stay=[run(60,-9),run(30,-9)]; for(let i=0;i<200;i++) H.step(); out.late=[]; for(let i=0;i<3;i++) out.late.push(run(60,.35)); out.early=run(60,1.2); return o2(out);
      function o2(q){ q.k=[Math.min(...q.k),Math.max(...q.k)].map(x=>+x.toFixed(2)); return q; } }""")
    check("oncoming viruses: after one minute, faster and faster, one lane always free", 60 < o["first"]+12 and o["first"] > 50 and o["rows"] > 8 and o["blocked"] <= 2 and o["k"][1] > o["k"][0]+.3, o)
    check("oncoming viruses: red lane well ahead, hit at 30 and 60 images/s, avoidable late", all(q["hit"] and q["warn"] > 1.5 for q in o["stay"]) and not any(q["hit"] for q in o["late"]+[o["early"]]), o)
    check("near miss: pays only for a last-moment dodge", all(q["near"] == 1 for q in o["late"]) and o["early"]["near"] == 0 and all(q["near"] == 0 for q in o["stay"]), o)

    # people crossing: they wait, cross and stop well ahead; never run over; politeness pays
    k = pg.evaluate("""()=>{ const M=__mb, o={}; H.start(0); for(let i=0;i<60;i++) H.step();
      const run=(w,l,to,opt={})=>{ for(const t of M.things) if(t.type!=='deco') t.done=true; while(M.s.lane!==to) M.move(to-M.s.lane); for(let i=0;i<200;i++) H.step();
        const d=M.s.traveled+90; M.fn.addWalker(d,w,w%2?-1:1,l); const v=M.things[M.things.length-1], t0=M.s.tickets, n0=M.near, m0=document.getElementById('mission').classList.contains('done'); let stop=null, lives=3, min=9, top=0; if(opt.turbo){ M.charge(); }
        while(M.s.traveled<d+4){ M.give(3); for(const t of M.things) if(t!==v&&t.type!=='deco') t.done=true; const ttc=(d-M.s.traveled)/M.s.speed; if(opt.turbo&&ttc<1) M.turbo(); if(opt.late&&ttc<.3){ opt.late=0; M.move(to?-1:1); }
          M.update(1/60); lives=Math.min(lives,M.s.lives); if(stop===null&&Math.abs(v.x-(l-1)*1.6)<.02) stop=+((d-M.s.traveled)/M.s.speed).toFixed(2); top=Math.max(top,v.who.position.y); }
        return {lives,flew:!!v.fly,away:Math.abs(v.x)>2.5,pay:M.s.tickets-t0-(document.getElementById('mission').classList.contains('done')&&!m0?5:0),near:M.near-n0,stop}; };
      o.polite=[0,1,2,3].map(w=>run(w,2,0)); o.hit=run(0,1,1); H.start(0); for(let i=0;i<60;i++) H.step(); o.turbo=run(1,1,1,{turbo:1}); o.late=run(2,1,1,{late:1}); $=i=>document.getElementById(i); $('pauseB').click(); $('quit').click(); return o; }""")
    check("people crossing: stop 0.6 s ahead at least, letting them pass gives 2 tickets", all(q["lives"] == 3 and q["pay"] == 2 and q["stop"] and q["stop"] > .6 for q in k["polite"]), k)
    check("people crossing: never run over, a disk lost, no reward for a close call", k["hit"]["lives"] == 2 and k["hit"]["away"] and k["hit"]["pay"] == 0 and k["turbo"]["lives"] == 3 and k["turbo"]["away"] and k["turbo"]["pay"] == 0 and k["late"]["near"] == 0 and not any(q["flew"] for q in k["polite"]+[k["hit"], k["turbo"]]), k)

    gaps, worst = [], 0
    for _ in range(3):
        pg.evaluate("H.start(3)"); bombs = pg.evaluate("H.boss()")
        ts = sorted({round(t, 2) for t, _, _ in bombs}); gaps += [b-a for a, b in zip(ts, ts[1:])]
        for t, _, d in bombs:
            worst = max(worst, len({x for _, x, e in bombs if abs(e-d) < 6}))
    rhythm = {round(g/.25) for g in gaps}
    check("final boss: irregular rhythm", len(rhythm) >= 4, sorted(rhythm))
    check("fair: final boss always leaves one lane free", worst <= 2, f"{worst} lanes blocked at most")
    check("race with friends is unchanged", "racePace=d=>15+Math.min(9,d*.005)" in SRC)

    q = pg.evaluate("""()=>{ H.start(0);
      for(let i=0;i<1800;i++){ const k=__mb.things.find(t=>t.type==='ticket'&&t.d>__mb.s.traveled+1);
        if(k) __mb.move(Math.sign(Math.round(k.x/1.6)+1-__mb.s.lane)); H.collect(); }
      const n=k=>+localStorage.getItem('mb2_'+k)||0, b0=n('bank'), s={...__mb.s};
      document.getElementById('pauseB').click(); document.getElementById('quit').click();
      const b1=n('bank'), rec=n('best');
      document.getElementById('gar').click(); document.getElementById('gBack').click();
      return {tickets:s.tickets, gain:b1-b0, again:n('bank')-b1, score:s.score, rec}; }""")
    check("Menu from pause keeps tickets and record", q["tickets"] > 0 and q["gain"] == q["tickets"] and q["rec"] == q["score"], q)
    check("tickets are banked only once", q["again"] == 0, q["again"])

    g = pg.evaluate("""()=>{ H.start(0); const n=()=>{__mb.draw(); return __mb.info.memory.geometries;}, f=__mb.fn;
      const fill=()=>{ const d=__mb.s.traveled; for(let i=0;i<10;i++){ f.addWall(d+9+i,[1]); f.addGap(d+9+i); } };
      fill(); const a=n(); for(let i=0;i<5;i++) fill(); return [a,n()]; }""")
    check("walls and gaps reuse their geometry", g[1] - g[0] <= 2, g)

    h = pg.evaluate("""()=>{ localStorage.removeItem('mb2_best'); const n=k=>+localStorage.getItem('mb2_'+k)||0, $=i=>document.getElementById(i);
      const hide=()=>{ Object.defineProperty(document,'hidden',{value:true,configurable:true}); document.dispatchEvent(new Event('visibilitychange')); delete document.hidden; };
      const play=k=>{ for(let i=0;i<k;i++){ const q=__mb.things.find(t=>t.type==='ticket'&&t.d>__mb.s.traveled+1);
        if(q) __mb.move(Math.sign(Math.round(q.x/1.6)+1-__mb.s.lane)); H.collect(); } };
      H.start(0); play(1800); const b0=n('bank'), a={...__mb.s}; hide(); hide();
      const o={state:__mb.s.state, tickets:a.tickets, gain:n('bank')-b0, score:a.score, rec:n('best')};
      $('resume').click(); play(300); __mb.give(1); let i=0;
      while(__mb.s.state!=='over' && i++<2000){ if(i%120===1) __mb.fn.addWall(__mb.s.traveled+4,[0,1,2]); __mb.update(1/60); } // again: a shield may take the first one
      return {...o, end:__mb.s.state, total:__mb.s.tickets, totalGain:n('bank')-b0, label:$('oBest').textContent}; }""")
    check("hidden page saves the run once", h["tickets"] > 0 and h["gain"] == h["tickets"] and h["state"] == "pause", h)
    check("resuming after that counts no ticket twice", h["end"] == "over" and h["totalGain"] == h["total"], [h["totalGain"], h["total"]])

    t = pg.evaluate("""()=>{ H.start(0); const n=()=>+localStorage.getItem('mb2_bank')||0, b0=n(), $=i=>document.getElementById(i);
      for(let i=0;i<9000&&(!__mb.boss||__mb.boss.mini);i++) H.collect();
      $('pauseB').click(); Object.defineProperty(document,'hidden',{value:true,configurable:true}); document.dispatchEvent(new Event('visibilitychange')); delete document.hidden; $('resume').click();
      const saved=n()-b0;
      for(let i=0;i<3000&&__mb.boss;i++){ for(const k of __mb.things) if(k.type==='key'||k.type==='ticket') k.done=true; H.collect(); }
      const left=__mb.s.tickets; $('pauseB').click(); $('quit').click(); return {saved, left, gain:n()-b0}; }""")
    check("tickets stolen by a boss leave the bank too", t["left"] < t["saved"] and t["gain"] == t["left"], t)

    # leaderboard with a fake server: nothing is sent before the player asks for it
    lb = pg.evaluate("""async()=>{ const $=i=>document.getElementById(i), w=()=>new Promise(r=>setTimeout(r,60)), real=window.fetch, sent=[]; let down=false;
      window.fetch=async(u,o)=>{ const fn=u.split('/').pop(), b=JSON.parse(o.body); sent.push([fn,b]); if(down) return new Response('{}',{status:400});
        return fn==='submit_score'?new Response(null,{status:204}):new Response(JSON.stringify([{place:1,name:'<b>x</b>',score:9,season:1,up:61,me:false},{place:42,name:'moi',score:5,season:0,up:5,me:true}])); };
      const quit=()=>{ localStorage.setItem('mb2_nick','moi'); H.start(0); for(let i=0;i<90;i++) H.collect(); $('pauseB').click(); $('quit').click(); };
      quit(); await w(); const silent=sent.length;
      $('brd').click(); await w(); $('nick').value='moi'; $('bSend').click(); await w(); await w();
      const sub=sent.find(x=>x[0]==='submit_score')[1], li=[...document.querySelectorAll('#bList li')].map(e=>[e.children[0].textContent,e.className,e.querySelectorAll('b').length]);
      down=true; $('bSend').click(); await w(); const err=$('bInfo').textContent; window.fetch=real; $('bBack').click();
      return {silent, keys:Object.keys(sub).sort().join(), uuid:/^[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}$/.test(sub.p_id), score:sub.p_score===+localStorage.getItem('mb2_best'), li, err}; }""")
    check("leaderboard: sends only on request, shows own place", lb["silent"] == 0 and lb["uuid"] and lb["score"]
          and lb["keys"] == "p_car,p_id,p_name,p_score,p_season,p_up" and lb["li"] == [["1", "", 1], ["42", "me", 1]] and "impossible" in lb["err"], lb)

    # daily challenge: a good player and a bad one on a slower phone meet the same obstacles
    D = """([day,fps,hits,sec,enter])=>{ const real=Date.prototype.toISOString; Date.prototype.toISOString=()=>day+'T12:00:00.000Z'; __mb.startDaily(); Date.prototype.toISOString=real; __mb.manual();
      const seen=new WeakSet(), rows={}, boss={}, keys={}, mis=[]; let i=0, inside=false, lane={};
      while(__mb.s.runT<sec && i++<sec*fps*2){ __mb.give(3); const m=document.getElementById('mission').textContent.split('(')[0]; if(/^Ticket #\\d+ :/.test(m)&&m!==mis[mis.length-1]) mis.push(m);
        for(const t of __mb.things){ if(!seen.has(t)&&!['deco','ticket'].includes(t.type)){ seen.add(t);
            const w=document.getElementById('bossN').textContent; (t.kind==='bomb'?boss[w]??=[]:t.type==='key'?keys[w]??=[]:rows[t.row]??=[]).push([t.type,t.kind==='monitor'||!t.kind?t.k||'':t.kind,t.mid??t.x].join(' ')); }
          if(!(hits&&i%900<120) && (t.type==='block'||t.type==='gap')) t.done=true; }
        if(hits) __mb.turbo(); // only one of the two players uses the turbo
        const q=__mb.tun; // near the tunnel: take it or stay in the middle
        if(q&&!q.in&&!q.miss){ lane[q.id]=q.l+'.'+q.w; __mb.move((enter?q.l:1)-__mb.s.lane); } else if(i%50===0) __mb.move(i%100?1:-1);
        __mb.update(1/fps);
        if(__mb.tun&&__mb.tun.in&&!inside){ inside=true; for(const k of Object.keys(rows)){ const m=k.match(/^row(\\d+)\\.(\\d+)$/); if(m&&+m[1]===__mb.tun.id&&+m[2]>=__mb.tun.row) delete rows[k]; } } if(!__mb.tun) inside=false; }
      const o={rows,boss,keys,mis,lane,season:__mb.s.season}; document.getElementById('pauseB').click(); document.getElementById('quit').click(); return o; }"""
    A, B, C = (pg.evaluate(D, a) for a in (["2026-12-26", 60, False, 215, True], ["2026-12-26", 40, True, 215, True], ["2026-12-27", 60, False, 30, True]))
    E = pg.evaluate(D, ["2026-12-26", 60, False, 130, False])
    pairs = {k: [p for w in A[k].keys() & B[k].keys() for p in zip(A[k][w], B[k][w])] for k in ("boss", "keys")}; pairs["mis"] = list(zip(A["mis"], B["mis"]))
    same = {k: [len(v), sum(x != y for x, y in v)] for k, v in pairs.items()}
    both = A["rows"].keys() & B["rows"].keys(); same["rows"] = [len(both), sum(A["rows"][k] != B["rows"][k] for k in both)]
    check("daily challenge: same course for everyone", same["rows"][0] > 100 and same["boss"][0] > 5 and all(n[1] == 0 for n in same.values()), same)
    tun = lambda q: {k for k in q["rows"] if k.startswith("tun")}; road = A["rows"].keys() & E["rows"].keys(); bad = [k for k in road if A["rows"][k] != E["rows"][k]]
    check("daily tunnel: same place and obstacles for everyone; the road is the same with or without it", len(tun(A) & tun(B)) > 12 and A["lane"] == B["lane"] and E["lane"].get("0") == A["lane"].get("0") is not None and not tun(E) and len(road) > 40 and not bad, [len(tun(A) & tun(B)), A["lane"], B["lane"], E["lane"], len(road), bad])
    check("daily challenge: another day, another course", sum(A["rows"].get(k) == v for k, v in C["rows"].items()) < len(C["rows"])/2, [A["rows"]["row0.0"], C["rows"]["row0.0"]])
    d = pg.evaluate("""()=>{ const $=i=>document.getElementById(i), n=k=>localStorage.getItem('mb2_'+k);
      localStorage.setItem('mb2_cars','0,2'); const best=n('best'); __mb.car(2); $('day').click(); let i=0;
      for(;i<300;i++) H.collect(); __mb.give(1); __mb.fn.addWall(__mb.s.traveled+3,[0,1,2]); while(__mb.s.state!=='over'&&i++<2000) __mb.update(1/60);
      const o={end:__mb.s.state, saved:JSON.parse(n('daily')).score===__mb.s.score||$('oBest').textContent, generalSame:n('best')===best, restore:$('restore').offsetParent!==null, board:$('oDay').offsetParent!==null};
      $('menuB').click(); H.start(0); __mb.give(1); for(i=0;i<60;i++) __mb.update(1/60); __mb.fn.addWall(__mb.s.traveled+3,[0,1,2]); while(__mb.s.state!=='over'&&i++<2000) __mb.update(1/60);
      o.soloRestore=$('restore').offsetParent!==null; o.soloBoard=$('oDay').offsetParent!==null; $('menuB').click(); return o; }""")
    check("daily challenge: own record, no paid restore", d["end"] == "over" and d["generalSame"] and not d["restore"] and d["board"] and d["soloRestore"] and not d["soloBoard"], d)

    # mini-boss: early, no other obstacle around, beatable, and the season boss still comes
    M = """win=>{ H.start(0); const o={at:0,rows:0,lanes:0,last:0,season:0}, $=i=>document.getElementById(i); let n=0, t0=0, s0=0;
      while(__mb.s.runT<160 && n++<12000){ const b=__mb.boss, x=__mb.s;
        if(b&&b.mini&&!o.at){ o.at=x.runT; t0=x.tickets; s0=x.score; }
        if(b&&b.mini&&!b.out){ o.last=x.runT; for(const t of __mb.things) if(t.kind!=='bomb'&&['block','gap'].includes(t.type)&&t.d>x.traveled&&t.d<x.traveled+60) o.rows++;
          const k=__mb.things.find(t=>t.type==='key'&&t.d>x.traveled-1); if(k){ const l=Math.round(k.x/1.6)+1; if(win?l!==x.lane:l===x.lane) __mb.move(win?Math.sign(l-x.lane):l?-1:1); } }
        if(b&&b.out&&b.mini&&o.win===undefined){ o.win=!!b.win; o.tickets=x.tickets-t0; }
        if(__mb.tun) __mb.move(1-x.lane); // stay on the road: a hidden world would delay the season boss
        if(b&&!b.mini) o.season=x.runT; for(const t of __mb.things) if(t.type==='ticket') t.done=true; H.collect(); }
      $('pauseB').click(); $('quit').click(); return o; }"""
    w, l = pg.evaluate(M, True), pg.evaluate(M, False)
    check("mini-boss: arrives early on a clear road, beatable", 44 < w["at"] < 47 and w["win"] and w["tickets"] == 5 and w["last"]-w["at"] < 16 and w["rows"] == 0 and w["season"] > 140, w)
    check("mini-boss: leaves by itself and steals nothing", l["win"] is False and l["tickets"] == 0 and l["last"]-l["at"] < 17 and l["season"] > 140, l)

    # virus wave: once per season, only viruses, one lane always free and never two lanes away, reward only without a crash
    wv = pg.evaluate("""()=>{ const go=(bad,sea=1)=>{ H.start(sea); let i=0,w=null; const o={n:0,w:0,seen:0,last:0}, v=new Map(); let was=false,b0=0;
      while(__mb.s.season===sea&&!__mb.portal&&i++<14000){ const x=__mb.wave; if(x&&!was){ o.w++; b0=__mb.s.tickets; } if(x&&x.on){ w=x; for(const t of __mb.things) if(t.on&&t.d>=x.a&&t.d<x.b){ const k=t.d.toFixed(2); if(!v.has(k)) v.set(k,new Set()); v.get(k).add(t.l); }
          o.other=(o.other||0)+__mb.things.filter(t=>t.type==='block'&&!t.on&&t.d>x.a&&t.d<x.b).length; if(bad&&!x.hit&&__mb.s.traveled>x.a){ const t=__mb.things.find(t=>t.on&&t.d>__mb.s.traveled&&t.d-__mb.s.traveled<30); if(t){ t.done=false; while(__mb.s.lane!==t.l) __mb.move(Math.sign(t.l-__mb.s.lane)); __mb.give(3); __mb.update(1/60); continue; } } o.b=__mb.boss?1:0; }
        if(was&&!x) o.gain=__mb.s.tickets-o.last; o.last=__mb.s.tickets; was=!!x; H.step(); }
      const r=[...v.entries()].sort((a,b)=>a[0]-b[0]).map(e=>[...e[1]]); o.rows=r.length; o.max=Math.max(...r.map(e=>e.length)); o.hit=w&&w.hit; delete o.last; return o; }; return [go(false),go(true),go(false,0)]; }""")
    check("virus wave: once a season, only viruses, a free lane, reward without a crash", all(q["w"] == 1 and q["rows"] >= 7 and q["max"] <= 2 and not q["other"] and not q["b"] for q in wv) and not wv[0]["hit"] and wv[0]["gain"] >= 10 and wv[1]["hit"] and wv[1]["gain"] < 10, wv)
    # winter: the ransomware comes sooner, then the satellite and its drones end the year
    st = pg.evaluate("""()=>{ H.start(2); H.until(62); __mb.time(__mb.s.T+__mb.timeLeft()-12); let i=0; while((__mb.s.season!==3||__mb.portal)&&i++<3000) H.step(); __mb.time(__mb.s.T+__mb.timeLeft()-66); i=0; const o=[]; let b=null,k=new Set(); while(!__mb.portal&&i++<9000){ const y=__mb.boss&&__mb.things.filter(t=>t.type==='key'&&!t.done&&t.d>__mb.s.traveled).sort((a,b)=>a.d-b.d)[0]; if(y) __mb.move(Math.sign([-1,0,1].find(q=>Math.sign(Math.round(y.x))===q)+1-__mb.s.lane)); H.collect(); const c=__mb.boss; if(c&&!c.mini&&c!==b){ b=c; o.push([c.name,Math.round(__mb.timeLeft()),0]); } if(c&&!c.mini) for(const t of __mb.things) if(t.kind==='bomb'||t.kind==='drone') k.add(o.length+t.kind); if(b&&b.win) o[o.length-1][2]=1; } return [o,[...k].sort()]; }""")
    check("winter: the ransomware, then the satellite with its drones, both beatable", [q[0] for q in st[0]] == ["Ransomware", "MégaSat"] and 55 < st[0][0][1] <= 62 and st[0][1][1] <= 32 and st[0][0][2] and st[0][1][2] and st[1] == ["1bomb", "2drone"], st)
    # turbo: charged by tickets, used when wanted, breaks obstacles, blocked in front of a boss
    tb = pg.evaluate("""()=>{ const $=i=>document.getElementById(i), o={}; H.start(0); o.early=__mb.turbo(); let i=0; while(__mb.nitro<50&&i++<4000){ const k=__mb.things.find(t=>t.type==='ticket'&&!t.done&&t.d>__mb.s.traveled+1); if(k){ const l=Math.round(k.x/1.6)+1; if(l!==__mb.s.lane) __mb.move(Math.sign(l-__mb.s.lane)); if(k.y>1&&k.d-__mb.s.traveled<5) __mb.jump(); } H.collect(); }
      __mb.draw(); o.at=Math.round(__mb.s.runT); o.on=$('nitro').className; const q=$('nitro').getBoundingClientRect(), tap=(x,y)=>{ for(const e of ['pointerdown','pointerup']) $('c').dispatchEvent(new PointerEvent(e,{clientX:x,clientY:y,pointerId:1})); };
      while(__mb.s.y>0||__mb.s.boostT>0) H.step(); for(i=0;i<150;i++) H.step(); const v=__mb.s.speed; tap(q.left+38,q.top+38); o.boost=__mb.s.boostT; o.left=__mb.nitro; for(i=0;i<60;i++) H.step(); o.faster=__mb.s.speed/v>1.3; o.ground=__mb.s.y===0;
      __mb.give(3); __mb.fn.addWall(__mb.s.traveled+6,[0,1,2]); for(i=0;i<40;i++) __mb.update(1/60); o.lives=__mb.s.lives; tap(q.left+38,q.top+38); __mb.update(1/60); o.jump=__mb.s.y>0;
      i=0; while(!__mb.boss&&i++<4000) H.step(); __mb.charge(); o.boss=__mb.turbo(); o.kept=__mb.nitro; $('pauseB').click(); $('quit').click(); return o; }""")
    check("turbo: tickets charge it, a tap uses it, not in front of a boss", tb["early"] is False and 12 < tb["at"] < 60 and tb["on"] == "on" and tb["boost"] == 3 and tb["left"] == 0 and tb["faster"] and tb["ground"] and tb["lives"] == 3 and tb["jump"] and tb["boss"] is False and tb["kept"] == 50, tb)

    # bosses dodge some shots, never two in a row, and stay beatable
    dg = pg.evaluate("""()=>{ const runs=[]; for(const sea of [0,1,2,3,0,3]){ H.start(sea); H.until(13); __mb.time(__mb.s.T+__mb.timeLeft()-34); let n=0; while((!__mb.boss||__mb.boss.mini)&&n++<3000) H.step(); const seq=[]; let last=0, b=__mb.boss; while(__mb.boss&&!b.out&&n++<6000){ for(const q of b.shots) if(!q.seen){ q.seen=1; seq.push(q.to?'d':'h'); }
        const k=__mb.things.find(t=>t.type==='key'&&!t.done&&t.d>__mb.s.traveled-1); if(k){ const l=Math.round(k.x/1.6)+1; if(l!==__mb.s.lane) __mb.move(Math.sign(l-__mb.s.lane)); } for(const t of __mb.things) if(t.type==='block') t.done=true; __mb.update(1/60); } runs.push([sea,b.max,seq.join(''),!!b.win]); } return runs; }""")
    check("bosses: dodge, never twice in a row, always beatable", all(q[3] and "dd" not in q[2] and q[2].count("d") <= 2 for q in dg) and any("d" in q[2] for q in dg), dg)

    # first run: the game waits for each gesture, then never shows it again
    f = pg.evaluate("""()=>{ const $=i=>document.getElementById(i), key=k=>dispatchEvent(new KeyboardEvent('keydown',{key:k,bubbles:true})), o={tips:[],waits:[]};
      const best=localStorage.getItem('mb2_best'); localStorage.removeItem('mb2_tuto'); localStorage.removeItem('mb2_daily'); __mb.best(0); __mb.startRun(); __mb.manual(); let n=0, still=0;
      while(localStorage.getItem('mb2_tuto')!=='1' && n++<6000){ const a=__mb.s.traveled; __mb.update(1/60); still=__mb.s.traveled===a?still+1:0;
        if(still===200){ o.tips.push($('tip').hidden?'':$('tip').firstChild.textContent); o.waits.push(Math.round(a)); key(['ArrowLeft','ArrowUp','ArrowDown'][o.tips.length-1]); } }
      o.lives=__mb.s.lives; o.state=__mb.s.state; o.hidden=$('tip').hidden; $('pauseB').click(); $('quit').click();
      __mb.best(0); __mb.startRun(); for(let i=0;i<120;i++) __mb.update(1/60); o.again=!$('tip').hidden; $('pauseB').click(); $('quit').click();
      localStorage.removeItem('mb2_tuto'); __mb.best(0); $('day').click(); o.beforeDaily=0; n=0;
      while(localStorage.getItem('mb2_tuto')!=='1' && n++<6000){ const a=__mb.s.traveled; __mb.update(1/60); if(__mb.s.traveled===a) key(['ArrowLeft','ArrowUp','ArrowDown'][o.beforeDaily++]); }
      o.fresh=[Math.round(__mb.s.runT),__mb.s.tickets,Math.round(__mb.s.traveled)]; for(let i=0;i<120;i++) __mb.update(1/60); o.inDaily=!$('tip').hidden; $('pauseB').click(); $('quit').click();
      localStorage.setItem('mb2_tuto','1'); localStorage.setItem('mb2_best',best); __mb.best(+best); return o; }""")
    check("first run: waits for the three gestures, no disk lost", f["tips"] == ["\u2194", "\u2191", "\u2193"] and f["lives"] == 3 and f["state"] == "play" and f["hidden"], f)
    check("first run: shown once; before the first challenge, which then starts from zero", not f["again"] and not f["inDaily"] and f["beforeDaily"] == 3 and f["fresh"] == [0, 0, 0], f)

    # sharing: picture ready, link in the text, copy as a fallback, cancel is silent
    sh = pg.evaluate("""async()=>{ const $=i=>document.getElementById(i), w=ms=>new Promise(r=>setTimeout(r,ms)), o={}, got=[]; let mode='';
      const def=(k,v)=>Object.defineProperty(navigator,k,{value:v,configurable:true});
      def('canShare',()=>mode!=='nofile'); def('share',async d=>{ got.push(d); if(mode==='cancel') throw new DOMException('x','AbortError'); }); def('clipboard',{writeText:async t=>{o.copied=t}});
      const die=()=>{ __mb.give(1); __mb.fn.addWall(__mb.s.traveled+3,[0,1,2]); let i=0; while(__mb.s.state!=='over'&&i++<2000) __mb.update(1/60); };
      $('day').click(); for(let i=0;i<200;i++) H.collect(); die(); await w(1500); const s=__mb.s.score;
      $('share').click(); await w(20); const a=got[0], im=await createImageBitmap(a.files[0]); o.daily=[a.files[0].type,im.width,a.text.includes('?d='+s+'&j='),a.text.includes(String(s)),a.files[0].size>20000];
      mode='nofile'; $('share').click(); await w(20); o.text=[!got[1].files,got[1].url.includes('?d='+s)];
      mode='cancel'; $('share').click(); await w(20); o.cancel=o.copied===undefined;
      def('share',undefined); $('share').click(); await w(20); o.copy=[!!o.copied&&o.copied.includes('?d='+s),$('share').textContent]; delete o.copied;
      $('menuB').click(); H.start(0); for(let i=0;i<60;i++) __mb.update(1/60); die(); await w(300); $('share').click(); await w(20); o.solo=!o.copied.includes('?d='); delete o.copied;
      $('menuB').click(); return o; }""")
    check("sharing: picture, link, copy and cancel", sh == {"daily": ["image/jpeg", 1080, True, True, True], "text": [True, True], "cancel": True, "copy": [True, "Lien copié"], "solo": True}, sh)

    # languages: every text passed to tr() has a translation with the same {placeholders}
    keys = set(re.findall(r"tr\((?:day\?)?'([^']+)'", SRC)) | set(re.findall(r"\['([^']*\{n\}[^']*)','", SRC)) | {"Graphismes : "+q for q in ("auto", "élevés", "légers")}
    bad = pg.evaluate("""keys=>{ const ph=t=>[...new Set(t.match(/\\{\\w+\\}/g)||[])].sort().join(), bad=[];
      for(const k of keys) if(!DICT[k] && k!=='Graphismes : ') bad.push(k);
      for(const [k,[ar,en]] of Object.entries(DICT)){ if(ph(en)!==ph(k)) bad.push('en '+k); if(ph(ar)!==ph(k) && !(ph(ar)==='' && ph(k)==='{n}')) bad.push('ar '+k); }
      return bad; }""", sorted(keys))
    check("languages: no missing translation", len(keys) > 100 and not bad, [len(keys), bad])
    ctx = b.new_context(viewport={"width": 320, "height": 640}, locale="ar-DZ"); pa = ctx.new_page(); pa.set_default_timeout(120000)
    pa.on("pageerror", lambda e: errs.append(str(e))); pa.route("**/*", serve); pa.goto("http://game.test/")
    ready = "window.__mb && !document.getElementById('play').disabled"; pa.wait_for_function(ready)
    ar = pa.evaluate("""()=>{ __mb.manual(); __mb.startRun(); __mb.update(1/60); __mb.draw();
      const T=[...document.querySelectorAll('body *')].filter(e=>!['SCRIPT','STYLE'].includes(e.tagName)&&!e.closest('#langSel')).flatMap(e=>[...e.childNodes].filter(n=>n.nodeType===3).map(n=>n.data.trim())).filter(t=>/[a-zà-ÿ]{3}/i.test(t.replace(/VLAN|DDoS/g,'')));
      document.getElementById('pauseB').click(); document.getElementById('quit').click();
      return {dir:document.documentElement.dir, wide:document.documentElement.scrollWidth<=innerWidth, latin:T}; }""")
    check("Arabic phone: Arabic, right to left, nothing left in French", ar == {"dir": "rtl", "wide": True, "latin": ["Mini Bolide", "Mini Bolide"]}, ar)
    day = pa.evaluate("new Date().toISOString().slice(0,10)"); link = []
    for q in (f"?d=4200&j={day}", "?d=4200&j=2020-01-01", "?d=<b>1&j=x"):
        pa.goto("http://game.test/"+q); pa.wait_for_function(ready)
        link.append(pa.evaluate("[document.getElementById('sub').textContent.includes('4200'), document.getElementById('sub').textContent.includes('صديقك'), !!(document.getElementById('day').compareDocumentPosition(document.getElementById('play'))&4)]"))
    check("challenge link: friend's score today, warning on another day, bad link ignored", link == [[True, True, True], [False, True, True], [False, False, False]], link)
    home = pa.evaluate("""()=>{ const $=i=>document.getElementById(i), vis=e=>e.checkVisibility({visibilityProperty:true}), o={}; if(!vis($('start'))) $('menuB').click(); __mb.bank(77); $('optB').click(); o.opt=[vis($('langSel')),vis($('start')),__mb.s.state];
      const a=$('mute').textContent; $('mute2').click(); o.mute=[$('mute').textContent!==a,$('mute2').textContent===$('mute').textContent]; $('mute2').click(); $('optX').click(); o.back=vis($('start')); o.bank=$('mBank').textContent;
      o.words=$('start').innerText.trim().split(/\\s+/).length; o.named=[...document.querySelectorAll('#start button')].every(e=>e.getAttribute('aria-label')||e.innerText.trim()); o.fits=$('start').scrollHeight<=innerHeight; return o; }""")
    check("home: few words, everything fits, settings open and close", home == {"opt": [True, False, "menu"], "mute": [True, True], "back": True, "bank": "77", "words": home["words"], "named": True, "fits": True} and home["words"] <= 12, home)
    pa.click("#optB"); pa.click("#langSel [lang=en]"); pa.wait_for_function("document.documentElement.lang==='en' && "+ready)
    check("language button works and is remembered", pa.inner_text("#play") == "Play" and pa.evaluate("document.documentElement.dir") == "ltr", pa.inner_text("#play"))
    ctx.close()

    # offline: a real local server, then none; a new version shows at the next visit
    web = {"v": "", "up": True, "hits": []}
    class Web(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *a): super().__init__(*a, directory=str(ROOT))
        def log_message(self, *a): pass
        def do_GET(self):
            web["hits"].append(self.path)
            if not web["up"]: return self.connection.close()
            if self.path.split("?")[0] != "/": return super().do_GET()
            body = SRC.replace("<title>", "<title>"+web["v"]).encode()
            self.send_response(200); self.send_header("Content-Type", "text/html"); self.send_header("Content-Length", str(len(body))); self.send_header("Cache-Control", "max-age=600"); self.end_headers(); self.wfile.write(body)
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Web); threading.Thread(target=srv.serve_forever, daemon=True).start()
    home = f"http://localhost:{srv.server_port}/"; ctx = b.new_context(viewport={"width": 320, "height": 640}, locale="ar-DZ"); po = ctx.new_page(); po.set_default_timeout(60000)
    po.on("pageerror", lambda e: errs.append(str(e))); other = []; po.on("request", lambda q: other.append(q.url) if not q.url.startswith((home, "data:", "blob:")) else None)
    po.goto(home); po.wait_for_function(ready); po.evaluate("navigator.serviceWorker.ready.then(()=>{__mb.manual()})")
    po.evaluate("caches.open('other-project')"); missing = po.evaluate("""async()=>{ const c=await caches.open('mb-1'), bad=[]; for(const e of performance.getEntriesByType('resource')) if(!await c.match(e.name)&&!e.name.endsWith('sw.js')) bad.push(e.name); return bad; }""")
    web["v"] = "v2 "; po.reload(); po.wait_for_function(ready); new = po.title()
    web["up"] = False; ctx.set_offline(True); po.goto(home+"?d=4200&j=2020-01-01"); po.wait_for_function(ready)
    off = po.evaluate("""async()=>{ __mb.manual(); await document.fonts.ready; __mb.startRun(); for(let i=0;i<60;i++) __mb.update(1/60);
      return [__mb.s.state, document.title, document.documentElement.lang, document.fonts.check("20px Lalezar",'ا'), document.getElementById('sub').textContent.includes('صديقك')]; }""")
    check("offline: starts without internet, needs no other site, updates at once", not missing and not other and new.startswith("v2") and off == ["play", new, "ar", True, True], [missing, other, new, off])
    ctx.set_offline(False); reach = po.evaluate("fetch(SUPABASE_URL,{mode:'no-cors'}).then(()=>true,()=>false)"); ctx.set_offline(True)
    check("tests cannot reach the real leaderboard", reach is False, reach)
    # a record made offline is sent when the connection comes back
    sent = po.evaluate("""async()=>{ const $=i=>document.getElementById(i), w=ms=>new Promise(r=>setTimeout(r,ms)), n=[]; localStorage.setItem('mb2_nick','x'); localStorage.setItem('mb2_pub','1');
      $('pauseB').click(); $('quit').click(); await w(300); const a=localStorage.getItem('mb2_todo'); window.fetch=async(u,o)=>{ n.push(u.split('/').pop()); return new Response(null,{status:204}); };
      dispatchEvent(new Event('online')); await w(100); dispatchEvent(new Event('online')); await w(100); return [a,n,localStorage.getItem('mb2_todo')]; }""")
    check("offline: record sent once when the connection returns", sent == ["1", ["submit_score"], "0"], sent)
    ctx.close(); srv.shutdown()

    # garage skins: try, cannot pay, buy, keep after reload, no effect on the run
    sk = pg.evaluate("""()=>{ const $=i=>document.getElementById(i), o={}, L=()=>__mb.look.slice(0,2), run=()=>{ __mb.startRun(); for(let i=0;i<120;i++) __mb.update(1/60); const s=__mb.s; $('pauseB').click(); $('quit').click(); return [s.lives,s.speed.toFixed(3),s.traveled.toFixed(2),__mb.boost]; };
      $('menuB').click(); if(__mb.s.state!=='menu'){$('pauseB').click();$('quit').click();} localStorage.setItem('mb2_tuto','1'); __mb.manual(); const C=i=>$('colSel').children[i].click(), T=i=>$('trSel').children[i].click();
      __mb.bank(0); $('gar').click(); C(1); T(0); $('gBack').click(); const a=run();
      __mb.bank(1499); $('gar').click(); C(6); o.poor=[L(),$('gBuy').disabled]; $('gBack').click(); o.left=L();
      __mb.bank(2600); $('gar').click(); C(6); $('gBuy').click(); o.gold=[L(),$('gBank').textContent]; const q=$('colSel').children, z=e=>e.querySelector('small').offsetHeight; o.price=[z(q[6]),z(q[5])>0]; T(3); $('gBuy').click(); o.fire=[L(),$('gBank').textContent];
      for(let i=0;i<60;i++) __mb.update(1/60); $('gBack').click(); o.free=JSON.stringify(run())===JSON.stringify(a); o.saved=['skins','col','trail','bank'].map(k=>localStorage.getItem('mb2_'+k)); return o; }""")
    pg.reload(); pg.wait_for_function(ready); sk["reload"] = pg.evaluate("__mb.manual(), __mb.look.slice(0,2)")
    # a paint and a trail together: one total, one purchase; a second tap drops an item, another paint replaces the first
    two = pg.evaluate("""()=>{ const $=i=>document.getElementById(i), o={}, L=()=>__mb.look.slice(0,2), C=i=>$('colSel').children[i].click(), T=i=>$('trSel').children[i].click(), B=()=>[L(),/\\d+/.exec($('gBuy').textContent)?.[0],$('gBuy').disabled];
      __mb.bank(799); $('gar').click(); C(4); C(5); T(2); o.poor=B(); $('gBuy').click(); o.kept=$('gBank').textContent; T(2); o.drop=B(); T(1); C(0); o.only=B(); C(4); o.both=B();
      $('gBuy').click(); o.after=[L(),$('gBank').textContent,localStorage.getItem('mb2_skins')]; C(5); $('gNext').click(); o.next=L(); $('gPrev').click(); $('gBack').click(); return o; }""")
    check("garage: buy a paint and a trail together", two == {"poor": [[5, 2], "1200", True], "kept": "799", "drop": [[5, 3], "700", False], "only": [[0, 1], "200", False], "both": [[4, 1], "500", False], "after": [[4, 1], "299", "c6,t3,t1,c4"], "next": [4, 1]}, two)
    # the car on show is bought with its paint and trail; a purchase made in another window is never erased
    pg.evaluate("localStorage.setItem('mb2_cars','0');localStorage.setItem('mb2_car','0')"); pg.reload(); pg.wait_for_function(ready); pg.evaluate("__mb.manual()")
    car = pg.evaluate("""()=>{ const $=i=>document.getElementById(i), o={}, N=n=>{for(let i=0;i<n;i++)$('gNext').click()}, L=k=>localStorage.getItem('mb2_'+k), cars=()=>L('cars').split(',').map(Number).sort().join();
      __mb.bank(3300); $('gar').click(); while(!$('gBuy').textContent.includes('1800')) N(1); $('colSel').children[6].click(); o.short=$('gBuy').disabled||L('skins').includes('c6'); $('colSel').children[0].click();
      $('colSel').children[5].click(); $('trSel').children[2].click(); o.price=/[0-9]{4}/.exec($('gBuy').textContent)[0]; $('gBuy').click(); o.all=[cars(),L('bank'),['c5','t2'].every(k=>L('skins').split(',').includes(k))];
      localStorage.setItem('mb2_cars','0,2,4'); localStorage.setItem('mb2_bank','1000'); dispatchEvent(new Event('storage')); N(4); $('gBuy').click(); o.other=[cars(),L('bank')]; $('gBack').click(); return o; }""")
    check("garage: the car is bought with its look, and another window's purchase is kept", car == {"short": True, "price": "3000", "all": ["0,4", "300", True], "other": ["0,2,3,4", "100"]}, car)
    pg.evaluate("localStorage.setItem('mb2_cars','0');localStorage.setItem('mb2_car','0')")
    sk["cheat"] = pg.evaluate("localStorage.setItem('mb2_skins',''), 1"); pg.reload(); pg.wait_for_function(ready); sk["cheat"] = pg.evaluate("__mb.manual(), __mb.look.slice(0,2)")
    check("garage skins: try, buy, keep, no effect on the run", sk["poor"] == [[6, 0], True] and sk["left"] == [1, 0] and sk["gold"] == [[6, 0], "1100"] and sk["price"] == [0, True] and sk["fire"] == [[6, 3], "100"] and sk["free"] and sk["saved"][:3] == ["c6,t3", "6", "3"] and sk["reload"] == [6, 3] and sk["cheat"] == [0, 0], sk)
    pg.evaluate(JS)

    # hidden tunnel (solo): can be ignored; inside, the season waits; reward and road at the exit
    tn = pg.evaluate("""()=>{ const $=i=>document.getElementById(i), o={}, mem=()=>__mb.info.memory.geometries, wait=()=>{ let i=0; while(!__mb.tun&&i++<9000) H.step(); };
      const go=()=>{ const q=__mb.tun; __mb.move(q.l-__mb.s.lane); let i=0; while(!q.in&&i++<900) H.step(); return q; };
      H.start(0); wait(); const q0=__mb.tun; let t0=__mb.s.T, seen=false; o.sign=Math.round((q0.d-__mb.s.traveled)/__mb.s.speed); while(__mb.tun){ H.step(); seen=seen||!!(__mb.tun&&__mb.tun.in); } o.ignored=!seen&&__mb.s.T>t0&&__mb.outside;
      const trip=w=>{ __mb.world(w); H.start(3); wait(); const at=__mb.s.runT, q=go(); H.step(); const a={...__mb.s}, hid=!__mb.outside; let n=new Set(), i=0, T=a.T, b; while(__mb.tun&&i++<3000){ for(const t of __mb.things) if(t.type==='block'||t.type==='gap') n.add(t); T=__mb.s.T; b={...__mb.s}; H.step(); if(i%300===0) __mb.draw(); }
        const c={...__mb.s}; __mb.draw(); return {at:Math.round(at), hid, sec:Math.round(c.runT-a.runT), waits:T===a.T, obstacles:n.size, pay:[c.score-b.score>=150, c.tickets-b.tickets>=10], road:__mb.outside, near:__mb.things.filter(t=>t.type!=='deco'&&t.type!=='ticket'&&t.d<c.traveled+25).length}; };
      o.trip=trip(0); o.sea=trip(1); o.egypt=trip(2); o.forest=trip(3); const grow=()=>{ const g=mem(); for(const w of [0,1,2,3]) trip(w); return mem()-g; }; o.leak=Math.min(grow(),grow()); /* a shape seen for the first time counts once, a leak every time */ let i=0; while(!(__mb.boss&&!__mb.boss.mini)&&i++<4000) H.step(); o.boss=!!__mb.boss&&__mb.s.season===3; __mb.world(-1); const ws=new Set(); for(let i=0;i<9;i++){ H.start(3); wait(); ws.add(__mb.tun.w); } o.worlds=ws.size;
      H.start(3); wait(); go(); for(let i=0;i<120;i++) H.step(); $('pauseB').click(); $('quit').click(); o.quit=__mb.outside&&!__mb.tun;
      H.start(3); wait(); go(); for(let i=0;i<120;i++) H.step(); __mb.give(1); __mb.bank(500); for(const t of __mb.things) t.done=true; i=0; while(__mb.s.state!=='over'&&i++<900){ if(i%120===1) __mb.fn.addWall(__mb.s.traveled+4,[0,1,2]); __mb.update(1/60); } o.over=[__mb.s.state,!!__mb.tun&&__mb.tun.in]; $('menuB').click(); o.menu=__mb.outside; return o; }""")
    ok = lambda k: k["hid"] and 20 <= k["sec"] <= 30 and k["waits"] and k["obstacles"] > 12 and k["pay"] == [True, True] and k["road"] and k["near"] == 0
    check("hidden worlds (tunnel, ocean, Egypt, forest): optional, 20 to 30 s, the season waits, pays at the exit", tn["sign"] >= 4 and tn["ignored"] and ok(tn["trip"]) and ok(tn["sea"]) and ok(tn["egypt"]) and ok(tn["forest"]) and tn["worlds"] >= 2, tn)
    check("hidden worlds: no GPU leak, boss still comes, quit and game over bring the road back", tn["leak"] <= 6 and tn["boss"] and tn["quit"] and tn["over"] == ["over", True] and tn["menu"], tn)

    # recovery code: two devices share one garage; a lost answer or a repeated send never changes the tickets
    G, lose = {}, []
    pg.evaluate("__mb.manual()")
    def garage(rt):
        q = json.loads(rt.request.post_data); assert all(re.fullmatch("[ctd][0-9]{1,2}", k) for k in q["p_skins"]); g = G.get(q["p_code"])
        if q["p_new"]: g = G[q["p_code"]] = {"nets": {}, "cars": set(), "skins": set(), "best": 0, "info": "", "name": "", "pid": q["p_id"]}
        if not g: return rt.fulfill(body="null", content_type="application/json")
        g["nets"][q["p_dev"]] = q["p_net"]; g["cars"] |= set(q["p_cars"]); g["skins"] |= set(q["p_skins"])
        if q["p_best"] > g["best"]: g["best"], g["info"] = q["p_best"], q["p_info"]
        if q["p_name"]: g["name"] = q["p_name"]
        if lose: lose.pop(); return rt.abort()
        rt.fulfill(json={**{k: g[k] for k in ("best", "info", "name", "pid")}, "bank": sum(g["nets"].values()), "cars": sorted(g["cars"]), "skins": sorted(g["skins"])})
    def device(**kv):
        c = b.new_context(viewport={"width": 320, "height": 480}, locale="fr-FR"); d = c.new_page(); d.set_default_timeout(60000); d.on("pageerror", lambda e: errs.append(str(e)))
        d.add_init_script("{const A=window.AudioContext;window.AudioContext=class extends A{constructor(){super();window.ac=this}}}")
        d.route("**/*", serve); d.route("**/rpc/*", lambda rt: rt.abort()); d.route("**/rpc/sync_garage", garage)
        d.goto("http://game.test/lang.js"); d.evaluate("o=>{for(const k in o)localStorage.setItem('mb2_'+k,o[k])}", {"tuto": "1", "qual": "low", **kv}); d.goto("http://game.test/"); d.wait_for_function(ready); d.evaluate("__mb.manual()"); return d
    def has(d): d.wait_for_timeout(150); return d.evaluate("['bank','cars','skins','best','nick'].map(k=>{const v=localStorage.getItem('mb2_'+k)||'';return k==='cars'||k==='skins'?v.split(',').sort().join():v})")
    def use(d, code): d.evaluate("c=>{const $=i=>document.getElementById(i);$('optB').click();$('savB').click();$('vIn').value=c;$('vUse').click()}", code); d.wait_for_timeout(150)
    def loaded(d): d.wait_for_function(ready); d.evaluate("__mb.manual()")
    wake = "document.dispatchEvent(new Event('visibilitychange'))"; rc = {}
    d1 = device(bank="2000", cars="0,4", skins="c6,d1", best="900", nick="Lina"); d2 = device(bank="300", cars="0,1", best="50")
    d1.evaluate("document.getElementById('optB').click();document.getElementById('savB').click();document.getElementById('vNew').click()"); d1.wait_for_timeout(200)
    code = d1.evaluate("document.getElementById('vCode').textContent"); rc["code"] = bool(re.fullmatch("([A-HJ-NP-Z2-9]{4}-){2}[A-HJ-NP-Z2-9]{4}", code))
    use(d2, "AAAA-BBBB-CCCC"); rc["wrong"] = [d2.evaluate("document.getElementById('vInfo').textContent")[:12], has(d2)[0]]
    use(d2, code.lower()); d2.wait_for_function("localStorage.getItem('mb2_code')"); loaded(d2); rc["joined"] = has(d2); rc["pid"] = d1.evaluate("localStorage.mb2_pid") == d2.evaluate("localStorage.mb2_pid")
    lose.append(1); d2.evaluate("()=>{const $=i=>document.getElementById(i);$('gar').click();while(!$('gBuy').textContent.includes('900'))$('gNext').click();$('gBuy').click()}"); d2.wait_for_timeout(200)
    for _ in range(3): d2.evaluate(wake); d2.wait_for_timeout(80)
    d1.evaluate(wake); rc["bought"] = [has(d1)[:2], has(d2)[:2]]
    d3 = device(bank="70", code="ZZZZYYYYXXXX", dev="aaaaaaaaaa"); use(d3, code); rc["ask"] = [d3.evaluate("localStorage.mb2_code"), has(d3)[0]]
    d3.evaluate("document.getElementById('vUse').click()"); d3.wait_for_function("localStorage.getItem('mb2_code')!=='ZZZZYYYYXXXX'"); loaded(d3); rc["switched"] = has(d3)[:2]
    check("recovery code: one garage on every device, tickets never doubled", rc == {"code": True, "wrong": ["Code inconnu", "300"], "joined": ["2300", "0,1,4", "c6,d1", "900", "Lina"], "pid": True,
        "bought": [["1400", "0,1,3,4"]]*2, "ask": ["ZZZZYYYYXXXX", "70"], "switched": ["1400", "0,1,3,4"]}, rc)
    for d in (d1, d2, d3): d.context.close()
    # no sound while the game is in the background; a one-time reminder to save the garage
    d = device(cars="0,4", nick="Lina"); hide = "h=>{Object.defineProperty(document,'hidden',{value:h,configurable:true});document.dispatchEvent(new Event('visibilitychange'))}"
    d.click("#play"); d.wait_for_function("ac.state==='running'"); d.evaluate("__mb.update(1/60)"); d.evaluate(hide, True); d.wait_for_timeout(300); snd = [d.evaluate("ac.state")]; d.evaluate(hide, False); d.wait_for_timeout(300); snd += d.evaluate("[ac.state,__mb.s.state]")
    check("sound stops when the game goes to the background and comes back", snd == ["suspended", "running", "pause"], snd)
    tip = d.evaluate("""()=>{ const $=i=>document.getElementById(i), vis=i=>$(i).checkVisibility({visibilityProperty:true}), o=[]; $('quit').click(); $('gar').click(); o.push(vis('gSave')); $('gSave').click(); o.push(vis('vNew')); $('vX').click(); o.push(vis('garage'),vis('gSave')); $('gBack').click(); $('gar').click(); o.push(vis('gSave')); $('gBack').click(); return o; }""")
    check("garage: reminder to save it with a code, shown once", tip == [True, True, True, False, False], tip); d.context.close()
    # drivers: one row shown at a time, bought like a paint, visible in every car, look only
    d = device(bank="1000", cars="0,1,2,3,4", savTip="1")
    dv = d.evaluate("""()=>{ const $=i=>document.getElementById(i), o={}, rows=()=>['colSel','trSel','drSel'].map(i=>+$(i).checkVisibility()).join(''); $('gar').click(); o.rows=[rows()]; $('gTab').children[1].click(); o.rows.push(rows()); $('gTab').children[2].click(); o.rows.push(rows());
      $('drSel').children[3].click(); o.dear=[__mb.driver,$('gBuy').disabled]; $('drSel').children[2].click(); o.price=/[0-9]{3,4}/.exec($('gBuy').textContent)[0]; $('gBuy').click(); o.own=['skins','drv','bank'].map(k=>localStorage.getItem('mb2_'+k));
      o.cars=[0,1,2,3,4].map(()=>{ $('gNext').click(); let v=0; __mb.scene.traverseVisible(q=>{ if(q.material&&q.material.emissive&&q.material.emissive.getHex()===0x35ff7a) v++; }); return v>0; }); $('drSel').children[3].click(); $('gBack').click(); o.kept=__mb.driver; o.fits=document.documentElement.scrollWidth<=innerWidth; return o; }""")
    d.reload(); d.wait_for_function(ready); dv["reload"] = d.evaluate("__mb.driver"); d.context.close()
    check("drivers: tried, bought once, seen in every car, kept", dv == {"rows": ["100", "010", "001"], "dear": [3, True], "price": "800", "own": ["d2", "2", "200"], "cars": [True]*5, "kept": 2, "fits": True, "reload": 2}, dv)
    # slow phones: a lighter drawing level is found while loading, kept, and lowered during a run without a stop
    d = device(qual="auto", lvl="1"); lo = {"bar": d.evaluate("(()=>{const l=document.getElementById('load');return l.classList.contains('off')||l.hidden})()"), "soft": d.evaluate("""()=>{ __mb.startRun(); const q=[]; __mb.draw(); const a=__mb.progs; for(const l of [2,3,4]){ __mb.softLvl(l); __mb.update(1/60); __mb.draw(); q.push(__mb.pxr); } return [__mb.progs-a,q,localStorage.getItem('mb2_lvl')]; }""")}
    d.reload(); d.wait_for_function(ready); lo["kept"] = d.evaluate("[__mb.lvl,__mb.pxr]")
    lo["found"] = d.evaluate("""async()=>{ __mb.manual(); const out=[], real=window.requestAnimationFrame; for(const [from,ms] of [['1',16],['1',40],['1',90]]){ __mb.softLvl(+from); localStorage.removeItem('mb2_lvl'); let t=0; window.requestAnimationFrame=f=>setTimeout(()=>f(t+=ms),0); await __mb.tryLvl(); out.push(+localStorage.getItem('mb2_lvl')); } window.requestAnimationFrame=real; return out; }""")
    check("slow phones: loading screen, level found and kept, no new shaders during a run", lo == {"bar": True, "soft": [0, [1, 1, .75], "4"], "kept": [4, .75], "found": [1, 4, 4]}, lo)
    # scores of every player: the end of a run asks for a name once
    op = d.evaluate("""async()=>{ const $=i=>document.getElementById(i), w=()=>new Promise(r=>setTimeout(r,80)), sent=[], vis=()=>$('oPub').checkVisibility(), end=()=>{ __mb.startRun(); for(let i=0;i<200;i++) __mb.update(1/60); __mb.give(1); let i=0; while(__mb.s.state!=='over'&&i++<3000){ if(i%60===1) __mb.fn.addWall(__mb.s.traveled+3,[0,1,2]); __mb.update(1/60); } };
      window.fetch=async(u,o)=>{ const fn=u.split('/').pop(); sent.push([fn,JSON.parse(o.body).p_name]); return new Response(fn.startsWith('top')?'[]':'null'); };
      end(); const o={first:vis(),silent:sent.filter(q=>q[0]==='submit_score').length}; $('oNick').value='Lina'; $('oSend').click(); await w(); await w(); o.sent=sent.find(q=>q[0]==='submit_score'); o.board=$('board').checkVisibility()&&$('bTab').children[1].getAttribute('aria-pressed'); $('bBack').click(); end(); o.again=vis(); return o; }""")
    check("scores: the end of a run asks for a name once, then shows everyone", op == {"first": True, "silent": 0, "sent": ["submit_score", "Lina"], "board": "true", "again": False}, op); d.context.close()
    # car upgrades: bought once per level, kept, real effect in a solo run, none in the daily challenge; in a friends race the room's creator decides
    g = device(cars="0,2", bank="1000", skins="u211,u423")
    up = g.evaluate("""async()=>{ __mb.manual(); const $=i=>document.getElementById(i), o={}, row=k=>$('upSel').children[k], b=k=>row(k).querySelector('button'), on=()=>[0,1,2].map(k=>row(k).querySelectorAll('.on').length).join('');
      const speed=()=>{ __mb.startRun(); for(let i=0;i<1200;i++){ __mb.give(3); for(const t of __mb.things) if(t.type!=='deco') t.done=true; __mb.update(1/60); } const v=__mb.s.speed; $('pauseB').click(); $('quit').click(); return v; };
      const v0=speed(); $('gar').click(); $('gTab').children[3].click(); o.see=[$('upSel').checkVisibility(),on()]; b(0).click(); o.one=[on(),localStorage.getItem('mb2_bank')]; b(0).click(); b(0).click(); o.max=[on(),b(0).disabled]; o.saved=localStorage.getItem('mb2_skins');
      $('gNext').click(); o.other=[on(),b(0).disabled]; $('gNext').click(); o.tank=on(); $('gPrev').click(); $('gPrev').click(); $('gBack').click();
      o.faster=+(speed()/v0).toFixed(3); __mb.startRun(); o.solo=__mb.up; $('pauseB').click(); $('quit').click(); __mb.startDaily(); o.daily=__mb.up; $('pauseB').click(); $('quit').click(); return o; }""")
    g.evaluate("localStorage.setItem('mb2_car','2'); localStorage.setItem('mb2_skins','u213,u223')"); g.reload(); g.wait_for_function(ready)
    up["tank"] = [up["tank"], g.evaluate("""()=>{ __mb.manual(); const t=()=>{ let i=0; __mb.move(1); while(__mb.s.x<1.4&&i++<200) __mb.update(1/60); const n=i; __mb.move(-1); for(i=0;i<60;i++) __mb.update(1/60); return n; }; document.querySelectorAll('#seaSel button')[3].click(); __mb.startRun(); const sh=!document.getElementById('pShield').hidden; const a=t(); return [__mb.up,sh,a<18]; }""")]
    RACE_UP = """async u=>{ const $=i=>document.getElementById(i), w=ms=>new Promise(r=>setTimeout(r,ms)), chs=[]; __mb.manual();
      window.supabase={createClient:()=>({removeChannel:async()=>{},channel(){ const h={}, c={on(_,f,cb){h[f.event]=cb;return c},subscribe(cb){setTimeout(()=>cb('SUBSCRIBED'),0);return c},send:async m=>{ if(m.payload.s&&m.payload.s.go) window.go=m.payload.s.go; }}; chs.push(h); return c; }})};
      $('ami').click(); await w(300); $('sNick').value='me'; $('sNew').click(); await w(300); const T=n=>{for(let i=0;i<n;i++)__mb.update(1/60)}, get=()=>chs[chs.length-1].s({payload:{p:'zzz',s:{n:'x',c:0,k:6,r:true,d:0}}}); get(); T(30);
      const o={first:$('sUp').children[0].getAttribute('aria-pressed'),mine:!$('sUp').children[1].disabled}; if(u) $('sUp').children[1].click(); T(30); $('sReady').click(); await w(50); T(30); o.up=[__mb.race.up,__mb.up]; o.now=__mb.s.state; $('rQuit').click(); return o; }"""
    up["race"] = []
    for u in (False, True):
        g.reload(); g.wait_for_function(ready); up["race"].append(g.evaluate(RACE_UP, u))
    g.context.close()
    check("upgrades: bought level by level, kept, not for a car you do not own", up["see"] == [True, "000"] and up["one"] == ["100", "900"] and up["max"] == ["300", True] and "u003" in up["saved"] and up["other"] == ["000", True] and up["tank"][0] == "010", up)
    check("upgrades: faster in a solo run, nothing in the daily challenge", up["faster"] == 1.03 and up["solo"] == [3, 0, 0] and up["daily"] == [0, 0, 0] and up["tank"][1] == [[0, 3, 3], True, True], up)
    check("upgrades: a friends race is equal unless the room's creator changes it", [q["up"] for q in up["race"]] == [[False, [0, 0, 0]], [True, [0, 3, 3]]] and up["race"][0]["first"] == "true" and up["race"][0]["mine"], up["race"])
    # two phones in one race, each 0.2 s behind the other: cars never go through each other, a hit never costs speed
    duo = []
    for i in (0, 1):
        q = device(); duo.append(q)
        q.evaluate("""async i=>{ __mb.manual(); const $=k=>document.getElementById(k), w=ms=>new Promise(r=>setTimeout(r,ms)), chs=[]; 
          window.supabase={createClient:()=>({removeChannel:async()=>{},channel(){ const h={}, c={on(_,f,cb){h[f.event]=cb;return c},subscribe(cb){setTimeout(()=>cb('SUBSCRIBED'),0);return c},send:async m=>{window.last=m.payload.s||window.last}}; chs.push(h); return c; }})};
          $('ami').click(); await w(300); $('sNick').value='p'+i; $('sNew').click(); await w(300);
          window.get=x=>chs[chs.length-1].s({payload:{p:i?'0':'zzz',s:{n:'o',c:0,k:6,r:true,d:0,...x}}}); get({}); $('sReady').click(); await w(50); get({go:{id:'g1',seed:5}}); for(let k=0;k<600&&__mb.s.state!=='play';k++) __mb.update(1/60);
          await w(500); const id=i?'g1':window.last.go.id; window.clock=Date.now(); Date.now=()=>window.clock; const raw=window.get; window.get=x=>raw({...x,s:id});
          window.pos=()=>{ const s=__mb.s; return {d:s.traveled,x:s.x,y:s.y,v:s.speed,l:s.lane}; }; }""", i)
    def duel(rounds, act):  # 6 frames at a time, positions cross with one round of delay
        old = [q.evaluate("pos()") for q in duo]; out = []
        for k in range(rounds):
            new = [q.evaluate("""([o,mv,put,boost])=>{ get(o); if(put!=null) __mb.put(put); if(mv) __mb.move(mv); if(boost){ __mb.charge(); __mb.turbo(); } let low=1e9; for(let i=0;i<6;i++){ window.clock+=1000/60; for(const t of __mb.things) if(t.type!=='deco') t.done=true; const a=__mb.s.speed; __mb.update(1/60); low=Math.min(low,__mb.s.speed-a); } const G=__mb.ghosts[0]; return {...pos(),low,over:__mb.s.y<.8?Math.min(1.15-Math.abs(G[1]-__mb.s.x),1.42-Math.abs(G[0]-__mb.s.traveled)):-9,st:__mb.s.state}; }""", [old[1-i], *act(k, i, old)]) for i, q in enumerate(duo)]
            old = new; out.append(new)
        return out
    none = lambda k, i, o: [0, None, False]
    duel(30, none); duel(20, lambda k, i, o: [(-1 if i == 0 and o[0]["l"] > 0 else 1 if i == 1 and o[1]["l"] < 1 else 0), 300 if k == 0 else None, False])
    side = duel(25, lambda k, i, o: [1 if k == 0 and i == 0 else 0, None, False])  # A turns into B's lane: B is pushed over
    duel(15, none); same = duel(6, lambda k, i, o: [0, 420 if k == 0 and i else 414 if k == 0 else None, False]); duel(8, lambda k, i, o: [(1-o[i]["l"]), None, False])
    tail = duel(25, lambda k, i, o: [0, (520 if i else 518) if k == 0 else None, k == 2])  # both use a turbo in one lane, A against B's bumper
    duel(30, none); duel(1, lambda k, i, o: [0, 620 if i else 614, False]); ram = duel(30, lambda k, i, o: [0, None, k == 2 and i == 0])  # A comes from behind with a turbo: B is moved aside
    over = max(q["over"] for part in (side, tail, ram) for r in part[3:] for q in r)  # as drawn on each screen
    d2 = {"side": [q["l"] for q in side[-1]], "ram": [q["l"] for q in ram[-1]], "ahead": ram[0][1]["d"] > ram[0][0]["d"], "over": round(over, 2), "low": round(min(q["low"] for r in side+tail[:12] for q in r), 2)}
    check("race: two phones, cars never go through each other, no speed lost", d2["side"] == [1, 2] and d2["ram"][0] == 1 and d2["ram"][1] != 1 and d2["ahead"] and d2["over"] < .5 and d2["low"] > -.5, d2)
    for q in duo: q.context.close()
    # friends race with a fake realtime channel, right after a solo game over (0 disks left)
    m = pg.evaluate("""async()=>{ const $=i=>document.getElementById(i), w=ms=>new Promise(r=>setTimeout(r,ms)), chs=[];
      window.chs=chs; window.supabase={createClient:()=>({removeChannel:async()=>{},channel(){ const h={}, c={on(_,f,cb){h[f.event]=cb;return c},subscribe(cb){setTimeout(()=>cb('SUBSCRIBED'),0);return c},send:async()=>{}}; chs.push(h); return c; }})};
      H.start(0); __mb.give(0); $('pauseB').click(); $('quit').click();
      $('ami').click(); await w(300); $('sNick').value='me'; $('sNew').click(); await w(300);
      const send=x=>chs[chs.length-1].s({payload:{p:'0',s:{n:'x',c:0,k:6,t:2,h:2,r:true,d:0,...x}}});
      send({}); $('sReady').click(); await w(50); send({go:{id:'g1',seed:5}});
      let i=0; while(__mb.s.state!=='play' && i++<600) __mb.update(1/60);
      const start=__mb.s.state; __mb.fn.addWall(__mb.s.traveled+3,[0,1,2]); const sp=__mb.s.speed; let low=sp;
      for(i=0;i<120;i++){ __mb.update(1/60); low=Math.min(low,__mb.s.speed); }
      const gold=()=>{let n=0;__mb.scene.traverse(e=>{const q=e.material;if(q&&q!==__mb.paint&&q.metalness===1&&q.color&&q.clearcoat===1)n++;});return n>0;}, hacker=()=>{let n=0;__mb.scene.traverseVisible(e=>{const q=e.material;if(q&&q.emissive&&q.emissive.getHex()===0x35ff7a)n++;});return n>0;};
      send({s:'g1',d:__mb.s.traveled+6,v:__mb.s.speed}); __mb.update(1/60); const g=__mb.ghosts.length; let stars=0; for(i=0;i<40;i++){ send({s:'g1',d:__mb.s.traveled+6,v:__mb.s.speed}); __mb.update(1/60); stars=Math.max(stars,__mb.look[2]); }
      // collisions: pushed one lane, then off the road, then back; pushing the other; braking behind the other
      const near=(x,dz,n,f)=>{ for(let j=0;j<n;j++){ for(const t of __mb.things) if(t.type!=='deco') t.done=true; send({s:'g1',d:__mb.s.traveled+dz,v:__mb.s.speed,x:typeof x==='function'?x(j/n):x}); __mb.update(1/60); f&&f(); } };
      const c={}; near(-1.6,-1.6,200); while(__mb.s.lane!==1) __mb.move(1-__mb.s.lane); near(-1.6,-1.6,60); c.a=__mb.s.lane; near(k=>-1.6+1.6*k,-1.6,14); c.pushed=__mb.s.lane; near(0,-1.6,80); let far=0,top=0; near(k=>1.6*k,-1.6,14); near(1.6,-20,50,()=>{far=Math.max(far,__mb.s.x);top=Math.max(top,__mb.s.y)}); c.off=[far>3.2,top>=.45,__mb.s.state];
      near(1.6,-20,120); c.back=[Math.abs(__mb.s.x-1.6)<.1,__mb.s.y===0]; near(0,-1.6,60); let v0=__mb.s.speed; __mb.move(-1); near(0,-1.6,14); c.push=[__mb.s.lane,__mb.s.speed>=v0]; near(0,-20,90); near(0,3,75); v0=__mb.s.speed; near(0,-.8,12); c.rear=__mb.s.speed>v0*.95; near(0,20,60);
      const y={}; near(0,40,60); y.calm=Object.values(__mb.race).slice(1,4).some(Boolean); near(0,8,40); y.draft=__mb.race.draft; near(-1.6,6,1); near(-1.6,-6,60); y.warn=[__mb.race.wl,__mb.race.wr]; near(0,20,60);
      const b0=__mb.s.boostT; y.empty=__mb.turbo(); __mb.charge(); y.turbo=[b0,__mb.turbo(),__mb.s.boostT>2,__mb.nitro]; __mb.draw(); y.hud=[$('map').hidden,$('spd').hidden,$('nitro').hidden,+$('spd').querySelector('b').textContent===Math.round(__mb.s.speed*8)];
      const sent=[], real=window.fetch; window.fetch=async(u,o)=>{ const fn=u.split('/').pop(); sent.push([fn,JSON.parse(o.body)]); return fn==='submit_race'?new Response(null,{status:204}):new Response(JSON.stringify([{place:1,name:'me',wins:3,races:5,best:98765,me:true}])); };
      window.after=async()=>{ await w(50); const T=n=>{for(let j=0;j<n;j++)__mb.update(1/60)}, e={}; T(30); e.first=__mb.race.w; send({s:'g1',f:1,d:2400}); T(30); e.second=__mb.race.w;
        $('rAgain').click(); T(30); $('sLen').children[0].click(); send({}); T(30); e.mine=[$('sLen').children[0].getAttribute('aria-pressed'),$('sLen').children[0].disabled]; send({go:{id:'g2',seed:5,l:0}}); T(30); e.next=[__mb.race.len,__mb.race.w]; const q=sent.filter(z=>z[0]==='submit_race'); $('rQuit').click(); $('brd').click(); await w(50); $('bTab').children[2].click(); await w(50); const li=$('bList').children[0]; const o={e,n:q.length,race:q[0]&&q[0][1].p_race,ms:q[0]&&q[0][1].p_ms>55000,keys:q[0]&&Object.keys(q[0][1]).sort().join(),left:localStorage.getItem('mb2_race'),row:li.textContent,send:$('bSend').offsetParent!==null}; window.fetch=real; $('bBack').click(); return o; };
      return {c, y, start, hit:low<sp*.6, state:__mb.s.state, ghost:g, gold:gold(), hacker:hacker(), stars:stars>0, tunnel:(()=>{ let n=0, seen=false; while(__mb.s.state==='play'&&n++<9000){ for(const t of __mb.things) if(t.type==='block'||t.type==='gap') t.done=true; __mb.update(1/60); seen=seen||!!__mb.tun; } return [__mb.s.state,seen]; })()}; }""")
    check("a hit in a friends race never ends it", [m[k] for k in ("start", "hit", "state")] == ["play", True, "play"], m)
    check("no tunnel in a friends race", m["tunnel"] == ["over", False], m["tunnel"])
    check("race: cars collide, push each other, leave the road and come back", m["c"] == {"a": 1, "pushed": 2, "off": [True, True, "play"], "back": [True, True], "push": [1, True], "rear": True}, m["c"])
    check("race: slipstream, warning from behind, turbo on demand, map and speed shown", m["y"] == {"calm": False, "draft": True, "warn": [True, False], "empty": False, "turbo": [0, True, True, 0], "hud": [False, False, False, True]}, m["y"])
    af = pg.evaluate("after()"); check("race: evening points and the length chosen by the room's creator", af["e"] == {"first": 10, "second": 7, "mine": ["true", False], "next": [1200, 7]}, af["e"])
    check("race: the result is sent once and shows in the races ranking", af["n"] == 1 and af["race"] == "g1" and af["ms"] and af["keys"] == "p_id,p_len,p_ms,p_name,p_race" and af["left"] == "" and "98.8" in af["row"] and af["row"].endswith("3") and af["send"] is False, af)
    # a race shows the same people and viruses to everyone, whatever the phone's speed or the car's hits
    rs = [pg.evaluate("""async([fps,hits])=>{ const $=i=>document.getElementById(i), w=ms=>new Promise(r=>setTimeout(r,ms)), seen=new Set(), out=[]; $('ami').click(); await w(300); $('sNew').click(); await w(300);
      const send=x=>chs[chs.length-1].s({payload:{p:'0',s:{n:'x',c:0,k:0,t:0,r:true,d:0,...x}}}); send({}); $('sReady').click(); await w(50); send({go:{id:'h'+fps,seed:1234567,l:2}}); let i=0;
      while(__mb.s.state!=='over'&&i++<16000){ __mb.update(1/fps); for(const t of __mb.things) if(!seen.has(t)&&t.type!=='deco'&&t.type!=='ticket'){ seen.add(t); out.push([t.type,t.kind||t.k,Math.round(t.d*10),t.mid??(t.who?t.w+'/'+t.side+'/'+t.l:t.x),t.on?t.on.toFixed(3):''].join(' ')); if(!hits) t.done=t.type==='block'||t.type==='gap'; } }
      const o={end:__mb.s.state,out}; $('rQuit').click(); await w(50); return o; }""", a) for a in ([60, False], [30, True])]
    ra, rb = (q["out"] for q in rs); cnt = [sum(" walker " in x for x in ra), sum(x[-1] != " " for x in ra)]
    check("race: same people and oncoming viruses for everyone", ra == rb and len(ra) > 60 and min(cnt) >= 2 and rs[0]["end"] == rs[1]["end"] == "over", [len(ra), len(rb), cnt, [z for z in zip(ra, rb) if z[0] != z[1]][:3]])
    check("a friend's skin and driver show in the race", m["ghost"] == 1 and m["gold"] and m["hacker"] and m["stars"], m)
    check("no script errors", not errs, errs[:2])
    b.close()
sys.exit(0 if all(results) else 1)
