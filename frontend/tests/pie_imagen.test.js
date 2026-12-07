// Pie de la imagen de un modelo (logica.js: pieImagen): imagen de modelo 3D, foto de referencia o ilustracion.
const test = require("node:test");
const assert = require("node:assert/strict");
const L = require("../static/js/logica.js");

const MODELO_3D = { tipo: "modelo3d", obra: "MiG-29", autor: "Fulano", licencia: "CC BY 4.0", plataforma: "Sketchfab",
  pagina: "https://sketchfab.com/3d-models/abc" };
const WIKIMEDIA = { obra: "MiG-29 en vuelo", autor: "Mengano", licencia: "CC BY-SA 4.0" };

test("la imagen de un modelo 3D dice de quien es el modelo, sin 'Foto' ni 'Referencia'", () => {
  for (const estilo of ["ficha", "tarjeta"]) {
    const pie = L.pieImagen("/static/fotos/3d_mig29.jpg", MODELO_3D, estilo);
    assert.deepEqual(pie, { prefijo: "Imagen: modelo 3D de ", autor: "Fulano (Sketchfab), CC BY 4.0" });
  }
});

test("las fotos de Wikimedia llevan su obra; las ilustraciones dicen Imagen", () => {
  assert.deepEqual(L.pieImagen("/static/fotos/ref_mig29.jpg", WIKIMEDIA),
    { prefijo: "Referencia: MiG-29 en vuelo. Foto: ", autor: "Mengano, CC BY-SA 4.0" });
  assert.deepEqual(L.pieImagen("/static/fotos/ref_mig29.jpg", WIKIMEDIA, "tarjeta"),
    { prefijo: "Foto de referencia (MiG-29 en vuelo): ", autor: "Mengano, CC BY-SA 4.0" });
  assert.deepEqual(L.pieImagen("/static/fotos/ref_x.jpg", { autor: "A", licencia: "CC0" }), { prefijo: "Foto: ", autor: "A, CC0" });
  assert.equal(L.pieImagen("/static/fotos/dron_armado.svg", { autor: "Simulador", licencia: "CC0" }).prefijo, "Imagen: ");
  assert.deepEqual(L.pieImagen(null, null), { prefijo: "Imagen: ", autor: "" });
});
