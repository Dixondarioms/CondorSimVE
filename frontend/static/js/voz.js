/* Comunicaciones por voz del Cóndor: las alertas en vivo se leen en voz alta, como por radio, con las voces en español
 * que trae el sistema (Windows: Helena, Laura, Pablo...; Android: la de Google). Funciona sin internet y cada puesto oye
 * solo los avisos de su bando (los que le llegan). Preferencias de cada puesto en el navegador (localStorage).
 * Las funciones puras (textoHablado, elegirVoz, debeHablar, leerPreferencias) se prueban en tests/voz.test.js. */
(function (raiz) {
  "use strict";

  const CLAVE = "condor.voz";
  const POR_DEFECTO = { activa: false, nivel: "criticas", voz: "", velocidad: 1.05, tono: true };
  const MAX_COLA = 4;

  // lectura de abreviaturas y simbolos (en orden: lo mas largo primero)
  const LECTURAS = [
    [/\bkm\/h\b/g, "kilómetros por hora"], [/\bkt\b/g, "nudos"], [/\bNM\b/g, "millas náuticas"],
    [/(\d)\s*km\b/g, "$1 kilómetros"], [/(\d)\s*m\b/g, "$1 metros"], [/(\d)\s*%/g, "$1 por ciento"],
    [/(\d)\s*min\b/g, "$1 minutos"], [/(\d)\s*h\b/g, "$1 horas"], [/×\s*(\d)/g, "por $1"], [/\bx(\d)\b/g, "por $1"],
    [/\bA-1\b/g, "A uno"], [/\bA-2\b/g, "A dos"], [/\bA-3\b/g, "A tres"], [/\bA-4\b/g, "A cuatro"],
    [/\bC-E\b/g, "C E"], [/\bJEM\b/g, "jem"], [/\bCMDTE\b/g, "comandante"], [/\bSTOL\b/g, "estol"],
    [/\bIFF\b/g, "i efe efe"], [/\bCSAR\b/g, "rescate en combate"], [/\bIA\b/g, "i a"],
    [/«|»|"/g, ""], [/\s*·\s*/g, ". "],
  ];

  /** Texto tal como se lee: sin la hora del principio, con las abreviaturas en palabras. */
  function textoHablado(texto, critica = false) {
    let t = String(texto || "").replace(/^\[\d\d:\d\d\]\s*/, "").trim();
    for (const [re, por] of LECTURAS) t = t.replace(re, por);
    return (critica ? "Atención. " : "") + t;
  }

  /** La voz a usar: la elegida por nombre; si no, una de Venezuela, de Latinoamérica o cualquiera en español. */
  function elegirVoz(voces, nombre = "") {
    const lista = (voces || []).filter((v) => /^es([-_]|$)/i.test(v.lang || ""));
    if (nombre) {
      const v = lista.find((x) => x.name === nombre);
      if (v) return v;
    }
    const por = (re) => lista.find((v) => re.test((v.lang || "").replace("_", "-")));
    return por(/^es-VE$/i) || por(/^es-(419|CO|MX|US|AR|CL|PE)$/i) || lista[0] || null;
  }

  function debeHablar(alerta, prefs) {
    if (!prefs || !prefs.activa || !alerta || !alerta.texto) return false;
    return prefs.nivel === "todas" || alerta.nivel === "critica";
  }

  function leerPreferencias(almacen) {
    try {
      const d = JSON.parse((almacen && almacen.getItem(CLAVE)) || "{}");
      return { ...POR_DEFECTO, ...(d && typeof d === "object" ? d : {}) };
    } catch (_) {
      return { ...POR_DEFECTO };
    }
  }

  function guardarPreferencias(almacen, prefs) {
    try { almacen.setItem(CLAVE, JSON.stringify(prefs)); } catch (_) { /* sin almacenamiento */ }
  }

  /** Locutor: lee en cola (un aviso por vez) con un tono corto de radio antes de cada uno. */
  function crear(entorno = raiz) {
    const sintesis = entorno.speechSynthesis;
    const Enunciado = entorno.SpeechSynthesisUtterance;
    let prefs = leerPreferencias(entorno.localStorage);
    const cola = [];
    let hablando = false;
    let audio = null;

    const disponible = () => !!(sintesis && Enunciado);
    const voces = () => (disponible() ? sintesis.getVoices() : []);

    function tono() {
      if (!prefs.tono) return Promise.resolve();
      try {
        const Ctx = entorno.AudioContext || entorno.webkitAudioContext;
        if (!Ctx) return Promise.resolve();
        audio = audio || new Ctx();
        const o = audio.createOscillator();
        const g = audio.createGain();
        o.type = "square";
        o.frequency.value = 1250;
        g.gain.setValueAtTime(0.05, audio.currentTime);
        g.gain.exponentialRampToValueAtTime(0.0001, audio.currentTime + 0.12);
        o.connect(g).connect(audio.destination);
        o.start();
        o.stop(audio.currentTime + 0.12);
        return new Promise((r) => setTimeout(r, 180));
      } catch (_) {
        return Promise.resolve();
      }
    }

    function siguiente() {
      if (hablando || !cola.length || !disponible()) return;
      hablando = true;
      const texto = cola.shift();
      tono().then(() => {
        const u = new Enunciado(texto);
        const v = elegirVoz(voces(), prefs.voz);
        if (v) { u.voice = v; u.lang = v.lang; } else u.lang = "es-ES";
        u.rate = Math.max(0.7, Math.min(1.5, Number(prefs.velocidad) || 1));
        u.onend = u.onerror = () => { hablando = false; siguiente(); };
        sintesis.speak(u);
      });
    }

    function decir(texto, critica = false) {
      if (!disponible()) return;
      cola.push(textoHablado(texto, critica));
      while (cola.length > MAX_COLA) cola.shift();  // si se acumulan, quedan los ultimos
      siguiente();
    }

    return {
      disponible,
      voces: () => voces().filter((v) => /^es([-_]|$)/i.test(v.lang || "")),
      preferencias: () => ({ ...prefs }),
      configurar(nuevas) {
        prefs = { ...prefs, ...nuevas };
        guardarPreferencias(entorno.localStorage, prefs);
        if (!prefs.activa) this.callar();
      },
      /** Una alerta en vivo: se lee si las preferencias lo piden. */
      alerta(a) { if (debeHablar(a, prefs)) decir(a.texto, a.nivel === "critica"); },
      probar() { decir("Prueba de comunicaciones del Cóndor. Contacto nuevo: aeronave desconocida a 40 km al norte.", false); },
      callar() { cola.length = 0; hablando = false; if (disponible()) sintesis.cancel(); },
    };
  }

  const api = { crear, textoHablado, elegirVoz, debeHablar, leerPreferencias, POR_DEFECTO };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else raiz.Voz = api;
})(typeof window !== "undefined" ? window : globalThis);
