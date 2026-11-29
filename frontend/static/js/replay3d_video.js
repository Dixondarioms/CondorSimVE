/* Repeticion en 3D: grabar en video. Repite el ejercicio desde el comienzo, copia cada cuadro de la escena a un lienzo
 * con la hora, el marcador, el clima y las ultimas novedades encima, y baja el MP4 (o WebM) al terminar. */
import { $, aviso } from "./replay3d_base.js";

/** `fuente()`: el lienzo de three.js; `nombre()`: el del ejercicio; `empezar()`: vuelve al comienzo y reproduce;
 * `jugando()`: si la repeticion sigue reproduciendose. */
export function crearGrabador({ fuente, nombre, empezar, jugando }) {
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
    const lienzo = document.createElement("canvas");
    const k = Math.min(1, 1920 / fuente().width);
    lienzo.width = Math.round(fuente().width * k) & ~1;
    lienzo.height = Math.round(fuente().height * k) & ~1;
    const rec = new MediaRecorder(lienzo.captureStream(30), { mimeType: tipo, videoBitsPerSecond: 12e6 });
    const trozos = [];
    rec.ondataavailable = (e) => { if (e.data.size) trozos.push(e.data); };
    rec.onstop = () => {
      const blob = new Blob(trozos, { type: tipo.split(";")[0] });
      const a = document.createElement("a");
      a.href = URL.createObjectURL(blob);
      const archivo = (nombre() || "ejercicio").replace(/[^\p{L}\p{N}-]+/gu, "_");
      a.download = `Repeticion_3D_${archivo}.${tipo.includes("mp4") ? "mp4" : "webm"}`;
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
    empezar();  // la repeticion desde el comienzo, reproduciendo
    rec.start(1000);
  }
  /** Copia la escena al lienzo del video y le dibuja encima la hora, el marcador, el clima y las ultimas novedades. */
  function componer(ahora) {
    const { g, lienzo } = grabador;
    const W = lienzo.width, H = lienzo.height, s = H / 1080;
    g.drawImage(fuente(), 0, 0, W, H);
    const caja = (x, y, w, h) => {
      g.fillStyle = "rgba(13,17,23,.82)";
      g.beginPath();
      g.roundRect(x, y, w, h, 10 * s);
      g.fill();
    };
    g.textBaseline = "middle";
    const titulo = nombre() || "";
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
    if (!jugando() && grabador.fin == null) grabador.fin = ahora + 2500;  // al terminar deja ver las ultimas explosiones
    if (grabador.fin != null && ahora >= grabador.fin) grabador.terminar();
  }

  return {
    alternar: grabar,
    componer,
    activo: () => !!grabador,
    tipoVideo,
    /** Una novedad para el recuadro del video (quedan las ultimas cuatro). */
    novedad(texto) {
      ultimasNovedades.unshift(texto);
      ultimasNovedades.length = Math.min(ultimasNovedades.length, 4);
    },
    limpiarNovedades() { ultimasNovedades.length = 0; },
  };
}
