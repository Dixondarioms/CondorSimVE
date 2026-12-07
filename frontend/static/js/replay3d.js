/* Repeticion del ejercicio en 3D (Cóndor): relieve del terreno (exagerado) con la foto satelital, unidades con su
 * modelo 3D que se mueven entre los cuadros del informe (uno cada 5 min simulados), aeronaves en altura con su estela,
 * disparos con su explosion, cupulas de alcance, luz segun la hora y el clima, seguimiento de una unidad con su ficha
 * y sus rutas, grabacion en video, marcas de los momentos clave en la barra, modo presentacion (camara automatica),
 * objetivos en el terreno, camara detras de la unidad, detecciones de radar, modo en vivo y calidad automatica.
 * three.js 0.170 (MIT) en /static/vendor/three/. Partes: replay3d_base.js (constantes, pedidos, foto satelital,
 * rotulos), replay3d_mallas.js (el modelo de cada unidad), replay3d_ficha.js (ficha de la unidad seguida),
 * replay3d_video.js (grabar), replay3d_efectos.js (disparos, cupulas, clima) y replay3d_logica.js (las cuentas). */
import * as THREE from "../vendor/three/three.module.min.js";
import { OrbitControls } from "../vendor/three/OrbitControls.js";
import { Disparos, crearCupula, Clima, ponerPuntos, humear } from "./replay3d_efectos.js";
import { L, $, EXAGERA, ALTURA_AVION_KM, LARGO_ESTELA, aviso, json, textura, etiqueta } from "./replay3d_base.js";
import { crearMallas, cargarModelos } from "./replay3d_mallas.js";
import { pintarFicha } from "./replay3d_ficha.js";
import { crearGrabador } from "./replay3d_video.js";
import { Cielo, Mar, crearRelieve, FotoDetalle, RelieveFino, FONDO_MAR_KM } from "./replay3d_entorno.js";

/** El terreno de contexto cubre este multiplo del area del ejercicio: llega hasta donde la bruma ya lo borra. */
const CONTEXTO = 4;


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
  const lim = L.encuadrar(L.limites(cuadros));  // sin tiras angostas: el area se ve como una region
  const tam = L.tamanoKm(lim);
  const lado = Math.max(tam.ancho, tam.alto);
  aviso("Armando el relieve y la foto satelital…");
  const celdas = Math.round(Math.min(200, Math.max(60, lado / 1.5)));
  const limGrande = L.ampliar(lim, CONTEXTO), tamGrande = L.tamanoKm(limGrande);
  const alturas = (l, n) => json(`/api/terreno/alturas?s=${l.s}&w=${l.w}&n=${l.n}&e=${l.e}&ancho=${n}&alto=${n}`);
  const [alt, altGrande, mapas] = await Promise.all([
    alturas(lim, celdas),
    alturas(limGrande, 120).catch(() => null),  // sin el contexto la escena igual funciona
    json("/api/terreno/mapas").then((d) => d.mapas).catch(() => []),
  ]);

  // ---------------------------------------------------------------- escena
  const cont = $("escena");
  // logarithmicDepthBuffer: con la camara lejos, la costa y el agua (metros de diferencia) no parpadean
  const render = new THREE.WebGLRenderer({ antialias: true, logarithmicDepthBuffer: true });
  render.setPixelRatio(Math.min(2, window.devicePixelRatio || 1));
  render.toneMapping = THREE.ACESFilmicToneMapping;  // luces y sombras con el tono de una foto, sin blancos quemados
  render.toneMappingExposure = 1.12;
  render.shadowMap.enabled = true;
  render.shadowMap.type = THREE.PCFSoftShadowMap;
  render.setSize(cont.clientWidth, cont.clientHeight);
  cont.appendChild(render.domElement);
  const escena = new THREE.Scene();
  escena.background = new THREE.Color(0x9cc3e6);
  escena.fog = new THREE.Fog(0x9cc3e6, lado * 0.9, lado * 2.5);  // la bruma borra el borde del terreno de contexto
  // plano cercano de 2 m: de muy cerca las aeronaves se ven a su tamaño real (el buffer logaritmico aguanta el rango)
  const camara = new THREE.PerspectiveCamera(50, cont.clientWidth / cont.clientHeight, 0.002, lado * 10);
  const controles = new OrbitControls(camara, render.domElement);
  controles.zoomToCursor = true;  // la rueda acerca hacia donde apunta el raton
  controles.maxPolarAngle = Math.PI * 0.47;
  controles.enableDamping = true;
  controles.maxDistance = lado * 1.9;  // mas lejos se veria el borde del mundo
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
  // sombras del relieve (las montanas, exageradas x3, dan sombra sobre los valles): cubren el area del ejercicio
  sol.castShadow = true;
  sol.shadow.mapSize.set(4096, 4096);
  Object.assign(sol.shadow.camera, { left: -lado * 0.75, right: lado * 0.75, top: lado * 0.75, bottom: -lado * 0.75, near: lado * 0.05, far: lado * 3 });
  sol.shadow.bias = -0.0004;
  sol.shadow.normalBias = (lado * 1.5) / 4096 * 1.5;
  escena.add(sol);
  const clima = new Clima(escena, tam);
  const cielo = new Cielo(escena, lado);
  const mar = new Mar(escena, lado);

  // relieve: el area del ejercicio con la foto mas detallada y, alrededor, el terreno de contexto hasta el horizonte
  const anchoFoto = Math.min(4096, render.capabilities.maxTextureSize || 2048);
  const [foto, fotoGrande] = await Promise.all([
    textura(lim, mapas, tam, anchoFoto),
    altGrande ? textura(limGrande, mapas, tamGrande, 2048).catch(() => null) : null,
  ]);
  const terreno = crearRelieve(alt, tam, foto && foto.tex);
  escena.add(terreno);
  const mallasRelieve = [terreno];  // se estiran en altura segun la exageracion elegida (ver aplicarExagera)
  const detalle = new FotoDetalle();  // la foto mas fina del sector que se mira (ver pedirDetalle)
  detalle.aplicarA(terreno.material, { hueco: true });  // donde esta el relieve fino, la malla general no se dibuja
  // relieve fino del sector que se mira (ver pedirRelieve): la malla general, en km de escena, para empalmar con ella
  const kmDeAltura = (h) => (h <= 0 ? -FONDO_MAR_KM : (h / 1000) * EXAGERA);
  const relieveFino = new RelieveFino(escena, {
    hKm: Float32Array.from(alt.alturas, (h) => kmDeAltura(h || 0)), ancho: alt.ancho, alto: alt.alto,
    rect: { x0: -tam.ancho / 2, x1: tam.ancho / 2, z0: -tam.alto / 2, z1: tam.alto / 2 },
  }, new THREE.MeshStandardMaterial(foto ? { map: foto.tex, roughness: 0.95, metalness: 0 } : { color: 0x6f8f5a, roughness: 1 }), detalle);
  detalle.aplicarA(relieveFino.material);
  if (altGrande) {
    // sin los triangulos que caen bajo el area detallada (un borde de una celda de solape para que no quede rendija)
    const celda = tamGrande.ancho / (altGrande.ancho - 1);
    const hueco = { x0: -tam.ancho / 2 + celda, x1: tam.ancho / 2 - celda, z0: -tam.alto / 2 + celda, z1: tam.alto / 2 - celda };
    const contexto = crearRelieve(altGrande, tamGrande, fotoGrande && fotoGrande.tex, { hueco, bajar: 0.05 });
    contexto.castShadow = false;
    escena.add(contexto);
    detalle.aplicarA(contexto.material);
    mallasRelieve.push(contexto);
  }
  // exageracion del relieve elegida (×1 real, ×2, ×3): las mallas se arman con EXAGERA y se estiran en altura
  let exagera = EXAGERA, factorRelieve = 1;
  try { exagera = L.exageracionValida(localStorage.getItem("replay3d.exagera"), EXAGERA); } catch (_) { /* sin almacenamiento */ }
  function escalarRelieve() {
    factorRelieve = exagera / EXAGERA;
    for (const m of mallasRelieve) m.scale.y = factorRelieve;
    relieveFino.escalar(factorRelieve);
    $("exagera").value = String(exagera);
    $("atribucion").textContent = `${foto ? foto.fuente + " · " : ""}Relieve: SRTM/GMTED (${exagera === 1 ? "altura real" : `exagerado ×${exagera}`})`;
  }
  escalarRelieve();

  // foto detallada: al acercarse se pide la foto de teselas mas finas del sector que mira la camara (la general es
  // una sola imagen para toda el area: de cerca se ve borrosa). Se revisa cada medio segundo, un pedido a la vez.
  const mppBase = foto ? (tam.ancho * 1000) / foto.tex.image.width : Infinity;
  let sectorActual = null, pidiendoDetalle = false, ultimaRevision = 0;
  async function pedirDetalle(ahora) {
    if (pidiendoDetalle || ahora - ultimaRevision < 500) return;
    ultimaRevision = ahora;
    const px = nivelCalidad === "baja" ? 1024 : 2048;
    const centro = { x: controles.target.x, z: controles.target.z };
    // la region con la foto mas fina en el punto que se mira (puede ser mas detallada que la de la foto general)
    const punto = L.limitesDe({ x0: centro.x, x1: centro.x, z0: centro.z, z1: centro.z }, lim);
    const region = L.regionDeFoto(mapas, punto);
    if (!region || region.carpeta !== "tiles_sat") { detalle.objetivo = 0; return; }
    const nuevo = L.sectorDetalle(centro, camara.position.distanceTo(controles.target),
      { mppBase, mppMin: L.mppTesela(region.z_max, punto.n), px });
    if (!nuevo) { detalle.objetivo = 0; return; }
    if (!L.renovarDetalle(sectorActual, nuevo)) { detalle.objetivo = 1; return; }
    const limSector = L.limitesDe(nuevo, lim);
    pidiendoDetalle = true;
    try {
      const r = await textura(limSector, mapas, { ancho: nuevo.lado, alto: nuevo.lado }, px);
      if (r) {
        sectorActual = nuevo;
        detalle.poner(r.tex, nuevo);
      }
    } catch (e) {
      console.warn("Foto detallada:", e);
    } finally {
      pidiendoDetalle = false;
    }
  }

  // relieve fino: al acercarse, una malla mas densa del sector que mira la camara (con alturas interpoladas: los
  // datos son celdas de ~600 m en Venezuela y ~5 km en el resto de America), en lugar de la general (de 200 x 200
  // puntos para toda el area). Se revisa cada 0,6 s, un pedido a la vez, como la foto detallada.
  const celdaBase = tam.ancho / (alt.ancho - 1);
  let sectorRelieve = null, pidiendoRelieve = false, revisionRelieve = 0;
  async function pedirRelieve(ahora) {
    if (pidiendoRelieve || ahora - revisionRelieve < 600) return;
    revisionRelieve = ahora;
    const centro = { x: controles.target.x, z: controles.target.z };
    const punto = L.limitesDe({ x0: centro.x, x1: centro.x, z0: centro.z, z1: centro.z }, lim);
    const dentro = (m) => m.metros_alturas && m.bbox && punto.w >= m.bbox[0] && punto.w <= m.bbox[2] && punto.n >= m.bbox[1] && punto.n <= m.bbox[3];
    const region = (mapas || []).filter(dentro).sort((a, b) => a.metros_alturas - b.metros_alturas)[0];
    const nuevo = region ? L.sectorRelieve(centro, camara.position.distanceTo(controles.target),
      { celdaBase, celdaMin: region.metros_alturas / 2000, area: tam }) : null;
    if (!nuevo) {
      if (sectorRelieve) { relieveFino.retirar(); sectorRelieve = null; }
      return;
    }
    if (!L.renovarDetalle(sectorRelieve, nuevo)) return;
    pidiendoRelieve = true;
    try {
      const n = nuevo.celdas;
      const d = await alturas(L.limitesDe(nuevo, lim), n);
      if (d && d.alturas && d.alturas.length === n * n) {
        const borde = Math.max(3, Math.round(n * 0.08));
        const hFin = new Float32Array(n * n);
        for (let j = 0; j < n; j++) {
          for (let i = 0; i < n; i++) {
            const x = nuevo.x0 + (nuevo.lado * i) / (n - 1), z = nuevo.z0 + (nuevo.lado * j) / (n - 1);
            const general = relieveFino.alturaGeneral(x, z);
            hFin[j * n + i] = general + (kmDeAltura(d.alturas[j * n + i] || 0) - general) * L.pesoBorde(i, j, n, borde);
          }
        }
        relieveFino.poner(nuevo, n, hFin);
        sectorRelieve = nuevo;
      }
    } catch (e) {
      console.warn("Relieve fino:", e);
    } finally {
      pidiendoRelieve = false;
    }
  }

  /** Altura del terreno (km de escena) en (lat, lon): la de la malla que se dibuja alli (la fina si la hay). */
  function alturaKm(lat, lon) {
    const q = L.proyectar(lat, lon, lim);
    return Math.max(0, relieveFino.altura(q.x, q.z) ?? relieveFino.alturaGeneral(q.x, q.z)) * factorRelieve;
  }

  // ---------------------------------------------------------------- unidades
  const escala = Math.max(0.6, lado / 140);
  aviso("Cargando los modelos 3D…");
  const unicas = new Map();
  for (const c of cuadros) for (const u of c.unidades || []) unicas.set(u.id, u);
  const modelos = await cargarModelos([...unicas.values()]);  // los modelos reales que hacen falta (static/modelos3d)
  const { cuerpoDe } = crearMallas(escala, modelos);  // el modelo 3D de cada unidad (replay3d_mallas.js)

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
      rapidez: minPorSegundo() / 5, fuerte: (c.perdida_defensor || 0) >= 25 || (d && d.estado === "destruida"),
      alImpacto: () => { const od = objetos.get(c.defensor_id); if (od) od.golpe = performance.now(); },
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

  /** Recorta el contorno y el barrido de una cupula con el relieve (detras de las montañas no se dibujan). Se
   * recalcula solo si la unidad se movio mas de medio km o cambio la exageracion. Las aereas ven por encima. */
  function recortarCupula(cu, u) {
    if (u.tipo === "aerea") return;
    const { x, y, z } = cu.g.position;
    const clave = `${Math.round(x * 2)},${Math.round(z * 2)},${factorRelieve}`;
    if (cu.clave === clave) return;
    cu.clave = clave;
    const alturaEn = (a, b) => Math.max(0, relieveFino.alturaGeneral(a, b) ?? 0) * factorRelieve;
    cu.recortar(L.alcanceRadial(alturaEn, x, z, y + 0.2, cu.radio, cu.azimuts, 140));
  }

  // ---------------------------------------------------------------- daño: humo, fuego y destello al recibir
  const QUEMADO = new THREE.Color(0x1c1917);
  const ROJO_GOLPE = new THREE.Color(0xff3b1f);
  const puntoHumo = new THREE.Vector3();
  function mostrarDanio(ahora, dt) {
    const lejos = lado * 1.6;
    for (const o of objetos.values()) {
      if (o.golpe && ahora - o.golpe < 900) {  // destello rojo al recibir el impacto
        const k = 1 - (ahora - o.golpe) / 900;
        for (const mat of o.malla.materiales) {
          if (mat.userData.em0 == null) { mat.userData.em0 = mat.emissive.getHex(); mat.userData.ei0 = mat.emissiveIntensity; }
          mat.emissive.copy(ROJO_GOLPE);
          mat.emissiveIntensity = 1.6 * k * (0.6 + 0.4 * Math.sin(ahora / 40));
        }
        o.golpeando = true;
      } else if (o.golpeando) {
        o.golpeando = false;
        for (const mat of o.malla.materiales) {
          mat.emissive.setHex(mat.userData.em0);
          mat.emissiveIntensity = o.malla.modelo3d ? mat.userData.ei0 : 0.25 * (1 - (o.tono || 0) / 15);
        }
      }
      if (!o.g.visible || !o.danio || !o.danio.nivel || !$("danio").checked) continue;
      if (cabina && o.u.id === seguido) continue;  // el humo propio taparia la vista
      if (camara.position.distanceTo(o.g.position) > lejos) continue;
      const alto = o.malla.alto * o.malla.g.scale.x;
      puntoHumo.copy(o.g.position).y += alto * 0.7;
      humear(disparos, o, o.danio, puntoHumo, Math.max(alto * 1.5, 0.15, 0.35 * escala * factorEn(puntoHumo)), dt);  // al menos 150 m: una columna real
    }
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

  /** Gira la unidad hacia donde va en su recorrido (la proa de la malla mira a -z). Sale de los cuadros y no del
   * paso anterior en pantalla: al mover la barra hacia atras o volver a empezar no queda mirando al reves. */
  function orientar(o, u) {
    if (o.malla.giraFijo) return;
    const d = L.avanceEn(cuadros, t, u.id);
    if (!d) return;  // detenida: conserva el rumbo
    const a = L.proyectar(u.lat, u.lon, lim), b = L.proyectar(u.lat + d.dLat, u.lon + d.dLon, lim);
    const dx = b.x - a.x, dz = b.z - a.z;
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
  const simDe = (c) => (c && c.sim_segundos != null ? c.sim_segundos : null);
  /** Lo que abarca la repeticion (lo ya simulado): si el ejercicio va por la mitad, se ve solo hasta ahi. */
  function mostrarGrabado() {
    const a = cuadros[0], b = cuadros[cuadros.length - 1];
    const min = Math.round(((simDe(b) ?? 0) - (simDe(a) ?? 0)) / 60);
    const dura = min >= 60 ? `${Math.floor(min / 60)} h ${String(min % 60).padStart(2, "0")} min` : `${min} min`;
    $("grabado").textContent = a && b && a.hora && b.hora ? `Simulado: ${a.hora} → ${b.hora} (${dura})` : "";
  }
  mostrarGrabado();
  // segundos simulados entre dos cuadros (los ejercicios por turnos no lo traen: se deduce de lo que dura cada cuadro,
  // que el servidor calcula a razon de 100 ms por minuto simulado)
  const segPorCuadro = rep.escenario.segundos_por_cuadro || ((rep.escenario.duracion_cuadro_ms || 500) / 100) * 60;
  /** El selector de velocidad dice cuantos minutos del ejercicio pasan por cada segundo de repeticion. */
  const minPorSegundo = () => Number($("velocidad").value) || 2;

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
      video.novedad(p.textContent);
    }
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
      o.destruida = destruida;
      o.danio = L.aspectoDanio(u.fuerza, u.estado);
      const tono = Math.round(o.danio.oscuro * 20);
      if (o.tono !== tono) {  // cuanto mas dañada, mas oscura (quemada); los restos casi negros
        o.tono = tono;
        const base = new THREE.Color(o.malla.modelo3d ? 0xffffff : o.malla.colorBase).lerp(QUEMADO, tono / 20);
        for (const mat of o.malla.materiales) {
          mat.color.copy(base);
          if (!o.malla.modelo3d) mat.emissiveIntensity = 0.25 * (1 - tono / 15);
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
      orientar(o, u);
      const cu = cupulaPara(u);
      if (cu) {
        cu.g.position.set(p.x, u.tipo === "naval" ? 0 : alturaKm(u.lat, u.lon), p.z);
        cu.g.visible = $("alcances").checked && !destruida;
        if (cu.g.visible) recortarCupula(cu, u);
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
  /** Luz ambiente: de noche, el doble de la que da la cuenta (luna y cielo nocturno) para que el terreno se lea. */
  const ambienteDe = (luz) => (luz.noche ? luz.ambiente * 2 : luz.ambiente);
  function aplicarLuz() {
    const c0 = cuadros[Math.min(cuadros.length - 1, Math.floor(t))];
    const hora = horaEn(), estado = climaForzado || c0.clima || "despejado";
    const clave = `${hora}|${estado}`;
    if (clave === claveLuz) return;
    claveLuz = clave;
    const luz = L.luzPara(hora || "12:00", estado);
    luzActual = luz;
    hemi.intensity = ambienteDe(luz);
    render.toneMappingExposure = luz.noche ? 1.45 : 1.12;  // de noche se abre el diafragma: noche clara, no pantalla negra
    hemi.color.setHex(luz.noche ? 0x9fb3d8 : 0xffffff);
    hemi.groundColor.setHex(luz.noche ? 0x1a2030 : 0x445566);
    // de noche alumbra la luna (alta, azulada) para que el terreno se siga viendo
    sol.intensity = luz.noche ? 1.05 : luz.sol;
    sol.color.setHex(luz.noche ? 0xb4c6ee : luz.colorSol);
    const el = ((luz.noche ? 55 : Math.max(luz.elevacion, 3)) * Math.PI) / 180, az = ((luz.noche ? 200 : luz.azimut) * Math.PI) / 180;
    sol.position.set(Math.sin(az) * Math.cos(el) * lado, Math.sin(el) * lado, -Math.cos(az) * Math.cos(el) * lado);
    escena.background.setHex(luz.cielo);
    escena.fog.color.setHex(luz.cielo);
    escena.fog.near = lado * 0.9 * (1 - 0.8 * luz.niebla);
    escena.fog.far = lado * 2.5 * (1 - 0.6 * luz.niebla);
    clima.aplicar(luz);
    cielo.aplicar(luz);
    mar.aplicar(luz);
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
    alternarCabina(false);
    seguido = null;
    vuelo = null;
    $("ficha").hidden = true;
    vaciar(rutaSeguido);
  }
  const llenarFicha = (u) => pintarFicha(u, fichas, misiones);  // replay3d_ficha.js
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
    viaje = null;
  });
  render.domElement.addEventListener("wheel", () => terminarPresentacion(), { passive: true });
  render.domElement.addEventListener("pointerup", (e) => {
    if (!abajo || e.button !== 0 || Math.hypot(e.clientX - abajo[0], e.clientY - abajo[1]) > 5) return;
    const id = unidadEnPantalla(e.clientX, e.clientY);
    if (id != null) seguir(id);
  });
  $("btn-soltar").addEventListener("click", soltar);
  // atajos de teclado (no mientras se escribe en un campo ni con Ctrl/Alt: esas combinaciones son del navegador)
  window.addEventListener("keydown", (e) => {
    if (e.key === "Escape") {
      soltar();
      terminarPresentacion();
      return;
    }
    if (e.ctrlKey || e.altKey || e.metaKey || e.repeat) return;
    const campo = e.target && e.target.tagName;
    if (campo === "INPUT" && e.target.type !== "range" || campo === "TEXTAREA" || campo === "SELECT" || (e.target && e.target.isContentEditable)) return;
    const accion = {
      " ": alternarJuego,
      n: () => unidadSiguiente(e.shiftKey ? -1 : 1),
      m: () => momentoSiguiente(e.shiftKey ? -1 : 1),
      c: () => alternarCabina(),
      b: () => alternarDetras(),
      o: () => alternarOrbita(),
      p: () => (presentacion ? terminarPresentacion() : iniciarPresentacion()),
      g: vistaGeneral,
    }[e.key.toLowerCase()];
    if (!accion) return;
    e.preventDefault();  // la barra espaciadora no aprieta el boton que tenga el foco
    accion();
  });

  /** N: sigue a la unidad siguiente (o anterior) de las que se ven: azul, rojo y el resto, por nombre. */
  function unidadSiguiente(sentido) {
    const vivas = [...objetos.values()].filter((o) => o.g.visible && !o.destruida).map((o) => o.u);
    const id = L.siguienteEnCiclo(L.ordenUnidades(vivas), seguido, sentido);
    if (id == null) return;
    const modo = cabina ? "cabina" : detras ? "detras" : null;  // la nueva se ve igual que la anterior
    seguir(id);
    if (modo === "cabina") alternarCabina(true);
    else if (modo === "detras") alternarDetras(true);
  }

  /** M: salta al momento clave siguiente (o anterior) de la barra y lleva la camara a donde ocurre. */
  let avisoMomento = null;
  function momentoSiguiente(sentido) {
    const m = L.marcaSiguiente(marcas, t, sentido);
    if (!m) return;
    detenerVivo();
    irA(m.t);
    const foco = L.focoDeMarca(cuadros, m);
    if (foco) {
      const q = L.proyectar(foco.lat, foco.lon, lim);
      volarA(new THREE.Vector3(q.x, alturaKm(foco.lat, foco.lon) + ALTURA_AVION_KM / 2, q.z), foco.distKm);
    }
    aviso(m.texto);
    clearTimeout(avisoMomento);
    avisoMomento = setTimeout(() => aviso(""), 3500);
  }

  /** Lleva la camara a mirar `punto` desde `dist` km, desde la direccion en que ya miraba (1,2 s, suave). */
  let viaje = null;
  function volarA(punto, dist) {
    soltar();
    terminarPresentacion();
    const dir = camara.position.clone().sub(controles.target).normalize();
    if (dir.y < 0.35) dir.setY(0.35).normalize();  // nunca a ras del suelo
    viaje = { inicio: performance.now(), t0: controles.target.clone(), c0: camara.position.clone(), t1: punto, c1: punto.clone().addScaledVector(dir, dist) };
  }
  function moverCamaraViaje(ahora) {
    if (!viaje) return;
    const k = Math.min(1, (ahora - viaje.inicio) / 1200);
    const e = k < 0.5 ? 2 * k * k : 1 - Math.pow(-2 * k + 2, 2) / 2;
    controles.target.lerpVectors(viaje.t0, viaje.t1, e);
    camara.position.lerpVectors(viaje.c0, viaje.c1, e);
    if (k >= 1) viaje = null;
  }

  // O: orbita lenta alrededor de lo que se mira (sirve tambien siguiendo a una unidad)
  let orbita = false;
  function alternarOrbita(valor = !orbita) {
    orbita = !!valor;
    controles.autoRotate = orbita;
    controles.autoRotateSpeed = 0.8;  // una vuelta en algo mas de un minuto
    $("btn-orbita").classList.toggle("activo", orbita);
    $("btn-orbita").textContent = orbita ? "⏹ Detener órbita" : "🔄 Órbita";
  }

  function moverCamaraSeguido(ahora, dt) {
    if (seguido == null) return;
    const o = objetos.get(seguido);
    if (!o || !o.g.visible) return;
    const p = o.g.position;
    if (detras && !vuelo) return camaraDetras(o, dt);
    if (cabina && !vuelo) return camaraCabina(o, dt);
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

  // grabar en video (replay3d_video.js)
  const video = crearGrabador({
    fuente: () => render.domElement, nombre: () => rep.escenario.nombre, jugando: () => jugando,
    empezar() {
      irA(0);
      jugando = true;
      $("btn-play").textContent = "⏸ Pausa";
    },
  });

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
      $("velocidad").value = "5";  // la presentacion va a 5 min por segundo: una hora de ejercicio en 12 s
      alternarJuego();
    }
  }
  function terminarPresentacion() {
    if (!presentacion) return;
    presentacion = null;
    controles.enabled = !detras && !cabina;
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
    if (valor && cabina) alternarCabina(false);
    detras = !!valor && seguido != null;
    controles.enabled = !detras && !cabina && !presentacion;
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

  // ---------------------------------------------------------------- camara en la cabina de la unidad seguida
  let cabina = false, ocultaEnCabina = null;
  function alternarCabina(valor = !cabina) {
    if (valor && detras) alternarDetras(false);
    cabina = !!valor && seguido != null;
    if (ocultaEnCabina) { ocultaEnCabina.visible = true; ocultaEnCabina = null; }
    const o = cabina ? objetos.get(seguido) : null;
    if (o) { ocultaEnCabina = o.malla.g; o.malla.g.visible = false; }  // desde adentro solo se veria el modelo por dentro
    controles.enabled = !detras && !cabina && !presentacion;
    $("btn-cabina").textContent = cabina ? "👁 Vista libre" : "👁 Cabina";
  }
  /** Coloca la camara en la cabina (o el puente) de la unidad, mirando hacia adelante y un poco hacia abajo. */
  function camaraCabina(o, dt) {
    const r = o.rumbo || 0;
    const dir = new THREE.Vector3(Math.sin(r), 0, -Math.cos(r));
    const tamano = Math.max(0.004, o.malla.alto * o.malla.g.scale.x);
    const aerea = o.u.tipo === "aerea";
    // en tierra o en el mar, el ojo a 50 m como minimo: mas abajo solo se ve la foto del suelo de cerca
    const ojo = o.g.position.clone().addScaledVector(dir, tamano * 0.8).add(new THREE.Vector3(0, Math.max(tamano * 0.9, aerea ? 0 : 0.05), 0));
    const mira = ojo.clone().addScaledVector(dir, 30).add(new THREE.Vector3(0, aerea ? -3 : -0.3, 0));
    const k = 1 - Math.exp(-dt * 10);
    camara.position.lerp(ojo, k);
    controles.target.lerp(mira, k);
  }

  // ---------------------------------------------------------------- en vivo (director y observadores)
  const SONDEO_MS = 4000;
  let enVivo = false, sondeo = null;
  let nReales = cuadros.filter((c) => !c.vivo).length;
  if (rep.escenario.estado !== "finalizado") document.body.classList.add("puede-vivo");
  // si el tiempo simulado no se mueve en varios sondeos seguidos, el reloj esta parado: se avisa por que
  let simVisto = null, sondeosQuieto = 0;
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
      mostrarGrabado();
      sondeosQuieto = simDe(r.cuadro) === simVisto ? sondeosQuieto + 1 : 0;
      simVisto = simDe(r.cuadro);
      $("reloj-quieto").hidden = !(sondeosQuieto >= 2 && r.estado !== "finalizado");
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
    $("reloj-quieto").hidden = true;
    sondeosQuieto = 0;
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
    sol.castShadow = nivelCalidad !== "baja";  // las sombras del relieve son lo que mas cuesta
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
    if (modoCalidad !== "auto" || video.activo()) return;
    const nuevo = L.calidadSegun(medida.fps, nivelCalidad);
    if (nuevo === nivelCalidad) return;
    nivelCalidad = nuevo;
    aplicarCalidad();
    aviso(`Se bajó la calidad de la imagen a «${nivelCalidad}» para que se vea fluido.`);
    setTimeout(() => aviso(""), 3000);
  }

  /** Las unidades y sus nombres se achican al acercar la camara (como los iconos de un mapa): de lejos se ven, de
   * cerca no tapan todo. 1 = tamaño en la vista general. */
  /** Lejos, cada unidad se agranda para que se vea; al acercarse se achica hasta su tamaño real (Replay3DLogica.
   * radioVisible): ninguna baja de unos PX_MINIMO pixeles de radio en pantalla salvo que ya este a su tamaño verdadero. */
  const PX_MINIMO = 14;
  function ajustarTamanos() {
    const pxPorRad = render.domElement.clientHeight / (2 * Math.tan((camara.fov * Math.PI) / 360));
    const minRad = PX_MINIMO / Math.max(1, pxPorRad);
    for (const o of objetos.values()) {
      if (!o.g.visible) continue;
      const d = camara.position.distanceTo(o.g.position);
      const m = o.malla;
      const radio = L.radioVisible(d, { radioVista: m.radioVista, radioReal: m.radioReal, lado, minRad: minRad * Math.sqrt(m.tam || 1) });
      const f = radio / m.alto;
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
      t = Math.min(cuadros.length - 1, t + dt * L.cuadrosPorSegundo(minPorSegundo(), segPorCuadro));
      if (t >= cuadros.length - 1) { jugando = false; $("btn-play").textContent = "▶ Reproducir"; }
      actualizar();
    }
    mostrarDanio(ahora, dt);
    disparos.actualizar(ahora);
    const cerca = Math.min(1, Math.max(0, (camara.position.distanceTo(controles.target) - lado * 0.12) / (lado * 0.6)));
    for (const cu of cupulas.values()) if (cu && cu.g.visible) cu.actualizar(ahora, cerca);
    moverCamaraViaje(ahora);
    moverCamaraSeguido(ahora, dt);
    moverCamaraPresentacion(dt, ahora);
    if (controles.enabled) controles.update();
    ajustarTamanos();
    ajustarObjetivos(ahora);
    despejarRotulos3d();
    if (cabina && seguido != null) objetos.get(seguido).rotulo.visible = false;  // su nombre quedaria delante de la camara
    const rayo = clima.actualizar(ahora, controles.target, Math.min(220, Math.max(6, camara.position.distanceTo(controles.target) * 0.9)));
    if (luzActual) hemi.intensity = ambienteDe(luzActual) + rayo;
    mar.actualizar(ahora);
    pedirDetalle(ahora);
    detalle.actualizar(dt);
    pedirRelieve(ahora);
    if (relieveFino.actualizar(dt)) actualizar();  // las unidades y objetivos se apoyan en el relieve nuevo
    cielo.seguir(camara);
    render.render(escena, camara);
    if (video.activo()) video.componer(ahora);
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
    video.limpiarNovedades();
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
  $("btn-cabina").addEventListener("click", () => alternarCabina());
  $("btn-orbita").addEventListener("click", () => alternarOrbita());
  $("btn-vivo").addEventListener("click", () => (enVivo ? detenerVivo() : iniciarVivo()));
  // exageracion del relieve: las mallas se estiran y todo lo que se apoya en el terreno se vuelve a ubicar
  $("exagera").addEventListener("change", () => {
    exagera = L.exageracionValida($("exagera").value, EXAGERA);
    try { localStorage.setItem("replay3d.exagera", String(exagera)); } catch (_) { /* sin almacenamiento */ }
    escalarRelieve();
    if (rutasArmadas) {  // las rutas en tierra siguen el relieve: se rehacen
      vaciar(rutasTodas);
      rutasArmadas = false;
      if ($("rutas").checked) mostrarRutas();
    }
    if (seguido != null) {
      const o = objetos.get(seguido);
      dibujarRutaSeguido(L.unidadesEn(cuadros, t).find((x) => x.id === seguido) || (o && o.u));
    }
    actualizar();
  });
  $("calidad").addEventListener("change", () => {
    modoCalidad = $("calidad").value;
    try { localStorage.setItem("replay3d.calidad", modoCalidad); } catch (_) { /* sin almacenamiento */ }
    nivelCalidad = modoCalidad === "auto" ? L.calidadInicial(navigator.userAgent, navigator.hardwareConcurrency) : modoCalidad;
    aplicarCalidad();
  });
  $("nombres").addEventListener("change", actualizar);
  $("alcances").addEventListener("change", actualizar);
  $("rutas").addEventListener("change", mostrarRutas);
  $("btn-grabar").addEventListener("click", () => video.alternar());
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
    iniciarPresentacion, terminarPresentacion, alternarDetras, alternarCabina, alternarOrbita, unidadSiguiente, momentoSiguiente,
    iniciarVivo, detenerVivo, efectos: disparos, datos: () => cuadros, actualizar, posDe: (id) => objetos.get(id)?.g.position.clone(), camara, controles,
    extra: () => ({ marcas: marcas.length, objetivos: objetivos3d.filter((x) => x.g.visible).length, detecciones: nDetecciones,
      presentacion: !!presentacion, detras, cabina, orbita, viaje: !!viaje, enVivo, deteccionesReales, cuadros: cuadros.length, calidad: nivelCalidad, fps: medida.fps }),
    forzarClima(c) { climaForzado = c; claveLuz = ""; aplicarLuz(); },
    estado: () => ({ seguido, disparos: disparos.vivos.length, cupulas: [...cupulas.values()].filter((c) => c && c.g.visible).length,
      rutas: rutasTodas.children.length, luz: luzActual, clima: $("clima").textContent, grabando: video.activo(), tipoVideo: video.tipoVideo() }),
    mirar(lat, lon, km, aire = false) {  // para las pruebas: acerca la camara a un punto (o a la altura de vuelo)
      const q = L.proyectar(lat, lon, lim), y = alturaKm(lat, lon) + (aire ? ALTURA_AVION_KM : 0);
      controles.target.set(q.x, y, q.z);
      camara.position.set(q.x + km * 0.6, y + km * 0.7, q.z + km * 0.8);
      controles.update();
    } };  // para las pruebas
  requestAnimationFrame(cuadroAnimado);
}

iniciar().catch((e) => aviso(`No se pudo abrir la repetición en 3D: ${e.message}`));
