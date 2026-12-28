// Shared uniforms, sky, fog, sun shadow and the post chain.
import * as THREE from 'three';
import { FullScreenQuad } from 'three/addons/postprocessing/Pass.js';

const v3 = (r, g, b) => new THREE.Vector3(r, g, b);
export const G = {
  uTime: { value: 0 }, uSun: { value: v3(0, 1, 0) }, uSunCol: { value: v3(1, 1, 1) }, uZen: { value: v3(.1, .2, .5) }, uHor: { value: v3(.6, .6, .6) }, uGlow: { value: v3(1, .5, .2) },
  uFogDen: { value: .00022 }, uFogH: { value: .006 }, uNight: { value: 0 }, uWind: { value: new THREE.Vector2(1, .3) }, uNoise: { value: null }, uBurnFx: { value: 1 }, uCloudLit: { value: v3(1, 1, 1) }, uCloudSh: { value: v3(.4, .45, .55) },
};
export const SKY_GLSL = /* glsl */`
uniform vec3 uSun,uSunCol,uZen,uHor,uGlow; uniform float uFogDen,uFogH,uNight;
vec3 skyBase(vec3 d){ float h=max(d.y,0.); vec3 c=mix(uHor,uZen,1.-exp(-h*3.6)); float s=max(dot(d,uSun),0.); float az=max(dot(normalize(d.xz+1e-4),normalize(uSun.xz+1e-4)),0.); c+=uGlow*(.55*pow(az,3.)*exp(-h*5.5)+.35*pow(s,10.)+.5*pow(s,90.)); return c; }
vec3 applyFog(vec3 c,vec3 w,vec3 cam){ vec3 r=w-cam; float l=length(r); vec3 d=r/max(l,1e-3); float hy=max(cam.y,0.)*uFogH; float k=uFogH*d.y*l; float f=uFogDen*l*exp(-hy)*(abs(k)>1e-3?(1.-exp(-k))/k:1.); f=1.-exp(-max(f,0.)-pow(l*.00016,3.)); return mix(c,skyBase(normalize(vec3(d.x,max(d.y,.015),d.z))),clamp(f,0.,1.)); }
`;
THREE.ShaderChunk.fog_pars_vertex = `#ifdef USE_FOG\nvarying vec3 vFogW;\n#endif`;
THREE.ShaderChunk.fog_vertex = `#ifdef USE_FOG\nvFogW=cameraPosition+transpose(mat3(viewMatrix))*mvPosition.xyz;\n#endif`;
THREE.ShaderChunk.fog_pars_fragment = `#ifdef USE_FOG\nvarying vec3 vFogW;\n${SKY_GLSL}\n#endif`;
THREE.ShaderChunk.fog_fragment = `#ifdef USE_FOG\ngl_FragColor.rgb=applyFog(gl_FragColor.rgb,vFogW,cameraPosition);\n#endif`;
// ambient light from the sky map is dimmed a little inside the sun shadow by AO in the post chain; nothing else is overridden

export function patch(mat, fn, key) { mat.onBeforeCompile = (s, r) => { Object.assign(s.uniforms, G); fn && fn(s, r); }; mat.customProgramCacheKey = () => key || mat.uuid; return mat; }

const lin = (hex, k = 1) => { const c = new THREE.Color(hex); return v3(c.r * k, c.g * k, c.b * k); };
const TIMES = {
  morning: { el: 17, az: 82, sun: lin(0xffc98f, 4.6), zen: lin(0x3a6ea8, .85), hor: lin(0xc9d3d6, .95), glow: lin(0xffb070, .8), env: 1.25, fog: .00024, exp: 1.12, night: 0, lit: lin(0xffe6c8, 1.35), sh: lin(0x7f93ad, .8) },
  noon: { el: 55, az: 170, sun: lin(0xfff2dd, 5.2), zen: lin(0x2561b0, .95), hor: lin(0xa9cbe4, 1.0), glow: lin(0xfff0d0, .3), env: 1.2, fog: .00017, exp: .9, night: 0, lit: lin(0xffffff, 1.6), sh: lin(0x8fa8c4, 1.) },
  evening: { el: 13, az: 248, sun: lin(0xffb878, 6.2), zen: lin(0x3a6aa6, .72), hor: lin(0xdcc6a4, .76), glow: lin(0xff9440, .95), env: 1.35, fog: .00026, exp: 1.24, night: .25, lit: lin(0xffc08a, 1.5), sh: lin(0x6d6c86, .62) },
  night: { el: 38, az: 215, sun: lin(0x9fbfff, 1.25), zen: lin(0x0c1a36, .62), hor: lin(0x24385a, .62), glow: lin(0x6f8fc0, .06), env: 1.9, fog: .00022, exp: 1.95, night: 1, lit: lin(0x8aa0c8, .16), sh: lin(0x18202f, .3) },
};

export class Gfx {
  constructor(canvas) {
    const r = this.r = new THREE.WebGLRenderer({ canvas, antialias: false, powerPreference: 'high-performance', stencil: false }); r.toneMapping = THREE.NoToneMapping; r.outputColorSpace = THREE.LinearSRGBColorSpace; r.shadowMap.enabled = true; r.shadowMap.type = THREE.PCFShadowMap; r.info.autoReset = false;
    this.scene = new THREE.Scene(); this.scene.fog = new THREE.Fog(0, 1, 2); this.fx = new THREE.Scene(); // fx = soft particles, drawn at lower resolution over the resolved depth
    this.camera = new THREE.PerspectiveCamera(70, 1, .4, 14000);
    this.sun = new THREE.DirectionalLight(0xffffff, 1); this.sun.castShadow = true; this.sun.shadow.bias = -.0004; this.sun.shadow.normalBias = .35; this.scene.add(this.sun, this.sun.target);
    this.lamps = Array.from({ length: 4 }, () => { const l = new THREE.PointLight(0xff8a3c, 0, 90, 1.7); this.scene.add(l); return l; });
    this.quad = new FullScreenQuad(); this.scale = 1; this.exposure = 1; this.heat = { value: 0 }; this.speed = 0; this.pulse = 0; this.quality = 'high'; this.makeSky(); this.makePost(); this.setTime('evening');
  }
  makeSky() {
    const m = new THREE.ShaderMaterial({ uniforms: G, side: THREE.BackSide, depthWrite: false, depthTest: true, fog: false, vertexShader: `varying vec3 vD; void main(){ vD=position; vec4 p=projectionMatrix*mat4(mat3(viewMatrix))*vec4(position,1.); gl_Position=p.xyww; }`,
      fragmentShader: SKY_GLSL + /* glsl */`varying vec3 vD; uniform float uTime; uniform sampler2D uNoise; uniform vec3 uCloudLit,uCloudSh;
      float cl(vec2 p){ vec4 a=texture2D(uNoise,p*.11); vec4 b=texture2D(uNoise,p*.37+.3); vec4 c=texture2D(uNoise,p*1.3); return a.x*.55+a.y*.25+b.y*.18+b.z*.12+c.z*.07; }
      void main(){ vec3 d=normalize(vD); vec3 c=skyBase(d); float s=max(dot(d,uSun),0.);
        if(uNight>.5){ vec2 q=d.xz/(1.+abs(d.y))*180.; vec2 i=floor(q),f=fract(q)-.5; float h=fract(sin(dot(i,vec2(12.98,78.23)))*43758.5); float st=smoothstep(.12,.0,length(f-(fract(h*vec2(31.,57.))-.5)*.6))*step(.955,h); c+=st*(.5+.5*sin(uTime*2.+h*90.))*smoothstep(.02,.3,d.y)*vec3(.8,.9,1.)*1.2; c+=vec3(.9,.95,1.)*2.2*smoothstep(.99955,.9997,s); }
        else c+=uSunCol*2.6*smoothstep(.99985,.99996,s);
        if(d.y>.005){ vec2 p=d.xz/(d.y+.09)*.55+uTime*vec2(.0011,.0004); float n=cl(p), n2=cl(p+normalize(uSun.xz)*.16); float cov=smoothstep(.565,.72,n); float lit=clamp(.5+(n-n2)*3.8,0.,1.); vec3 cc=mix(uCloudSh,uCloudLit,lit*.85+.15*(1.-cov))+uGlow*pow(s,6.)*1.1*(1.-cov*.6); c=mix(c,cc,cov*.88*smoothstep(.01,.16,d.y)); }
        gl_FragColor=vec4(min(c,vec3(40.)),1.); }` });
    this.dome = new THREE.Mesh(new THREE.SphereGeometry(1, 48, 32), m); this.dome.frustumCulled = false; this.dome.renderOrder = 50; this.scene.add(this.dome);
    this.envScene = new THREE.Scene(); const d2 = new THREE.Mesh(new THREE.SphereGeometry(50, 48, 32), new THREE.ShaderMaterial({ uniforms: G, side: THREE.BackSide, vertexShader: `varying vec3 vD; void main(){ vD=position; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }`, fragmentShader: SKY_GLSL + `varying vec3 vD; void main(){ vec3 d=normalize(vD); vec3 c=skyBase(vec3(d.x,max(d.y,.0),d.z)); vec3 g=mix(uHor*.35,vec3(.5,.42,.3)*(uSunCol*.10*max(uSun.y,.12)+uZen*.35),.7); c=mix(g,c,smoothstep(-.12,.05,d.y)); gl_FragColor=vec4(min(c,vec3(6.)),1.); }` })); this.envScene.add(d2); this.pmrem = new THREE.PMREMGenerator(this.r);
  }
  setTime(name) {
    const t = TIMES[name] || TIMES.evening; this.time = name; const e = t.el * Math.PI / 180, a = t.az * Math.PI / 180; G.uSun.value.set(Math.sin(a) * Math.cos(e), Math.sin(e), -Math.cos(a) * Math.cos(e)); G.uSunCol.value.copy(t.sun); G.uZen.value.copy(t.zen); G.uHor.value.copy(t.hor); G.uGlow.value.copy(t.glow); G.uFogDen.value = t.fog; G.uNight.value = t.night; G.uCloudLit.value.copy(t.lit); G.uCloudSh.value.copy(t.sh);
    this.sun.color.setRGB(t.sun.x, t.sun.y, t.sun.z); this.sun.intensity = 1; this.exposure = t.exp; this.env && this.env.dispose(); this.env = this.pmrem.fromScene(this.envScene, 0); this.scene.environment = this.env.texture; this.scene.environmentIntensity = t.env;
  }
  setQuality(q) {
    this.quality = q; const c = { low: [.72, 0, 1536, .5, 0], medium: [.9, 2, 2048, .5, 1], high: [1, 4, 4096, .5, 1], ultra: [1, 4, 4096, .75, 1] }[q] || [1, 4, 4096, .5, 1]; [this.scale, this.samples, this.shadowSize, this.fxScale, this.aoOn] = c; const s = this.sun.shadow; if (s.mapSize.x !== this.shadowSize) { s.mapSize.set(this.shadowSize, this.shadowSize); s.map && s.map.dispose(); s.map = null; } this.resize(this.w || innerWidth, this.h || innerHeight, true);
  }
  resize(w, h, force) {
    if (!force && w === this.w && h === this.h) return; this.w = w; this.h = h; this.camera.aspect = w / h; this.camera.updateProjectionMatrix(); this.r.setPixelRatio(1); const pr = Math.min(devicePixelRatio || 1, this.quality === 'ultra' ? 1.5 : 1) * this.scale; const W = Math.max(8, Math.round(w * pr)), H = Math.max(8, Math.round(h * pr)); this.r.setSize(Math.round(w * Math.min(devicePixelRatio || 1, 1.5)), Math.round(h * Math.min(devicePixelRatio || 1, 1.5)), false); this.W = W; this.H = H;
    for (const k of ['main', 'part', 'ao', 'ao2']) this[k] && this[k].dispose(); this.bl && this.bl.forEach(b => b.dispose());
    const o = { type: THREE.HalfFloatType, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, depthBuffer: false }; const dt = new THREE.DepthTexture(W, H, THREE.UnsignedIntType); dt.minFilter = dt.magFilter = THREE.NearestFilter; this.main = new THREE.WebGLRenderTarget(W, H, { ...o, depthBuffer: true, samples: this.samples, depthTexture: dt });
    const pw = Math.round(W * this.fxScale), ph = Math.round(H * this.fxScale); this.part = new THREE.WebGLRenderTarget(pw, ph, o); const a = { ...o, type: THREE.UnsignedByteType }; this.ao = new THREE.WebGLRenderTarget(W >> 1, H >> 1, a); this.ao2 = new THREE.WebGLRenderTarget(W >> 1, H >> 1, a); this.bl = []; for (let i = 1; i <= 6; i++) this.bl.push(new THREE.WebGLRenderTarget(Math.max(2, W >> i), Math.max(2, H >> i), o));
  }
  makePost() {
    const vs = `varying vec2 vUv; void main(){ vUv=uv; gl_Position=vec4(position.xy,0.,1.); }`; const M = (fs, u) => new THREE.ShaderMaterial({ vertexShader: vs, fragmentShader: `varying vec2 vUv;\n` + fs, uniforms: u, depthTest: false, depthWrite: false });
    const DEPTH = `uniform sampler2D tDepth; uniform vec2 uNF; float lz(vec2 u){ float d=texture2D(tDepth,u).x; return uNF.x*uNF.y/(uNF.y-d*(uNF.y-uNF.x)); }`;
    this.mAO = M(DEPTH + /* glsl */`uniform vec2 uTan,uRes; 
      vec3 vp(vec2 u){ return vec3((u*2.-1.)*uTan,-1.)*lz(u); }
      void main(){ float z=lz(vUv); if(z>900.){ gl_FragColor=vec4(1.); return; } vec3 p=vp(vUv); vec2 e=1./uRes; vec3 a=vp(vUv+vec2(e.x,0.))-p,b=p-vp(vUv-vec2(e.x,0.)); vec3 dx=abs(a.z)<abs(b.z)?a:b; a=vp(vUv+vec2(0.,e.y))-p; b=p-vp(vUv-vec2(0.,e.y)); vec3 dy=abs(a.z)<abs(b.z)?a:b; vec3 n=normalize(cross(dx,dy));
        float R=clamp(z*.035,.7,7.), o=0.; float an=fract(52.9829189*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715))))*6.283; vec2 pr=R/(z*uTan)*.5; pr=min(pr,vec2(.12)); 
        for(int i=0;i<12;i++){ float k=(float(i)+.5)/12.; float t=an+float(i)*2.399; vec3 v=vp(vUv+vec2(cos(t),sin(t))*pr*sqrt(k))-p; float l=length(v); o+=max(dot(n,v/max(l,1e-3))-.12,0.)*smoothstep(R*1.4,R*.3,l); }
        gl_FragColor=vec4(clamp(1.-o/12.*2.1,0.,1.)); }`, { tDepth: { value: null }, uNF: { value: new THREE.Vector2() }, uTan: { value: new THREE.Vector2() }, uRes: { value: new THREE.Vector2() } });
    this.mBlur = M(DEPTH + `uniform sampler2D tA; uniform vec2 uD; void main(){ float z=lz(vUv),s=0.,w=0.; for(int i=-3;i<=3;i++){ vec2 u=vUv+uD*float(i); float k=exp(-abs(lz(u)-z)/(z*.02+.05))*(1.-abs(float(i))*.18); s+=texture2D(tA,u).x*k; w+=k; } gl_FragColor=vec4(s/w); }`, { tA: { value: null }, tDepth: { value: null }, uNF: { value: new THREE.Vector2() }, uD: { value: new THREE.Vector2() } });
    this.mDown = M(`uniform sampler2D tA,tP; uniform vec2 uE; uniform float uFirst; vec3 g(vec2 u){ vec3 c=min(texture2D(tA,u).rgb,vec3(60.)); if(uFirst>.5){ vec4 p=texture2D(tP,u); c=c*(1.-p.a)+p.rgb; float l=max(c.r,max(c.g,c.b)); c*=smoothstep(.9,2.6,l); c/=1.+l*.04; } return c; } void main(){ vec3 c=g(vUv)*.25+(g(vUv+uE)+g(vUv-uE)+g(vUv+vec2(uE.x,-uE.y))+g(vUv+vec2(-uE.x,uE.y)))*.125+(g(vUv+vec2(uE.x,0.)*1.6)+g(vUv-vec2(uE.x,0.)*1.6)+g(vUv+vec2(0.,uE.y)*1.6)+g(vUv-vec2(0.,uE.y)*1.6))*.0625; gl_FragColor=vec4(c,1.); }`, { tA: { value: null }, tP: { value: null }, uE: { value: new THREE.Vector2() }, uFirst: { value: 0 } });
    this.mUp = M(`uniform sampler2D tA; uniform vec2 uE; uniform float uK; void main(){ vec3 c=texture2D(tA,vUv).rgb*4.; for(int i=0;i<4;i++){ float s=i<2?1.:-1.; c+=texture2D(tA,vUv+uE*vec2(i%2==0?1.:-1.,s)).rgb; } c+=2.*(texture2D(tA,vUv+vec2(uE.x,0.)).rgb+texture2D(tA,vUv-vec2(uE.x,0.)).rgb+texture2D(tA,vUv+vec2(0.,uE.y)).rgb+texture2D(tA,vUv-vec2(0.,uE.y)).rgb); gl_FragColor=vec4(c/16.*uK,1.); }`, { tA: { value: null }, uE: { value: new THREE.Vector2() }, uK: { value: 1 } }); this.mUp.blending = THREE.AdditiveBlending; this.mUp.transparent = true;
    this.mFinal = M(DEPTH + SKY_GLSL + /* glsl */`uniform sampler2D tA,tP,tB,tAO,uNoise; uniform float uTime,uExp,uSpeed,uAO,uPulse,uSunVis; uniform vec2 uSunUv,uRes;
      vec3 film(vec3 c){ c=max(c,0.)*.74; float l=dot(c,vec3(.2126,.7152,.0722)); c=max(mix(vec3(l),c,1.06),0.); c=(c*(2.51*c+.03))/(c*(2.43*c+.59)+.14); return pow(clamp(c,0.,1.),vec3(1./2.2)); }
      void main(){ vec2 u=vUv; vec2 q=u-.5;
        float ht=texture2D(tP,u-vec2(0.,.035)).r+texture2D(tP,u-vec2(0.,.08)).r*.6; vec2 nz=texture2D(uNoise,u*vec2(3.,2.)-vec2(0.,uTime*.45)).zw-.5; u+=nz*.0085*clamp(ht*.6,0.,1.);
        vec3 c=texture2D(tA,u).rgb; 
        if(uSpeed>.01){ vec3 s=c; float k=uSpeed*.03*dot(q,q)*4.; for(int i=1;i<6;i++) s+=texture2D(tA,u-q*k*float(i)).rgb; c=s/6.; }
        float z=lz(u); if(uAO>.5&&z<900.){ float ao=texture2D(tAO,u).x; c*=mix(1.,ao,.85*exp(-z*.002)); }
        // light shafts: march towards the sun over the sky mask
        if(uSunVis>.01){ vec2 dl=(uSunUv-u)/20.; vec2 p=u+dl*fract(52.98*fract(dot(gl_FragCoord.xy,vec2(.0671,.00584)))); float s=0.; for(int i=0;i<20;i++){ s+=step(.99999,texture2D(tDepth,p).x)*(1.-float(i)/26.); p+=dl; } c+=uGlow*s/20.*uSunVis*.34*exp(-length((uSunUv-u)*vec2(1.6,1.))*2.); }
        vec4 p=texture2D(tP,u); c=c*(1.-p.a)+p.rgb; c+=texture2D(tB,u).rgb*.085; c*=uExp*(1.+uPulse*.25); c=film(c);
        float l=dot(c,vec3(.299,.587,.114)); c=mix(c,c*vec3(.97,1.,1.05),(1.-l)*.35); c=mix(c,c*c*(3.-2.*c),.16); c*=1.-dot(q,q)*.42; c+=(fract(sin(dot(gl_FragCoord.xy+fract(uTime)*61.,vec2(12.9898,78.233)))*43758.5453)-.5)*.012;
        gl_FragColor=vec4(c,1.); }`, { ...G, tA: { value: null }, tP: { value: null }, tB: { value: null }, tAO: { value: null }, tDepth: { value: null }, uNF: { value: new THREE.Vector2() }, uExp: { value: 1 }, uSpeed: { value: 0 }, uAO: { value: 1 }, uPulse: { value: 0 }, uSunVis: { value: 0 }, uSunUv: { value: new THREE.Vector2() }, uRes: { value: new THREE.Vector2() } });
  }
  // the sun shadow box follows the focus and widens with height
  shadow(focus, extent) {
    const s = this.sun.shadow, c = s.camera, e = extent; if (Math.abs(c.right - e) > .1) { c.left = c.bottom = -e; c.right = c.top = e; c.near = 1; c.far = 2400; c.updateProjectionMatrix(); s.normalBias = Math.max(.12, e * 2 / this.shadowSize * 1.6); } const d = G.uSun.value, t = this._t || (this._t = { m: new THREE.Matrix4(), i: new THREE.Matrix4(), p: new THREE.Vector3(), o: new THREE.Vector3(), u: new THREE.Vector3(0, 1, 0) }); t.m.lookAt(d, t.o, t.u); t.i.copy(t.m).invert(); const px = e * 2 / this.shadowSize; t.p.copy(focus).applyMatrix4(t.i); t.p.x = Math.round(t.p.x / px) * px; t.p.y = Math.round(t.p.y / px) * px; t.p.applyMatrix4(t.m); this.sun.target.position.copy(t.p); this.sun.position.copy(t.p).addScaledVector(d, 1200); this.sun.target.updateMatrixWorld();
  }
  pass(m, target, clear) { this.quad.material = m; this.r.setRenderTarget(target); if (clear) this.r.clear(); this.quad.render(this.r); }
  render() {
    const r = this.r, c = this.camera, nf = [c.near, c.far]; r.info.reset(); c.updateMatrixWorld(); r.autoClear = true; r.setRenderTarget(this.main); r.setClearColor(0, 1); r.render(this.scene, c); const D = this.main.depthTexture;
    G.tDepthFx.value = D; G.uResFx.value.set(this.part.width, this.part.height); G.uNFx.value.set(...nf); r.setRenderTarget(this.part); r.setClearColor(0, 0); r.shadowMap.autoUpdate = false; r.render(this.fx, c); r.shadowMap.autoUpdate = true; r.autoClear = false;
    const ty = Math.tan(c.fov * Math.PI / 360); if (this.aoOn) { const u = this.mAO.uniforms; u.tDepth.value = D; u.uNF.value.set(...nf); u.uTan.value.set(ty * c.aspect, ty); u.uRes.value.set(this.ao.width, this.ao.height); this.pass(this.mAO, this.ao); const b = this.mBlur.uniforms; b.tDepth.value = D; b.uNF.value.set(...nf); b.tA.value = this.ao.texture; b.uD.value.set(1 / this.ao.width, 0); this.pass(this.mBlur, this.ao2); b.tA.value = this.ao2.texture; b.uD.value.set(0, 1 / this.ao.height); this.pass(this.mBlur, this.ao); }
    const d = this.mDown.uniforms; this.bl.forEach((t, i) => { d.tA.value = i ? this.bl[i - 1].texture : this.main.texture; d.tP.value = this.part.texture; d.uFirst.value = i ? 0 : 1; d.uE.value.set(1 / t.width * .5, 1 / t.height * .5); this.pass(this.mDown, t); }); const u = this.mUp.uniforms; for (let i = this.bl.length - 1; i > 0; i--) { u.tA.value = this.bl[i].texture; u.uE.value.set(1 / this.bl[i].width, 1 / this.bl[i].height); u.uK.value = .95; this.pass(this.mUp, this.bl[i - 1]); }
    const f = this.mFinal.uniforms; f.tA.value = this.main.texture; f.tP.value = this.part.texture; f.tB.value = this.bl[0].texture; f.tAO.value = this.ao.texture; f.tDepth.value = D; f.uNF.value.set(...nf); f.uExp.value = this.exposure; f.uSpeed.value = this.speed; f.uAO.value = this.aoOn; f.uPulse.value = this.pulse; const s = this._s || (this._s = new THREE.Vector3()); s.copy(G.uSun.value).multiplyScalar(5000).add(c.position).project(c); const vis = s.z < 1 && this.quality !== 'low' ? THREE.MathUtils.clamp(1.6 - Math.max(Math.abs(s.x), Math.abs(s.y)), 0, 1) : 0; f.uSunVis.value = vis * (1 - .8 * (G.uNight.value > .5)); f.uSunUv.value.set(s.x * .5 + .5, s.y * .5 + .5); f.uRes.value.set(this.W, this.H);
    // r.outputColorSpace is linear and AgX above already returns display values
    this.pass(this.mFinal, null);
  }
}
Object.assign(G, { tDepthFx: { value: null }, uResFx: { value: new THREE.Vector2(1, 1) }, uNFx: { value: new THREE.Vector2(.4, 1e4) } });
