/* Efectos de la repeticion en 3D (los usa replay3d.js): disparos (misil, obus en arco o trazadora) que siguen a su
 * blanco y terminan en una explosion; cupulas de alcance de las defensas antiaereas y de los radares (con su barrido);
 * nubes y lluvia segun el clima. Las cuentas puras (trayectorias, luz, alcances) estan en replay3d_logica.js. */
import * as THREE from "../vendor/three/three.module.min.js";

const L = window.Replay3DLogica;

/** Textura de un brillo redondo (centro blanco, borde transparente), para el fuego y la cabeza de los misiles. */
function texturaBrillo() {
  const c = document.createElement("canvas");
  c.width = c.height = 64;
  const g = c.getContext("2d");
  const r = g.createRadialGradient(32, 32, 0, 32, 32, 32);
  r.addColorStop(0, "rgba(255,255,255,1)");
  r.addColorStop(0.25, "rgba(255,220,150,.9)");
  r.addColorStop(0.6, "rgba(255,120,40,.35)");
  r.addColorStop(1, "rgba(255,80,0,0)");
  g.fillStyle = r;
  g.fillRect(0, 0, 64, 64);
  return new THREE.CanvasTexture(c);
}

/** Textura de una nube: varios circulos difusos superpuestos. */
function texturaNube() {
  const c = document.createElement("canvas");
  c.width = 256;
  c.height = 128;
  const g = c.getContext("2d");
  let semilla = 7;
  const azar = () => ((semilla = (semilla * 16807) % 2147483647) / 2147483647);
  for (let k = 0; k < 22; k++) {
    const x = 50 + azar() * 156, y = 50 + azar() * 34, r = 22 + azar() * 30;
    const d = g.createRadialGradient(x, y, 0, x, y, r);
    d.addColorStop(0, "rgba(255,255,255,.55)");
    d.addColorStop(1, "rgba(255,255,255,0)");
    g.fillStyle = d;
    g.fillRect(0, 0, 256, 128);
  }
  return new THREE.CanvasTexture(c);
}

/** Pone los puntos de una linea que cambia de largo (estelas) en un buffer fijo de `max` puntos: three.js no deja
 * agrandar un buffer ya creado con setFromPoints. */
export function ponerPuntos(geo, puntos, max) {
  let attr = geo.getAttribute("position");
  if (!attr || attr.count < max) {
    attr = new THREE.BufferAttribute(new Float32Array(max * 3), 3);
    attr.setUsage(THREE.DynamicDrawUsage);
    geo.setAttribute("position", attr);
  }
  const n = Math.min(max, puntos.length);
  for (let k = 0; k < n; k++) attr.setXYZ(k, puntos[k].x, puntos[k].y, puntos[k].z);
  attr.needsUpdate = true;
  geo.setDrawRange(0, n);
  geo.computeBoundingSphere();
}

let BRILLO = null;
const brillo = () => BRILLO || (BRILLO = texturaBrillo());

// ---------------------------------------------------------------------------------------------------- disparos
const GEO_MISIL = new THREE.ConeGeometry(0.1, 0.9, 6).rotateX(Math.PI / 2);  // la punta hacia +z (lookAt)
const GEO_OBUS = new THREE.SphereGeometry(0.16, 8, 6);
const GEO_BOLA = new THREE.SphereGeometry(1, 16, 10);
const GEO_ANILLO = new THREE.RingGeometry(0.85, 1, 48).rotateX(-Math.PI / 2);

/**
 * Disparos en vuelo y explosiones. `tamano(pos)` devuelve el radio base (km de escena) de una explosion vista
 * desde la camara actual, para que se vean igual de lejos que de cerca.
 */
export class Disparos {
  constructor(escena, tamano) {
    this.escena = escena;
    this.tamano = tamano;
    this.vivos = [];
  }

  /** `desde`: Vector3; `blanco()`: Vector3 actual del defensor (el disparo lo sigue); `rapidez`: velocidad de la
   * repeticion (a mas rapidez, vuelos mas cortos); `fuerte`: el blanco quedo destruido (explosion mayor). */
  lanzar({ desde, blanco, tipo, color, rapidez = 1, fuerte = false }) {
    const b0 = blanco();
    const dist = Math.hypot(b0.x - desde.x, b0.z - desde.z);
    const dur = (L.vueloDisparo(dist) * 1000) / Math.max(1, rapidez / 2);
    const g = new THREE.Group();
    let cabeza = null;
    if (tipo === "misil") {
      cabeza = new THREE.Mesh(GEO_MISIL, new THREE.MeshBasicMaterial({ color: 0xf8fafc }));
      const fuego = new THREE.Sprite(new THREE.SpriteMaterial({ map: brillo(), color: 0xffb060, blending: THREE.AdditiveBlending, depthWrite: false, transparent: true }));
      fuego.scale.setScalar(0.9);
      fuego.position.z = -0.5;  // detras de la punta
      cabeza.add(fuego);
    } else if (tipo === "obus") {
      cabeza = new THREE.Mesh(GEO_OBUS, new THREE.MeshBasicMaterial({ color: 0xffa040 }));
    } else {
      cabeza = new THREE.Sprite(new THREE.SpriteMaterial({ map: brillo(), color: 0xfff080, blending: THREE.AdditiveBlending, depthWrite: false, transparent: true }));
      cabeza.scale.setScalar(0.5);
    }
    g.add(cabeza);
    const colorEstela = tipo === "misil" ? 0xd4d4d8 : tipo === "obus" ? 0x9ca3af : color;
    const estela = new THREE.Line(new THREE.BufferGeometry(), new THREE.LineBasicMaterial({ color: colorEstela, transparent: true, opacity: tipo === "trazadora" ? 1 : 0.75 }));
    this.escena.add(g, estela);
    this.vivos.push({ g, cabeza, estela, puntos: [], tipo, desde: desde.clone(), blanco, inicio: performance.now(), dur, fuerte, explosion: null });
  }

  actualizar(ahora) {
    for (let i = this.vivos.length - 1; i >= 0; i--) {
      const d = this.vivos[i];
      const k = (ahora - d.inicio) / d.dur;
      if (k < 1) {
        const b = d.blanco();
        const p = L.puntoDisparo(d.desde, b, k, d.tipo);
        const q = L.puntoDisparo(d.desde, b, Math.min(1, k + 0.03), d.tipo);
        d.g.position.set(p.x, p.y, p.z);
        d.g.lookAt(q.x, q.y, q.z);
        d.g.scale.setScalar(this.tamano(d.g.position) * 1.1);
        d.puntos.push(d.g.position.clone());
        const largo = d.tipo === "trazadora" ? 4 : 60;
        while (d.puntos.length > largo) d.puntos.shift();
        ponerPuntos(d.estela.geometry, d.puntos, 60);
        continue;
      }
      if (!d.explosion) {
        d.g.visible = false;
        d.explosion = this.explotar(d.blanco(), d.fuerte || d.tipo !== "trazadora", d.fuerte);
        d.finEstela = ahora;
      }
      const edadEstela = (ahora - d.finEstela) / 1500;
      d.estela.material.opacity = Math.max(0, 0.75 * (1 - edadEstela));
      const sigue = d.explosion.actualizar(ahora);
      if (!sigue && edadEstela >= 1) {
        this.quitar(d);
        this.vivos.splice(i, 1);
      }
    }
  }

  /** Explosion: destello, bola de fuego, onda expansiva, chispas y humo que sube. Devuelve {actualizar(ahora)}. */
  explotar(pos, grande, fuerte) {
    const R = this.tamano(pos) * (fuerte ? 1.8 : grande ? 1.1 : 0.5);
    const g = new THREE.Group();
    g.position.copy(pos);
    const aditivo = (color, op) => new THREE.MeshBasicMaterial({ color, transparent: true, opacity: op, blending: THREE.AdditiveBlending, depthWrite: false });
    const destello = new THREE.Sprite(new THREE.SpriteMaterial({ map: brillo(), color: 0xfff2c0, blending: THREE.AdditiveBlending, depthWrite: false, transparent: true }));
    const fuego = new THREE.Mesh(GEO_BOLA, aditivo(0xff7a1a, 0.9));
    const onda = new THREE.Mesh(GEO_ANILLO, new THREE.MeshBasicMaterial({ color: 0xffe0a0, transparent: true, opacity: 0.8, side: THREE.DoubleSide, depthWrite: false }));
    const humo = new THREE.Mesh(GEO_BOLA, new THREE.MeshBasicMaterial({ color: 0x3f3f46, transparent: true, opacity: 0, depthWrite: false }));
    // chispas
    const n = fuerte ? 48 : 26;
    const pos0 = new Float32Array(n * 3), vel = [];
    for (let k = 0; k < n; k++) {
      const a = Math.random() * Math.PI * 2, e = Math.random() * Math.PI * 0.45, v = R * (1.5 + Math.random() * 2.5);
      vel.push([Math.cos(a) * Math.cos(e) * v, Math.sin(e) * v + R, Math.sin(a) * Math.cos(e) * v]);
    }
    const geoChispas = new THREE.BufferGeometry();
    geoChispas.setAttribute("position", new THREE.BufferAttribute(pos0, 3));
    const chispas = new THREE.Points(geoChispas, new THREE.PointsMaterial({ color: 0xffc060, size: R * 0.22, transparent: true, opacity: 1, blending: THREE.AdditiveBlending, depthWrite: false }));
    g.add(humo, fuego, onda, destello, chispas);
    this.escena.add(g);
    const inicio = performance.now();
    const DUR = fuerte ? 3200 : 2400;
    return {
      actualizar: (ahora) => {
        const s = (ahora - inicio) / 1000;
        if (s * 1000 >= DUR) {
          this.escena.remove(g);
          for (const o of [destello, fuego, onda, humo, chispas]) o.material.dispose();
          geoChispas.dispose();
          return false;
        }
        const ease = 1 - Math.pow(1 - Math.min(1, s / 0.35), 3);
        destello.scale.setScalar(R * (1 + 3 * ease));
        destello.material.opacity = Math.max(0, 1 - s / 0.4);
        fuego.scale.setScalar(R * (0.3 + 0.9 * ease));
        fuego.material.opacity = Math.max(0, 0.9 * (1 - s / 0.9));
        fuego.material.color.setHex(s < 0.25 ? 0xffd27a : 0xff6a10);
        onda.scale.setScalar(R * (0.5 + 3.5 * Math.min(1, s / 0.8)));
        onda.material.opacity = Math.max(0, 0.7 * (1 - s / 0.8));
        humo.scale.setScalar(R * (0.6 + 1.1 * Math.min(1, s / 2)));
        humo.position.y = R * 1.4 * s;
        humo.material.opacity = Math.max(0, Math.min(0.55, s * 1.6) * (1 - (s * 1000) / DUR));
        const p = geoChispas.attributes.position;
        for (let k = 0; k < n; k++) {
          p.setXYZ(k, vel[k][0] * s, vel[k][1] * s - 2.5 * R * s * s, vel[k][2] * s);
        }
        p.needsUpdate = true;
        chispas.material.opacity = Math.max(0, 1 - s / 1.2);
        return true;
      },
    };
  }

  quitar(d) {
    this.escena.remove(d.g, d.estela);
    d.estela.geometry.dispose();
    d.estela.material.dispose();
    d.cabeza.material.dispose();
  }

  /** Borra todo (al saltar a otro momento con la barra). */
  limpiar() {
    for (const d of this.vivos) {
      this.quitar(d);
      if (d.explosion) d.explosion.actualizar(Infinity);
    }
    this.vivos = [];
  }
}

// ---------------------------------------------------------------------------------------------------- cupulas
const GEO_CUPULA = new THREE.SphereGeometry(1, 48, 12, 0, Math.PI * 2, 0, Math.PI / 2);
const GEO_BORDE = new THREE.BufferGeometry().setFromPoints(
  Array.from({ length: 128 }, (_, k) => new THREE.Vector3(Math.cos((k / 128) * Math.PI * 2), 0, Math.sin((k / 128) * Math.PI * 2))));
const GEO_BARRIDO = new THREE.CircleGeometry(1, 24, 0, 0.45).rotateX(-Math.PI / 2);

/**
 * Cupula de alcance: semiesfera transparente del color del bando con su borde en el suelo. Las defensas antiaereas
 * llevan una cupula alta; los radares una mas baja con el barrido girando. Devuelve {g, actualizar(ahora, factor)}.
 */
export function crearCupula(tipo, radioKm, color) {
  const g = new THREE.Group();
  const alto = tipo === "defensa" ? Math.min(radioKm * 0.35, 30) : Math.min(radioKm * 0.12, 18);
  const cupula = new THREE.Mesh(GEO_CUPULA, new THREE.MeshBasicMaterial({
    color, transparent: true, opacity: tipo === "defensa" ? 0.06 : 0.035, depthWrite: false, side: THREE.FrontSide,  // desde adentro no tiñe la vista
  }));
  cupula.scale.set(radioKm, alto, radioKm);
  const borde = new THREE.LineLoop(GEO_BORDE, new THREE.LineBasicMaterial({ color, transparent: true, opacity: 0.6 }));
  borde.scale.set(radioKm, 1, radioKm);
  borde.position.y = 0.15;
  g.add(cupula, borde);
  let barrido = null;
  if (tipo === "radar") {
    barrido = new THREE.Mesh(GEO_BARRIDO, new THREE.MeshBasicMaterial({ color, transparent: true, opacity: 0.22, depthWrite: false, side: THREE.DoubleSide }));
    barrido.scale.set(radioKm, 1, radioKm);
    barrido.position.y = 0.2;
    g.add(barrido);
  }
  const fase = Math.random() * Math.PI * 2;
  const opacidad = cupula.material.opacity;
  return {
    g,
    /** `cerca`: 0 con la camara muy cerca del suelo, 1 en la vista general (de cerca el relleno casi no se ve, para
     * que las cupulas que se superponen no tiñan todo; el borde queda). */
    actualizar(ahora, cerca = 1) {
      if (barrido) barrido.rotation.y = fase - (ahora / 1000) * 1.2;  // una vuelta cada ~5 s
      cupula.material.opacity = opacidad * (0.15 + 0.85 * cerca);
    },
  };
}

// ---------------------------------------------------------------------------------------------------- clima
/** Nubes y lluvia sobre el area del ejercicio. `tam`: {ancho, alto} en km; las nubes van entre 9 y 12 km. */
export class Clima {
  constructor(escena, tam) {
    this.escena = escena;
    this.nubes = new THREE.Group();
    const tex = texturaNube();
    let semilla = 11;
    const azar = () => ((semilla = (semilla * 16807) % 2147483647) / 2147483647);
    const lado = Math.max(tam.ancho, tam.alto);
    const cuantas = 70;
    this.materialesNube = [];
    for (let k = 0; k < cuantas; k++) {
      const mat = new THREE.SpriteMaterial({ map: tex, transparent: true, opacity: 0, depthWrite: false, color: 0xffffff });
      this.materialesNube.push(mat);
      const s = new THREE.Sprite(mat);
      const ancho = lado * (0.06 + azar() * 0.1);
      s.scale.set(ancho, ancho * 0.5, 1);
      s.position.set((azar() - 0.5) * tam.ancho, 9 + azar() * 3, (azar() - 0.5) * tam.alto);
      this.nubes.add(s);
    }
    this.nubes.visible = false;
    escena.add(this.nubes);
    // lluvia: segmentos que caen alrededor del punto que mira la camara
    this.gotas = 1600;
    const pos = new Float32Array(this.gotas * 6);
    this.geoLluvia = new THREE.BufferGeometry();
    this.geoLluvia.setAttribute("position", new THREE.BufferAttribute(pos, 3));
    this.semillas = Array.from({ length: this.gotas }, () => [Math.random(), Math.random(), Math.random()]);
    this.lluvia = new THREE.LineSegments(this.geoLluvia, new THREE.LineBasicMaterial({ color: 0xc8d4e3, transparent: true, opacity: 0.45 }));
    this.lluvia.frustumCulled = false;
    this.lluvia.visible = false;
    escena.add(this.lluvia);
    this.relampago = 0;
  }

  /** Aplica la luz y el clima del momento (ver Replay3DLogica.luzPara). */
  aplicar(luz) {
    this.nubes.visible = luz.nubes > 0;
    const gris = luz.nubes >= 1 ? 0x8a8f98 : luz.nubes > 0.7 ? 0xb8bec6 : 0xffffff;
    for (const m of this.materialesNube) {
      m.opacity = 0.8 * luz.nubes;
      m.color.setHex(luz.noche ? 0x4b5563 : gris);
    }
    this.lluvia.visible = luz.lluvia;
    this.tormenta = luz.nubes >= 1;
  }

  /** Mueve la lluvia (alrededor de `centro`, en una caja de `caja` km) y devuelve el brillo extra de un relampago. */
  actualizar(ahora, centro, caja) {
    if (this.lluvia.visible) {
      const p = this.geoLluvia.attributes.position;
      const alto = caja * 0.8, largo = caja * 0.025;
      for (let k = 0; k < this.gotas; k++) {
        const [a, b, c] = this.semillas[k];
        const y = centro.y + alto - ((c * alto + (ahora / 1000) * caja * 0.6) % alto);
        const x = centro.x + (a - 0.5) * caja, z = centro.z + (b - 0.5) * caja;
        p.setXYZ(2 * k, x, y, z);
        p.setXYZ(2 * k + 1, x + largo * 0.15, y - largo, z);
      }
      p.needsUpdate = true;
    }
    if (!this.tormenta) return 0;
    if (this.relampago <= 0 && Math.random() < 0.004) this.relampago = 1;
    if (this.relampago > 0) this.relampago = Math.max(0, this.relampago - 0.08);
    return this.relampago > 0.5 ? 2.5 * this.relampago : 0;
  }
}
