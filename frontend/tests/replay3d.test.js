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
