const test = require("node:test");
const assert = require("node:assert/strict");
const C = require("../static/js/conjunto.js");

const u = (extra) => ({ id: 1, nombre: "U", estado: "activa", tipo: "terrestre", clase: "infanteria", fuerza: 100,
  combustible: 100, municion: 100, aeronaves: 1, en_tierra: false, ...extra });

test("resumen de un componente: activas, medias y aeronaves", () => {
  const r = C.resumir([
    u({ id: 1, tipo: "aerea", clase: "caza", aeronaves: 4, en_tierra: true, fuerza: 80 }),
    u({ id: 2, tipo: "aerea", clase: "caza", aeronaves: 2, fuerza: 60, combustible: 50 }),
    u({ id: 3, tipo: "base", clase: "base_aerea", fuerza: 100, combustible: null, municion: null }),
    u({ id: 4, estado: "destruida" }),
  ]);
  assert.equal(r.total, 4);
  assert.equal(r.activas, 3);
  assert.equal(r.destruidas, 1);
  assert.equal(r.aeronaves, 6);
  assert.equal(r.aeronavesEnTierra, 4);
  assert.equal(Math.round(r.fuerza), 80);
  assert.equal(Math.round(r.combustible), 75); // la base no cuenta
});

test("alertas por poca fuerza, combustible o municion", () => {
  const a = C.alertasDe([
    u({ id: 1, fuerza: 30 }),
    u({ id: 2, combustible: 10 }),
    u({ id: 3, municion: 5 }),
    u({ id: 4, tipo: "aerea", clase: "caza", en_tierra: true, combustible: 5 }), // en tierra: no alerta de combustible
    u({ id: 5, clase: "transporte", municion: 0 }), // un convoy no dispara
  ]);
  assert.deepEqual(a.map((x) => [x.unidad.id, x.motivo]), [[1, "fuerza 30%"], [2, "combustible 10%"], [3, "munición 5%"]]);
});

test("las unidades se agrupan por familia del componente y las desconocidas van aparte", () => {
  const comp = { familias: [{ id: "a", nombre: "A", clases: ["infanteria"] }, { id: "b", nombre: "B", clases: ["blindado"] }] };
  const g = C.agruparPorFamilia(comp, [u({ id: 1 }), u({ id: 2, clase: "artilleria" }), u({ id: 3 })]);
  assert.deepEqual(g.map((x) => [x.id, x.unidades.length]), [["a", 2], ["otras", 1]]);
});

test("datos especiales de cada componente, de la FANB y del adversario", () => {
  const gnb = [u({ clase: "gnb_seguridad" }), u({ id: 2, tipo: "base", clase: "refineria", fuerza: 50 })];
  const d = C.datosEspeciales("gnb", gnb, C.resumir(gnb));
  assert.equal(d[0][1], "1");
  assert.equal(d[2][1], "50%");
  const irr = [u({ clase: "columna_irregular" }), u({ id: 2, clase: "celula_urbana" }), u({ id: 3, tipo: "base", clase: "campamento_irregular" })];
  const di = C.datosEspeciales("irregular", irr, C.resumir(irr));
  assert.deepEqual(di.map((x) => x[1]), ["2", "1", "0"]);
  assert.deepEqual(C.datosEspeciales("inexistente", [], C.resumir([])), []);
});

const OP = { plan: {
  ejercito: { rol: "principal", modo: "conjunto", cometido: "Maniobra", con: ["aviacion"] },
  aviacion: { rol: "apoyo", modo: "conjunto", cometido: "Apoyo", con: ["ejercito"] },
  armada: { rol: "apoyo", modo: "individual", cometido: "Rios", con: [] },
  gnb: { rol: "apoyo", modo: "individual", cometido: "Vias", con: [] },
  milicia: { rol: "reserva", modo: "conjunto", cometido: "Guarnicion", con: [] },
} };

test("el plan efectivo suma los cambios de la Comandancia en Jefe al del tipo de operacion", () => {
  const sin = C.planEfectivo(OP, null);
  assert.equal(sin.armada.modo, "individual");
  const cambiado = C.planEfectivo(OP, JSON.stringify({ armada: { rol: "principal", modo: "conjunto" }, gnb: { cometido: "Otro" } }));
  assert.equal(cambiado.armada.rol, "principal");
  assert.equal(cambiado.armada.modo, "conjunto");
  assert.equal(cambiado.armada.cometido, "Rios"); // lo que no se cambia queda
  assert.equal(cambiado.gnb.cometido, "Otro");
  assert.equal(sin.armada.modo, "individual"); // el catalogo no se modifica
  assert.deepEqual(C.planEfectivo(null, "no es json"), {});
});

test("quien actua en conjunto coordina con los demas que tambien lo hacen; los individuales, con nadie", () => {
  const plan = C.planEfectivo(OP, null);
  assert.deepEqual(C.coordinaCon(plan, "ejercito"), ["aviacion"]);
  assert.deepEqual(C.coordinaCon(plan, "armada"), []);
  assert.deepEqual(C.coordinaCon(plan, "milicia"), ["ejercito", "aviacion"]);
  assert.deepEqual(C.coordinaCon(plan, "inexistente"), []);
});

test("datos especiales del CODAI: vigilancia, antiaerea e interceptores asignados", () => {
  const codai = [u({ clase: "radar" }), u({ id: 2, clase: "alerta_temprana", tipo: "aerea" }), u({ id: 3, clase: "antiaerea" }),
    u({ id: 4, clase: "antiaerea_portatil" }), u({ id: 5, tipo: "aerea", clase: "caza", aeronaves: 4 })];
  const d = C.datosEspeciales("codai", codai, C.resumir(codai));
  assert.deepEqual(d.map((x) => x[1]), ["2", "2", "4"]); // el avion de alerta temprana es sensor, no interceptor
});

test("cada componente es un aula: el Estado Mayor Conjunto conduce todo, el de un componente solo lo suyo", () => {
  const fanb = [{ id: "armada", nombre: "Armada Bolivariana", siglas: "ARB" }];
  assert.equal(C.nombreAula(fanb, "armada", "azul"), "Estado Mayor de Armada Bolivariana (ARB)");
  assert.equal(C.nombreAula(fanb, "", "azul"), "Estado Mayor Conjunto (Comandancia en Jefe)");
  assert.equal(C.nombreAula([], "", "rojo"), "Mando conjunto del adversario");
  assert.equal(C.delAula(u({ componente: "armada" }), "armada"), true);
  assert.equal(C.delAula(u({ componente: "ejercito" }), "armada"), false);
  assert.equal(C.delAula(u({ componente: "ejercito" }), ""), true);
  assert.equal(C.delAula(null, "armada"), false);
});

test("resumen del adversario: Estado real, pais imaginario o actor no estatal, y quien lo conduce", () => {
  const info = { perfiles: { estado_real: "Estado real", imaginario: "País imaginario", no_estatal: "Actor no estatal" },
    naciones_reales: [{ id: "colombia", nombre: "Colombia" }],
    nombre_por_defecto: { imaginario: "País Rojo (ficticio)", no_estatal: "Grupo armado irregular" } };
  const real = C.resumenAdversario({ perfil_rojo: "estado_real", nacion_rojo: "colombia", ia_rojo: true, ia_nivel: "agresiva" }, info);
  assert.deepEqual([real.perfil, real.nombre, real.conduce, real.ia], ["estado_real", "Colombia", "IA (agresiva)", true]);
  const imag = C.resumenAdversario({ perfil_rojo: "imaginario", nombre_rojo: "Ostrania", nacion_rojo: "ostrania" }, info);
  assert.deepEqual([imag.nombre, imag.conduce], ["Ostrania", "Alumnos"]);
  assert.equal(C.resumenAdversario({ perfil_rojo: "no_estatal" }, info).nombre, "Grupo armado irregular");
  // escenarios previos sin perfil: se deduce de la nacion
  assert.equal(C.resumenAdversario({ nacion_rojo: "ostrania" }, info).perfil, "imaginario");
  assert.equal(C.resumenAdversario({ nacion_rojo: "colombia" }, info).perfil, "estado_real");
  assert.equal(C.resumenAdversario(null, null).nombrePerfil, "Sin definir");
});
