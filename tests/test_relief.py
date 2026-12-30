"""Tests: hills, bends and half-pipe. Usage: python3 tests/test_relief.py
The ground is bent only when it is drawn; the rules keep working on a flat, straight road.
Contract the game must expose:
  __mb.track(d) = {h, c, p}   at distance d (m): height, sideways shift (m), half-pipe strength 0..1
  __mb.fx.bend  = strength really drawn now, 0..1
  __mb.flat(v)  = test switch, true removes the relief
Group A passes before AND after. Group B fails until the feature exists."""
import mimetypes, os, pathlib, re, shutil, sys
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
JS = r"""
window.F = {
  start(sea=0){ localStorage.setItem('mb2_tuto','1'); document.querySelectorAll('#seaSel button')[sea].click(); __mb.startRun(); __mb.manual(); this.run(1.5); },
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

    T = "([a,b,s])=>{const o=[];for(let d=a;d<b;d+=s){const q=__mb.track(d);o.push([q.h,q.c,q.p])}return o}"
    def calls():
        n = pg.evaluate("()=>{__mb.softLvl(4);const i=__mb.renderer.info;i.autoReset=false;i.reset();__mb.draw();const c=i.render.calls;i.autoReset=true;return c;}")
        return n <= 300, f"{n} draw calls"
    check("A drawing stays affordable for a phone", calls)

    def start():
        q = pg.evaluate(T, [0, 40, 1]); m = max(abs(v) for r in q for v in r); return m < .05, r3([m])
    check("B the first 40 m are flat and straight", start)
    def real():
        q = pg.evaluate(T, [0, 3000, 2]); h, c, k = zip(*q)
        return max(h)-min(h) > 2.5 and max(c)-min(c) > 5 and max(k) > .8, r3([max(h)-min(h), max(c)-min(c), max(k)])
    check("B there are real hills, bends and half-pipes", real)
    def smooth():
        q = pg.evaluate(T, [0, 3000, 1]); m = [max(abs(q[i+1][j]-2*q[i][j]+q[i-1][j]) for i in range(1, len(q)-1)) for j in range(3)]
        return m[0] < .02 and m[1] < .03 and m[2] < .02, r3(m)
    check("B no step or kink in the ground", smooth)
    def sight():
        # camera 2.25 m high, 5.1 m behind; the top of a .5 m obstacle must show 1.2 s ahead at full speed (41 m)
        h = [r[0] for r in pg.evaluate(T, [0, 3100, 1])]; bad = []
        for d in range(6, 3000, 3):
            y0 = h[d]+2.25; y1 = h[d+41]+.5
            if any(h[d+s] > y0+(y1-y0)*(s+5.1)/46.1 for s in range(1, 41)): bad.append(d)
        return not bad, f"{len(bad)} hidden places {bad[:4]}"
    check("B a crest never hides an obstacle", sight)
    def corner():
        # inside a bend the straight view line to an obstacle 41 m ahead must stay near the road (half width 2.7 m)
        c = [r[1] for r in pg.evaluate(T, [0, 3100, 1])]
        m = max(abs(c[d+s]-(c[d-5]+(c[d+41]-c[d-5])*(s+5)/46)) for d in range(6, 3000, 3) for s in range(0, 41, 4)); return m < 2.2, r3([m])
    check("B a bend never hides an obstacle", corner)
    def same():
        o = page(); a, c = [x.evaluate(T, [0, 2400, 7]) for x in (pg, o)]; o.close(); return a == c, "two players, same road"
    check("B every player of a race gets the same road", same)
    def rules():
        run = "f=>{__mb.flat(f);F.start();F.mid();__mb.jump();const o=F.run(4,60,()=>[__mb.s.x,__mb.s.y,__mb.s.traveled]);__mb.flat(false);return o}"
        a, c = pg.evaluate(run, True), pg.evaluate(run, False); return a == c, f"{len(a)} steps compared"
    check("B relief changes nothing in position, jump or distance", rules)
    def shape():
        # the car alone on screen: its drawn area at the top of a jump, on the side of a half-pipe, against a flat road
        js = r"""([flat,lane])=>{F.start(1);__mb.flat(flat);let n=0;while(__mb.s.traveled<165&&n++<5000)F.step();
          while(__mb.s.lane!==lane)__mb.move(Math.sign(lane-__mb.s.lane));F.run(.5);__mb.jump();F.run(.3);
          __mb.softLvl(4);__mb.post(false);const keep=new Set();let car=null;
          __mb.scene.traverse(o=>{if(o.material===__mb.paint&&!car){car=o;while(car.parent!==__mb.scene)car=car.parent}});
          const was=__mb.scene.children.map(o=>[o,o.visible]);for(const o of __mb.scene.children)if(!o.isLight&&o!==car)o.visible=false;
          const g=__mb.renderer.getContext(),w=g.drawingBufferWidth,h=g.drawingBufferHeight,A=new Uint8Array(w*h*4),B=new Uint8Array(w*h*4);
          const shot=b=>{__mb.draw();g.readPixels(0,0,w,h,g.RGBA,g.UNSIGNED_BYTE,b)};shot(A);car.visible=false;shot(B);for(const [o,v] of was)o.visible=v;
          let k=0;for(let i=0;i<A.length;i+=4)if(Math.abs(A[i]-B[i])+Math.abs(A[i+1]-B[i+1])+Math.abs(A[i+2]-B[i+2])>12)k++;__mb.flat(false);return [k/(w*h),__mb.s.y,__mb.track(__mb.s.traveled).p]}"""
        out = []
        for lane in (0, 2):
            f, c = pg.evaluate(js, [True, lane]), pg.evaluate(js, [False, lane]); out.append((c[0]/f[0], c[1], c[2], f[0]))
        return all(.9 < o[0] < 1.15 and o[1] > .8 and o[2] > .9 for o in out), [r3(o) for o in out]
    check("B the car keeps its shape when it jumps in a half-pipe", shape)
    def drawn():
        a = pg.evaluate("()=>{F.start();F.run(6);return __mb.fx.bend}")
        w = pg.evaluate("()=>{F.start(1);__mb.world(0);let n=0;while(!(__mb.tun&&__mb.tun.in)&&n++<6000){if(__mb.tun){const l=__mb.tun.l;while(__mb.s.lane!==l)__mb.move(Math.sign(l-__mb.s.lane))}F.step()}F.run(1);return [!!(__mb.tun&&__mb.tun.in),__mb.fx.bend]}")
        return a > .9 and w == [True, 0], [a, w]
    check("B relief outside, none inside the hidden worlds", drawn)
    def calm():
        c = page(reduced_motion="reduce"); v = c.evaluate("()=>{F.run(6);return __mb.fx.bend}"); c.close(); return v == 0, v
    check("B reduced motion: flat road", calm)

    check("A no JavaScript error", lambda: (not errs, errs[:2]))
    b.close()
print(f"{sum(results)}/{len(results)}"); sys.exit(0 if all(results) else 1)
