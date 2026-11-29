/* Repeticion del ejercicio en 3D (Cóndor): relieve del terreno (exagerado) con la foto satelital, unidades con su
 * modelo 3D que se mueven entre los cuadros del informe (uno cada 5 min simulados), aeronaves en altura con su estela,
 * disparos con su explosion, cupulas de alcance, luz segun la hora y el clima, seguimiento de una unidad con su ficha
 * y sus rutas, grabacion en video, marcas de los momentos clave en la barra, modo presentacion (camara automatica),
 * objetivos en el terreno, camara detras de la unidad, detecciones de radar, modo en vivo y calidad automatica. three.js 0.170 (MIT) en /static/vendor/three/. Las cuentas puras:
 * replay3d_logica.js; los efectos: replay3d_efectos.js. */
import * as THREE from "../vendor/three/three.module.min.js";
import { OrbitControls } from "../vendor/three/OrbitControls.js";
import { Disparos, crearCupula, Clima, ponerPuntos } from "./replay3d_efectos.js";

const L = window.Replay3DLogica;
const $ = (id) => document.getElementById(id);
const EXAGERA = 3;          // el relieve se dibuja 3 veces mas alto (si no, casi no se nota)
const ALTURA_AVION_KM = 4;  // altura a la que se dibujan las aeronaves sobre el terreno
const LARGO_ESTELA = 14;    // puntos de la estela de cada aeronave
const ANCHO_FOTO = 2048;

function aviso(texto) {
  $("aviso").hidden = !texto;
  $("aviso").textContent = texto || "";
}

async function json(url) {
  const r = await fetch(url, { credentials: "same-origin" });
  if (!r.ok) {
    let d = "";
    try { d = (await r.json()).detail; } catch (_) { /* sin detalle */ }
    throw new Error(d || `Error ${r.status}`);
  }
  return r.json();
}

function cargarImagen(url) {
  return new Promise((ok) => {
    const im = new Image();
    im.onload = () => ok(im);
    im.onerror = () => ok(null);  // tesela que no existe: queda en negro
    im.src = url;
  });
}

/** Foto satelital (o el relieve) del rectangulo, en una imagen con las filas en latitud lineal (como el terreno). */
async function textura(lim, mapas, tam) {
  const region = L.regionDeFoto(mapas, lim);
  if (!region) return null;
  const z = L.zoomPara(lim, ANCHO_FOTO, region.z_min, region.z_max);
  const t = L.teselas(lim, z);
  if (t.lista.length > 400) return null;
  const mosaico = document.createElement("canvas");
  mosaico.width = t.columnas * 256;
  mosaico.height = t.filas * 256;
  const cm = mosaico.getContext("2d");
  const imagenes = await Promise.all(t.lista.map((p) => cargarImagen(`/static/${region.carpeta}/${region.id}/${z}/${p.x}/${p.y}.jpg`)));
  t.lista.forEach((p, i) => { if (imagenes[i]) cm.drawImage(imagenes[i], (p.x - t.x0) * 256, (p.y - t.y0) * 256); });
  const ancho = Math.min(ANCHO_FOTO, mosaico.width);
  const alto = Math.max(2, Math.round(ancho * tam.alto / tam.ancho));
  const salida = document.createElement("canvas");
  salida.width = ancho;
  salida.height = alto;
  const cs = salida.getContext("2d");
  const sx = (L.lon2x(lim.w, z) - t.x0) * 256;
  const sw = (L.lon2x(lim.e, z) - L.lon2x(lim.w, z)) * 256;
  for (let j = 0; j < alto; j++) {  // fila a fila: de Mercator a latitud lineal
    const lat = lim.n - (lim.n - lim.s) * (j + 0.5) / alto;
    const sy = (L.lat2y(lat, z) - t.y0) * 256;
    cs.drawImage(mosaico, sx, sy, sw, 1, 0, j, ancho, 1);
  }
  const tex = new THREE.CanvasTexture(salida);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.anisotropy = 8;
  return { tex, fuente: region.carpeta === "tiles_sat" ? "Satélite: Sentinel-2 cloudless (EOX, CC BY 4.0)" : "Relieve del mapa del Cóndor" };
}

function etiqueta(texto, color) {
  const c = document.createElement("canvas");
  const g = c.getContext("2d");
  g.font = "600 28px Segoe UI, sans-serif";
  c.width = Math.ceil(g.measureText(texto).width) + 20;
  c.height = 40;
  g.font = "600 28px Segoe UI, sans-serif";
  g.fillStyle = "rgba(13,17,23,.75)";
  g.fillRect(0, 0, c.width, c.height);
  g.fillStyle = color;
  g.fillText(texto, 10, 29);
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: tex, depthTest: false, transparent: true }));
  s.userData.relacion = c.width / c.height;
  return s;
}

async function iniciar() {
  const id = new URLSearchParams(location.search).get("escenario");
  if (!id) return aviso("Falta el número de escenario en la dirección (?escenario=…).");
  aviso("Cargando la repetición…");
  const rep = await json(`/api/escenarios/${id}/aar/replay`);
  const cuadros = rep.turnos || [];
  const pideVivo = new URLSearchParams(location.search).get("vivo") === "1";
  if (pideVivo && cuadros.length < 2 && rep.escenario.estado !== "finalizado") {
    // en vivo recien empezado: se arranca con donde esta cada unidad ahora
    const ahora = await json(`/api/escenarios/${id}/aar/replay/ahora`);
    while (cuadros.length < 2) cuadros.push(ahora.cuadro);
  }
  if (cuadros.length < 2) return aviso("Todavía no hay suficiente ejercicio para repetirlo (hace falta al menos 10 min simulados).");
  $("titulo").textContent = rep.escenario.nombre;
  const fichas = rep.fichas || {};
  const misiones = rep.misiones || [];
  const objetivosDatos = rep.objetivos || [];
  const lim = L.limites(cuadros);
  const tam = L.tamanoKm(lim);
  const lado = Math.max(tam.ancho, tam.alto);
  aviso("Armando el relieve y la foto satelital…");
  const celdas = Math.round(Math.min(200, Math.max(60, lado / 1.5)));
  const [alt, mapas] = await Promise.all([
    json(`/api/terreno/alturas?s=${lim.s}&w=${lim.w}&n=${lim.n}&e=${lim.e}&ancho=${celdas}&alto=${celdas}`),
    json("/api/terreno/mapas").then((d) => d.mapas).catch(() => []),
  ]);

  // ---------------------------------------------------------------- escena
  const cont = $("escena");
  const render = new THREE.WebGLRenderer({ antialias: true });
  render.setPixelRatio(Math.min(2, window.devicePixelRatio || 1));
  render.setSize(cont.clientWidth, cont.clientHeight);
  cont.appendChild(render.domElement);
  const escena = new THREE.Scene();
  escena.background = new THREE.Color(0x9cc3e6);
  escena.fog = new THREE.Fog(0x9cc3e6, lado * 1.2, lado * 3.5);
  const camara = new THREE.PerspectiveCamera(50, cont.clientWidth / cont.clientHeight, 0.5, lado * 10);
  const controles = new OrbitControls(camara, render.domElement);
  controles.zoomToCursor = true;  // la rueda acerca hacia donde apunta el raton
  controles.maxPolarAngle = Math.PI * 0.47;
  controles.enableDamping = true;
  const vistaGeneral = () => {
    camara.position.set(0, lado * 0.75, lado * 0.85);
    controles.target.set(0, 0, 0);
    controles.update();
  };
  vistaGeneral();
  const hemi = new THREE.HemisphereLight(0xffffff, 0x445566, 1.6);
  escena.add(hemi);
  const sol = new THREE.DirectionalLight(0xffffff, 1.6);
  sol.position.set(-lado, lado * 1.2, lado * 0.6);
  escena.add(sol);
  const clima = new Clima(escena, tam);

  // relieve
  const geo = new THREE.PlaneGeometry(tam.ancho, tam.alto, alt.ancho - 1, alt.alto - 1);
  geo.rotateX(-Math.PI / 2);
  const pos = geo.attributes.position;
  for (let k = 0; k < pos.count; k++) pos.setY(k, (alt.alturas[k] || 0) / 1000 * EXAGERA);
  geo.computeVertexNormals();
  const foto = await textura(lim, mapas, tam);
  const terreno = new THREE.Mesh(geo, new THREE.MeshStandardMaterial(foto ? { map: foto.tex, roughness: 1 } : { color: 0x6f8f5a, roughness: 1 }));
  escena.add(terreno);
  $("atribucion").textContent = `${foto ? foto.fuente + " · " : ""}Relieve: SRTM/GMTED (exagerado ×${EXAGERA})`;

  /** Altura del terreno (km de escena) en (lat, lon), interpolada en la grilla. */
  function alturaKm(lat, lon) {
    const fx = (lon - lim.w) / (lim.e - lim.w) * (alt.ancho - 1);
    const fy = (lim.n - lat) / (lim.n - lim.s) * (alt.alto - 1);
    const i = Math.max(0, Math.min(alt.ancho - 2, Math.floor(fx))), j = Math.max(0, Math.min(alt.alto - 2, Math.floor(fy)));
    const dx = Math.min(1, Math.max(0, fx - i)), dy = Math.min(1, Math.max(0, fy - j));
    const h = (a, b) => alt.alturas[b * alt.ancho + a] || 0;
    const v = h(i, j) * (1 - dx) * (1 - dy) + h(i + 1, j) * dx * (1 - dy) + h(i, j + 1) * (1 - dx) * dy + h(i + 1, j + 1) * dx * dy;
    return v / 1000 * EXAGERA;
  }

  // ---------------------------------------------------------------- unidades
  const escala = Math.max(0.6, lado / 140);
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

  const objetos = new Map();
  const grupoUnidades = new THREE.Group();
  escena.add(grupoUnidades);

  function objetoDe(u) {
    let o = objetos.get(u.id);
    if (o) return o;
    const color = L.colorBando(u.bando);
    const malla = cuerpoDe(u);
    const g = new THREE.Group();
    g.add(malla.g);
    const rotulo = etiqueta(u.nombre, u.bando === "azul" ? "#93c5fd" : u.bando === "rojo" ? "#fca5a5" : "#e5e7eb");
    rotulo.scale.set(rotulo.userData.relacion * 1.1 * escala, 1.1 * escala, 1);
    rotulo.position.y = malla.alto + 1.2 * escala;
    g.add(rotulo);
    let poste = null, estela = null;
    if (u.tipo === "aerea") {
      poste = new THREE.Line(new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(), new THREE.Vector3(0, -1, 0)]),
        new THREE.LineBasicMaterial({ color, transparent: true, opacity: 0.35 }));
      g.add(poste);
      estela = new THREE.Line(new THREE.BufferGeometry(), new THREE.LineBasicMaterial({ color, transparent: true, opacity: 0.7 }));
      escena.add(estela);
    }
    grupoUnidades.add(g);
    o = { g, malla, rotulo, poste, estela, puntos: [], u };
    objetos.set(u.id, o);
    return o;
  }

  /** Cuanto se achica algo en `pos` al acercar la camara (1 en la vista general). */
  const factorEn = (pos) => Math.min(1, Math.max(0.12, Math.sqrt(camara.position.distanceTo(pos) / (lado * 1.1))));

  // ---------------------------------------------------------------- combates: disparos y explosiones
  const disparos = new Disparos(escena, (pos) => 1.1 * escala * factorEn(pos));
  const mostrados = new Set();  // combates ya dibujados (en vivo el mismo llega dos veces)
  const esNuevo = (c) => c.id == null || !mostrados.has(c.id);
  function combate(c, porId) {
    if (c.id != null) mostrados.add(c.id);
    const a = porId.get(c.atacante_id), d = porId.get(c.defensor_id);
    const q = L.proyectar(c.lat, c.lon, lim);
    const lugar = new THREE.Vector3(q.x, alturaKm(c.lat, c.lon) + 0.3, q.z);
    const blanco = () => {  // el disparo sigue al defensor mientras vuela
      const o = objetos.get(c.defensor_id);
      if (o && o.g.visible) return o.g.position.clone().add(new THREE.Vector3(0, 0.2, 0));
      return d ? posicion(d) : lugar;
    };
    const oa = a && objetos.get(a.id);
    const desde = oa && oa.g.visible ? oa.g.position.clone().add(new THREE.Vector3(0, 0.3, 0)) : a ? posicion(a) : blanco();
    const dist = desde.distanceTo(blanco());
    disparos.lanzar({
      desde, blanco, tipo: a ? L.tipoDisparo(a, dist) : "trazadora", color: L.colorBando(c.atacante_bando),
      rapidez: Number($("velocidad").value), fuerte: (c.perdida_defensor || 0) >= 25 || (d && d.estado === "destruida"),
    });
  }

  // ---------------------------------------------------------------- cupulas de alcance
  const cupulas = new Map();
  function cupulaPara(u) {
    if (cupulas.has(u.id)) return cupulas.get(u.id);
    const c = L.cupulaDe(u, fichas[u.id]);
    const cu = c ? crearCupula(c.tipo, c.radioKm, L.colorBando(u.bando)) : null;
    if (cu) escena.add(cu.g);
    cupulas.set(u.id, cu);
    return cu;
  }

  // ---------------------------------------------------------------- rutas
  const tonoClaro = (b) => (b === "azul" ? 0x93c5fd : b === "rojo" ? 0xfca5a5 : 0xe5e7eb);
  /** Linea por puntos [lat, lon]; en tierra sigue el relieve (se subdivide cada ~2 km). */
  function lineaRuta(puntos, color, discontinua, aire) {
    const pts = [];
    const en = (la, lo) => { const q = L.proyectar(la, lo, lim); return new THREE.Vector3(q.x, alturaKm(la, lo) + (aire ? ALTURA_AVION_KM : 0.4), q.z); };
    for (let k = 0; k < puntos.length; k++) {
      const [la, lo] = puntos[k];
      if (k > 0 && !aire) {
        const [la0, lo0] = puntos[k - 1];
        const n = Math.min(60, Math.ceil(Math.hypot((la - la0) * L.KM_GRADO, (lo - lo0) * L.KM_GRADO) / 2));
        for (let j = 1; j < n; j++) pts.push(en(la0 + (la - la0) * j / n, lo0 + (lo - lo0) * j / n));
      }
      pts.push(en(la, lo));
    }
    const geo = new THREE.BufferGeometry().setFromPoints(pts);
    const mat = discontinua
      ? new THREE.LineDashedMaterial({ color, dashSize: escala * 1.4, gapSize: escala * 0.9, transparent: true, opacity: 0.95 })
      : new THREE.LineBasicMaterial({ color, transparent: true, opacity: 0.95 });
    const linea = new THREE.Line(geo, mat);
    if (discontinua) linea.computeLineDistances();
    return linea;
  }
  function vaciar(grupo) {
    for (const x of [...grupo.children]) {
      grupo.remove(x);
      if (x.geometry) x.geometry.dispose();
      if (x.material) x.material.dispose();
    }
  }
  const rutaSeguido = new THREE.Group();
  const rutasTodas = new THREE.Group();
  rutasTodas.visible = false;
  escena.add(rutaSeguido, rutasTodas);
  let rutasArmadas = false;
  function mostrarRutas() {
    if (!rutasArmadas) {
      // planificadas (punteadas) y lo que volo cada aeronave (continuo, tenue)
      for (const m of misiones) if (m.puntos.length > 1) rutasTodas.add(lineaRuta(m.puntos, L.colorBando(m.bando), true, true));
      const aereas = new Map();
      for (const c of cuadros) for (const u of c.unidades || []) if (u.tipo === "aerea" && !L.NO_UNIDAD.includes(u.clase)) aereas.set(u.id, u.bando);
      for (const [uid, bando] of aereas) {
        const real = L.trayectoria(cuadros, uid);
        if (real.length < 2) continue;
        const linea = lineaRuta(real, tonoClaro(bando), false, true);
        linea.material.opacity = 0.45;
        rutasTodas.add(linea);
      }
      rutasArmadas = true;
    }
    rutasTodas.visible = $("rutas").checked;
  }
  /** Ruta planificada (punteada, con sus puntos) y recorrido real (continuo) de la unidad seguida. */
  function dibujarRutaSeguido(u) {
    vaciar(rutaSeguido);
    if (!u) return;
    const aire = u.tipo === "aerea";
    const real = L.trayectoria(cuadros, u.id);
    if (real.length > 1) rutaSeguido.add(lineaRuta(real, tonoClaro(u.bando), false, aire));
    for (const m of L.misionesDe(misiones, u.id)) {
      if (m.puntos.length > 1) rutaSeguido.add(lineaRuta(m.puntos, L.colorBando(m.bando), true, true));
      for (const [la, lo] of m.puntos) {
        const q = L.proyectar(la, lo, lim);
        const bola = new THREE.Mesh(new THREE.SphereGeometry(0.35 * escala, 10, 8), new THREE.MeshBasicMaterial({ color: L.colorBando(m.bando) }));
        bola.position.set(q.x, alturaKm(la, lo) + ALTURA_AVION_KM, q.z);
        rutaSeguido.add(bola);
      }
    }
  }

  /** Gira la unidad hacia donde se mueve (la proa de la malla mira a -z). */
  function orientar(o, p) {
    if (o.malla.giraFijo) return;
    const previa = o.previa;
    o.previa = p.clone();
    if (!previa) return;
    const dx = p.x - previa.x, dz = p.z - previa.z;
    if (Math.hypot(dx, dz) < 0.02) return;  // detenida o casi: conserva el rumbo
    const rumbo = Math.atan2(dx, -dz);
    o.rumbo = rumbo;
    if (o.malla.modelo3d) o.malla.g.rotation.y = -rumbo;
    else if (o.u.tipo === "aerea") o.malla.g.rotation.y = Math.PI - rumbo;  // el cono simple apunta a +z
  }

  function posicion(u) {
    const p = L.proyectar(u.lat, u.lon, lim);
    const suelo = alturaKm(u.lat, u.lon);
    const y = u.tipo === "aerea" ? suelo + ALTURA_AVION_KM : u.tipo === "naval" ? 0.05 : suelo + 0.05;
    return new THREE.Vector3(p.x, y, p.z);
  }

  // ---------------------------------------------------------------- reproduccion
  let t = 0, jugando = false, cuadroPrevio = -1, ultimo = performance.now();
  const barra = $("barra");
  barra.max = String(cuadros.length - 1);
  const duracion = (rep.escenario.duracion_cuadro_ms || 500) / 1000;

  function mostrarNovedades(i, combates = cuadros[i].combates || []) {
    const c = cuadros[i];
    const lineas = [...combates.map((x) => `⚔ ${x.atacante} contra ${x.defensor}: pierde ${x.perdida_defensor} pts`),
      ...(c.eventos || []).map((e) => e.descripcion)];
    if (!lineas.length) return;
    const caja = $("lista-novedades");
    if (caja.querySelector(".ayuda")) caja.textContent = "";
    for (const l of lineas.slice(0, 8)) {
      const p = document.createElement("p");
      p.textContent = c.hora ? `${c.hora} · ${l}` : l;
      caja.prepend(p);
      ultimasNovedades.unshift(p.textContent);
    }
    ultimasNovedades.length = Math.min(ultimasNovedades.length, 4);
    while (caja.children.length > 60) caja.lastChild.remove();
  }

  function actualizar() {
    const unidades = L.unidadesEn(cuadros, t);
    const porId = new Map(unidades.map((u) => [u.id, u]));
    const vivos = new Set();
    for (const u of unidades) {
      const o = objetoDe(u);
      vivos.add(u.id);
      const p = posicion(u);
      o.g.position.copy(p);
      o.g.visible = true;
      const destruida = u.estado === "destruida";
      if (o.destruida !== destruida) {  // los restos quedan en gris oscuro
        o.destruida = destruida;
        for (const mat of o.malla.materiales) {
          mat.color.setHex(destruida ? 0x3f3f46 : o.malla.modelo3d ? 0xffffff : o.malla.colorBase);
          if (!o.malla.modelo3d) mat.emissiveIntensity = destruida ? 0 : 0.25;
        }
      }
      o.rotuloQuiere = $("nombres").checked && !destruida;
      o.rotulo.visible = o.rotuloQuiere && !o.rotuloTapado;
      if (o.poste) {
        o.poste.geometry.setFromPoints([new THREE.Vector3(), new THREE.Vector3(0, alturaKm(u.lat, u.lon) - p.y, 0)]);
        o.poste.visible = !destruida;
      }
      if (o.estela) {
        const ultimoP = o.puntos[o.puntos.length - 1];
        if (!ultimoP || ultimoP.distanceTo(p) > 0.3) o.puntos.push(p.clone());
        while (o.puntos.length > LARGO_ESTELA) o.puntos.shift();
        ponerPuntos(o.estela.geometry, o.puntos, LARGO_ESTELA);
        o.estela.visible = !destruida && o.puntos.length > 1;
      }
      orientar(o, p);
      const cu = cupulaPara(u);
      if (cu) {
        cu.g.position.set(p.x, u.tipo === "naval" ? 0 : alturaKm(u.lat, u.lon), p.z);
        cu.g.visible = $("alcances").checked && !destruida;
      }
    }
    for (const [uid, o] of objetos) {
      if (!vivos.has(uid)) {
        o.g.visible = false;
        if (o.estela) o.estela.visible = false;
        const cu = cupulas.get(uid);
        if (cu) cu.g.visible = false;
      }
    }
    if (seguido != null) llenarFicha(porId.get(seguido));
    actualizarObjetivos(porId);
    actualizarDetecciones(unidades, porId);
    aplicarLuz();
    const i = Math.min(cuadros.length - 1, Math.floor(t));
    if (i !== cuadroPrevio) {
      if (i === cuadroPrevio + 1) {
        const nuevos = (cuadros[i].combates || []).filter(esNuevo);
        for (const c of nuevos) combate(c, porId);
        mostrarNovedades(i, nuevos);
        if (presentacion) planoPresentacion(nuevos);
      }
      cuadroPrevio = i;
      $("hora").textContent = cuadros[i].hora;
      const m = cuadros[i].marcador || {};
      $("pts-azul").textContent = (m.azul || {}).total ?? 0;
      $("pts-rojo").textContent = (m.rojo || {}).total ?? 0;
    }
    barra.value = String(t);
  }

  // ---------------------------------------------------------------- luz segun la hora y el clima
  const ICONO_CLIMA = { despejado: "☀", nublado: "☁", lluvia: "🌧", tormenta: "⛈" };
  const NOMBRE_CLIMA = { despejado: "Despejado", nublado: "Nublado", lluvia: "Lluvia", tormenta: "Tormenta" };
  let claveLuz = "", luzActual = null, climaForzado = null;  // climaForzado: solo para las pruebas
  /** Hora del instante t (interpolada entre los dos cuadros) o null si los cuadros no tienen hora. */
  function horaEn() {
    const i = Math.min(cuadros.length - 1, Math.floor(t)), k = t - i;
    const c0 = cuadros[i], c1 = cuadros[Math.min(cuadros.length - 1, i + 1)];
    if (!c0.hora) return null;
    const m0 = L.minutosDe(c0.hora);
    let m1 = c1.hora ? L.minutosDe(c1.hora) : m0;
    if (m1 < m0) m1 += 1440;
    const m = Math.round(m0 + (m1 - m0) * k) % 1440;
    return `${String(Math.floor(m / 60)).padStart(2, "0")}:${String(m % 60).padStart(2, "0")}`;
  }
  function aplicarLuz() {
    const c0 = cuadros[Math.min(cuadros.length - 1, Math.floor(t))];
    const hora = horaEn(), estado = climaForzado || c0.clima || "despejado";
    const clave = `${hora}|${estado}`;
    if (clave === claveLuz) return;
    claveLuz = clave;
    const luz = L.luzPara(hora || "12:00", estado);
    luzActual = luz;
    hemi.intensity = luz.ambiente;
    hemi.color.setHex(luz.noche ? 0x9fb3d8 : 0xffffff);
    hemi.groundColor.setHex(luz.noche ? 0x1a2030 : 0x445566);
    // de noche alumbra la luna (alta, azulada) para que el terreno se siga viendo
    sol.intensity = luz.noche ? 0.45 : luz.sol;
    sol.color.setHex(luz.noche ? 0xb4c6ee : luz.colorSol);
    const el = ((luz.noche ? 55 : Math.max(luz.elevacion, 3)) * Math.PI) / 180, az = ((luz.noche ? 200 : luz.azimut) * Math.PI) / 180;
    sol.position.set(Math.sin(az) * Math.cos(el) * lado, Math.sin(el) * lado, -Math.cos(az) * Math.cos(el) * lado);
    escena.background.setHex(luz.cielo);
    escena.fog.color.setHex(luz.cielo);
    escena.fog.near = lado * 1.2 * (1 - 0.8 * luz.niebla);
    escena.fog.far = lado * 3.5 * (1 - 0.6 * luz.niebla);
    clima.aplicar(luz);
    const icono = luz.noche && estado === "despejado" ? "🌙" : ICONO_CLIMA[estado] || "";
    $("clima").textContent = `${icono} ${NOMBRE_CLIMA[estado] || estado}${luz.noche ? " · noche" : ""}`;
    if (hora) $("hora").textContent = hora;
  }

  // ---------------------------------------------------------------- seguir una unidad
  let seguido = null, vuelo = null;
  function seguir(id) {
    const o = objetos.get(id);
    if (!o) return;
    terminarPresentacion();
    seguido = id;
    const dir = camara.position.clone().sub(controles.target).normalize();
    const dist = Math.min(camara.position.distanceTo(controles.target), Math.max(35, 22 * escala));
    vuelo = { inicio: performance.now(), t0: controles.target.clone(), c0: camara.position.clone(), dist, dir };
    const u = L.unidadesEn(cuadros, t).find((x) => x.id === id) || o.u;
    dibujarRutaSeguido(u);
    ajustarPaneles();
    $("ficha").hidden = false;
    llenarFicha(u);
  }
  function soltar() {
    alternarDetras(false);
    seguido = null;
    vuelo = null;
    $("ficha").hidden = true;
    vaciar(rutaSeguido);
  }
  const ESTADOS = { activa: "Operativa", destruida: "Destruida", averiada: "Averiada", retirada: "Retirada" };
  function llenarFicha(u) {
    if (!u) return;
    const f = fichas[u.id] || {};
    $("ficha-nombre").textContent = u.nombre;
    $("ficha-nombre").style.color = u.bando === "azul" ? "#93c5fd" : u.bando === "rojo" ? "#fca5a5" : "#e6edf3";
    $("ficha-tipo").textContent = `${f.tipo_nombre || u.clase || u.tipo} · bando ${u.bando}`;
    const fuerza = Math.max(0, Math.min(100, Math.round(u.fuerza ?? 0)));
    const filas = [["Fuerza", `${fuerza} %`], ["Estado", ESTADOS[u.estado] || u.estado || "—"]];
    if (u.tipo === "aerea" && f.aeronaves > 1) filas.push(["Aeronaves", String(f.aeronaves)]);
    if (f.velocidad_kmh) filas.push(["Velocidad", `${f.velocidad_kmh} km/h`]);
    if (f.alcance_km) filas.push(["Alcance de armas", `${f.alcance_km} km`]);
    if (f.deteccion_km) filas.push(["Detección", `${f.deteccion_km} km`]);
    const ms = L.misionesDe(misiones, u.id);
    if (ms.length) filas.push(["Misión", ms.map((m) => `${m.rol_nombre}${m.nombre ? ` (${m.nombre})` : ""}`).join("; ")]);
    filas.push(["Posición", `${u.lat.toFixed(3)}, ${u.lon.toFixed(3)}`]);
    const dl = $("ficha-datos");
    dl.textContent = "";
    for (const [k, v] of filas) {
      const dt = document.createElement("dt"), dd = document.createElement("dd");
      dt.textContent = k;
      dd.textContent = v;
      if (k === "Fuerza") {
        const b = document.createElement("div"), sp = document.createElement("span");
        b.className = "barra-fuerza";
        sp.style.width = `${fuerza}%`;
        sp.style.background = fuerza > 60 ? "#3fb950" : fuerza > 30 ? "#d29922" : "#f85149";
        b.appendChild(sp);
        dd.appendChild(b);
      }
      dl.append(dt, dd);
    }
  }
  /** Unidad mas cercana al punto de la pantalla (a menos de 18 px de su modelo o de su nombre). */
  function unidadEnPantalla(x, y) {
    const r = render.domElement.getBoundingClientRect();
    let mejor = null, dmin = 18;
    const v = new THREE.Vector3();
    for (const [id, o] of objetos) {
      if (!o.g.visible || o.destruida) continue;
      for (const local of [new THREE.Vector3(), o.rotulo.visible ? o.rotulo.position : null]) {
        if (!local) continue;
        v.copy(local).add(o.g.position).project(camara);
        if (v.z > 1) continue;
        const d = Math.hypot(((v.x + 1) / 2) * r.width + r.left - x, ((1 - v.y) / 2) * r.height + r.top - y);
        if (d < dmin) { dmin = d; mejor = id; }
      }
    }
    return mejor;
  }
  let abajo = null;
  render.domElement.addEventListener("pointerdown", (e) => {
    abajo = [e.clientX, e.clientY];
    terminarPresentacion();  // el usuario toma la camara
  });
  render.domElement.addEventListener("wheel", () => terminarPresentacion(), { passive: true });
  render.domElement.addEventListener("pointerup", (e) => {
    if (!abajo || e.button !== 0 || Math.hypot(e.clientX - abajo[0], e.clientY - abajo[1]) > 5) return;
    const id = unidadEnPantalla(e.clientX, e.clientY);
    if (id != null) seguir(id);
  });
  $("btn-soltar").addEventListener("click", soltar);
  window.addEventListener("keydown", (e) => {
    if (e.key === "Escape") {
      soltar();
      terminarPresentacion();
    }
  });

  function moverCamaraSeguido(ahora, dt) {
    if (seguido == null) return;
    const o = objetos.get(seguido);
    if (!o || !o.g.visible) return;
    const p = o.g.position;
    if (detras && !vuelo) return camaraDetras(o, dt);
    if (vuelo) {
      const k = Math.min(1, (ahora - vuelo.inicio) / 1200);
      const e = k < 0.5 ? 2 * k * k : 1 - Math.pow(-2 * k + 2, 2) / 2;
      controles.target.lerpVectors(vuelo.t0, p, e);
      camara.position.lerpVectors(vuelo.c0, p.clone().add(vuelo.dir.clone().multiplyScalar(vuelo.dist)), e);
      if (k >= 1) vuelo = null;
      return;
    }
    const delta = p.clone().sub(controles.target);
    controles.target.add(delta);
    camara.position.add(delta);
  }

  // ---------------------------------------------------------------- grabar en video
  let grabador = null;
  const ultimasNovedades = [];
  function tipoVideo() {
    const tipos = ["video/mp4;codecs=avc1.640028", "video/mp4;codecs=avc1", "video/mp4", "video/webm;codecs=vp9", "video/webm"];
    return window.MediaRecorder ? tipos.find((x) => MediaRecorder.isTypeSupported(x)) || null : null;
  }
  function grabar() {
    if (grabador) return grabador.terminar();
    const tipo = tipoVideo();
    if (!tipo) {
      aviso("Este navegador no puede grabar video.");
      setTimeout(() => aviso(""), 3000);
      return;
    }
    const fuente = render.domElement;
    const lienzo = document.createElement("canvas");
    const k = Math.min(1, 1920 / fuente.width);
    lienzo.width = Math.round(fuente.width * k) & ~1;
    lienzo.height = Math.round(fuente.height * k) & ~1;
    const rec = new MediaRecorder(lienzo.captureStream(30), { mimeType: tipo, videoBitsPerSecond: 12e6 });
    const trozos = [];
    rec.ondataavailable = (e) => { if (e.data.size) trozos.push(e.data); };
    rec.onstop = () => {
      const blob = new Blob(trozos, { type: tipo.split(";")[0] });
      const a = document.createElement("a");
      a.href = URL.createObjectURL(blob);
      const nombre = (rep.escenario.nombre || "ejercicio").replace(/[^\p{L}\p{N}-]+/gu, "_");
      a.download = `Repeticion_3D_${nombre}.${tipo.includes("mp4") ? "mp4" : "webm"}`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      setTimeout(() => URL.revokeObjectURL(a.href), 60000);
    };
    grabador = {
      rec, lienzo, g: lienzo.getContext("2d"), fin: null,
      terminar() {
        if (rec.state !== "inactive") rec.stop();
        grabador = null;
        $("btn-grabar").classList.remove("grabando");
        $("btn-grabar").textContent = "⏺ Grabar video";
      },
    };
    $("btn-grabar").classList.add("grabando");
    $("btn-grabar").textContent = "⏹ Detener grabación";
    ultimasNovedades.length = 0;
    irA(0);
    jugando = true;
    $("btn-play").textContent = "⏸ Pausa";
    rec.start(1000);
  }
  /** Copia la escena al lienzo del video y le dibuja encima la hora, el marcador, el clima y las ultimas novedades. */
  function componer(ahora) {
    const { g, lienzo } = grabador;
    const W = lienzo.width, H = lienzo.height, s = H / 1080;
    g.drawImage(render.domElement, 0, 0, W, H);
    const caja = (x, y, w, h) => {
      g.fillStyle = "rgba(13,17,23,.82)";
      g.beginPath();
      g.roundRect(x, y, w, h, 10 * s);
      g.fill();
    };
    g.textBaseline = "middle";
    const titulo = rep.escenario.nombre || "";
    g.font = `600 ${30 * s}px Segoe UI, sans-serif`;
    const anchoTit = g.measureText(titulo).width;
    g.font = `500 ${24 * s}px Segoe UI, sans-serif`;
    const anchoClima = g.measureText($("clima").textContent).width;
    caja(24 * s, 24 * s, anchoTit + anchoClima + 480 * s, 64 * s);
    g.fillStyle = "#e6edf3";
    g.font = `600 ${30 * s}px Segoe UI, sans-serif`;
    g.fillText(titulo, 44 * s, 56 * s);
    let x = 44 * s + anchoTit + 28 * s;
    g.font = `700 ${36 * s}px Segoe UI, sans-serif`;
    g.fillText($("hora").textContent, x, 56 * s);
    x += 120 * s;
    g.font = `600 ${28 * s}px Segoe UI, sans-serif`;
    g.fillStyle = "#60a5fa";
    const az = `AZUL ${$("pts-azul").textContent}`;
    g.fillText(az, x, 56 * s);
    x += g.measureText(az).width + 22 * s;
    g.fillStyle = "#f87171";
    const ro = `ROJO ${$("pts-rojo").textContent}`;
    g.fillText(ro, x, 56 * s);
    x += g.measureText(ro).width + 22 * s;
    g.fillStyle = "#c9d1d9";
    g.font = `500 ${24 * s}px Segoe UI, sans-serif`;
    g.fillText($("clima").textContent, x, 56 * s);
    if (ultimasNovedades.length) {
      g.font = `500 ${21 * s}px Segoe UI, sans-serif`;
      const lineas = ultimasNovedades.slice(0, 4);
      const ancho = Math.min(W * 0.5, Math.max(...lineas.map((l) => g.measureText(l).width)) + 36 * s);
      const alto = lineas.length * 32 * s + 20 * s;
      caja(W - ancho - 24 * s, H - alto - 56 * s, ancho, alto);
      g.fillStyle = "#e6edf3";
      lineas.forEach((l, k) => g.fillText(l, W - ancho - 6 * s, H - alto - 56 * s + 26 * s + k * 32 * s, ancho - 36 * s));
    }
    g.font = `500 ${16 * s}px Segoe UI, sans-serif`;
    g.fillStyle = "rgba(230,237,243,.85)";
    g.fillText($("atribucion").textContent, 24 * s, H - 24 * s);
    if (!jugando && grabador.fin == null) grabador.fin = ahora + 2500;  // al terminar deja ver las ultimas explosiones
    if (grabador.fin != null && ahora >= grabador.fin) grabador.terminar();
  }

  // ---------------------------------------------------------------- objetivos en el terreno
  const GEO_CIRCULO = new THREE.BufferGeometry().setFromPoints(
    Array.from({ length: 72 }, (_, k) => new THREE.Vector3(Math.cos((k / 72) * Math.PI * 2), 0, Math.sin((k / 72) * Math.PI * 2))));
  const GEO_POSTE = new THREE.CylinderGeometry(1, 1, 1, 6).translate(0, 0.5, 0);
  const GEO_ROMBO = new THREE.OctahedronGeometry(1);
  const COLOR_OBJETIVO = { cumplido: 0x3fb950, fallido: 0x6b7280 };
  const objetivos3d = objetivosDatos.map((o) => {
    const g = new THREE.Group();
    const anillo = new THREE.LineLoop(GEO_CIRCULO, new THREE.LineBasicMaterial({ transparent: true, opacity: 0.85 }));
    const r = Math.max(1.5, o.radio_km || 3);
    anillo.scale.set(r, 1, r);
    anillo.position.y = 0.2;
    const poste = new THREE.Mesh(GEO_POSTE, new THREE.MeshBasicMaterial({ transparent: true, opacity: 0.8 }));
    const rombo = new THREE.Mesh(GEO_ROMBO, new THREE.MeshBasicMaterial());
    g.add(anillo, poste, rombo);
    g.visible = false;
    escena.add(g);
    return { o, g, anillo, poste, rombo, rotulo: null, estado: null };
  });
  /** Colores y rotulo de un objetivo segun su estado: del bando (pendiente), verde (cumplido) o gris (fallido). */
  function pintarObjetivo(x, estado) {
    x.estado = estado;
    const color = COLOR_OBJETIVO[estado] ?? L.colorBando(x.o.bando);
    for (const m of [x.anillo.material, x.poste.material, x.rombo.material]) m.color.setHex(color);
    if (x.rotulo) {
      x.g.remove(x.rotulo);
      x.rotulo.material.map.dispose();
      x.rotulo.material.dispose();
    }
    const signo = estado === "cumplido" ? "✓" : estado === "fallido" ? "✗" : "◎";
    const tono = estado === "cumplido" ? "#7ee787" : estado === "fallido" ? "#9ca3af" : x.o.bando === "azul" ? "#93c5fd" : "#fca5a5";
    x.rotulo = etiqueta(`${signo} ${x.o.nombre} · ${x.o.puntos} pts`, tono);
    x.g.add(x.rotulo);
  }
  function actualizarObjetivos(porId) {
    const cuadro = cuadros[Math.min(cuadros.length - 1, Math.floor(t))];
    const ver = $("objetivos").checked;
    for (const x of objetivos3d) {
      const u = x.o.unidad_id != null ? porId.get(x.o.unidad_id) : null;  // objetivo = batir una unidad: la sigue
      const lat = u ? u.lat : x.o.lat, lon = u ? u.lon : x.o.lon;
      if (lat == null || lon == null || !ver) { x.g.visible = false; continue; }
      const q = L.proyectar(lat, lon, lim);
      x.g.position.set(q.x, u && u.tipo === "naval" ? 0 : alturaKm(lat, lon), q.z);
      x.g.visible = true;
      const estado = L.estadoObjetivo(x.o, cuadro);
      if (estado !== x.estado) pintarObjetivo(x, estado);
    }
  }
  function ajustarObjetivos(ahora) {
    for (const x of objetivos3d) {
      if (!x.g.visible || !x.rotulo) continue;
      const d = camara.position.distanceTo(x.g.position), f = factorEn(x.g.position);
      const alto = 7 * escala * f;
      x.poste.scale.set(0.07 * escala * f, alto, 0.07 * escala * f);
      x.rombo.scale.setScalar(0.55 * escala * f);
      x.rombo.position.y = alto;
      x.rombo.rotation.y = ahora / 1000;  // gira despacio para llamar la atencion
      const h = d * 0.02;
      x.rotulo.scale.set(x.rotulo.userData.relacion * h, h, 1);
      x.rotulo.position.y = alto + 0.6 * escala * f + h * 0.7;
    }
  }

  // ---------------------------------------------------------------- detecciones de radar
  const MAX_DETECCIONES = 600;
  const geoDet = new THREE.BufferGeometry();
  geoDet.setAttribute("position", new THREE.BufferAttribute(new Float32Array(MAX_DETECCIONES * 6), 3));
  geoDet.setAttribute("color", new THREE.BufferAttribute(new Float32Array(MAX_DETECCIONES * 6), 3));
  const lineasDet = new THREE.LineSegments(geoDet, new THREE.LineBasicMaterial({ vertexColors: true, transparent: true, opacity: 0.55, depthWrite: false }));
  lineasDet.frustumCulled = false;
  lineasDet.visible = false;
  escena.add(lineasDet);
  let nDetecciones = 0;
  let deteccionesReales = false;
  /** Lineas de cada sensor a los enemigos que detecta: las guardadas en el cuadro (quien detectaba a quien de
   * verdad) o, en ejercicios anteriores, las estimadas por alcance (radares contra aeronaves enemigas). */
  function actualizarDetecciones(unidades, porId) {
    lineasDet.visible = $("detecciones").checked;
    nDetecciones = 0;
    if (!lineasDet.visible) return;
    const pos = geoDet.attributes.position, col = geoDet.attributes.color;
    const c = new THREE.Color();
    let k = 0;
    const cuadro = cuadros[Math.min(cuadros.length - 1, Math.floor(t))];
    const reales = L.deteccionesDelCuadro(cuadro, porId);
    deteccionesReales = reales !== null;
    for (const p of reales || L.detecciones(unidades, fichas)) {
      if (k >= MAX_DETECCIONES) break;
      const a = objetos.get(p.sensor.id), b = objetos.get(p.blanco.id);
      if (!a || !b || !a.g.visible || !b.g.visible) continue;
      c.setHex(p.sensor.bando === "azul" ? 0x93c5fd : 0xfca5a5);
      pos.setXYZ(2 * k, a.g.position.x, a.g.position.y + 0.5, a.g.position.z);
      pos.setXYZ(2 * k + 1, b.g.position.x, b.g.position.y, b.g.position.z);
      col.setXYZ(2 * k, c.r, c.g, c.b);
      col.setXYZ(2 * k + 1, c.r, c.g, c.b);
      k++;
    }
    pos.needsUpdate = true;
    col.needsUpdate = true;
    geoDet.setDrawRange(0, 2 * k);
    nDetecciones = k;
  }

  // ---------------------------------------------------------------- marcas en la barra de tiempo
  let marcas = [];
  function dibujarMarcas() {
    marcas = L.marcasDeTiempo(cuadros);
    const caja = $("marcas");
    caja.textContent = "";
    const n = Math.max(1, cuadros.length - 1);
    for (const m of marcas) {
      const b = document.createElement("button");
      b.type = "button";
      b.className = `marca ${m.tipo}${m.bando ? ` ${m.bando}` : ""}`;
      b.style.left = `${(m.t / n) * 100}%`;
      b.title = m.texto;
      b.setAttribute("aria-label", m.texto);
      b.addEventListener("click", () => {  // un poco antes, para ver como pasa
        detenerVivo();
        irA(Math.max(0, m.t - 0.6));
        if (!jugando) alternarJuego();
      });
      caja.appendChild(b);
    }
  }

  // ---------------------------------------------------------------- modo presentacion
  let presentacion = null;
  /** Centro de un grupo de combates: donde estan ahora sus unidades (o el lugar del combate). */
  function centroDeGrupo(g) {
    const pts = g.ids.map((uid) => objetos.get(uid)).filter((o) => o && o.g.visible).map((o) => o.g.position);
    if (pts.length) return pts.reduce((s, p) => s.add(p), new THREE.Vector3()).multiplyScalar(1 / pts.length);
    const q = L.proyectar(g.lat, g.lon, lim);
    return new THREE.Vector3(q.x, alturaKm(g.lat, g.lon) + ALTURA_AVION_KM / 2, q.z);
  }
  function vistaAmplia() {
    const vivas = [...objetos.values()].filter((o) => o.g.visible && !o.destruida);
    const c = vivas.length ? vivas.reduce((s, o) => s.add(o.g.position), new THREE.Vector3()).multiplyScalar(1 / vivas.length) : new THREE.Vector3();
    return { centro: c, dist: lado * 0.7, amplia: true };
  }
  function iniciarPresentacion() {
    soltar();
    const ahora = performance.now();
    presentacion = {
      centro: controles.target.clone(), dist: camara.position.distanceTo(controles.target),
      ang: Math.atan2(camara.position.x - controles.target.x, camara.position.z - controles.target.z),
      meta: null, cambio: 0, ultimoCombate: ahora,
    };
    controles.enabled = false;
    $("btn-presentacion").classList.add("activo");
    $("btn-presentacion").textContent = "⏹ Terminar presentación";
    if (!enVivo && !jugando) {
      $("velocidad").value = "1";
      alternarJuego();
    }
  }
  function terminarPresentacion() {
    if (!presentacion) return;
    presentacion = null;
    controles.enabled = !detras;
    $("btn-presentacion").classList.remove("activo");
    $("btn-presentacion").textContent = "🎬 Presentación";
  }
  /** Con los combates de un cuadro nuevo, elige a donde va la camara: el grupo con mas daño, sin cambiar de plano
   * antes de unos segundos y buscando otro lugar si el mismo se repite mucho. */
  function planoPresentacion(combates) {
    const ahora = performance.now();
    const grupos = L.agruparCombates(combates);
    if (!grupos.length) return;
    presentacion.ultimoCombate = ahora;
    const m = presentacion.meta;
    if (m && !m.amplia && ahora - presentacion.cambio < 4500) return;
    let g = grupos[0];
    if (m && !m.amplia && grupos.length > 1 && ahora - presentacion.cambio > 9000 && L.distanciaKm(m, g) < 25) g = grupos[1];
    presentacion.meta = { centro: centroDeGrupo(g), dist: Math.min(140, Math.max(35, g.extensionKm * 2.5 + 30)), lat: g.lat, lon: g.lon, ids: g.ids };
    presentacion.cambio = ahora;
  }
  function moverCamaraPresentacion(dt, ahora) {
    if (!presentacion) return;
    if (!presentacion.meta || (!presentacion.meta.amplia && ahora - presentacion.ultimoCombate > 8000)) presentacion.meta = vistaAmplia();
    const m = presentacion.meta;
    if (m.ids) m.centro.lerp(centroDeGrupo(m), 0.08);  // acompaña a las unidades que se mueven
    const k = 1 - Math.exp(-dt * 1.1);
    presentacion.centro.lerp(m.centro, k);
    presentacion.dist += (m.dist - presentacion.dist) * k;
    presentacion.ang += dt * 0.1;  // gira despacio alrededor
    const polar = 0.95;  // ~54 grados desde la vertical
    controles.target.copy(presentacion.centro);
    camara.position.set(
      presentacion.centro.x + presentacion.dist * Math.sin(polar) * Math.sin(presentacion.ang),
      presentacion.centro.y + presentacion.dist * Math.cos(polar),
      presentacion.centro.z + presentacion.dist * Math.sin(polar) * Math.cos(presentacion.ang));
  }

  // ---------------------------------------------------------------- camara detras de la unidad seguida
  let detras = false;
  function alternarDetras(valor = !detras) {
    detras = !!valor && seguido != null;
    controles.enabled = !detras && !presentacion;
    $("btn-detras").textContent = detras ? "🎥 Vista libre" : "🎥 Ver desde atrás";
  }
  /** Coloca la camara detras de la unidad, un poco por encima, mirando hacia donde va. */
  function camaraDetras(o, dt) {
    const r = o.rumbo || 0;
    const dir = new THREE.Vector3(Math.sin(r), 0, -Math.cos(r));
    const tamano = Math.max(0.4, o.malla.alto * o.malla.g.scale.x);
    const deseada = o.g.position.clone().addScaledVector(dir, -tamano * 5).add(new THREE.Vector3(0, tamano * 1.6, 0));
    const mira = o.g.position.clone().addScaledVector(dir, tamano * 8);
    const k = 1 - Math.exp(-dt * 3);
    camara.position.lerp(deseada, k);
    controles.target.lerp(mira, k);
  }

  // ---------------------------------------------------------------- en vivo (director y observadores)
  const SONDEO_MS = 4000;
  let enVivo = false, sondeo = null;
  let nReales = cuadros.filter((c) => !c.vivo).length;
  if (rep.escenario.estado !== "finalizado") document.body.classList.add("puede-vivo");
  const simDe = (c) => (c && c.sim_segundos != null ? c.sim_segundos : null);
  /** Segundos simulados del instante x (indice de cuadro con decimales) y al reves. */
  function simEn(x) {
    const i = Math.min(cuadros.length - 1, Math.floor(x)), k = x - i;
    const a = simDe(cuadros[i]) ?? i, b = simDe(cuadros[Math.min(cuadros.length - 1, i + 1)]) ?? a;
    return a + (b - a) * k;
  }
  function tDeSim(s) {
    for (let i = 0; i < cuadros.length - 1; i++) {
      const a = simDe(cuadros[i]), b = simDe(cuadros[i + 1]);
      if (a != null && b != null && s >= a && s <= b) return i + (b > a ? (s - a) / (b - a) : 0);
    }
    return cuadros.length - 1;
  }
  /** Trae donde esta cada unidad ahora (un cuadro provisorio mas) y, cuando el servidor guardo fotogramas nuevos,
   * cambia los provisorios por los guardados. */
  async function refrescarVivo() {
    if (!enVivo) return;
    try {
      const desde = simDe(cuadros[cuadros.length - 1]);
      const r = await json(`/api/escenarios/${id}/aar/replay/ahora${desde != null ? `?desde=${desde}` : ""}`);
      if (!enVivo) return;
      const ultimoReal = nReales > 0 ? simDe(cuadros[nReales - 1]) : null;  // sin fotogramas guardados todavia: null
      const cada = rep.escenario.segundos_por_cuadro || 300;  // cada cuanto guarda fotogramas el servidor
      if (simDe(r.cuadro) != null && simDe(r.cuadro) >= (ultimoReal ?? 0) + cada) {
        const nuevo = await json(`/api/escenarios/${id}/aar/replay`);
        const turnos = nuevo.turnos || [];
        if (turnos.length > nReales) {
          const sim = simEn(t);
          cuadros.splice(0, cuadros.length, ...turnos);
          nReales = turnos.length;
          Object.assign(fichas, nuevo.fichas || {});
          misiones.splice(0, misiones.length, ...(nuevo.misiones || []));
          for (const o of nuevo.objetivos || []) {
            const x = objetivos3d.find((y) => y.o.id === o.id);
            if (x) Object.assign(x.o, o);
          }
          t = tDeSim(sim);
          cuadroPrevio = Math.floor(t);
        }
      }
      if (simDe(r.cuadro) > (simDe(cuadros[cuadros.length - 1]) ?? -1)) cuadros.push(r.cuadro);
      barra.max = String(cuadros.length - 1);
      dibujarMarcas();
      if (r.estado === "finalizado") {
        detenerVivo();
        document.body.classList.remove("puede-vivo");
        aviso("El ejercicio terminó. Ya se puede repetir completo.");
        setTimeout(() => aviso(""), 4000);
      }
    } catch (_) {
      /* sin conexion un momento: se reintenta en el proximo sondeo */
    }
  }
  function iniciarVivo() {
    if (enVivo) return;
    enVivo = true;
    jugando = false;
    $("btn-play").textContent = "▶ Reproducir";
    $("btn-vivo").classList.add("activo");
    $("btn-vivo").textContent = "● En vivo (activo)";
    $("insignia-vivo").hidden = false;
    t = cuadros.length - 1;
    cuadroPrevio = Math.floor(t);
    actualizar();
    refrescarVivo();
    sondeo = setInterval(refrescarVivo, SONDEO_MS);
  }
  function detenerVivo() {
    if (!enVivo) return;
    enVivo = false;
    clearInterval(sondeo);
    $("btn-vivo").classList.remove("activo");
    $("btn-vivo").textContent = "● En vivo";
    $("insignia-vivo").hidden = true;
  }

  // ---------------------------------------------------------------- calidad de la imagen
  let modoCalidad = "auto";
  try { modoCalidad = localStorage.getItem("replay3d.calidad") || "auto"; } catch (_) { /* sin almacenamiento */ }
  let nivelCalidad = modoCalidad === "auto" ? L.calidadInicial(navigator.userAgent, navigator.hardwareConcurrency) : modoCalidad;
  function aplicarCalidad() {
    render.setPixelRatio(L.resolucionPara(nivelCalidad, window.devicePixelRatio));
    render.setSize(cont.clientWidth, cont.clientHeight);
    $("calidad").value = modoCalidad;
    $("calidad").options[0].textContent = `Calidad automática (${nivelCalidad})`;
  }
  aplicarCalidad();
  const medida = { n: 0, desde: performance.now(), fps: null };
  /** Cuenta los cuadros por segundo y, en automatico, baja la calidad si se ve entrecortado. */
  function medirFluidez(ahora) {
    if (!document.hasFocus()) {  // ventana en segundo plano: el navegador la frena y la medida no sirve
      medida.n = 0;
      medida.desde = ahora;
      return;
    }
    medida.n++;
    if (ahora - medida.desde < 3000) return;
    medida.fps = (medida.n * 1000) / (ahora - medida.desde);
    medida.n = 0;
    medida.desde = ahora;
    if (modoCalidad !== "auto" || grabador) return;
    const nuevo = L.calidadSegun(medida.fps, nivelCalidad);
    if (nuevo === nivelCalidad) return;
    nivelCalidad = nuevo;
    aplicarCalidad();
    aviso(`Se bajó la calidad de la imagen a «${nivelCalidad}» para que se vea fluido.`);
    setTimeout(() => aviso(""), 3000);
  }

  /** Las unidades y sus nombres se achican al acercar la camara (como los iconos de un mapa): de lejos se ven, de
   * cerca no tapan todo. 1 = tamaño en la vista general. */
  function ajustarTamanos() {
    for (const o of objetos.values()) {
      if (!o.g.visible) continue;
      const d = camara.position.distanceTo(o.g.position);
      const f = factorEn(o.g.position);
      o.malla.g.scale.setScalar(f);
      const h = d * 0.022;  // el nombre conserva su tamaño en pantalla (unos 11 px de alto)
      o.rotulo.scale.set(o.rotulo.userData.relacion * h, h, 1);
      o.rotulo.position.y = o.malla.alto * f + h * 0.7;
    }
  }

  /** Esconde los nombres que se enciman en pantalla (unidades y objetivos): quedan los de la unidad seguida, los
   * objetivos y las aeronaves primero. Se recalcula cada pocos cuadros (no hace falta en cada uno). */
  let cuentaDespeje = 0;
  function despejarRotulos3d() {
    if (++cuentaDespeje % 6) return;
    const r = render.domElement.getBoundingClientRect();
    const alto = 0.022 / (2 * Math.tan((camara.fov * Math.PI) / 360)) * r.height;  // alto en pixeles de un nombre
    const v = new THREE.Vector3();
    const cajas = [];
    const poner = (id, rotulo, base, prioridad) => {
      v.copy(rotulo.position).add(base).project(camara);
      if (v.z > 1 || Math.abs(v.x) > 1.2 || Math.abs(v.y) > 1.2) return;
      cajas.push({ id, x: ((v.x + 1) / 2) * r.width, y: ((1 - v.y) / 2) * r.height, w: rotulo.userData.relacion * alto, h: alto, prioridad, rotulo });
    };
    for (const [id, o] of objetos) {
      if (!o.g.visible || !o.rotuloQuiere) continue;
      poner(`u${id}`, o.rotulo, o.g.position, id === seguido ? 4 : o.u.tipo === "aerea" ? 1 : 0);
    }
    for (const x of objetivos3d) if (x.g.visible && x.rotulo) poner(`o${x.o.id}`, x.rotulo, x.g.position, 2);
    const tapados = L.rotulosTapados(cajas);
    for (const c of cajas) {
      const tapado = tapados.has(c.id);
      c.rotulo.visible = !tapado;
      if (c.id[0] === "u") objetos.get(Number(c.id.slice(1))).rotuloTapado = tapado;
    }
  }

  function cuadroAnimado(ahora) {
    const dt = Math.min(0.5, (ahora - ultimo) / 1000);
    ultimo = ahora;
    medirFluidez(ahora);
    if (enVivo) {  // en vivo: avanza hasta el ultimo cuadro (un sondeo por cuadro; mas rapido si quedo atras)
      const fin = cuadros.length - 1;
      if (t < fin) {
        t = Math.min(fin, t + (dt / (SONDEO_MS / 1000)) * Math.max(1, fin - t));
        actualizar();
      }
    } else if (jugando) {
      t = Math.min(cuadros.length - 1, t + dt * Number($("velocidad").value) / duracion);
      if (t >= cuadros.length - 1) { jugando = false; $("btn-play").textContent = "▶ Reproducir"; }
      actualizar();
    }
    disparos.actualizar(ahora);
    const cerca = Math.min(1, Math.max(0, (camara.position.distanceTo(controles.target) - lado * 0.12) / (lado * 0.6)));
    for (const cu of cupulas.values()) if (cu && cu.g.visible) cu.actualizar(ahora, cerca);
    moverCamaraSeguido(ahora, dt);
    moverCamaraPresentacion(dt, ahora);
    if (controles.enabled) controles.update();
    ajustarTamanos();
    ajustarObjetivos(ahora);
    despejarRotulos3d();
    const rayo = clima.actualizar(ahora, controles.target, Math.min(220, Math.max(6, camara.position.distanceTo(controles.target) * 0.9)));
    if (luzActual) hemi.intensity = luzActual.ambiente + rayo;
    render.render(escena, camara);
    if (grabador) componer(ahora);
    requestAnimationFrame(cuadroAnimado);
  }

  /** Salta al instante `nuevo` sin repetir los combates del medio. */
  function irA(nuevo) {
    t = nuevo;
    cuadroPrevio = Math.floor(t) - 1;
    for (const o of objetos.values()) o.puntos = [];
    disparos.limpiar();
    mostrados.clear();
    $("lista-novedades").textContent = "";
    ultimasNovedades.length = 0;
    actualizar();
  }
  function alternarJuego() {
    detenerVivo();
    if (t >= cuadros.length - 1) irA(0);
    jugando = !jugando;
    $("btn-play").textContent = jugando ? "⏸ Pausa" : "▶ Reproducir";
  }
  $("btn-play").addEventListener("click", alternarJuego);
  barra.addEventListener("input", () => {
    detenerVivo();
    irA(Number(barra.value));
  });
  $("objetivos").addEventListener("change", actualizar);
  $("detecciones").addEventListener("change", actualizar);
  $("btn-presentacion").addEventListener("click", () => (presentacion ? terminarPresentacion() : iniciarPresentacion()));
  $("btn-detras").addEventListener("click", () => alternarDetras());
  $("btn-vivo").addEventListener("click", () => (enVivo ? detenerVivo() : iniciarVivo()));
  $("calidad").addEventListener("change", () => {
    modoCalidad = $("calidad").value;
    try { localStorage.setItem("replay3d.calidad", modoCalidad); } catch (_) { /* sin almacenamiento */ }
    nivelCalidad = modoCalidad === "auto" ? L.calidadInicial(navigator.userAgent, navigator.hardwareConcurrency) : modoCalidad;
    aplicarCalidad();
  });
  $("nombres").addEventListener("change", actualizar);
  $("alcances").addEventListener("change", actualizar);
  $("rutas").addEventListener("change", mostrarRutas);
  $("btn-grabar").addEventListener("click", grabar);
  $("btn-vista").addEventListener("click", vistaGeneral);
  // panel de novedades: se oculta y se muestra con el boton (o la × del panel); se recuerda la eleccion
  function verNovedades(ver) {
    document.body.classList.toggle("sin-novedades", !ver);
    $("btn-novedades").textContent = ver ? "Ocultar novedades" : "Novedades";
    try { localStorage.setItem("replay3d.novedades", ver ? "1" : "0"); } catch (_) { /* sin almacenamiento */ }
  }
  let elegido = null;
  try { elegido = localStorage.getItem("replay3d.novedades"); } catch (_) { /* sin almacenamiento */ }
  verNovedades(elegido ? elegido === "1" : window.innerWidth >= 1100);
  $("btn-novedades").addEventListener("click", () => verNovedades(document.body.classList.contains("sin-novedades")));
  $("cerrar-novedades").addEventListener("click", () => verNovedades(false));
  /** Los paneles de la izquierda y la derecha empiezan debajo de la cabecera (que puede ocupar dos lineas). */
  function ajustarPaneles() {
    const y = `${Math.round($("cabecera").getBoundingClientRect().bottom + 8)}px`;
    $("novedades").style.top = y;
    $("ficha").style.top = y;
  }
  ajustarPaneles();
  window.addEventListener("resize", ajustarPaneles);
  window.addEventListener("resize", () => {
    camara.aspect = cont.clientWidth / cont.clientHeight;
    camara.updateProjectionMatrix();
    render.setSize(cont.clientWidth, cont.clientHeight);
    dibujarMarcas();
  });
  dibujarMarcas();
  actualizar();
  aviso("");
  if (pideVivo && rep.escenario.estado !== "finalizado") iniciarVivo();
  window.__replay3d = { cuadros: cuadros.length, unidades: objetos.size, foto: !!foto, celdas, seguir, soltar, irA,
    iniciarPresentacion, terminarPresentacion, alternarDetras, iniciarVivo, detenerVivo,
    extra: () => ({ marcas: marcas.length, objetivos: objetivos3d.filter((x) => x.g.visible).length, detecciones: nDetecciones,
      presentacion: !!presentacion, detras, enVivo, deteccionesReales, cuadros: cuadros.length, calidad: nivelCalidad, fps: medida.fps }),
    forzarClima(c) { climaForzado = c; claveLuz = ""; aplicarLuz(); },
    estado: () => ({ seguido, disparos: disparos.vivos.length, cupulas: [...cupulas.values()].filter((c) => c && c.g.visible).length,
      rutas: rutasTodas.children.length, luz: luzActual, clima: $("clima").textContent, grabando: !!grabador, tipoVideo: tipoVideo() }),
    mirar(lat, lon, km, aire = false) {  // para las pruebas: acerca la camara a un punto (o a la altura de vuelo)
      const q = L.proyectar(lat, lon, lim), y = alturaKm(lat, lon) + (aire ? ALTURA_AVION_KM : 0);
      controles.target.set(q.x, y, q.z);
      camara.position.set(q.x + km * 0.6, y + km * 0.7, q.z + km * 0.8);
      controles.update();
    } };  // para las pruebas
  requestAnimationFrame(cuadroAnimado);
}

iniciar().catch((e) => aviso(`No se pudo abrir la repetición en 3D: ${e.message}`));
