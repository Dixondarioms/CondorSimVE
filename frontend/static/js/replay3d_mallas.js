/* Repeticion en 3D: el modelo de cada unidad. Las miniaturas del mapa (js/modelo3d.js + js/miniaturas.js) pasadas a
 * three.js, en los colores de su bando; sin modelo, una figura simple. */
import * as THREE from "../vendor/three/three.module.min.js";
import { L } from "./replay3d_base.js";

/** Fabrica de cuerpos para una escena de `escala` (km de escena por unidad de tamaño). */
export function crearMallas(escala) {
  const formas = {
    aerea: new THREE.ConeGeometry(0.9 * escala, 2.6 * escala, 4).rotateX(Math.PI / 2),
    naval: new THREE.BoxGeometry(2.6 * escala, 0.8 * escala, 0.9 * escala),
    base: new THREE.CylinderGeometry(1.6 * escala, 1.6 * escala, 0.4 * escala, 6),
    terrestre: new THREE.BoxGeometry(1.4 * escala, 0.9 * escala, 1.4 * escala),
  };
  // Las miniaturas de cada unidad (js/modelo3d.js + js/miniaturas.js, las mismas del mapa) pasadas a three.js.
  // Ejes de la malla: x estribor, y proa, z arriba -> three: x, -z, y (la proa queda hacia -z, el norte).
  const M3 = window.Modelo3d;
  const TAM_MALLA = 1.5 * escala;  // radio en planta de un caza (tam 1), en km de escena
  const geometrias = new Map();
  function geometriaDe(id, bando) {
    const clave = `${id}|${bando}`;
    if (geometrias.has(clave)) return geometrias.get(clave);
    const m = M3 && M3.piezas3d(id);
    let res = null;
    if (m && m.piezas.length) {
      const capas = { opaca: { pos: [], col: [] }, clara: { pos: [], col: [], alfa: 0.3 } };
      let radio = 0, zMin = Infinity;
      for (const p of m.piezas) for (const f of p.caras) for (const [x, y, z] of f) {
        radio = Math.max(radio, Math.hypot(x, y));
        zMin = Math.min(zMin, z);
      }
      const k = TAM_MALLA * (m.tam || 1) / (radio || 1);
      const z0 = m.suelo ? zMin : 0;  // lo que va en tierra o en el agua se apoya sobre su base
      for (const p of m.piezas) {
        const base = p.tono === "deriva" || p.tono === "bando" ? M3.COLOR[bando] || M3.COLOR.neutro : M3.COLOR[p.tono] || M3.COLOR.cuerpo;
        const capa = base.length > 3 ? capas.clara : capas.opaca;
        if (base.length > 3) capa.alfa = base[3];
        const c = [base[0] / 255, base[1] / 255, base[2] / 255];
        for (const f of p.caras) {
          const v = f.map(([x, y, z]) => [x * k, (z - z0) * k, -y * k]);
          for (let i = 1; i < v.length - 1; i++) {  // abanico de triangulos (las caras son convexas)
            for (const q of [v[0], v[i], v[i + 1]]) { capa.pos.push(...q); capa.col.push(...c); }
          }
        }
      }
      const hacer = (capa) => {
        if (!capa.pos.length) return null;
        const g = new THREE.BufferGeometry();
        g.setAttribute("position", new THREE.Float32BufferAttribute(capa.pos, 3));
        g.setAttribute("color", new THREE.Float32BufferAttribute(capa.col, 3));
        g.computeVertexNormals();
        return g;
      };
      res = { opaca: hacer(capas.opaca), clara: hacer(capas.clara), alfa: capas.clara.alfa,
        alto: TAM_MALLA * (m.tam || 1), rumbo: m.rumbo, suelo: !!m.suelo };
    }
    geometrias.set(clave, res);
    return res;
  }

  /** Malla 3D de la unidad (su modelo o su clase) o, si no tiene, una figura simple. */
  function cuerpoDe(u) {
    const id = M3 ? M3.mallaPara(u) : null;
    const geo = id ? geometriaDe(id, u.bando) : null;
    const g = new THREE.Group();
    const materiales = [];
    if (geo) {
      if (geo.opaca) {
        const mat = new THREE.MeshStandardMaterial({ vertexColors: true, flatShading: true, roughness: 0.75, metalness: 0.1 });
        materiales.push(mat);
        g.add(new THREE.Mesh(geo.opaca, mat));
      }
      if (geo.clara) {
        const mat = new THREE.MeshStandardMaterial({ vertexColors: true, transparent: true, opacity: geo.alfa, depthWrite: false, side: THREE.DoubleSide });
        materiales.push(mat);
        g.add(new THREE.Mesh(geo.clara, mat));
      }
      if (geo.rumbo != null) g.rotation.y = -geo.rumbo * Math.PI / 180;
      return { g, materiales, alto: geo.alto, giraFijo: geo.rumbo != null, modelo3d: true };
    }
    const color = L.colorBando(u.bando);
    const mat = new THREE.MeshStandardMaterial({ color, emissive: color, emissiveIntensity: 0.25 });
    g.add(new THREE.Mesh(formas[u.tipo] || formas.terrestre, mat));
    return { g, materiales: [mat], alto: 1.2 * escala, giraFijo: false, modelo3d: false, colorBase: color };
  }

  return { cuerpoDe, TAM_MALLA };
}
