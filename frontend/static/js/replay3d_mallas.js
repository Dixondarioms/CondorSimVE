/* Repeticion en 3D: el modelo de cada unidad. Si hay modelo 3D real (static/modelos3d/<id>.c3d, hechos con
 * tools/sprites3d/exportar.mjs de los mismos modelos que las imagenes del mapa), ese, a su tamaño real; si no, las
 * miniaturas del mapa (js/modelo3d.js + js/miniaturas.js) pasadas a three.js, en los colores de su bando; sin
 * miniatura, una figura simple. Cada cuerpo dice su radio en la vista general (`radioVista`) y su radio real
 * (`radioReal`): replay3d.js los agranda de lejos y, de muy cerca, los deja a su tamaño verdadero. */
import * as THREE from "../vendor/three/three.module.min.js";
import { L } from "./replay3d_base.js";

/** Modelos 3D reales que hay en static/modelos3d (ids de las imagenes del mapa: Modelo3d.spritePara). */
export const MODELOS_3D = ["a29", "at27", "k8", "f22", "fa18", "f35", "mi17", "mi24", "ah64", "mq1", "shahed136", "e2", "b737",
  "su30", "f16", "y8", "c130", "uh60", "mq9", "mi26", "f15", "ch47", "kc135", "e3", "b52", "c17", "a10", "mig29",
  "su25", "tb2", "rq4", "mohajer6", "kfir", "a37", "sf260", "c212", "bell212", "uh1y", "mig21", "mig23", "mirage2000",
  "mirage_f1", "f5e", "gripen", "rafale", "typhoon", "su57", "su24", "f14a", "f4e", "tornado", "av8b", "super_etendard", "l39",
  "hawk", "j10c", "tu95", "tu160", "tu22m3", "b1b", "b2", "il76", "a400m", "y20", "e7", "a330mrtt", "p3c", "ka52", "mi28",
  "tiger", "nh90", "mv22", "akinci", "mig25", "mig31", "j7", "j20", "tejas", "f2", "fa50", "yak130", "f111f", "f117a",
  "ea6b", "mb339", "pc7", "t38", "h6k", "il38", "c390", "an26", "an124", "c5m", "dhc6", "a50u", "sa227", "p1",
  "as332", "ah1z", "aw101", "aw139", "orlan10", "ka27", "harop", "lancet3", "a320neo", "a340", "a350", "b777",
  "atr72", "b747f", "q400", "jf17", "kf21", "a7e", "jh7", "pampa", "sp2h_neptune", "e99", "globaleye", "erieye",
  "il20", "kc10", "bt67", "md83", "mh6m", "a129", "z10", "ch53e", "h125", "h145m", "bell206", "wildcat", "z9",
  "crucero", "kalibr", "brahmos", "harpoon", "sovremenny", "ticonderoga", "invincible", "kuznetsov",
  "charles_de_gaulle", "shandong", "type054a", "tamandare", "molniya", "u209", "kilo636", "virginia", "wasp",
  "mistral_bpc", "contenedores_np", "petrolero_vlcc", "granelero", "carga_general", "ferry", "crucero_turistico",
  "arrastrero", "penero", "t72b1", "t90a", "m1a2", "leopard2a6", "scorpion90", "ztz99a", "btr80a", "m2a3", "stryker",
  "m113", "lav25", "brdm2", "hmmwv", "m109a7", "caesar", "m777", "d30", "nona_svk", "bm21", "bm30", "himars", "p18",
  "bal_e", "s60_57mm", "gepard", "zsu23_4", "zu23_2", "buk_m3", "s300vm", "s75_sa2", "kub_sa6", "pantsir_s1",
  "tor_m2e", "s400", "hq9", "patriot", "nasams", "mim23", "mistral"];

/** Trae los modelos reales que usan estas unidades (Map id -> datos de Replay3DLogica.leerC3d). Los que fallan
 * quedan con su miniatura de siempre. */
export async function cargarModelos(unidades) {
  const M3 = window.Modelo3d;
  const ids = new Set();
  for (const u of unidades) {
    const id = M3 && M3.spritePara ? M3.spritePara(u) : null;
    if (id && MODELOS_3D.includes(id)) ids.add(id);
  }
  const modelos = new Map();
  await Promise.all([...ids].map(async (id) => {
    try {
      const r = await fetch(`/static/modelos3d/${id}.c3d`);
      const datos = r.ok ? L.leerC3d(await r.arrayBuffer()) : null;
      if (datos) modelos.set(id, datos);
    } catch (_) { /* sin el modelo: la miniatura */ }
  }));
  return modelos;
}

/** Fabrica de cuerpos para una escena de `escala` (km de escena por unidad de tamaño); `modelos`: los de cargarModelos. */
export function crearMallas(escala, modelos = new Map()) {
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

  /** Geometria (km de escena, tamaño real) de un modelo 3D real, una sola vez por modelo. */
  const geometriasReales = new Map();
  function geometriaReal(id) {
    if (geometriasReales.has(id)) return geometriasReales.get(id);
    const d = modelos.get(id);
    const g = new THREE.BufferGeometry();
    g.setAttribute("position", new THREE.BufferAttribute(d.posiciones.map((v) => v / 1000), 3));  // metros -> km
    g.setAttribute("normal", new THREE.BufferAttribute(d.normales, 3));
    g.setAttribute("color", new THREE.BufferAttribute(d.colores, 3));
    g.setIndex(new THREE.BufferAttribute(d.indices, 1));
    const res = { g, radio: Math.max(d.largo, d.envergadura) / 2 / 1000, medioAlto: d.alto / 2 / 1000 };
    geometriasReales.set(id, res);
    return res;
  }

  /** Malla 3D de la unidad (su modelo real, su miniatura o su clase) o, si no tiene, una figura simple. */
  function cuerpoDe(u) {
    const id = M3 ? M3.mallaPara(u) : null;
    const geo = id ? geometriaDe(id, u.bando) : null;
    const tam = (geo && geo.alto / TAM_MALLA) || 1;
    const g = new THREE.Group();
    const materiales = [];
    const real = M3 && M3.spritePara ? M3.spritePara(u) : null;
    if (real && modelos.has(real)) {
      // pintura del modelo con un toque del color del bando (de lejos se distingue quien es quien)
      const color = L.colorBando(u.bando);
      // por ambos lados: algunos modelos traen caras invertidas (un ala que desde arriba no se veria)
      const mat = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.5, metalness: 0.25, emissive: color, emissiveIntensity: 0.08,
        side: THREE.DoubleSide });
      const gr = geometriaReal(real);
      const malla = new THREE.Mesh(gr.g, mat);
      if (u.tipo !== "aerea") malla.position.y = gr.medioAlto;  // vehiculos y buques se apoyan sobre su base
      malla.castShadow = true;
      g.add(malla);
      return { g, materiales: [mat], alto: gr.radio, radioVista: TAM_MALLA * tam, radioReal: gr.radio, tam,
        giraFijo: false, modelo3d: true, real: true };
    }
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
      return { g, materiales, alto: geo.alto, radioVista: geo.alto, radioReal: L.radioRealKm(u.tipo, tam), tam,
        giraFijo: geo.rumbo != null, modelo3d: true };
    }
    const color = L.colorBando(u.bando);
    const mat = new THREE.MeshStandardMaterial({ color, emissive: color, emissiveIntensity: 0.25 });
    g.add(new THREE.Mesh(formas[u.tipo] || formas.terrestre, mat));
    return { g, materiales: [mat], alto: 1.2 * escala, radioVista: 1.2 * escala, radioReal: L.radioRealKm(u.tipo), tam: 1,
      giraFijo: false, modelo3d: false, colorBase: color };
  }

  return { cuerpoDe, TAM_MALLA };
}
