/* Miniaturas 3D de las unidades para el mapa.
 *
 * F-16 y Su-30: imagenes renderizadas de modelos 3D reales (24 rumbos cada uno, ver tools/sprites3d y
 * frontend/static/aeronaves/CREDITOS.md). Cualquier otra unidad (aeronaves, buques, vehiculos, instalaciones) es
 * una malla procedural: las de este archivo son los cazas; el resto se registra desde js/miniaturas.js con
 * `registrar()` usando las primitivas exportadas en `primitivas`. Todo es puro y se prueba con Node.
 *
 * Respaldo procedural. Sin librerias ni archivos de modelos: cada avion es una malla de
 * poligonos 3D (fuselaje, cabina, alas, derivas...) que se gira segun su rumbo, se proyecta en perspectiva
 * ortografica (camara inclinada) y se sombrea; el resultado es un SVG pequeño. Las funciones son puras y se
 * prueban con Node. Las formas son estilizadas (reconocibles, no planos tecnicos):
 *   f16   monomotor, ala en flecha, una deriva.
 *   su30  bimotor, canards, dos derivas, mayor tamaño.
 *   generico  caza sencillo para aeronaves sin modelo (p. ej. enemigos no identificados). */
(function (raiz) {
  "use strict";

  const PITCH = (42 * Math.PI) / 180; // inclinacion de la camara sobre el horizonte
  const LUZ = normalizar([-0.45, -0.3, 0.84]); // sol arriba a la izquierda y algo hacia la camara
  const AMBIENTE = 0.42;
  // Paleta: [r, g, b] o [r, g, b, alfa]. "deriva" y "bando" toman el color del bando.
  const COLOR = {
    cuerpo: [142, 153, 166], ala: [122, 134, 149], toma: [58, 63, 72], cabina: [38, 62, 104],
    azul: [58, 134, 255], rojo: [239, 35, 60], neutro: [203, 213, 225],
    // buques
    casco: [118, 128, 138], cubierta: [88, 94, 100], vuelo: [64, 68, 74], superestructura: [150, 158, 166],
    linea: [236, 236, 226], sub: [46, 50, 56], vls: [52, 56, 62],
    // vehiculos y personal
    oliva: [96, 108, 64], oliva2: [76, 86, 50], oruga: [46, 46, 42], caucho: [34, 34, 34], metal: [104, 108, 104],
    lona: [126, 118, 84], uniforme: [92, 100, 70], piel: [196, 160, 128],
    // sensores, armas e instalaciones
    antena: [196, 202, 210], radomo: [222, 224, 220], misil: [226, 228, 232], negro: [30, 30, 32],
    concreto: [158, 158, 152], pista: [66, 68, 72], techo: [112, 122, 116], tanque: [196, 196, 186],
    grua: [214, 172, 44], cesped: [104, 122, 84],
    // infraestructura civil
    agua: [70, 112, 148], ladrillo: [150, 92, 72], llama: [244, 140, 40],
    // helices y rotores (translucidos)
    rotor: [30, 30, 30, 0.28], pala: [40, 40, 40],
  };

  // ---------------------------------------------------------------- algebra minima
  function normalizar(v) {
    const l = Math.hypot(v[0], v[1], v[2]) || 1;
    return [v[0] / l, v[1] / l, v[2] / l];
  }
  const restar = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
  const punto = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
  const centro = (pts) => {
    const s = pts.reduce((a, p) => [a[0] + p[0], a[1] + p[1], a[2] + p[2]], [0, 0, 0]);
    return [s[0] / pts.length, s[1] / pts.length, s[2] / pts.length];
  };

  /** Normal (metodo de Newell) de un poligono; robusta para poligonos no triangulares. */
  function normal(pts) {
    let x = 0, y = 0, z = 0;
    for (let i = 0; i < pts.length; i++) {
      const a = pts[i], b = pts[(i + 1) % pts.length];
      x += (a[1] - b[1]) * (a[2] + b[2]);
      y += (a[2] - b[2]) * (a[0] + b[0]);
      z += (a[0] - b[0]) * (a[1] + b[1]);
    }
    return normalizar([x, y, z]);
  }

  // ---------------------------------------------------------------- constructores de piezas
  // Una pieza es { caras: [[[x,y,z],...],...], tono } con las caras orientadas hacia afuera.
  // x: derecha (estribor), y: proa, z: arriba. La pieza es convexa (o casi), asi que basta comprobar
  // que cada cara mire lejos del centro de la pieza.
  // `capa`: las piezas de una capa mayor se pintan siempre despues (encima) de las de una capa menor. Sirve para
  // lo que esta apoyado sobre una superficie grande (superestructura sobre la cubierta, torreta sobre el casco),
  // donde el orden por profundidad de cada cara falla. Las aeronaves usan todas la capa 0.
  function pieza(caras, tono, cx, capa = 0) {
    const c = cx || centro(caras.reduce((a, f) => a.concat(f), []));
    return {
      tono, capa,
      caras: caras.map((f) => (punto(normal(f), restar(centro(f), c)) < 0 ? f.slice().reverse() : f)),
    };
  }

  /** La misma pieza (o lista de piezas) en otra capa. */
  function enCapa(p, capa) {
    if (Array.isArray(p)) return p.map((x) => enCapa(x, capa));
    return { ...p, capa };
  }

  /** Anillo elipsoidal (n lados) en el plano y. */
  const anillo = (y, ancho, alto, zc, xc, n) => Array.from({ length: n }, (_, k) => {
    const a = (2 * Math.PI * k) / n;
    return [xc + (ancho / 2) * Math.cos(a), y, zc + (alto / 2) * Math.sin(a)];
  });

  /** Fuselaje: secciones [y, ancho, alto, zc] unidas en cuadrilateros, con tapas en los extremos. */
  function fuselaje(secciones, tono, xc = 0, n = 8) {
    const anillos = secciones.map(([y, w, h, z]) => anillo(y, w, h, z || 0, xc, n));
    const caras = [anillos[0].slice(), anillos[anillos.length - 1].slice()];
    for (let i = 0; i < anillos.length - 1; i++) {
      for (let k = 0; k < n; k++) {
        caras.push([anillos[i][k], anillos[i][(k + 1) % n], anillos[i + 1][(k + 1) % n], anillos[i + 1][k]]);
      }
    }
    return pieza(caras, tono);
  }

  /** Prisma a partir de un contorno convexo 2D y un espesor. `plano`: "xy" (ala, horizontal) o "yz" (deriva). */
  function placa(contorno, espesor, plano, desplazamiento, tono) {
    const h = espesor / 2;
    // "xy": horizontal (p = [x, y]); "yz": vertical longitudinal (p = [y, z]); "xz": vertical transversal (p = [x, z])
    const en = (p, lado) => (plano === "xy"
      ? [p[0], p[1], desplazamiento + lado * h]
      : plano === "xz" ? [p[0], desplazamiento + lado * h, p[1]]
        : [desplazamiento + lado * h, p[0], p[1]]);
    const sup = contorno.map((p) => en(p, 1));
    const inf = contorno.map((p) => en(p, -1));
    const caras = [sup, inf];
    for (let i = 0; i < contorno.length; i++) {
      const j = (i + 1) % contorno.length;
      caras.push([sup[i], sup[j], inf[j], inf[i]]);
    }
    return pieza(caras, tono);
  }

  /** Caja alineada con los ejes: [x0,x1], [y0,y1], [z0,z1]. */
  function caja([x0, x1], [y0, y1], [z0, z1], tono) {
    const v = [
      [x0, y0, z0], [x1, y0, z0], [x1, y1, z0], [x0, y1, z0],
      [x0, y0, z1], [x1, y0, z1], [x1, y1, z1], [x0, y1, z1],
    ];
    return pieza([[v[0], v[1], v[2], v[3]], [v[4], v[5], v[6], v[7]], [v[0], v[1], v[5], v[4]],
      [v[1], v[2], v[6], v[5]], [v[2], v[3], v[7], v[6]], [v[3], v[0], v[4], v[7]]], tono);
  }

  const espejo = (contorno) => contorno.map(([x, y]) => [-x, y]);

  /** Solido por secciones transversales: [[y, [[x, z], ...]], ...], todas con el mismo numero de puntos
   * (cascos de buques, chasis con frente inclinado, torretas). */
  function secciones(lista, tono) {
    const anillos = lista.map(([y, pts]) => pts.map(([x, z]) => [x, y, z]));
    const n = anillos[0].length;
    const caras = [anillos[0].slice(), anillos[anillos.length - 1].slice()];
    for (let i = 0; i < anillos.length - 1; i++) {
      for (let k = 0; k < n; k++) {
        caras.push([anillos[i][k], anillos[i][(k + 1) % n], anillos[i + 1][(k + 1) % n], anillos[i + 1][k]]);
      }
    }
    return pieza(caras, tono);
  }

  /** Cilindro (o tronco de cono) a lo largo de un eje ("x", "y" o "z"), centrado en `c`. */
  function cilindro(eje, c, radio, largo, tono, n = 10, radio2 = radio) {
    const anillo2 = (t, r) => Array.from({ length: n }, (_, k) => {
      const a = (2 * Math.PI * k) / n;
      const u = r * Math.cos(a), v = r * Math.sin(a);
      if (eje === "x") return [c[0] + t, c[1] + u, c[2] + v];
      if (eje === "y") return [c[0] + u, c[1] + t, c[2] + v];
      return [c[0] + u, c[1] + v, c[2] + t];
    });
    const a = anillo2(-largo / 2, radio), b = anillo2(largo / 2, radio2);
    const caras = [a.slice(), b.slice()];
    for (let k = 0; k < n; k++) caras.push([a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]]);
    return pieza(caras, tono, c);
  }

  /** Esfera (o elipsoide) de poca resolucion: cupulas de radar, cabezas, cascos. */
  function esfera(c, r, tono, n = 8, achatado = 1) {
    const cortes = [-0.92, -0.6, 0, 0.6, 0.92];
    return fuselaje(cortes.map((t) => {
      const w = 2 * r * Math.sqrt(1 - t * t);
      return [c[1] + t * r, w, w * achatado, c[2]];
    }), tono, c[0], n);
  }

  /** Disco horizontal delgado (rotores, helices de empuje en el plano xz con `plano`). */
  function disco(c, r, tono, plano = "xy", n = 14) {
    const contorno = Array.from({ length: n }, (_, k) => {
      const a = (2 * Math.PI * k) / n;
      return [r * Math.cos(a), r * Math.sin(a)];
    });
    if (plano === "xy") return placa(contorno.map(([u, v]) => [c[0] + u, c[1] + v]), 0.01, "xy", c[2], tono);
    if (plano === "yz") return placa(contorno.map(([u, v]) => [c[1] + u, c[2] + v]), 0.01, "yz", c[0], tono);
    return placa(contorno.map(([u, v]) => [c[0] + u, c[2] + v]), 0.01, "xz", c[1], tono);
  }

  /** Gira (grados) y traslada una pieza o lista de piezas. Orden: `rx` (cabeceo, alrededor del eje x), `ry`
   * (alabeo), `rz` (guiñada, positivo = hacia babor), todo alrededor de `pivote`, y luego se suma `t`. */
  function transformar(p, { rx = 0, ry = 0, rz = 0, pivote = [0, 0, 0], t = [0, 0, 0], escala = 1 } = {}) {
    if (Array.isArray(p)) return p.map((x) => transformar(x, { rx, ry, rz, pivote, t, escala }));
    const r = Math.PI / 180;
    const [cx, sx, cy, sy, cz, sz] = [Math.cos(rx * r), Math.sin(rx * r), Math.cos(ry * r), Math.sin(ry * r), Math.cos(rz * r), Math.sin(rz * r)];
    const mover = ([x0, y0, z0]) => {
      let x = (x0 - pivote[0]) * escala, y = (y0 - pivote[1]) * escala, z = (z0 - pivote[2]) * escala;
      [y, z] = [y * cx - z * sx, y * sx + z * cx];
      [x, z] = [x * cy + z * sy, -x * sy + z * cy];
      [x, y] = [x * cz - y * sz, x * sz + y * cz];
      return [x + pivote[0] + t[0], y + pivote[1] + t[1], z + pivote[2] + t[2]];
    };
    return { ...p, caras: p.caras.map((f) => f.map(mover)) };
  }

  // ---------------------------------------------------------------- las tres mallas
  function mallaF16() {
    const ala = [[0.14, 0.1], [0.66, -0.42], [0.66, -0.62], [0.14, -0.62]];
    const estab = [[0.15, -0.6], [0.42, -0.86], [0.42, -0.96], [0.15, -0.96]];
    return {
      radio: 1.12,
      piezas: [
        fuselaje([[1.0, 0.04, 0.04], [0.78, 0.16, 0.16], [0.45, 0.26, 0.26], [0.1, 0.3, 0.3], [-0.3, 0.28, 0.26], [-0.75, 0.22, 0.22], [-1.0, 0.18, 0.18]], "cuerpo"),
        fuselaje([[0.58, 0.05, 0.03, 0.13], [0.36, 0.2, 0.14, 0.16], [0.1, 0.2, 0.12, 0.16], [-0.06, 0.06, 0.03, 0.13]], "cabina"),
        caja([-0.11, 0.11], [0.05, 0.4], [-0.3, -0.1], "toma"),
        placa(ala, 0.035, "xy", -0.02, "ala"), placa(espejo(ala), 0.035, "xy", -0.02, "ala"),
        placa(estab, 0.03, "xy", -0.02, "ala"), placa(espejo(estab), 0.03, "xy", -0.02, "ala"),
        placa([[-0.35, 0.13], [-0.72, 0.58], [-0.9, 0.58], [-0.92, 0.13]], 0.035, "yz", 0, "deriva"),
      ],
    };
  }

  function mallaSu30() {
    const ala = [[0.22, 0.2], [0.85, -0.55], [0.85, -0.75], [0.22, -0.7]];
    const canard = [[0.2, 0.55], [0.5, 0.4], [0.5, 0.32], [0.2, 0.36]];
    const estab = [[0.3, -0.7], [0.62, -0.92], [0.62, -1.02], [0.3, -1.02]];
    const deriva = [[-0.55, 0.12], [-0.9, 0.62], [-1.05, 0.62], [-1.05, 0.12]];
    return {
      radio: 1.3,
      piezas: [
        fuselaje([[1.0, 0.04, 0.04], [0.8, 0.2, 0.16], [0.5, 0.34, 0.24, 0.02], [0.1, 0.44, 0.24], [-0.35, 0.44, 0.24], [-0.7, 0.3, 0.2]], "cuerpo"),
        fuselaje([[0.1, 0.22, 0.22, -0.02], [-0.6, 0.24, 0.22, -0.02], [-1.05, 0.2, 0.2, -0.02]], "cuerpo", 0.2),
        fuselaje([[0.1, 0.22, 0.22, -0.02], [-0.6, 0.24, 0.22, -0.02], [-1.05, 0.2, 0.2, -0.02]], "cuerpo", -0.2),
        fuselaje([[0.7, 0.06, 0.04, 0.14], [0.5, 0.22, 0.17, 0.17], [-0.05, 0.24, 0.15, 0.17], [-0.25, 0.06, 0.04, 0.14]], "cabina"),
        caja([0.14, 0.32], [-0.05, 0.35], [-0.22, -0.06], "toma"), caja([-0.32, -0.14], [-0.05, 0.35], [-0.22, -0.06], "toma"),
        placa(ala, 0.04, "xy", 0, "ala"), placa(espejo(ala), 0.04, "xy", 0, "ala"),
        placa(canard, 0.03, "xy", 0.06, "ala"), placa(espejo(canard), 0.03, "xy", 0.06, "ala"),
        placa(estab, 0.03, "xy", -0.02, "ala"), placa(espejo(estab), 0.03, "xy", -0.02, "ala"),
        placa(deriva, 0.035, "yz", 0.36, "deriva"), placa(deriva, 0.035, "yz", -0.36, "deriva"),
      ],
    };
  }

  function mallaGenerico() {
    const ala = [[0.12, 0.35], [0.72, -0.75], [0.72, -0.85], [0.12, -0.85]];
    return {
      radio: 1.1,
      piezas: [
        fuselaje([[1.0, 0.04, 0.04], [0.7, 0.16, 0.16], [0.3, 0.26, 0.24], [-0.3, 0.26, 0.24], [-1.0, 0.18, 0.18]], "cuerpo"),
        fuselaje([[0.45, 0.05, 0.03, 0.12], [0.25, 0.18, 0.13, 0.14], [0.0, 0.18, 0.1, 0.14], [-0.15, 0.05, 0.03, 0.11]], "cabina"),
        placa(ala, 0.035, "xy", -0.02, "ala"), placa(espejo(ala), 0.035, "xy", -0.02, "ala"),
        placa([[-0.45, 0.12], [-0.8, 0.5], [-0.98, 0.5], [-1.0, 0.12]], 0.035, "yz", 0, "deriva"),
      ],
    };
  }

  const MALLAS = { f16: mallaF16, su30: mallaSu30, generico: mallaGenerico };
  // Por malla: `tam` (tamaño en pantalla relativo al de un caza), `suelo` (apoyada en tierra o en el agua: lleva
  // una peana del color del bando en lugar de la sombra de vuelo) y `rumbo` fijo (instalaciones que no giran).
  const INFO = { f16: { tam: 1 }, su30: { tam: 1 }, generico: { tam: 1 } };
  const POR_MODELO = {};
  const POR_CLASE = { caza: "generico", ataque: "generico" };
  const memoria = {};
  const tieneMalla = (id) => Object.prototype.hasOwnProperty.call(MALLAS, id);
  const malla = (id) => {
    if (memoria[id]) return memoria[id];
    const m = MALLAS[id]();
    return (memoria[id] = { ...m, piezas: m.piezas.flat(Infinity) }); // las mallas pueden anidar listas de piezas
  };
  const info = (id) => INFO[id] || { tam: 1 };

  /**
   * Agrega una malla al catalogo de miniaturas. `crear()` devuelve { piezas, radio? }; `clases` y `modelos` son los
   * ids del catalogo del servidor que se dibujan con ella.
   */
  function registrar(id, crear, { tam = 1, suelo = false, rumbo = null, clases = [], modelos = [] } = {}) {
    MALLAS[id] = crear;
    INFO[id] = { tam, suelo, rumbo };
    delete memoria[id];
    for (const c of clases) POR_CLASE[c] = id;
    for (const m of modelos) POR_MODELO[m] = id;
  }

  /** Malla que corresponde a una unidad: la de su modelo, la de su clase, o null si no hay miniatura. */
  function mallaPara(u) {
    if (!u) return null;
    if (u.modelo && tieneMalla(u.modelo)) return u.modelo;
    if (u.modelo && Object.prototype.hasOwnProperty.call(POR_MODELO, u.modelo)) return POR_MODELO[u.modelo];
    return Object.prototype.hasOwnProperty.call(POR_CLASE, u.clase) ? POR_CLASE[u.clase] : null;
  }

  /** Malla cruda de `id` para otros dibujos (el visor 3D): piezas sin proyectar y sus datos, o null si no existe. */
  function piezas3d(id) {
    if (!tieneMalla(id)) return null;
    const m = malla(id);
    return { piezas: m.piezas, ...info(id) };
  }

  /** Posiciones (x, y) de cada avion del grupo en el sistema local (y = proa). */
  function formacion(n) {
    const k = Math.max(1, Math.min(4, Math.round(n || 1)));
    if (k === 1) return [[0, 0]];
    if (k === 2) return [[-0.75, 0.2], [0.75, -0.5]];
    if (k === 3) return [[0, 0.6], [-1.05, -0.55], [1.05, -0.55]];
    return [[0, 0.8], [-1.1, -0.3], [1.1, -0.3], [0, -1.4]];
  }
  const escalaGrupo = (n) => (Math.max(1, Math.min(4, Math.round(n || 1))) === 1 ? 1 : 0.62);

  // ---------------------------------------------------------------- proyeccion y sombreado
  /**
   * Calcula los poligonos ya proyectados, de atras hacia adelante (algoritmo del pintor).
   * `rumbo`: grados desde el norte, en sentido horario (hacia donde apunta la proa en el mapa).
   * Devuelve { caras: [{ puntos: [[x,y],...], relleno: [r,g,b], profundidad }], radio }.
   */
  function proyectar({ modelo = "generico", rumbo = 0, bando = "neutro", n = 1 } = {}) {
    const id = tieneMalla(modelo) ? modelo : "generico";
    const m = malla(id);
    if (info(id).suelo) n = 1; // los grupos en formacion son solo de aeronaves
    const th = (((rumbo % 360) + 360) % 360) * (Math.PI / 180);
    const c = Math.cos(th), s = Math.sin(th);
    const sp = Math.sin(PITCH), cp = Math.cos(PITCH);
    const esc = escalaGrupo(n);
    const vista = [0, cp, -sp]; // direccion en la que mira la camara (hacia el norte y abajo)
    const guiar = (x, y, z) => [x * c + y * s, -x * s + y * c, z]; // rumbo: proa (0,1) -> (sin th, cos th)
    const caras = [];
    let radio = 0;
    for (const [ox, oy] of formacion(n)) {
      const [gx, gy] = [ox * c + oy * s, -ox * s + oy * c]; // desplazamiento del avion dentro de la formacion
      for (const p of m.piezas) {
        const base = p.tono === "deriva" || p.tono === "bando" ? COLOR[bando] || COLOR.neutro : COLOR[p.tono] || COLOR.cuerpo;
        for (const cara of p.caras) {
          const mundo = cara.map(([x, y, z]) => {
            const g = guiar(x * esc, y * esc, z * esc);
            return [g[0] + gx, g[1] + gy, g[2]];
          });
          const nv = normal(mundo);
          const translucida = base.length > 3; // rotores y helices: se ve el suelo a traves
          if (punto(nv, vista) >= 0) continue; // cara trasera
          const luz = AMBIENTE + (1 - AMBIENTE) * Math.max(0, punto(nv, LUZ));
          const proj = mundo.map(([x, y, z]) => [x, -(y * sp + z * cp)]);
          for (const [px, py] of proj) radio = Math.max(radio, Math.hypot(px, py));
          const ctr = centro(mundo);
          const relleno = [Math.round(base[0] * luz), Math.round(base[1] * luz), Math.round(base[2] * luz)];
          if (translucida) relleno.push(base[3]);
          caras.push({
            puntos: proj,
            relleno,
            capa: p.capa || 0,
            profundidad: ctr[1] * cp - ctr[2] * sp, // mayor = mas lejos de la camara
          });
        }
      }
    }
    caras.sort((a, b) => (a.capa - b.capa) || (b.profundidad - a.profundidad));
    return { caras, radio: Math.max(radio, radioDe(id) * esc) };
  }

  /** Radio del cuadro de una malla: el declarado, o el mayor radio proyectado en 24 rumbos (calculado una vez). */
  const radios = {};
  function radioDe(id) {
    const m = malla(id);
    if (m.radio) return m.radio;
    if (radios[id]) return radios[id];
    const sp = Math.sin(PITCH), cp = Math.cos(PITCH);
    let r = 0;
    for (let k = 0; k < 24; k++) {
      const th = (k * 15 * Math.PI) / 180, c = Math.cos(th), s = Math.sin(th);
      for (const p of m.piezas) for (const f of p.caras) for (const [x, y, z] of f) {
        const gx = x * c + y * s, gy = -x * s + y * c;
        r = Math.max(r, Math.hypot(gx, gy * sp + z * cp));
      }
    }
    radios[id] = r;
    return r;
  }

  /** Semilado del cuadro del SVG para un grupo de n aviones: constante con el rumbo (no "respira" al girar). */
  function semilado(modelo, n) {
    const id = tieneMalla(modelo) ? modelo : "generico";
    if (info(id).suelo) n = 1;
    const esc = escalaGrupo(n);
    const extremo = formacion(n).reduce((a, [x, y]) => Math.max(a, Math.hypot(x, y)), 0);
    return (extremo + radioDe(id) * esc) * 1.06;
  }

  const rgb = ([r, g, b, a]) => (a === undefined ? `rgb(${r},${g},${b})` : `rgba(${r},${g},${b},${a})`);
  const COLOR_PEANA = { azul: "58,134,255", rojo: "239,35,60", neutro: "203,213,225" };

  /** Huella (radio en planta) de una malla apoyada en el suelo: la peana la rodea. */
  const huellas = {};
  function huella(id) {
    if (huellas[id]) return huellas[id];
    let r = 0;
    for (const p of malla(id).piezas) for (const f of p.caras) for (const [x, y] of f) r = Math.max(r, Math.hypot(x, y));
    return (huellas[id] = r);
  }

  /** SVG (cadena) de la miniatura; `px` es el lado del cuadrado en pixeles. */
  function svg(op = {}) {
    const modelo = tieneMalla(op.modelo) ? op.modelo : mallaPara(op) || "generico";
    const px = op.px || 54;
    const n = op.n || 1;
    const h = semilado(modelo, n);
    const bando = op.bando || "neutro";
    const { caras } = proyectar({ modelo, rumbo: op.rumbo || 0, bando, n });
    const f = (v) => (Math.round(v * 1000) / 1000).toString();
    const trazo = (0.02 * h).toFixed(4);
    const poligonos = caras.map((c) => {
      const color = rgb(c.relleno);
      const borde = c.relleno.length > 3 ? "" : ` stroke="${color}" stroke-width="${trazo}" stroke-linejoin="round"`;
      return `<polygon points="${c.puntos.map(([x, y]) => `${f(x)},${f(y)}`).join(" ")}" fill="${color}"${borde}/>`;
    }).join("");
    let fondo;
    if (info(modelo).suelo) {
      // peana: circulo en el suelo (elipse en la vista inclinada) con el color del bando
      const r = Math.min(h * 0.98, huella(modelo) * 1.08);
      const cp = COLOR_PEANA[bando] || COLOR_PEANA.neutro;
      fondo = `<ellipse cx="0" cy="0" rx="${f(r)}" ry="${f(r * Math.sin(PITCH))}" fill="rgba(${cp},.22)" stroke="rgba(${cp},.95)" stroke-width="${f(h * 0.035)}"/>`;
    } else {
      fondo = `<ellipse cx="${f(h * 0.12)}" cy="${f(h * 0.5)}" rx="${f(h * 0.6)}" ry="${f(h * 0.2)}" fill="rgba(0,0,0,.28)"/>`;
    }
    return `<svg class="avion3d-svg" xmlns="http://www.w3.org/2000/svg" viewBox="${f(-h)} ${f(-h)} ${f(2 * h)} ${f(2 * h)}" width="${px}" height="${px}" aria-hidden="true">`
      + `${fondo}${poligonos}</svg>`;
  }

  /** Rumbo inicial en grados [0, 360) del punto 1 al punto 2 (0 = norte, 90 = este). */
  function rumbo(lat1, lon1, lat2, lon2) {
    const r = Math.PI / 180;
    const y = Math.sin((lon2 - lon1) * r) * Math.cos(lat2 * r);
    const x = Math.cos(lat1 * r) * Math.sin(lat2 * r) - Math.sin(lat1 * r) * Math.cos(lat2 * r) * Math.cos((lon2 - lon1) * r);
    return (((Math.atan2(y, x) * 180) / Math.PI) + 360) % 360;
  }

  /** Lado en pixeles para un grupo: cada avion se dibuja mas chico en formacion, asi que el cuadro crece. */
  const tamanoSugerido = (base, n) => Math.round(base * ((n || 1) <= 1 ? 1 : n === 2 ? 1.35 : 1.65));

  // ---------------------------------------------------------------- sprites de modelos 3D reales
  // Imagenes renderizadas de modelos 3D reales (tools/sprites3d, 24 rumbos), por id de sprite:
  //   marco: semilado (m) del cuadro con el que se renderizo; los cazas se dibujan a la misma escala de pixeles por
  //          metro, asi conservan su tamaño relativo real;
  //   tam:   si esta, el cuadro mide en pantalla `tam` veces el de un caza (como las mallas procedurales): vehiculos y
  //          buques se agrandan para que se vean en el mapa;
  //   suelo: unidad de superficie (una sola imagen, sin formacion); modelos y clases: unidades que usan el sprite.
  const SPRITES = {
    // `modelos`: tambien los de la misma familia (mismo avion o casi igual visto desde arriba): asi mas unidades
    // muestran el modelo 3D real en lugar de la malla generica
    f16: { marco: 11.07, modelos: ["f16_b70", "f16a"] },
    su30: { marco: 15.44, modelos: ["su27", "su30mki", "su33", "su35", "j11b", "j15", "j16", "su34"] },  // la familia Flanker
    // modelos 3D con licencia libre (frontend/static/aeronaves/CREDITOS.md, tools/sprites3d/modelos.json)
    a29: { marco: 7.8, tam: 0.95 },
    at27: { marco: 9.15, tam: 0.95 },
    k8: { marco: 8.37, tam: 0.95, modelos: ["ataque_ligero"] },
    f22: { marco: 7.12, tam: 1.1 },
    fa18: { marco: 7.39, tam: 1, modelos: ["fa18ef", "ea18g", "caza_embarcado", "fa18a", "fa18cd"] },
    f35: { marco: 7.29, tam: 1, modelos: ["f35a", "f35b", "f35c"] },
    mi17: { marco: 6.53, tam: 1.05, modelos: ["helo_transporte", "mi8amtsh", "mi171sh"] },
    mi24: { marco: 7.96, tam: 1, modelos: ["helo_ataque", "mi24v"] },
    ah64: { marco: 7.43, tam: 1, modelos: ["ah64e", "ah64a"] },
    mq1: { marco: 11.96, tam: 0.9, modelos: ["mq1c"] },
    shahed136: { marco: 9.22, tam: 0.62, modelos: ["lucas"] },  // el LUCAS es una copia del Shahed-136
    e2: { marco: 9.65, tam: 1.3, modelos: ["e2d", "e2c"] },
    b737: { marco: 8.39, tam: 1.6, modelos: ["b737ng", "b737max", "p8a"], clases: ["cisterna"] },  // el P-8 es un 737
    y8: { marco: 8.76, tam: 1.5, modelos: ["y8w", "y9", "an12", "kj500"] },  // el Y-8 es un An-12 chino
    c130: { marco: 10.13, tam: 1.45, modelos: ["c130h", "c130j", "kc130j", "ec130h"] },
    uh60: { marco: 7.4, tam: 1, modelos: ["uh60l", "mh60m", "mh60dap", "mh60r", "z20"] },  // el Z-20 chino copia al Black Hawk
    mq9: { marco: 10.98, tam: 0.95, modelos: ["ch4", "wingloong2"] },  // drones de la misma forma
    mi26: { marco: 7.84, tam: 1.35 },
    f15: { marco: 7.32, tam: 1.05, modelos: ["f15a", "f15c", "f15e"] },
    ch47: { marco: 7.15, tam: 1.25, modelos: ["ch47f", "mh47g"] },
    kc135: { marco: 8.71, tam: 1.65, modelos: ["rc135"] },
    e3: { marco: 8.24, tam: 1.65, modelos: ["e3g"] },
    b52: { marco: 8.74, tam: 1.75, modelos: ["b52h"] },
    c17: { marco: 8.37, tam: 1.75 },
    a10: { marco: 8.52, tam: 1.05 },
    mig29: { marco: 7.03, tam: 1 },
    su25: { marco: 8.11, tam: 1 },
    tb2: { marco: 10.81, tam: 0.75, modelos: ["tb3"] },
    rq4: { marco: 15.79, tam: 1.05 },
    mohajer6: { marco: 9.05, tam: 0.8, modelos: ["uav_armado"] },  // el Mohajer-6 del catalogo base
    kfir: { marco: 6.83, tam: 1, modelos: ["mirage5", "dagger"] },  // el Kfir sale del Mirage 5 (el Dagger es un Mirage 5)
    a37: { marco: 9.09, tam: 0.9 },
    sf260: { marco: 9.43, tam: 0.85 },
    c212: { marco: 9.76, tam: 1.2 },
    bell212: { marco: 7.5, tam: 1, modelos: ["bell412"] },
    uh1y: { marco: 7.68, tam: 1, modelos: ["uh1h"] },
    mig21: { marco: 6.65, tam: 1 },
    mig23: { marco: 7.59, tam: 1 },
    mirage2000: { marco: 7.09, tam: 1 },
    mirage_f1: { marco: 7.09, tam: 1 },
    f5e: { marco: 6.91, tam: 0.95 },
    gripen: { marco: 7.18, tam: 0.95 },
    rafale: { marco: 7.16, tam: 1 },
    typhoon: { marco: 7.31, tam: 1 },
    su57: { marco: 6.93, tam: 1.1 },
    su24: { marco: 7.2, tam: 1.1 },
    f14a: { marco: 6.92, tam: 1.1 },
    f4e: { marco: 7.14, tam: 1.05, modelos: ["f4g"] },
    tornado: { marco: 7.83, tam: 1.05 },
    av8b: { marco: 7.04, tam: 0.95, modelos: ["sea_harrier"] },
    super_etendard: { marco: 7.36, tam: 0.95 },
    l39: { marco: 7.81, tam: 0.9, modelos: ["l159"] },  // el L-159 sale del L-39
    hawk: { marco: 7.85, tam: 0.9 },  // modelo del T-45, el Hawk naval
    j10c: { marco: 7.36, tam: 1 },
    tu95: { marco: 8.73, tam: 1.75 },
    tu160: { marco: 8.39, tam: 1.8 },
    tu22m3: { marco: 7.44, tam: 1.6 },
    b1b: { marco: 7.69, tam: 1.7 },
    b2: { marco: 13.12, tam: 1.6 },
    il76: { marco: 8.79, tam: 1.65, modelos: ["il76md", "il78"] },
    a400m: { marco: 8.3, tam: 1.6 },
    y20: { marco: 8.58, tam: 1.7 },
    e7: { marco: 8.92, tam: 1.5 },
    a330mrtt: { marco: 8.43, tam: 1.75, modelos: ["a330", "kc46", "kc767"] },  // cisternas bimotores de fuselaje ancho
    p3c: { marco: 8.21, tam: 1.5, modelos: ["ep3e"] },
    ka52: { marco: 8.15, tam: 1.05 },
    mi28: { marco: 7.61, tam: 1.05, modelos: ["mi28ne"] },
    tiger: { marco: 7.14, tam: 1 },
    nh90: { marco: 7.78, tam: 1.1 },
    mv22: { marco: 9.61, tam: 1.15 },
    akinci: { marco: 12.48, tam: 0.95 },
    mig25: { marco: 7.03, tam: 1.05 },
    mig31: { marco: 6.82, tam: 1.05 },
    j7: { marco: 6.47 },
    j20: { marco: 6.84, tam: 1.05 },
    tejas: { marco: 7.35 },
    f2: { marco: 7.34 },
    fa50: { marco: 7.48 },
    yak130: { marco: 8.06, tam: 0.95, modelos: ["m346", "l15"] },  // entrenadores avanzados bimotores parecidos
    f111f: { marco: 7.66, tam: 1.1, modelos: ["ef111a"] },
    f117a: { marco: 7.16 },
    ea6b: { marco: 8.26, modelos: ["a6e"] },
    mb339: { marco: 8.25, tam: 0.9 },
    pc7: { marco: 8.73, tam: 0.85, modelos: ["pc9", "t6", "kt1", "pc21"] },  // entrenadores turbohelice parecidos
    t38: { marco: 6.98, tam: 0.95 },
    h6k: { marco: 7.8, tam: 1.6 },  // el H-6K es el Tu-16 chino
    il38: { marco: 7.97, tam: 1.5 },
    c390: { marco: 8.57, tam: 1.5 },
    an26: { marco: 9.51, tam: 1.35, modelos: ["an32"] },
    an124: { marco: 8.58, tam: 1.8 },
    c5m: { marco: 7.97, tam: 1.8 },  // el C-5 Galaxy
    dhc6: { marco: 10.87, tam: 1.2 },
    a50u: { marco: 8.79, tam: 1.65 },
    sa227: { marco: 8.55, tam: 1.2, modelos: ["sa227_elint"] },
    p1: { marco: 8.15, tam: 1.5 },
    as332: { marco: 7.45, tam: 1.1, modelos: ["as532", "h225m"] },  // la familia Puma / Super Puma
    ah1z: { marco: 7.67, tam: 1.05, modelos: ["ah1w"] },
    aw101: { marco: 8.01, tam: 1.15 },
    aw139: { marco: 7.8, tam: 1.05, modelos: ["aw109"] },
    orlan10: { marco: 11.02, tam: 0.7 },
    ka27: { marco: 9.25, tam: 1.05 },
    harop: { marco: 9.57, tam: 0.75, modelos: ["merodeadora"] },  // el Harop del catalogo
    lancet3: { marco: 7.72, tam: 0.7 },
    a320neo: { marco: 8.16, tam: 1.55 },
    a340: { marco: 8.71, tam: 1.75 },
    a350: { marco: 8.14, tam: 1.75 },
    b777: { marco: 7.78, tam: 1.75, modelos: ["b787"] },
    atr72: { marco: 8.52, tam: 1.4, modelos: ["atr72mp"] },
    b747f: { marco: 7.82, tam: 1.8 },  // el 747-8i: desde arriba casi igual al 747-8F
    q400: { marco: 7.67, tam: 1.4 },
    jf17: { marco: 7.38 },
    kf21: { marco: 7.27, tam: 1.05 },
    a7e: { marco: 8.15 },
    jh7: { marco: 6.86, tam: 1.1 },
    pampa: { marco: 8.27, tam: 0.9 },
    sp2h_neptune: { marco: 8.98, tam: 1.35 },
    e99: { marco: 7.09, tam: 1.35 },  // el ERJ-145, del que sale el E-99
    globaleye: { marco: 8.03, tam: 1.4 },
    erieye: { marco: 8.18, tam: 1.25 },  // el Saab 340
    il20: { marco: 8.6, tam: 1.5, modelos: ["ge_aereo"] },  // el Il-20, casi igual al Il-22 del catalogo
    kc10: { marco: 7.92, tam: 1.75 },
    bt67: { marco: 10.62, tam: 1.25 },  // el DC-3, del que sale el BT-67
    md83: { marco: 7.13, tam: 1.5 },  // el MD-82
    mh6m: { marco: 7.59, tam: 0.85, modelos: ["ah6m"] },  // la familia Little Bird
    a129: { marco: 7.31, tam: 1.05, modelos: ["t129"] },  // el T129 turco sale del A129
    z10: { marco: 7.91, tam: 1.05 },
    ch53e: { marco: 7.28, tam: 1.2, modelos: ["mh53j"] },
    h125: { marco: 7.86, tam: 0.95 },
    h145m: { marco: 7.88, tam: 1 },
    bell206: { marco: 6.81, tam: 0.9 },
    wildcat: { marco: 8.15, tam: 1.05 },  // el Lynx, del que sale el Wildcat
    z9: { marco: 7.76, tam: 1 },  // el Dauphin, del que sale el Z-9
    bmp3: { marco: 6.61, tam: 0.88, suelo: true, modelos: ["bmp2"], clases: ["blindado"] },
    "2s19": { marco: 6.83, tam: 0.9, suelo: true, modelos: ["msta_s"], clases: ["artilleria"] },
    ural4320: { marco: 6.82, tam: 1.05, suelo: true, modelos: ["kamaz6350"], clases: ["transporte"] },
    ddg51: { marco: 6.17, tam: 1.7, suelo: true, modelos: ["arleigh_burke"], clases: ["destructor"] },
    ffg7: { marco: 6.23, tam: 1.5, suelo: true, clases: ["fragata"] },
    nimitz: { marco: 6.42, tam: 2.2, suelo: true, modelos: ["gerald_ford"], clases: ["portaaviones"] },
    crucero: { marco: 6.48, tam: 0.6, clases: ["misil_crucero"] },
    kalibr: { marco: 6.16, tam: 0.6 },  // el 3M-54
    brahmos: { marco: 5.81, tam: 0.6 },
    harpoon: { marco: 6.26, tam: 0.55 },  // el RGM-84
    sovremenny: { marco: 6.07, tam: 1.7, suelo: true },
    ticonderoga: { marco: 6.39, tam: 1.75, suelo: true },
    invincible: { marco: 6.28, tam: 2.0, suelo: true },
    kuznetsov: { marco: 6.19, tam: 2.2, suelo: true },
    charles_de_gaulle: { marco: 6.51, tam: 2.1, suelo: true },
    shandong: { marco: 6.23, tam: 2.2, suelo: true },
    type054a: { marco: 6.13, tam: 1.5, suelo: true },
    tamandare: { marco: 6.23, tam: 1.45, suelo: true },  // la MEKO 200, de la que sale la MEKO A-100
    molniya: { marco: 6.75, tam: 1.1, suelo: true, clases: ["patrullero"] },
    u209: { marco: 6.13, tam: 1.2, suelo: true, clases: ["submarino"] },
    kilo636: { marco: 6.44, tam: 1.3, suelo: true },
    virginia: { marco: 5.87, tam: 1.5, suelo: true },
    wasp: { marco: 6.41, tam: 2.0, suelo: true },
    mistral_bpc: { marco: 6.45, tam: 1.9, suelo: true },
    contenedores_np: { marco: 5.9, tam: 2.0, suelo: true, modelos: ["contenedores_feeder"] },
    petrolero_vlcc: { marco: 5.83, tam: 2.2, suelo: true, modelos: ["petrolero_aframax"] },
    granelero: { marco: 6.18, tam: 1.9, suelo: true },
    carga_general: { marco: 6.57, tam: 1.6, suelo: true, clases: ["buque_mercante"] },
    ferry: { marco: 6.05, tam: 1.7, suelo: true },
    crucero_turistico: { marco: 5.84, tam: 2.1, suelo: true },
    arrastrero: { marco: 6.8, tam: 0.95, suelo: true, modelos: ["atunero", "palangrero"], clases: ["pesquero"] },
    penero: { marco: 7.38, tam: 0.7, suelo: true },
    t72b1: { marco: 6.71, tam: 0.9, suelo: true },  // el T-72B3
    t90a: { marco: 6.6, tam: 0.9, suelo: true },
    m1a2: { marco: 7.04, tam: 0.95, suelo: true },
    leopard2a6: { marco: 6.57, tam: 0.95, suelo: true },
    scorpion90: { marco: 8.91, tam: 0.75, suelo: true },
    ztz99a: { marco: 6.33, tam: 0.92, suelo: true },  // el ZTZ-99A2
    btr80a: { marco: 7.38, tam: 0.88, suelo: true },
    m2a3: { marco: 7.83, tam: 0.9, suelo: true },
    stryker: { marco: 7.44, tam: 0.9, suelo: true },
    m113: { marco: 7.54, tam: 0.82, suelo: true },
    lav25: { marco: 7.84, tam: 0.85, suelo: true },
    brdm2: { marco: 7.26, tam: 0.78, suelo: true },
    hmmwv: { marco: 9.22, tam: 0.75, suelo: true, modelos: ["tiuna"] },  // el Humvee
    m109a7: { marco: 7.2, tam: 0.92, suelo: true },
    caesar: { marco: 6.79, tam: 0.95, suelo: true },
    m777: { marco: 7.09, tam: 0.85, suelo: true },
    d30: { marco: 8.05, tam: 0.75, suelo: true },
    nona_svk: { marco: 7.86, tam: 0.85, suelo: true },  // el 2S9, del que sale el 2S23
    bm21: { marco: 6.89, tam: 0.95, suelo: true },
    bm30: { marco: 6.3, tam: 1.05, suelo: true },
    himars: { marco: 7.49, tam: 0.95, suelo: true },
    p18: { marco: 10.31, tam: 1.1, suelo: true },
    bal_e: { marco: 6.99, tam: 1.05, suelo: true, clases: ["lanzador_misiles"] },
    s60_57mm: { marco: 7.05, tam: 0.7, suelo: true },
    gepard: { marco: 7.63, tam: 0.92, suelo: true },
    zsu23_4: { marco: 7.97, tam: 0.85, suelo: true },
    zu23_2: { marco: 7.35, tam: 0.6, suelo: true, clases: ["artilleria_antiaerea"] },
    buk_m3: { marco: 7.93, tam: 0.95, suelo: true, modelos: ["buk_m2e"] },
    s300vm: { marco: 6.76, tam: 1.05, suelo: true },  // lanzador del S-300
    s75_sa2: { marco: 7.52, tam: 0.85, suelo: true },
    kub_sa6: { marco: 8.47, tam: 0.9, suelo: true },
    pantsir_s1: { marco: 7.56, tam: 1.0, suelo: true },
    tor_m2e: { marco: 8.78, tam: 0.9, suelo: true },
    s400: { marco: 7.2, tam: 1.1, suelo: true },
    hq9: { marco: 6.48, tam: 1.1, suelo: true },
    patriot: { marco: 7.56, tam: 1.05, suelo: true },
    nasams: { marco: 10.48, tam: 0.85, suelo: true },
    mim23: { marco: 8.61, tam: 0.8, suelo: true },
    mistral: { marco: 8.03, tam: 0.7, suelo: true },  // el VBL con Mistral
  };
  const SPRITE_DE_MODELO = {};
  const SPRITE_DE_CLASE = {};
  for (const [id, s] of Object.entries(SPRITES)) {
    for (const m of s.modelos || []) SPRITE_DE_MODELO[m] = id;
    for (const c of s.clases || []) SPRITE_DE_CLASE[c] = id;
  }
  const propio = (obj, k) => k !== undefined && k !== null && Object.prototype.hasOwnProperty.call(obj, k);
  const PASO_RUMBO = 15;
  const LADO_IMAGEN = 160; // px de cada imagen renderizada (tools/sprites3d)
  const LADO_MAX_IMAGEN = 1.6; // ampliacion maxima en pantalla antes de que se note borrosa
  const MARCO_REF = 15.44; // el cuadro del Su-30 (30,9 m) equivale al tamaño base en pixeles
  const SEPARACION_M = 9; // metros que representa una unidad de la formacion
  const RUTA_SPRITES = "/static/aeronaves";

  const tieneSprite = (modelo) => propio(SPRITES, modelo);

  /**
   * Sprite de una unidad: el de su modelo, el de un modelo que lo comparte (F-16 Block 70 = F-16), el de su clase si
   * su modelo no tiene malla propia mas fiel, o null.
   */
  function spritePara(u) {
    if (!u) return null;
    if (tieneSprite(u.modelo)) return u.modelo;
    if (propio(SPRITE_DE_MODELO, u.modelo)) return SPRITE_DE_MODELO[u.modelo];
    if (u.modelo && (propio(MALLAS, u.modelo) || propio(POR_MODELO, u.modelo))) return null;
    return propio(SPRITE_DE_CLASE, u.clase) ? SPRITE_DE_CLASE[u.clase] : null;
  }

  /** Imagen del modelo para un rumbo cualquiera (se elige la de 15 grados mas cercana). */
  function urlSprite(modelo, rumbo) {
    const paso = Math.round((((rumbo % 360) + 360) % 360) / PASO_RUMBO) % (360 / PASO_RUMBO);
    return `${RUTA_SPRITES}/${modelo}_${String(paso * PASO_RUMBO).padStart(3, "0")}.png`;
  }

  /**
   * Disposicion de un grupo con sprites: cada imagen con su posicion y tamaño en pixeles dentro de un cuadro.
   * `base`: pixeles que mide el cuadro de un Su-30 solo. Devuelve { ancho, alto, imagenes: [{ url, x, y, lado }] }.
   */
  function disposicion({ modelo, rumbo = 0, n = 1, base = 50 } = {}) {
    const sp0 = SPRITES[modelo];
    if (sp0.suelo) n = 1;
    // con `tam`, la escala sale del tamaño en pantalla pedido; sin el, de los metros reales (cazas)
    let ppm = sp0.tam ? (base * sp0.tam) / (2 * sp0.marco) : base / (2 * MARCO_REF);
    // las imagenes miden LADO_IMAGEN px: mas de LADO_MAX_IMAGEN veces eso se veria borroso (un portaaviones de cerca)
    ppm = Math.min(ppm, (LADO_IMAGEN * LADO_MAX_IMAGEN) / (2 * sp0.marco));
    const lado = 2 * sp0.marco * ppm;
    const th = (((rumbo % 360) + 360) % 360) * (Math.PI / 180);
    const c = Math.cos(th), s = Math.sin(th);
    const sp = Math.sin(PITCH);
    const puestos = formacion(n).map(([ox, oy]) => {
      const gx = (ox * c + oy * s) * SEPARACION_M, gy = (-ox * s + oy * c) * SEPARACION_M; // metros: este, norte
      return { x: gx * ppm, y: -gy * sp * ppm, norte: gy };
    });
    // lado constante con el rumbo: radio maximo de la formacion (sin la compresion vertical) mas medio sprite
    const radio = formacion(n).reduce((a, [ox, oy]) => Math.max(a, Math.hypot(ox, oy)), 0) * SEPARACION_M * ppm;
    const ancho = Math.ceil(2 * radio + lado);
    puestos.sort((a, b) => b.norte - a.norte); // lo mas al norte (lejos de la camara) se dibuja primero
    return {
      ancho, alto: ancho,
      imagenes: puestos.map((p) => ({ url: urlSprite(modelo, rumbo), x: Math.round(ancho / 2 + p.x - lado / 2), y: Math.round(ancho / 2 + p.y - lado / 2), lado: Math.round(lado) })),
    };
  }

  /** Rumbo con el que se dibuja la malla: el fijo de las instalaciones o el pedido. */
  const rumboDibujo = (id, r) => (info(id).rumbo === null || info(id).rumbo === undefined ? r : info(id).rumbo);

  /** Tamaño relativo (respecto de un caza) con que se dibuja la miniatura de una unidad. */
  const tamRelativo = (u) => {
    const sp = spritePara(u);
    if (sp) return SPRITES[sp].tam || SPRITES[sp].marco / MARCO_REF;
    const id = mallaPara(u);
    return id ? info(id).tam : 1;
  };

  /**
   * Marcador de una unidad: { html, ancho, alto }. F-16 y Su-30 con sus imagenes reales; el resto con su malla
   * procedural. `base`: pixeles del cuadro de un caza solo; cada malla lo escala con su `tam`.
   */
  function marcador({ modelo, clase, rumbo = 0, bando = "neutro", n = 1, base = 50 } = {}) {
    const sprite = spritePara({ modelo, clase });
    if (sprite) {
      const d = disposicion({ modelo: sprite, rumbo, n, base });
      const imgs = d.imagenes.map((i) => `<img src="${i.url}" alt="" draggable="false" style="left:${i.x}px;top:${i.y}px;width:${i.lado}px;height:${i.lado}px">`).join("");
      const suelo = !!SPRITES[sprite].suelo;
      // lo que esta en tierra o en el agua lleva la peana del color del bando, como las mallas
      const cp = COLOR_PEANA[bando] || COLOR_PEANA.neutro;
      const r = d.ancho * 0.46;
      const f = (v) => (Math.round(v * 100) / 100).toString();
      const peana = suelo
        ? `<svg class="peana" width="${d.ancho}" height="${d.alto}" viewBox="${-d.ancho / 2} ${-d.alto / 2} ${d.ancho} ${d.alto}" aria-hidden="true">`
          + `<ellipse cx="0" cy="0" rx="${f(r)}" ry="${f(r * Math.sin(PITCH))}" fill="rgba(${cp},.22)" stroke="rgba(${cp},.95)" stroke-width="${f(Math.max(1.2, d.ancho * 0.03))}"/></svg>`
        : "";
      return { html: `<div class="avion3d-grupo ${bando}" style="width:${d.ancho}px;height:${d.alto}px">${peana}${imgs}</div>`, ancho: d.ancho, alto: d.alto, suelo };
    }
    const id = mallaPara({ modelo, clase }) || "generico";
    const suelo = !!info(id).suelo;
    const px = tamanoSugerido(base * info(id).tam, suelo ? 1 : n);
    return { html: svg({ modelo: id, rumbo: rumboDibujo(id, rumbo), bando, n: suelo ? 1 : n, px }), ancho: px, alto: px, suelo };
  }

  /** Si la miniatura de esa unidad gira con su rumbo (las instalaciones fijas no). */
  const gira = (u) => {
    if (spritePara(u)) return true; // los sprites tienen sus 24 rumbos
    const id = mallaPara(u);
    return !!id && (info(id).rumbo === null || info(id).rumbo === undefined);
  };

  const primitivas = { pieza, enCapa, fuselaje, placa, caja, espejo, secciones, cilindro, esfera, disco, transformar };

  const api = {
    svg, proyectar, semilado, mallaPara, formacion, rumbo, tamanoSugerido, marcador, disposicion, urlSprite, tieneSprite, spritePara,
    registrar, primitivas, tamRelativo, gira, info, piezas3d, COLOR,
    get MALLAS() { return Object.keys(MALLAS); },
    SPRITES: Object.keys(SPRITES), PASO_RUMBO,
  };
  raiz.Modelo3d = api;
  if (typeof module !== "undefined" && module.exports) module.exports = api;
})(typeof window !== "undefined" ? window : globalThis);
