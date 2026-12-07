/* Boton «3D» sobre la imagen de la ficha de las unidades que tienen modelo 3D real (static/fotos/imagenes3d.json:
 * cada modelo del catalogo cuya imagen salio de un modelo 3D dice cual es). Al tocarlo, la imagen se cambia por el
 * modelo para girarlo y acercarlo (js/visor3d.js, que se carga recien entonces con three.js); «Foto» vuelve a la
 * imagen. Lo usan la ficha de la unidad (app.js) y las tarjetas del selector de aeronaves (aviacion.js). */
(function (raiz) {
  "use strict";
  let indice = null;  // promesa: Map id del catalogo -> id del .c3d

  function modelos3d() {
    if (!indice) {
      indice = fetch("/static/fotos/imagenes3d.json")
        .then((r) => (r.ok ? r.json() : {}))
        .then((d) => new Map(Object.entries((d && d.modelos) || {}).filter(([, v]) => v && v.modelo3d).map(([k, v]) => [k, v.modelo3d])))
        .catch(() => new Map());
    }
    return indice;
  }

  /** Pone el boton sobre `img` si el modelo `idModelo` del catalogo tiene modelo 3D. La imagen queda dentro de un
   *  marco del mismo tamaño, donde se abre el visor. */
  async function agregar(img, idModelo) {
    if (!img || !idModelo) return;
    const id3d = (await modelos3d()).get(idModelo);
    if (!id3d || !img.parentNode || img.closest(".visor3d-marco")) return;
    const marco = document.createElement("div");
    marco.className = "visor3d-marco";
    img.replaceWith(marco);
    marco.appendChild(img);
    const boton = document.createElement("button");
    boton.type = "button";
    boton.className = "visor3d-boton";
    boton.textContent = "3D";
    boton.title = "Ver el modelo en 3D: arrastre para girarlo, rueda para acercarlo";
    marco.appendChild(boton);
    let visor = null, abriendo = false;
    const volver = () => {
      visor = null;
      marco.style.height = "";
      marco.classList.remove("en-3d");
      boton.textContent = "3D";
      boton.title = "Ver el modelo en 3D: arrastre para girarlo, rueda para acercarlo";
    };
    boton.addEventListener("click", async (e) => {
      e.stopPropagation();  // en el selector, el clic en la tarjeta la elige
      e.preventDefault();
      if (visor) { visor.cerrar(); return; }
      if (abriendo) return;
      abriendo = true;
      boton.textContent = "…";
      // el marco toma el alto que tenia la imagen antes de ocultarla
      marco.style.height = `${img.getBoundingClientRect().height || img.clientHeight}px`;
      try {
        const m = await import("/static/js/visor3d.js");
        visor = await m.abrir(marco, id3d, { alCerrar: volver });
      } catch (err) {
        console.warn("Visor 3D:", err);
        visor = null;
      }
      abriendo = false;
      if (visor) {
        marco.classList.add("en-3d");
        boton.textContent = "Foto";
        boton.title = "Volver a la imagen";
      } else {
        marco.style.height = "";
        boton.textContent = "3D";
      }
    });
  }

  raiz.Visor3DEnlace = { agregar, modelos3d };
})(typeof window !== "undefined" ? window : globalThis);
