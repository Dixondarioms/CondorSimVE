const test = require("node:test");
const assert = require("node:assert/strict");
const R = require("../static/js/replay3d_logica.js");

const cuadros = [
  { unidades: [{ id: 1, clase: "caza", lat: 10, lon: -67, bando: "azul" }, { id: 2, clase: "radar", lat: 9, lon: -66, bando: "rojo" },
    { id: 3, clase: "misil_crucero", lat: 20, lon: -80, bando: "rojo" }] },
  { unidades: [{ id: 1, clase: "caza", lat: 10.4, lon: -66.6, bando: "azul" }, { id: 2, clase: "radar", lat: 9, lon: -66, bando: "rojo" }] },
];

test("el área cubre a todas las unidades con margen y deja afuera los misiles", () => {
  const l = R.limites(cuadros, 0.1);
  assert.ok(l.s < 9 && l.n > 10.4 && l.w < -67 && l.e > -66);
  assert.ok(l.n < 12 && l.w > -70);  // el misil en (20, -80) no estira el área
  assert.equal(R.limites([]), null);
  const chico = R.limites([{ unidades: [{ id: 1, clase: "caza", lat: 5, lon: 5 }] }], 0, 0.3);
  assert.ok(Math.abs((chico.n - chico.s) - 0.3) < 1e-9);  // un tamaño mínimo aunque haya una sola unidad
});

test("proyecta a kilómetros desde el centro (este = x, norte = -z)", () => {
  const l = { s: 9, n: 11, w: -68, e: -66 };
  const c = R.proyectar(10, -67, l);
  assert.ok(Math.abs(c.x) < 1e-9 && Math.abs(c.z) < 1e-9);
  const p = R.proyectar(11, -66, l);
  assert.ok(p.x > 100 && p.z < -100);
  assert.ok(Math.abs(R.tamanoKm(l).alto - 2 * R.KM_GRADO) < 1e-9);
});

test("entre dos cuadros las posiciones se interpolan", () => {
  const u = R.unidadesEn(cuadros, 0.5);
  const caza = u.find((x) => x.id === 1);
  assert.ok(Math.abs(caza.lat - 10.2) < 1e-9 && Math.abs(caza.lon + 66.8) < 1e-9);
  assert.equal(u.some((x) => x.clase === "misil_crucero"), false);
  assert.equal(R.unidadesEn(cuadros, 5).find((x) => x.id === 1).lat, 10.4);  // pasado el final, el ultimo cuadro
});

test("elige la foto satelital más detallada que cubre el área y su zoom", () => {
  const mapas = [{ id: "mundo", bbox: [-180, -85, 180, 85], z: 5, satelite: { z_min: 2, z_max: 6 } },
    { id: "venezuela", bbox: [-74, 0, -59, 13], z: 9, satelite: { z_min: 5, z_max: 13 } },
    { id: "relieve", bbox: [-70, 8, -60, 12], z: 11, satelite: null }];
  const l = { s: 9, n: 11, w: -68, e: -66 };
  assert.deepEqual(R.regionDeFoto(mapas, l), { id: "venezuela", carpeta: "tiles_sat", z_min: 5, z_max: 13 });
  const z = R.zoomPara(l, 2048, 5, 13);
  assert.ok((R.lon2x(l.e, z) - R.lon2x(l.w, z)) * 256 <= 2048 && z >= 5);
  const t = R.teselas(l, z);
  assert.equal(t.lista.length, t.columnas * t.filas);
  assert.equal(R.regionDeFoto(mapas, { s: 50, n: 51, w: 10, e: 11 }).id, "mundo");
});

test("cada disparo se dibuja según quién tira: misil, obús en arco o trazadora", () => {
  assert.equal(R.tipoDisparo({ tipo: "aerea", clase: "caza" }, 3), "misil");
  assert.equal(R.tipoDisparo({ tipo: "terrestre", clase: "antiaerea" }, 3), "misil");
  assert.equal(R.tipoDisparo({ tipo: "terrestre", clase: "artilleria" }, 20), "obus");
  assert.equal(R.tipoDisparo({ tipo: "terrestre", clase: "blindado" }, 2), "trazadora");
  assert.equal(R.tipoDisparo({ tipo: "terrestre", clase: "blindado" }, 30), "misil");
  assert.equal(R.tipoDisparo(null, 2), "misil");
  assert.ok(R.vueloDisparo(1) >= 0.6 && R.vueloDisparo(500) <= 2.2);
  const a = { x: 0, y: 0, z: 0 }, b = { x: 40, y: 0, z: 0 };
  assert.deepEqual(R.puntoDisparo(a, b, 0, "obus"), a);
  assert.deepEqual(R.puntoDisparo(a, b, 1, "obus"), b);
  assert.ok(R.puntoDisparo(a, b, 0.5, "obus").y > R.puntoDisparo(a, b, 0.5, "misil").y);
  assert.equal(R.puntoDisparo(a, b, 0.5, "trazadora").y, 0);
});

test("cúpulas de alcance: antiaéreas por su arma, radares de tierra por su detección, el resto nada", () => {
  const f = { alcance_km: 150, deteccion_km: 300 };
  assert.deepEqual(R.cupulaDe({ tipo: "terrestre", clase: "antiaerea" }, f), { tipo: "defensa", radioKm: 150 });
  assert.deepEqual(R.cupulaDe({ tipo: "terrestre", clase: "radar" }, f), { tipo: "radar", radioKm: 300 });
  assert.equal(R.cupulaDe({ tipo: "aerea", clase: "alerta_temprana" }, f), null);
  assert.equal(R.cupulaDe({ tipo: "terrestre", clase: "infanteria" }, f), null);
  assert.equal(R.cupulaDe({ tipo: "terrestre", clase: "antiaerea" }, null), null);
  assert.equal(R.cupulaDe({ tipo: "terrestre", clase: "antiaerea_portatil" }, { alcance_km: 0.5 }).radioKm, 2);
});

test("la luz sigue la hora (noche, amanecer, mediodía) y el clima la apaga y agrega nubes", () => {
  const noche = R.luzPara("00:30", "despejado"), alba = R.luzPara("06:20", "despejado"), dia = R.luzPara("12:00", "despejado");
  assert.ok(noche.noche && noche.sol === 0 && noche.elevacion < 0);
  assert.ok(!dia.noche && dia.sol > alba.sol && dia.elevacion > 80);
  assert.ok(alba.colorSol !== dia.colorSol);  // luz dorada al amanecer
  assert.ok(dia.azimut > 170 && dia.azimut < 190);
  const tormenta = R.luzPara("12:00", "tormenta");
  assert.ok(tormenta.sol < dia.sol && tormenta.nubes === 1 && tormenta.lluvia && tormenta.niebla > 0);
  assert.equal(R.luzPara("12:00", "nublado").lluvia, false);
  assert.equal(R.minutosDe("07:45"), 465);
  assert.equal(R.minutosDe(""), 720);
});

test("recorrido real de una unidad y sus misiones", () => {
  const c = [{ unidades: [{ id: 1, lat: 10, lon: -67 }] }, { unidades: [{ id: 1, lat: 10, lon: -67 }] }, { unidades: [{ id: 1, lat: 10.2, lon: -66.9 }] }];
  assert.deepEqual(R.trayectoria(c, 1), [[10, -67], [10.2, -66.9]]);
  assert.deepEqual(R.trayectoria(c, 9), []);
  assert.deepEqual(R.misionesDe([{ unidad_id: 1, id: 5 }, { unidad_id: 2, id: 6 }], 1).map((m) => m.id), [5]);
});
