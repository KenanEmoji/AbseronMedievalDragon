// Soft, depth-sorted sprites that play the simulated flipbooks. Written every frame from the CPU into one instanced draw.
import * as THREE from 'three';
import { G, SKY_GLSL } from '../core/gfx.js';
import { loadImage } from '../core/assets.js';
export const FLAME = 0, BALL = 1, SMOKE = 2, SPARK = 3, DUST = 4;

export class Sprites {
  constructor(gfx, max = 7000) { this.gfx = gfx; this.max = max; this.n = 0; this.a = new Float32Array(max * 12); this.b = new Float32Array(max * 12); this.key = new Float32Array(max); this.idx = new Uint32Array(max); this.frustum = new THREE.Frustum(); this.m = new THREE.Matrix4(); this.sp = new THREE.Sphere(); }
  async load() {
    const T = await Promise.all(['flame', 'fireball', 'smoke'].map(async n => { const t = new THREE.Texture(await loadImage(`fx/${n}.webp`)); t.flipY = false; t.premultiplyAlpha = false; t.colorSpace = THREE.NoColorSpace; t.minFilter = THREE.LinearMipmapLinearFilter; t.needsUpdate = true; return t; }));
    const g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0], 3)); g.setIndex([0, 1, 2, 0, 2, 3]); this.ib = new THREE.InstancedInterleavedBuffer(this.b, 12); this.ib.setUsage(THREE.DynamicDrawUsage); ['aA', 'aB', 'aC'].forEach((n, i) => g.setAttribute(n, new THREE.InterleavedBufferAttribute(this.ib, 4, i * 4)));
    const m = new THREE.ShaderMaterial({ uniforms: { ...G, t0: { value: T[0] }, t1: { value: T[1] }, t2: { value: T[2] } }, transparent: true, depthTest: false, depthWrite: false, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor, blendSrcAlpha: THREE.OneFactor, blendDstAlpha: THREE.OneMinusSrcAlphaFactor,
      vertexShader: /* glsl */`attribute vec4 aA,aB,aC; varying vec2 vU; varying vec4 vC; flat varying vec3 vF; varying vec3 vW; varying float vZ,vS;
        void main(){ vec2 c=position.xy; int ty=int(aB.y+.5); vec3 R=vec3(viewMatrix[0][0],viewMatrix[1][0],viewMatrix[2][0]),U=vec3(viewMatrix[0][1],viewMatrix[1][1],viewMatrix[2][1]); vec3 P=aA.xyz; float s=aA.w;
          if(ty==0){ vec3 up=normalize(mix(vec3(0.,1.,0.),U,.25)); vec3 r=normalize(cross(up,vec3(viewMatrix[0][2],viewMatrix[1][2],viewMatrix[2][2]))); up=normalize(up+r*aB.x); P+=r*c.x*s*.62*aB.w+up*(c.y+.82)*s; P+=vec3(viewMatrix[0][2],viewMatrix[1][2],viewMatrix[2][2])*s*.25; }
          else if(ty==3){ P+=(R*c.x+U*c.y)*s; }
          else { float a=aB.x,cs=cos(a),sn=sin(a); vec2 q=mat2(cs,sn,-sn,cs)*c; P+=(R*q.x+U*q.y)*s; }
          vU=c*.5+.5; vU.y=1.-vU.y; if(fract(aC.w*7.)>.5) vU.x=1.-vU.x; vC=aC; vF=vec3(aB.y,aB.z,0.); vW=P; vS=s; vec4 v=viewMatrix*vec4(P,1.); vZ=-v.z; gl_Position=projectionMatrix*v; }`,
      fragmentShader: SKY_GLSL + /* glsl */`uniform sampler2D t0,t1,t2,tDepthFx; uniform vec2 uResFx,uNFx; uniform float uTime; varying vec2 vU; varying vec4 vC; flat varying vec3 vF; varying vec3 vW; varying float vZ,vS;
        vec3 at(sampler2D t,vec2 u,float f){ f=mod(f,64.); float a=floor(f); vec2 c0=vec2(mod(a,8.),floor(a/8.)); float b=mod(a+1.,64.); vec2 c1=vec2(mod(b,8.),floor(b/8.)); u=clamp(u,.004,.996); return mix(texture2D(t,(c0+u)/8.).rgb,texture2D(t,(c1+u)/8.).rgb,f-a); }
        vec3 fire(float h){ h=max(h,0.); return vec3(1.,.13,.008)*h*1.15+vec3(1.,.31,.025)*h*h*1.9+vec3(1.,.62,.16)*h*h*h*1.7; }
        void main(){ float d=texture2D(tDepthFx,gl_FragCoord.xy/uResFx).x; float z=uNFx.x*uNFx.y/(uNFx.y-d*(uNFx.y-uNFx.x)); float soft=clamp((z-vZ)/max(vS*.45,.12),0.,1.)*clamp((vZ-.8)/max(vS*.5,.6),0.,1.); if(soft<=0.) discard; int ty=int(vF.x+.5);
          vec3 e=vec3(0.),t; float al=0.; vec3 col=vec3(0.);
          if(ty==3){ float r=length(vU-.5)*2.; float k=smoothstep(1.,0.,r); e=fire(vC.x*k); gl_FragColor=vec4(e*soft*vC.y,0.); return; }
          if(ty==0) t=at(t0,vU,vF.y); else if(ty==1) t=at(t1,vU,vF.y); else t=at(t2,vU,vF.y);
          al=t.g*vC.y; float sunh=clamp(uSun.y*2.+.25,.0,1.); vec3 amb=uZen*.55+uHor*.5; vec3 lit=(amb+uSunCol*.34*sunh*t.b*1.5)*vC.z; e=ty==4?vec3(0.):fire(t.r*vC.x*(ty==0?1.55:1.15)); float up=ty==2?max(vC.x,0.):0.; col=lit*al+vec3(1.,.27,.05)*up*al*(1.-t.b*.6)*smoothstep(.25,1.,vU.y);
          if(ty==2) e=vec3(0.); vec4 o=vec4((col+e)*soft,al*soft+min(dot(e,vec3(.12)),.35)*soft); float fk=1.; vec3 fg=applyFog(vec3(0.),vW,cameraPosition); vec3 f1=applyFog(vec3(1.),vW,cameraPosition); fk=clamp((f1-fg).g,0.,1.); o.rgb=o.rgb*fk+fg*o.a; gl_FragColor=o; }` });
    this.mesh = new THREE.Mesh(g, m); this.mesh.frustumCulled = false; this.gfx.fx.add(this.mesh); this.g = g;
  }
  begin() { this.n = 0; const c = this.gfx.camera; this.m.multiplyMatrices(c.projectionMatrix, c.matrixWorldInverse); this.frustum.setFromProjectionMatrix(this.m); this.cx = c.position.x; this.cy = c.position.y; this.cz = c.position.z; const e = c.matrixWorld.elements; this.fx = -e[8]; this.fy = -e[9]; this.fz = -e[10]; }
  add(x, y, z, size, rot, type, frame, stretch, heat, op, shade, seed) { if (this.n >= this.max) return; const zd = (x - this.cx) * this.fx + (y - this.cy) * this.fy + (z - this.cz) * this.fz; if (zd < -size) return; this.sp.center.set(x, type === FLAME ? y + size * .8 : y, z); this.sp.radius = size * 1.6; if (!this.frustum.intersectsSphere(this.sp)) return; const i = this.n++, k = i * 12, a = this.a; a[k] = x; a[k + 1] = y; a[k + 2] = z; a[k + 3] = size; a[k + 4] = rot; a[k + 5] = type; a[k + 6] = frame; a[k + 7] = stretch; a[k + 8] = heat; a[k + 9] = op; a[k + 10] = shade; a[k + 11] = seed; this.key[i] = type === FLAME ? zd - size * .5 : zd; }
  end() { // bucket sort, far to near
    const n = this.n, B = 1024, cnt = this._c || (this._c = new Uint32Array(B + 1)); cnt.fill(0); const bin = z => { const v = z <= 0 ? 0 : Math.log2(1 + z) * 78; return B - 1 - (v > B - 1 ? B - 1 : v | 0); }; for (let i = 0; i < n; i++) cnt[bin(this.key[i]) + 1]++; for (let i = 0; i < B; i++) cnt[i + 1] += cnt[i]; const a = this.a, b = this.b; for (let i = 0; i < n; i++) { const d = cnt[bin(this.key[i])]++ * 12, s = i * 12; for (let k = 0; k < 12; k++) b[d + k] = a[s + k]; } this.g.instanceCount = n; this.mesh.visible = n > 0; this.ib.clearUpdateRanges(); this.ib.addUpdateRange(0, n * 12); this.ib.needsUpdate = true; }
}
