// All buildings, trees and objects: one batched draw with a texture array. The burn (front, char, embers, holes, falling pieces)
// is a function of time and of up to four ignition points per object, evaluated identically here (flames) and in the shader (surface).
import * as THREE from 'three';
import { loadImage } from '../core/assets.js';
import { G, patch } from '../core/gfx.js';
import { buildPrefab, LAYERS } from './kit.js';

const cache = new Map();
export function textureArray(r, names, suffix, srgb, size, onStep) { const k = names.join() + suffix; if (!cache.has(k)) cache.set(k, makeArray(r, names, suffix, srgb, size, onStep)); return cache.get(k); }
async function makeArray(r, names, suffix, srgb, size, onStep) {
  const t = new THREE.DataArrayTexture(null, size, size, names.length); t.format = THREE.RGBAFormat; t.type = THREE.UnsignedByteType; t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.generateMipmaps = true; t.anisotropy = Math.min(8, r.capabilities.getMaxAnisotropy()); t.source.dataReady = false; t.needsUpdate = true; r.initTexture(t);
  const gl = r.getContext(), h = r.properties.get(t).__webglTexture; for (let i = 0; i < names.length; i++) { const b = await loadImage(`tex/${names[i]}${suffix}.webp`); r.state.activeTexture(gl.TEXTURE0); r.state.bindTexture(gl.TEXTURE_2D_ARRAY, h); gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false); gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL, gl.NONE); gl.pixelStorei(gl.UNPACK_ALIGNMENT, 4); gl.texSubImage3D(gl.TEXTURE_2D_ARRAY, 0, 0, 0, i, size, size, 1, gl.RGBA, gl.UNSIGNED_BYTE, b); b.close(); onStep && onStep(); } r.state.bindTexture(gl.TEXTURE_2D_ARRAY, h); gl.generateMipmap(gl.TEXTURE_2D_ARRAY); return t;
}
const TW = 384, K = 6; // burn texture: 6 texels per object -> 4 ignition points, params, blast
const BURN_GLSL = /* glsl */`
uniform highp sampler2D uBurn; uniform float uTime; uniform sampler2D uNoise;
vec4 bt(int i,int k){ int j=i*${K}+k; return texelFetch(uBurn,ivec2(j%${TW},j/${TW}),0); }
float arrive(int i,vec3 p,float sp){ float t=1e6; for(int k=0;k<4;k++){ vec4 q=bt(i,k); if(q.w<1e5) t=min(t,q.w+length((p-q.xyz)*vec3(1.,.75,1.))/sp); } return t; }`;
const VERT = /* glsl */`
{ int id=int(getIndirectIndex(gl_DrawID)); vId=id; vLoc=position; vL=aL; vMUv=uv; vec4 par=bt(id,4); vFire=par.y; vTint=par.z; float R=aL.z/255.; float sp=aL.w; vSh=0.;
  if(sp>1.5&&sp<2.5){ vec2 o=vec2(batchingMatrix[3].x,batchingMatrix[3].z); float a=sin(uTime*1.3+o.x*.07+o.y*.05+position.x*.4)+.6*sin(uTime*2.9+position.z*.7+R*9.); transformed.xz+=uWind*a*.045*clamp(position.y*.25,0.,1.6); }
  else if(sp>2.5&&sp<3.5){ float k=position.x-aP.x; transformed.z+=sin(k*2.1-uTime*6.+aP.x)*.16*k*.55; transformed.y+=sin(k*1.4-uTime*4.)*.05*k; }
  else if(sp>3.5){ float a=uTime*.55*(par.y>.5?0.:1.)+R; float c=cos(a),s=sin(a); transformed.xy=mat2(c,s,-s,c)*transformed.xy; }
  if(vFire>.5){ float F=aL.y/255.; vec4 bl=bt(id,5); float td=1e6; vec3 dir=vec3(0.); 
    if(bl.w>0.){ vec3 q=aP.xyz-bl.xyz; float h=length(q.xz); if((length(q)<bl.w||(h<bl.w*.62&&q.y>0.))&&F<.9||length(q)<bl.w){ td=uTime-par.w-max(q.y,0.)*.05*(.6+R)-length(q)*.02; dir=normalize(q+vec3(0.,.6,0.))*(6.+7.*R)*clamp(1.4-length(q)/bl.w,.15,1.2); } }
    if(aP.w<900.){ float t2=uTime-arrive(id,aP.xyz,par.x)-aP.w; if(td>1e5||t2>td) { if(t2>0.) { td=t2; dir=vec3((R-.5)*1.2,0.,(fract(R*17.)-.5)*1.2); } } }
    if(td>0.&&td<1e5){ float H=max(aP.y-.12-R*.25,0.); float y=dir.y*td-4.9*td*td; float tl=(dir.y+sqrt(dir.y*dir.y+19.6*H))/9.8; float k=min(td,tl); y=max(dir.y*k-4.9*k*k,-H); vec3 ax=normalize(vec3(R-.5,.25,fract(R*7.)-.5)); float an=(R*2.-1.)*min(k,1.6)*2.6; vec3 q=position-aP.xyz; q=q*cos(an)+cross(ax,q)*sin(an)+ax*dot(ax,q)*(1.-cos(an)); if(td>=tl) q.y*=mix(1.,.45,min((td-tl)*3.,1.)); transformed=aP.xyz+q+vec3(dir.x*k,y,dir.z*k); vSh=1.; } }
}`;
const DISSOLVE = /* glsl */`
float gAge=-1., gN=0.; int lay=int(vL.x+.5); float flam=vL.y/255.; 
if(vFire>.5){ vec3 lp=vLoc; vec4 n1=texture2D(uNoise,(lp.xz+lp.y*vec2(.71,.37))*.19); vec4 n2=texture2D(uNoise,(lp.xy+lp.z*vec2(.33,.61))*.55); gN=n1.y*.45+n1.z*.25+n2.z*.3; vec4 par=bt(vId,4); gAge=uTime-arrive(vId,lp,par.x)+(gN-.5)*3.4; if(flam>.5){ float life=mix(22.,8.5,smoothstep(.55,1.,flam))+(gN-.5)*13.; if(gAge>life) discard; } }`;

export class Props {
  constructor(gfx, max = 16000) { this.gfx = gfx; this.max = max; this.items = []; this.geo = {}; this.n = 0; this.burning = []; this.cells = new Map(); this.cs = 24; this.cursor = 0; this.now = 0; this.onIgnite = null; this.count = 0; this.nightW = { value: 0 }; }
  async load(onStep) { const r = this.gfx.r; this.alb = await textureArray(r, LAYERS, '', true, 1024, onStep); this.nrm = await textureArray(r, LAYERS, '_n', false, 1024, onStep); }
  build(list) { // list: [{n:name,x,y,z,r:yaw,s:scale,c:tint?}]
    const names = [...new Set(list.map(i => i.n))]; const g = {}; let V = 0, I = 0; for (const n of names) { g[n] = [buildPrefab(n, 0), buildPrefab(n, 1)]; for (const p of g[n]) { V += p.position.length / 3; I += p.index.length; } }
    const cnt = this.max = Math.min(this.max, list.length + 8); this.data = new Float32Array(TW * 4 * Math.ceil(cnt * K / TW)); for (let i = 0; i < cnt; i++) { for (let k = 0; k < 4; k++) this.data[(i * K + k) * 4 + 3] = 1e6; this.data[(i * K + 4) * 4] = 1.6; }
    this.tex = new THREE.DataTexture(this.data, TW, this.data.length / 4 / TW, THREE.RGBAFormat, THREE.FloatType); this.tex.needsUpdate = true; const u = { uBurn: { value: this.tex }, uAlb: { value: this.alb }, uNrm: { value: this.nrm } };
    const head = s => { Object.assign(s.uniforms, u); s.vertexShader = s.vertexShader.replace('#include <common>', `#include <common>\nattribute vec4 aL,aP; uniform vec2 uWind; flat varying int vId; flat varying vec4 vL; flat varying float vFire,vTint; varying vec3 vLoc; varying vec2 vMUv; varying float vSh;\n${BURN_GLSL}`).replace('#include <begin_vertex>', `#include <begin_vertex>\n${VERT}`); };
    const mat = this.mat = patch(new THREE.MeshStandardMaterial({ roughness: 1, metalness: 0, vertexColors: true, side: THREE.DoubleSide }), s => { head(s);
      s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\nuniform mediump sampler2DArray uAlb,uNrm; flat varying int vId; flat varying vec4 vL; flat varying float vFire,vTint; varying vec3 vLoc; varying vec2 vMUv; varying float vSh;\n${BURN_GLSL}`)
        .replace('#include <map_fragment>', /* glsl */`${DISSOLVE}
          vec2 mu=vec2(vMUv.x,-vMUv.y); vec4 tx=texture(uAlb,vec3(mu,float(lay))); vec4 tn=texture(uNrm,vec3(mu,float(lay))); bool leafy=lay>=11&&lay<=14; if(leafy){ float a=tx.a; a=(a-.42)/max(fwidth(a),.0001)+.5; if(a<.5) discard; }
          diffuseColor.rgb*=tx.rgb; if(lay==14) diffuseColor.rgb*=1.55; if(!leafy) diffuseColor.rgb*=.86+.28*texture2D(uNoise,(vLoc.xz+vLoc.yy)*.045+vTint).x; else diffuseColor.rgb*=.8+.45*fract(vTint*7.3)+vec3(.16,.06,-.02)*(fract(vTint*3.1)-.5);
          vec3 glow=vec3(0.); float soot=0.; if(vFire>.5&&gAge>0.){ float edge=exp(-gAge*1.15); float fl=texture2D(uNoise,vLoc.xy*.6+vLoc.z*.4+vec2(0.,-uTime*.22)).w; if(flam>.5){ soot=smoothstep(0.,1.6,gAge); float crack=smoothstep(.53,.62,texture2D(uNoise,(vLoc.xy+vLoc.zz)*.9).z); glow=vec3(1.,.17,.015)*(edge*2.4+crack*(.4+fl)*1.5*exp(-max(gAge-4.,0.)*.16)); }
            else { float up=smoothstep(26.,0.,gAge)*.0; soot=smoothstep(0.,3.,gAge)*(.55+.4*gN)*clamp(1.15-(gAge>200.?.0:.0),0.,1.); glow=vec3(1.,.17,.015)*edge*1.9*gN; } }
          diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.018,.016,.015)*(1.+2.*gN),clamp(soot*(flam>.5?.96:.86),0.,1.));`)
        .replace('#include <color_fragment>', `diffuseColor.rgb*=vColor.rgb;`)
        .replace('#include <roughnessmap_fragment>', `float roughnessFactor=mix(tn.b,.96,soot);`)
        .replace('#include <normal_fragment_maps>', /* glsl */`{ vec3 q0=dFdx(-vViewPosition),q1=dFdy(-vViewPosition); vec2 s0=dFdx(vMUv),s1=dFdy(vMUv); vec3 N=normal; vec3 qp=cross(q1,N),qn=cross(N,q0); vec3 T=qp*s0.x+qn*s1.x,B=qp*s0.y+qn*s1.y; float dt=max(dot(T,T),dot(B,B)); float sc=dt==0.?0.:inversesqrt(dt); vec3 m=vec3(tn.rg*2.-1.,1.); m.xy*=(leafy?.5:1.15); normal=normalize(T*m.x*sc+B*m.y*sc+N); }`)
        .replace('#include <emissivemap_fragment>', /* glsl */`totalEmissiveRadiance+=glow; if(vL.w>.5&&vL.w<1.5&&soot<.3){ diffuseColor.rgb*=.35; float on=step(fract(vTint*13.+vL.z*.37),.72); totalEmissiveRadiance+=vec3(1.,.5,.17)*uNightW*on*(.85+.15*sin(uTime*7.+vL.z)); }`)
        .replace('#include <aomap_fragment>', /* glsl */`{ float ao=vColorA; reflectedLight.indirectDiffuse*=ao; reflectedLight.indirectSpecular*=.45*ao; if(leafy){ // light through leaves
            #if NUM_DIR_LIGHTS>0
            float bk=max(dot(-normalize(vViewPosition),-directionalLights[0].direction)*.5+.5,0.); reflectedLight.directDiffuse+=directionalLights[0].color*diffuseColor.rgb*vec3(1.1,1.2,.5)*.1*pow(bk,3.)*ao;
            #endif
          } }`)
        .replace('void main() {', `uniform float uNightW; varying float vColorA;\nvoid main() {`);
      s.vertexShader = s.vertexShader.replace('void main() {', 'varying float vColorA;\nvoid main() {').replace('#include <color_vertex>', '#include <color_vertex>\nvColorA=color.a;').replace('#include <beginnormal_vertex>', `#include <beginnormal_vertex>`); s.uniforms.uNightW = this.nightW;
    }, 'props');
    mat.shadowSide = THREE.DoubleSide;
    const dm = patch(new THREE.MeshDepthMaterial({ side: THREE.DoubleSide }), s => { head(s); s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\nuniform mediump sampler2DArray uAlb; flat varying int vId; flat varying vec4 vL; flat varying float vFire,vTint; varying vec3 vLoc; varying vec2 vMUv; varying float vSh;\n${BURN_GLSL}`).replace('#include <map_fragment>', `${DISSOLVE}\nif(lay>=11&&lay<=14&&texture(uAlb,vec3(vMUv.x,-vMUv.y,float(lay))).a<.4) discard;`); }, 'propsDepth');
    const b = this.mesh = new THREE.BatchedMesh(cnt, V, I, mat); b.customDepthMaterial = dm; b.castShadow = b.receiveShadow = true; b.frustumCulled = false; b.sortObjects = false; b.perObjectFrustumCulled = true;
    for (const n of names) this.geo[n] = { ids: g[n].map(p => { const q = new THREE.BufferGeometry(); q.setAttribute('position', new THREE.BufferAttribute(p.position, 3)); q.setAttribute('normal', new THREE.BufferAttribute(p.normal, 3, true)); q.setAttribute('uv', new THREE.BufferAttribute(p.uv, 2)); q.setAttribute('color', new THREE.BufferAttribute(p.color, 4, true)); q.setAttribute('aL', new THREE.BufferAttribute(p.aL, 4)); q.setAttribute('aP', new THREE.BufferAttribute(p.aP, 4)); q.setIndex(new THREE.BufferAttribute(p.index, 1)); const id = b.addGeometry(q); q.dispose(); return id; }), emit: g[n][0].emit, solid: g[n][0].solid, lights: g[n][0].lights, tris: g[n][0].index.length / 3, tree: /olive|cypress|pine|leaf|bush|vine|wheat/.test(n), rad: Math.max(...g[n][0].position.reduce((a, v, i) => { const k = i % 3; a[k] = Math.max(a[k], Math.abs(v)); return a; }, [0, 0, 0])) };
    const m = new THREE.Matrix4(), q = new THREE.Quaternion(), P = new THREE.Vector3(), S = new THREE.Vector3(), Y = new THREE.Vector3(0, 1, 0); this.torches = [];
    for (const it of list) { if (this.n >= cnt) break; const G_ = this.geo[it.n], s = it.s || 1, id = b.addInstance(G_.ids[1]); q.setFromAxisAngle(Y, it.r || 0); b.setMatrixAt(id, m.compose(P.set(it.x, it.y, it.z), q, S.setScalar(s))); const R = G_.rad * s; const o = { id, name: it.n, g: G_, x: it.x, y: it.y, z: it.z, r: it.r || 0, c: Math.cos(it.r || 0), s_: Math.sin(it.r || 0), s, R, lod: 1, near: (G_.tris > 1000 ? 190 : R > 3 ? 130 : 70), far: R > 7 ? 9000 : R > 4 ? 2600 : R > 2.4 ? 1300 : 420, vis: true, fire: null, build: /house|barn|windmill|keep|hall|cathedral|tower|gate|stall|tent|temple|ship/.test(it.n) }; this.items[id] = o; this.data[(id * K + 4) * 4 + 2] = (Math.sin(id * 12.9898) * 43758.5453 % 1 + 1) % 1; this.n++; for (const l of G_.lights) { const w = this.world(o, l[0], l[1], l[2]); this.torches.push({ x: w[0], y: w[1], z: w[2], kind: l[3], o }); }
      if (G_.solid.length || G_.emit.length) { const c0 = Math.floor((it.x - R) / this.cs), c1 = Math.floor((it.x + R) / this.cs), d0 = Math.floor((it.z - R) / this.cs), d1 = Math.floor((it.z + R) / this.cs); for (let i = c0; i <= c1; i++) for (let j = d0; j <= d1; j++) { const k = i * 4096 + j; let a = this.cells.get(k); if (!a) this.cells.set(k, a = []); a.push(o); } } }
    this.gfx.scene.add(b); return this;
  }
  world(o, x, y, z) { return [o.x + (x * o.c + z * o.s_) * o.s, o.y + y * o.s, o.z + (-x * o.s_ + z * o.c) * o.s]; }
  local(o, x, y, z) { const a = (x - o.x) / o.s, b = (z - o.z) / o.s; return [a * o.c - b * o.s_, (y - o.y) / o.s, a * o.s_ + b * o.c]; }
  near(x, z) { return this.cells.get(Math.floor(x / this.cs) * 4096 + Math.floor(z / this.cs)); }
  // sphere vs building boxes; returns the push-out normal and depth, or null
  hit(x, y, z, r) { const a = this.near(x, z); if (!a) return null; for (const o of a) { if (o.gone) continue; const l = this.local(o, x, y, z), rr = r / o.s; for (const b of o.g.solid) { const dx = l[0] - b[0], dz = l[2] - b[1], ex = b[2] + rr - Math.abs(dx), ez = b[3] + rr - Math.abs(dz), top = b[4] + (b[5] - b[4]) * (o.fallen || 1), ey = top + rr - l[1]; if (ex > 0 && ez > 0 && ey > 0 && l[1] > b[4] - rr) { let n, d; if (ey < ex && ey < ez) { n = [0, 1, 0]; d = ey; } else if (ex < ez) { n = [Math.sign(dx) || 1, 0, 0]; d = ex; } else { n = [0, 0, Math.sign(dz) || 1]; d = ez; } return { o, d: d * o.s, l, n: [n[0] * o.c + n[2] * o.s_, n[1], -n[0] * o.s_ + n[2] * o.c] }; } } } return null; }
  arrival(o, x, y, z) { let t = 1e6; const d = this.data, b = o.id * K * 4; for (let k = 0; k < 4; k++) { const q = b + k * 4, w = d[q + 3]; if (w < 1e5) { const a = x - d[q], e = (y - d[q + 1]) * .75, c = z - d[q + 2], v = w + Math.sqrt(a * a + e * e + c * c) / d[b + 16]; if (v < t) t = v; } } return t; }
  ignite(o, x, y, z, delay = 0) { // world point
    if (!o.g.emit.length && !o.build) return false; const l = this.local(o, x, y, z), now = this.now + delay; const f = o.fire; if (f && (f.slots >= 4 || this.arrival(o, l[0], l[1], l[2]) < now + .4)) return false; const b = o.id * K * 4, k = f ? f.slots : 0; this.data.set([l[0], l[1], l[2], now], b + k * 4); this.data[b + 16] = o.g.tree ? 2.4 : Math.max(1.5, o.R / 9); this.data[b + 17] = 1; this.tex.needsUpdate = true;
    if (!f) { o.fire = { slots: 1, t0: now, near: 0, fx: Math.random(), done: false }; this.burning.push(o); if (o.build) this.count++; this.onIgnite && this.onIgnite(o, x, y, z); } else f.slots++; return true; }
  blast(o, x, y, z, r) { const l = this.local(o, x, y, z), b = o.id * K * 4; if (this.data[b + 23] > 0 && this.now - this.data[b + 19] < 1e5 && this.data[b + 23] > r / o.s * 1.3) return; const big = this.data[b + 23] > 0; if (!big) { this.data.set([l[0], l[1], l[2], r / o.s], b + 20); this.data[b + 19] = this.now; } this.data[b + 17] = 1; this.tex.needsUpdate = true; }
  reset() { for (const o of this.items) { if (!o) continue; const b = o.id * K * 4; if (o.fire || this.data[b + 23]) { for (let k = 0; k < 4; k++) this.data[b + k * 4 + 3] = 1e6; this.data[b + 17] = 0; this.data[b + 23] = 0; this.data[b + 19] = 0; } o.fire = null; o.gone = false; o.fallen = 0; } this.burning.length = 0; this.count = 0; this.tex.needsUpdate = true; }
  update(dt, cam) { // level of detail, a slice per frame
    const n = this.n, N = Math.min(n, Math.ceil(n / 10)), m = this.mesh; for (let k = 0; k < N; k++) { const o = this.items[this.cursor = (this.cursor + 1) % n]; const dx = o.x - cam.x, dy = o.y - cam.y, dz = o.z - cam.z, d = Math.sqrt(dx * dx + dy * dy + dz * dz) - o.R; const vis = d < o.far; if (vis !== o.vis) m.setVisibleAt(o.id, o.vis = vis); if (vis) { const l = d < o.near * (o.lod ? 1 : 1.12) * this.lodK ? 0 : 1; if (l !== o.lod) m.setGeometryIdAt(o.id, o.g.ids[o.lod = l]); } }
    this.nightW.value = G.uNight.value * (G.uNight.value > .5 ? 2.6 : 1.6);
  }
  lodAll(cam) { const n = this.n; this.cursor = 0; for (let i = 0; i < 10; i++) this.update(0, cam); }
  lodK = 1;
}
