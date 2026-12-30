"""Tests: wadis (rivers) and canals. Usage: python3 tests/test_wadi.py
Contract the game must expose:
  __mb.wadi(d) = {l, r, k}   at distance d (m): river along the left / right of the road, canal under the car; 0..1
  __mb.fn.addWadi(d)         a wide river across the road; a thing of type 'gap', kind 'wadi', width w (m)
  __mb.setSpeed(v)           test only, m/s
Group A passes before AND after. Group B fails until the feature exists."""
import mimetypes, os, pathlib, re, shutil, sys
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
JS = r"""
window.F = {
  start(sea=0){ localStorage.setItem('mb2_tuto','1'); document.querySelectorAll('#seaSel button')[sea].click(); __mb.startRun(); __mb.manual(); __mb.flat&&__mb.flat(true); this.run(1.5); },
  step(fps=60){ __mb.give(3); for(const t of __mb.things) if(t.type!=='deco') t.done=true; __mb.update(1/fps); },
  run(sec,fps=60,read){ const out=[]; for(let i=0;i<Math.round(sec*fps);i++){ this.step(fps); if(read) out.push(read()); } return out; },
  mid(){ while(__mb.s.lane!==1) __mb.move(1-__mb.s.lane); this.run(1.5); },
  jump(fps=60){ this.mid(); __mb.jump(); const y=this.run(1.2,fps,()=>__mb.s.y); return {top:Math.max(...y), air:y.filter(v=>v>.02).length/fps}; },
  lane(fps=60){ this.mid(); __mb.move(1); const x=this.run(1.5,fps,()=>__mb.s.x); return {t90:(x.findIndex(v=>v>1.44)+1)/fps, end:x[x.length-1]}; },
};
"""

def serve(route):
    f = ROOT / (re.sub(r"[?#].*", "", route.request.url.removeprefix("http://game.test/")) or "index.html")
    if route.request.url.startswith("http://game.test/") and f.is_file():
        return route.fulfill(body=f.read_bytes(), content_type="text/javascript" if f.suffix == ".js" else mimetypes.guess_type(f.name)[0] or "text/plain")
    route.abort()

results = []
def check(name, fn):
    try: ok, info = fn()
    except Exception as e: ok, info = False, str(e).splitlines()[0][:110]
    results.append(bool(ok)); print("PASS" if ok else "FAIL", "|", name, "|", info)

def r3(v): return [round(x, 3) for x in v]

with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get("CHROME_PATH") or shutil.which("google-chrome"),
        args=["--no-sandbox", "--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader",
        "--no-proxy-server", "--host-resolver-rules=MAP * ~NOTFOUND , EXCLUDE localhost"])
    errs = []
    def page(**k):
        pg = b.new_page(viewport={"width": 320, "height": 480}, locale="fr-FR", **k); pg.set_default_timeout(120000)
        pg.on("pageerror", lambda e: errs.append(str(e))); pg.route("**/*", serve); pg.goto("http://game.test/")
        pg.wait_for_function("window.__mb && !document.getElementById('play').disabled")
        pg.evaluate(JS); pg.evaluate("F.start()"); return pg
    pg = page()

    pg.evaluate(r"""()=>{ window.W={
      // drives alone towards one obstacle; jumps when its near edge is `at` seconds away (at<0: never)
      cross(add,v,at,boost,big,lane=1){ F.start(1); __mb.flat(true); F.mid(); const d=__mb.s.traveled+60; for(const t of __mb.things) if(t.type!=='deco') t.done=true; if(__mb.setSpeed) __mb.setSpeed(v); big?__mb.fn.addWadi(d,v,1):__mb.fn[add](d); while(__mb.s.lane!==lane)__mb.move(Math.sign(lane-__mb.s.lane)); let top=0, fast=0;
        const t=__mb.things.find(t=>t.type==="gap"&&t.d===d), n0=3; let done=false, i=0; const w=t.w||1.7;
        while(__mb.s.traveled<d+w/2+20&&i++<3000){ if(__mb.s.traveled<d-20) __mb.give(3); for(const q of __mb.things) if(q!==t&&q.type!=='deco'&&q.type!=='launch') q.done=true; if(__mb.s.traveled<d-w/2-6&&!t.bad&&__mb.setSpeed) __mb.setSpeed(v);
          if(boost&&__mb.s.traveled>d-12&&!done){ done=true; __mb.charge(); __mb.turbo(); }
          if(at>=0&&!done&&d-w/2-__mb.s.traveled<=at*__mb.s.speed){ done=true; __mb.jump(); } __mb.update(1/(big||60)); top=Math.max(top,__mb.s.y); if(__mb.s.traveled<d) fast=Math.max(fast,__mb.s.speed); }
        return {lost:n0-__mb.s.lives, w, top, fast, past:__mb.s.traveled>d+w/2+15}; } }; }""")
    def small():
        q = [pg.evaluate("a=>W.cross('addGap',a[0],a[1])", [20, at]) for at in (-1, .1)]; return q[0]["lost"] == 1 and q[1]["lost"] == 0, q
    check("A the small network cut keeps its rule", small)
    def calls():
        n = pg.evaluate("()=>{F.start();__mb.softLvl(4);F.run(8);const i=__mb.renderer.info;i.autoReset=false;i.reset();__mb.draw();const c=i.render.calls;i.autoReset=true;__mb.softLvl(0);return c;}")
        return n <= 300, f"{n} draw calls"
    check("A drawing stays affordable for a phone", calls)

    T = "([a,b,s])=>{const o=[];for(let d=a;d<b;d+=s){const q=__mb.wadi(d);o.push([q.l,q.r,q.k])}return o}"
    def along():
        q = pg.evaluate(T, [0, 4000, 2]); l, r, k = zip(*q); on = lambda v: sum(x > .9 for x in v)/len(v)
        return all(.05 < on(v) < .4 for v in (l, r)) and .02 < on(k) < .2 and max(max(x) for x in q[:30]) == 0, r3([on(l), on(r), on(k)])
    check("B rivers run along the road, canals sometimes, none in the first 60 m", along)
    def same():
        o = page(); a, c = [x.evaluate(T, [0, 3000, 7]) for x in (pg, o)]; o.close(); return a == c, "two players, same rivers"
    check("B every player of a race sees the same rivers", same)
    def wide():
        # at every speed there must be a comfortable moment to jump: at least 0.25 s
        out = []
        for v in (14, 22, 34):
            ok = [at for at in (.02, .06, .1, .14, .18, .22, .26, .3, .34, .38) if pg.evaluate("a=>W.cross('addWadi',a[0],a[1])", [v, at])["lost"] == 0]
            out.append([v, pg.evaluate("v=>W.cross('addWadi',v,-1).w", v), round(max(ok)-min(ok), 2) if ok else 0])
        return all(q[1] >= 4 and q[2] >= .24 for q in out), out
    check("B a wide river can always be jumped, at every speed", wide)
    def launch():
        # very wide river: the ramp speeds the car up and always carries it over, even at 20 images/s; without it no jump is long enough
        q = [pg.evaluate("a=>W.cross('addWadi',a[0],-1,false,a[1])", [v, f]) for v in (14, 22, 34) for f in (60, 20)]
        miss = [pg.evaluate("a=>W.cross('addWadi',a[0],a[1],false,60,2)", [v, at]) for v in (14, 34) for at in (-1, .03)]
        return all(x["lost"] == 0 and 15 <= x["w"] <= 20 and x["top"] > 3 and x["fast"] > v*1.04 for x, v in zip(q, (14, 14, 22, 22, 34, 34))) and all(x["lost"] == 1 and x["past"] for x in miss), [[x["lost"], round(x["w"], 1), round(x["top"], 1), round(x["fast"], 1)] for x in q+miss]
    check("B very wide river: the launch ramp speeds up and carries over it", launch)
    def fall():
        q = pg.evaluate("()=>W.cross('addWadi',20,-1)"); return q["lost"] == 1 and q["past"], q
    check("B without a jump: one disk lost, then the run goes on", fall)
    def turbo():
        q = pg.evaluate("()=>W.cross('addWadi',20,-1,true)"); return q["lost"] == 0, q
    check("B the turbo flies over the river, as over a network cut", turbo)
    def deep():
        q = pg.evaluate("()=>{F.start(1);const d=__mb.s.traveled+40;__mb.fn.addWadi(d);const t=__mb.things.find(t=>t.d===d&&t.kind==='wadi');let y=9;t.obj.updateMatrixWorld(true);t.obj.traverse(o=>{if(o.isMesh){const p=o.geometry.attributes.position,v=o.position.clone();for(let i=0;i<p.count;i++)y=Math.min(y,v.fromBufferAttribute(p,i).applyMatrix4(o.matrixWorld).y)}});return y}")
        return q < -1, r3([q])
    check("B the river is a real bed, more than 1 m below the road", deep)
    def fair():
        # 6 minutes of road: after a wide river nothing blocks the car for 1 s
        q = pg.evaluate("""()=>{let n=0,bad=0;for(const s of [0,1,2,3]){F.start(s);const seen=new Set();for(let i=0;i<5400;i++){F.step();for(const t of __mb.things)if(t.kind==='wadi'&&!seen.has(t)&&t.d<__mb.s.traveled+60){seen.add(t);n++;
          if(__mb.things.some(q=>q!==t&&['block','gap'].includes(q.type)&&q.d>t.d&&q.d<t.d+__mb.s.speed))bad++}}}return [n,bad]}""")
        return q[0] >= 6 and q[1] == 0, q
    check("B rivers come often enough and leave time to land", fair)

    check("A no JavaScript error", lambda: (not errs, errs[:2]))
    b.close()
print(f"{sum(results)}/{len(results)}"); sys.exit(0 if all(results) else 1)
