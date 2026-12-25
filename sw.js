// Hors ligne : le réseau d'abord pour la page (toujours la dernière version), la copie enregistrée seulement s'il ne répond pas.
// Changer CACHE quand un fichier de vendor/ ou une icône change.
const CACHE='mb-1',PAGE=['./','lang.js','manifest.webmanifest'],T='vendor/three-0.160.0/';
const FIXED=['three.module.min.js',...['postprocessing/EffectComposer','postprocessing/RenderPass','postprocessing/UnrealBloomPass','postprocessing/ShaderPass','postprocessing/MaskPass','postprocessing/Pass','shaders/CopyShader','shaders/LuminosityHighPassShader','utils/BufferGeometryUtils','geometries/RoundedBoxGeometry'].map(f=>'addons/'+f+'.js')].map(f=>T+f)
 .concat(['fonts.css','LilitaOne-latin.woff2','LilitaOne-latin-ext.woff2','Nunito-latin.woff2','Nunito-latin-ext.woff2','Lalezar-arabic.woff2','Cairo-arabic.woff2'].map(f=>'vendor/fonts/'+f),['icons/192.png','icons/512.png']);
const url=f=>new URL(f,self.registration.scope).href;
addEventListener('install',e=>e.waitUntil((async()=>{const c=await caches.open(CACHE);await c.addAll(PAGE.map(f=>new Request(url(f),{cache:'reload'})).concat(FIXED.map(url)));await skipWaiting();})()));
// le domaine peut servir d'autres projets : ne toucher qu'aux caches « mb- »
addEventListener('activate',e=>e.waitUntil((async()=>{for(const k of await caches.keys())if(k.startsWith('mb-')&&k!==CACHE)await caches.delete(k);await clients.claim();})()));
addEventListener('fetch',e=>{const r=e.request,u=new URL(r.url);if(r.method!=='GET'||!r.url.startsWith(self.registration.scope))return;
 const f=u.href.slice(self.registration.scope.length).split(/[?#]/)[0];
 if(FIXED.includes(f))e.respondWith(caches.match(url(f),{cacheName:CACHE}).then(x=>x||fetch(r)));
 else if(f===''||f==='index.html'||PAGE.includes(f))e.respondWith(fresh(e,url(f===''||f==='index.html'?'./':f)));});
async function fresh(e,key){const c=await caches.open(CACHE),old=await c.match(key);
 const net=fetch(key,{cache:'no-cache'}).then(async x=>{if(!x.ok)throw new Error(x.status);await c.put(key,x.clone());return x;});
 if(!old)return net;e.waitUntil(net.catch(()=>{}));
 return Promise.race([net.catch(()=>old),new Promise(ok=>setTimeout(()=>ok(old),5000))]).then(x=>x===old?old.clone():x);}
