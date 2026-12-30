"""Tests: movement and look (suspension, camera, relief, light). Usage: python3 tests/test_feel.py
Contract the game must expose, read only:
  __mb.rig = {heave, pitch, roll, steer, whip, cam:[x,y,z], camRoll, wheels:[y,y,y,y]}
             heave < 0: body pressed down on its springs, metres; angles in radians
  __mb.fx  = {relief, dapple, blur, rays}   what is really drawn at this quality level
Group A must pass before AND after the change: it protects the rules of the game.
Group B fails until the feature exists."""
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

    # ---- A: the rules of the game do not move ----
    def jump():
        q = [pg.evaluate("f=>F.jump(f)", f) for f in (60, 30)]
        return all(1.2 < j["top"] < 1.5 and .58 < j["air"] < .72 for j in q), q
    check("A jump keeps its height and its length", jump)
    def lane():
        q = [pg.evaluate("f=>F.lane(f)", f) for f in (60, 30)]
        return all(j["t90"] < .4 and abs(j["end"]-1.6) < .02 for j in q), q
    check("A a lane change answers as fast as before", lane)
    def calls():
        n = pg.evaluate("()=>{const i=__mb.renderer.info;i.autoReset=false;i.reset();__mb.draw();const c=i.render.calls;i.autoReset=true;return c;}")
        return n <= 300, f"{n} draw calls (about 240 before the change)"
    check("A drawing stays affordable for a phone", calls)

    # ---- B: movement ----
    def landing():
        h = pg.evaluate("()=>{F.mid();__mb.jump();return F.run(2,60,()=>__mb.rig.heave)}")
        low = min(h); i = h.index(low); return low < -.03 and max(h[i:]) > .004 and max(map(abs, h[-12:])) < .01, r3([low, max(h[i:]), h[-1]])
    check("B landing: the body sinks, rebounds, then settles", landing)
    def steer():
        q = pg.evaluate("()=>{F.mid();__mb.move(1);return F.run(1.5,60,()=>[__mb.rig.steer,__mb.rig.roll])}")
        s, r = [v[0] for v in q], [v[1] for v in q]; k = max(map(abs, r))
        return max(map(abs, s)) > .12 and k > .05 and min(r)*max(r) < 0 and abs(r[-1]) < k*.2, r3([max(map(abs, s)), min(r), max(r), r[-1]])
    check("B lane change: front wheels steer, the body leans, swings back and settles", steer)
    def wheels():
        q = pg.evaluate("()=>{F.mid();return F.run(3,60,()=>__mb.rig.wheels.slice())}")
        sp = [max(v)-min(v) for v in zip(*q)]; apart = max(abs((v[0]-q[0][0])-(v[1]-q[0][1])) for v in q)
        return all(.004 < x < .06 for x in sp) and apart > .003, r3(sp+[apart])
    check("B each wheel follows the bumps on its own", wheels)
    def cam():
        q = pg.evaluate("()=>{F.mid();__mb.move(1);return F.run(1.5,60,()=>[__mb.s.x/1.6,__mb.rig.cam[0]])}")
        x, c = [v[0] for v in q], [v[1] for v in q]; lag = next(i for i, v in enumerate(c) if v > c[-1]*.5)-next(i for i, v in enumerate(x) if v > .5)
        jerk = max(abs(c[i+1]-2*c[i]+c[i-1]) for i in range(1, len(c)-1)); return 2 <= lag <= 18 and jerk < .03, r3([lag, jerk])
    check("B camera follows with a short delay and without a jolt", cam)
    def rates():
        q = [pg.evaluate("f=>{F.mid();__mb.jump();return Math.min(...F.run(1.5,f,()=>__mb.rig.heave))}", f) for f in (60, 30, 20)]
        return max(q) < -.02 and min(q)/max(q) < 1.6, r3(q)
    check("B springs stay stable at 60, 30 and 20 images/s", rates)
    def calm():
        c = page(reduced_motion="reduce")
        k = c.evaluate("()=>{F.mid();__mb.move(1);return Math.max(...F.run(1.5,60,()=>Math.abs(__mb.rig.camRoll)))}"); c.close(); return k == 0, k
    check("B reduced motion: the camera never tilts", calm)

    # ---- B: look ----
    def relief():
        n = pg.evaluate("()=>{const s=new Set();__mb.scene.traverse(o=>{for(const m of [].concat(o.material||[]))if(m.normalMap)s.add(m)});return s.size}")
        return n >= 4, f"{n} materials with a normal map (0 before the change)"
    check("B road, soil, bricks and tyres have detailed relief (normal map)", relief)
    def fx():
        q = pg.evaluate("()=>[0,4].map(l=>{__mb.softLvl(l);__mb.post(l<2);__mb.update(1/60);__mb.draw();return {...__mb.fx}})")
        return all("dapple" in v for v in q) and q[0]["dapple"] and q[0]["blur"] and not q[1]["blur"], q
    check("B leaf shadows and speed blur on strong phones, blur off on slow ones", fx)

    def rays():
        # same picture with and without the light shafts, in autumn: seen, but never strong enough to hide the road
        q = pg.evaluate("""()=>{__mb.softLvl(0);F.start(2);F.run(6);__mb.post(false);const g=__mb.renderer.getContext(),w=g.drawingBufferWidth,h=g.drawingBufferHeight;
          const shot=v=>{const b=new Uint8Array(w*h*4);__mb.rays(v);__mb.draw();g.readPixels(0,0,w,h,g.RGBA,g.UNSIGNED_BYTE,b);return b};const on=__mb.fx.rays,A=shot(true),B=shot(false);__mb.rays(true);
          let seen=0,sum=0,n=0;for(let y=0;y<h;y++)for(let x=0;x<w;x++){const i=(y*w+x)*4,d=Math.max(A[i]-B[i],A[i+1]-B[i+1],A[i+2]-B[i+2]);if(d>5)seen++;if(y<h*.55&&Math.abs(x/w-.5)<.25){sum+=d;n++}}
          __mb.softLvl(4);F.run(.1);return [on>0,seen/(w*h),sum/n,__mb.fx.rays]}""")
        return q[0] and .04 < q[1] < .6 and q[2] < 14 and q[3] == 0, q
    check("B light shafts: seen, never dazzling on the road, off on slow phones", rays)
    check("A no JavaScript error", lambda: (not errs, errs[:2]))
    b.close()
print(f"{sum(results)}/{len(results)}"); sys.exit(0 if all(results) else 1)
