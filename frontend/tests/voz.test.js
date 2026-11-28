const test = require("node:test");
const assert = require("node:assert/strict");
const V = require("../static/js/voz.js");

test("el texto se lee sin la hora y con las abreviaturas en palabras", () => {
  assert.equal(V.textoHablado("[08:42] Caza azul a 40 km, combustible 25 %."),
    "Caza azul a 40 kilómetros, combustible 25 por ciento.");
  assert.equal(V.textoHablado("Velocidad 118 km/h · Autonomía 210 km"), "Velocidad 118 kilómetros por hora. Autonomía 210 kilómetros");
  assert.equal(V.textoHablado("Disponible en 2 h 10 min", true), "Atención. Disponible en 2 horas 10 minutos");
  assert.equal(V.textoHablado("F-16 x2 de «Halcón»"), "F-16 por 2 de Halcón");
  assert.equal(V.textoHablado("La A-4 informa"), "La A cuatro informa");
});

test("elige la voz pedida; si no, la de Venezuela, la latinoamericana o cualquiera en español", () => {
  const voces = [{ name: "Zira", lang: "en-US" }, { name: "Helena", lang: "es-ES" }, { name: "Sabina", lang: "es-MX" }];
  assert.equal(V.elegirVoz(voces).name, "Sabina");
  assert.equal(V.elegirVoz(voces, "Helena").name, "Helena");
  assert.equal(V.elegirVoz([...voces, { name: "Paola", lang: "es-VE" }]).name, "Paola");
  assert.equal(V.elegirVoz([{ name: "Helena", lang: "es_ES" }]).name, "Helena");
  assert.equal(V.elegirVoz([{ name: "Zira", lang: "en-US" }]), null);
});

test("solo habla si el puesto lo pidió, y por defecto solo lo crítico", () => {
  const critica = { texto: "Perdimos el caza", nivel: "critica" };
  const aviso = { texto: "Contacto nuevo", nivel: "aviso" };
  assert.equal(V.debeHablar(critica, { activa: false }), false);
  assert.equal(V.debeHablar(critica, { activa: true, nivel: "criticas" }), true);
  assert.equal(V.debeHablar(aviso, { activa: true, nivel: "criticas" }), false);
  assert.equal(V.debeHablar(aviso, { activa: true, nivel: "todas" }), true);
});

test("las preferencias se leen con valores por defecto y toleran datos rotos", () => {
  const almacen = (v) => ({ getItem: () => v });
  assert.deepEqual(V.leerPreferencias(almacen(null)), V.POR_DEFECTO);
  assert.equal(V.leerPreferencias(almacen('{"activa":true,"nivel":"todas"}')).nivel, "todas");
  assert.deepEqual(V.leerPreferencias(almacen("{roto")), V.POR_DEFECTO);
  assert.equal(V.POR_DEFECTO.activa, false);  // nadie oye voces sin pedirlo
});

test("el locutor lee en cola, con la voz elegida, y se calla al apagarlo", () => {
  const dichos = [];
  const entorno = {
    localStorage: { getItem: () => JSON.stringify({ activa: true, nivel: "todas", tono: false }), setItem() {} },
    speechSynthesis: {
      getVoices: () => [{ name: "Helena", lang: "es-ES" }],
      speak(u) { dichos.push(u); },
      cancel() { dichos.push("cancelado"); },
    },
    SpeechSynthesisUtterance: function (t) { this.text = t; },
  };
  const loc = V.crear(entorno);
  loc.alerta({ texto: "[09:00] Primero", nivel: "aviso" });
  loc.alerta({ texto: "[09:01] Segundo", nivel: "critica" });
  return new Promise((r) => setTimeout(r, 10)).then(() => {
    assert.equal(dichos.length, 1);  // el segundo espera a que termine el primero
    assert.equal(dichos[0].text, "Primero");
    assert.equal(dichos[0].voice.name, "Helena");
    dichos[0].onend();
    return new Promise((r) => setTimeout(r, 10));
  }).then(() => {
    assert.equal(dichos[1].text, "Atención. Segundo");
    loc.configurar({ activa: false });
    assert.equal(dichos[dichos.length - 1], "cancelado");
  });
});
