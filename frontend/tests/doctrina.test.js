const test = require("node:test");
const assert = require("node:assert");
const Doctrina = require("../static/js/doctrina.js");

test("leer convierte el valor del formulario y '' hereda del bando", () => {
  assert.strictEqual(Doctrina.leer("armas_aire", "restringido"), "restringido");
  assert.strictEqual(Doctrina.leer("disparos_por_blanco", "2"), 2);
  assert.strictEqual(Doctrina.leer("regreso_sin_armas", "false"), false);
  assert.strictEqual(Doctrina.leer("combustible_regreso", ""), null);
});

test("etiqueta da el texto de cada valor", () => {
  assert.strictEqual(Doctrina.etiqueta("armas_superficie", "retenido"), "Solo con orden");
  assert.strictEqual(Doctrina.etiqueta("distancia_pct", 75), "75 % del alcance");
});

test("los campos son los del motor (engine/doctrina.py)", () => {
  const tipos = ["caza", "helicoptero", "dron", "misil", "apoyo"];
  assert.deepStrictEqual(Doctrina.CAMPOS.map(([k]) => k),
    ["armas_aire", "armas_superficie", "disparos_por_blanco", "distancia_pct", "combustible_regreso", "regreso_sin_armas",
      "emcon", "sin_enlace", ...tipos.flatMap((c) => [`tiros_${c}`, `dist_${c}`])]);
  assert.deepStrictEqual(Doctrina.TIPOS_BLANCO.map(([c]) => c), tipos);
});

test("control de emisiones y tipos de blanco: valores del formulario", () => {
  assert.strictEqual(Doctrina.leer("emcon", "limitado"), "limitado");
  assert.strictEqual(Doctrina.leer("tiros_dron", "no"), "no");
  assert.strictEqual(Doctrina.leer("tiros_caza", "doctrina"), "doctrina");
  assert.strictEqual(Doctrina.leer("tiros_caza", "2"), 2);
  assert.strictEqual(Doctrina.leer("dist_misil", "50"), 50);
  assert.strictEqual(Doctrina.leer("dist_misil", ""), null);
  assert.strictEqual(Doctrina.etiqueta("tiros_dron", "no"), "No tirar (solo con orden)");
  assert.strictEqual(Doctrina.etiqueta("emcon", "pasivo"), "En silencio");
  assert.strictEqual(Doctrina.leer("sin_enlace", "esperar"), "esperar");
  assert.strictEqual(Doctrina.etiqueta("sin_enlace", "regresar"), "Vuelven a su base");
});
