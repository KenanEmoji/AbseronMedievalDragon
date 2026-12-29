// Sculpted people (tools/people/build_people.py), shared by the crowd and the rider.
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { loadAsset } from '../core/assets.js';
let p; export function loadPeople() { return p || (p = (async () => { const g = await new GLTFLoader().parseAsync(await loadAsset('models/people.glb'), ''), o = {}; g.scene.traverse(m => { if (m.isMesh) o[m.name] = m; }); return o; })()); }
