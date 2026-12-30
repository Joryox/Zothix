import type { Noche, Paso, Resultado } from "../api";

const paso = (n: number, titulo: string, resumen: string, datos: Record<string, unknown> = {}): Paso =>
  ({ n, titulo, resumen, datos, verbo: n < 3 ? "Ve" : n < 5 ? "Reconoce" : "Explica", segundos: 0.4, modulos: ["analisis.py"] });

const NOCHE: Noche = {
  momento: "2026-12-28T21:00:00-06:00", es_ahora: true, oscurece: true, cuando: "Ahora mismo", lugar: "TESH (Huixquilucan)", lugar_supuesto: false,
  nota: null, luz: 0.4, probados: 14, lista: [
    { clave: "32349", nombre: "Sirio", tipo: "estrella", constelacion: "CMa", frase: "Busca a Sirio.", que_es: "Es la estrella más brillante de la noche.", donde: "Al sureste, a media altura.",
      porque: "En tu foto, el cinturón de Orión apunta hacia ahí.", ficha: null, puntaje: 0.87, regla: 1,
      reglas: [{ regla: 5, si: "brilla mucho y está a media altura", fuerza: 0.6, valor: 0.7 }, { regla: 1, si: "una figura de la foto apunta hacia ella", fuerza: 1, valor: 1 }],
      facil: true, alt: 35, az: 130, ra: 101.3, dec: -16.7, flecha: [25930, 26311, 26727] },
    { clave: "Aur", nombre: "el Cochero", tipo: "constelación", constelacion: "Aur", frase: "Busca el Cochero.", que_es: "Es una constelación. Su estrella más brillante es Capella.", donde: "Al noreste, muy arriba.",
      porque: "Sus estrellas brillan mucho y está muy arriba.", ficha: null, puntaje: 0.8, regla: 4, reglas: [{ regla: 4, si: "brilla mucho y está muy arriba", fuerza: 0.9, valor: 0.85 }],
      facil: true, alt: 62, az: 40, ra: 82, dec: 41, flecha: null },
  ],
};
/** Una respuesta de POST /analisis inventada pero con la forma real (la de sothix/services/ia/analisis.py). */
export const RESULTADO: Resultado = {
  id: 41, imagen: "data:image/jpeg;base64,AAAA", ancho: 1024, alto: 768,
  metadatos: { fecha: "2026-12-28T21:00:00-06:00", lat: 19.36, lon: -99.35, rumbo: 120, altura: 40, giro: 0, camara: "Celular de prueba", origen: "sensores", campo_deg: 68, focal_35mm: 26 },
  pasos: [
    paso(1, "Leer la foto", "Foto de 4000 × 3000 px, tomada con Celular de prueba."),
    paso(2, "Separar el cielo", "El 75 % de la foto es cielo.", { filas: 2, columnas: 2, bloque: 32, cielo: [[1, 1], [0, 1]], fraccion: 0.75, modelo: "bosque_aleatorio", modelo_nombre: "Bosque aleatorio" }),
    paso(3, "Encontrar las estrellas", "3 puntos de luz dentro del cielo.", { detectadas: [{ x: 10, y: 10, flujo: 1, snr: 30 }, { x: 20, y: 30, flujo: 0.5, snr: 20 }, { x: 50, y: 40, flujo: 0.2, snr: 9 }], total: 3, ruido: 0.01, umbral: 0.05, brillo_fondo: 0.04, rechazadas: {} }),
    paso(4, "Reconocer las estrellas", "Reconocí 3 estrellas (Orión).", { exito: true, modo: "con brújula", pares: [[0, 1], [1, 2], [2, 3]], hipotesis: 1234, confianza_log10: 14, error_px: 0.8, campo: [68, 53], k1: 0 }),
    paso(5, "Dibujar y evaluar", "Dibujé 2 líneas de constelaciones. Cielo rural (índice 0.70 de 1).", { calidad: {
      aplica: true, indice: 0.7, categoria: "rural", mensaje: "Cielo rural (índice 0.70 de 1).", notas: [],
      entrada: { brillo_fondo: 0.04, magnitud_limite: 5.2 },
      pertenencias: { alcance: { bajo: 0, medio: 0.3, alto: 0.7 }, fondo: { oscuro: 1, medio: 0, claro: 0 } },
      reglas: [{ regla: "Si el alcance (estrella más débil) es alto y el fondo es oscuro → cielo muy oscuro", conclusion: "muy oscuro", fuerza: 0.7 }],
      calibracion: null } }),
    paso(6, "Explicar y recomendar", "Probé 8 reglas con 14 cosas que se ven esta noche. Ganó Sirio, con 0.87 de 1.", { probados: 14 }),
  ],
  reconocida: true, modo: "con brújula", mensaje: "Reconocí 3 estrellas de Orión. La cámara apuntaba hacia Orión.",
  capas: {
    lineas: [{ constelacion: "Ori", tramos: [[[10, 10], [20, 30]], [[20, 30], [50, 40]]] }],
    constelaciones: [{ abreviatura: "Ori", nombre: "Orión", x: 30, y: 25, rango: 1 }],
    estrellas: [{ hip: 27989, x: 200, y: 150, magnitud: 0.5, color_bv: 1.8, nombre: "Betelgeuse", designacion: "α Ori" }],
    horizonte: [[[0, 700], [1024, 690]]],
    cardinales: [{ texto: "E", x: 500, y: 695 }],
  },
  calidad: null, cuerpos: null, luna: null, sol: null,
  astros: [{ clave: "jupiter", nombre: "Júpiter", visto: true, certeza: "es", x: 300, y: 200, radio: null, separacion: 0.2 },
    { clave: "mars", nombre: "Marte", visto: false, certeza: null, x: 600, y: 300, radio: null, separacion: null }],
  constelaciones: [{ abreviatura: "Ori", nombre: "Orión", estrellas: 3 }],
  estrellas: [
    { hip: 27989, nombre: "Betelgeuse", constelacion: "Ori", magnitud: 0.5, x: 10, y: 10, error_px: 0.5 },
    { hip: 24436, nombre: "Rigel", constelacion: "Ori", magnitud: 0.1, x: 20, y: 30, error_px: 1.1 },
    { hip: 26727, nombre: "Alnitak", constelacion: "Ori", magnitud: 1.7, x: 50, y: 40, error_px: 0.8 },
  ],
  centro: { ra: 83.8, dec: -1.2, constelacion: "Ori", constelacion_nombre: "Orión", angulo_norte: 12 },
  explicacion: { que_ves: ["Estás viendo a Orión.", "Es una constelación. Su estrella más brillante es Rigel.", "También salió Júpiter, que es un planeta."],
    oscuridad: "El cielo estaba oscuro: reconocí 3 estrellas.", aviso: null, lo_que_si_se: [], como_lo_supe: null, pregunta: null, consejos: [], ficha: null },
  recomendacion: NOCHE,
  guardado: { id: 41, foto: false, lugar: false, tablas: [{ tabla: "analisis", filas: 1 }, { tabla: "estrella_reconocida", filas: 3 }, { tabla: "recomendacion", filas: 2 }] },
  segundos: 2.3,
};
/** Una foto en la que solo se reconoció la Luna, sin saber cuándo ni dónde se tomó. */
export const SOLO_LUNA: Resultado = {
  ...RESULTADO, id: 42, reconocida: false, modo: "sin reconocer", capas: null, calidad: null, centro: null, constelaciones: [], estrellas: [],
  metadatos: { ...RESULTADO.metadatos, fecha: null, lat: null, lon: null, rumbo: null, altura: null, giro: null, origen: "ninguno" },
  mensaje: "Parece la Luna, el satélite de la Tierra. No reconocí estrellas en esta foto.",
  luna: { regla: 9, respuesta: "parece", titulo: "Parece la Luna, el satélite de la Tierra.", detalle: null,
    porque: "es la única luz grande rodeada de puro cielo. Un foco lejano podría verse igual.", pregunta: "¿Cuándo y dónde la tomaste? Así lo compruebo." },
  explicacion: { que_ves: ["Parece la Luna, el satélite de la Tierra."], oscuridad: null, aviso: null, lo_que_si_se: [],
    como_lo_supe: "Es la única luz grande rodeada de puro cielo. Un foco lejano podría verse igual.", pregunta: "¿Cuándo y dónde la tomaste? Así lo compruebo.", consejos: [], ficha: null },
  astros: [{ clave: "moon", nombre: "Luna", visto: true, certeza: "parece", x: 500, y: 300, radio: 30, separacion: null }],
};
/** Una foto de día con el Sol, con su fecha y su lugar. No hay paso 5: de día no se dibujan las constelaciones. */
export const CON_SOL: Resultado = {
  ...SOLO_LUNA, id: 43, metadatos: { ...RESULTADO.metadatos, rumbo: null, altura: null, giro: null, origen: "exif" }, luna: null,
  pasos: [RESULTADO.pasos[0], RESULTADO.pasos[1],
    paso(3, "Encontrar las estrellas", "De día no se ven estrellas, así que busqué el Sol.", { luces_grandes: [{ x: 500, y: 300, diametro: 60 }] }),
    paso(4, "Reconocer las estrellas", "Casi seguro es el Sol.", { exito: false, modo: "sin reconocer", regla: 11 }), RESULTADO.pasos[5]],
  mensaje: "Casi seguro es el Sol, la estrella más cercana a la Tierra. De día, su luz no deja ver las demás estrellas.",
  sol: { regla: 11, respuesta: "casi seguro", titulo: "Casi seguro es el Sol, la estrella más cercana a la Tierra.", detalle: "Estaba al oeste, a 20° de altura. Nunca lo mires directo: daña los ojos.",
    porque: "su luz se parece mucho a la del Sol. A esa hora, el Sol estaba al oeste, a 20° de altura.", pregunta: null },
  explicacion: { que_ves: ["Casi seguro es el Sol, la estrella más cercana a la Tierra.", "Nunca lo mires directo: daña los ojos."], oscuridad: null, aviso: null, lo_que_si_se: [],
    como_lo_supe: "Su luz se parece mucho a la del Sol. A esa hora, el Sol estaba al oeste, a 20° de altura.", pregunta: null, consejos: [], ficha: null },
  astros: [{ clave: "sun", nombre: "Sol", visto: true, certeza: "casi seguro", x: 500, y: 300, radio: 30, separacion: null }],
};
RESULTADO.calidad = (RESULTADO.pasos[4].datos as { calidad: Resultado["calidad"] }).calidad;

/** Un `fetch` falso: cada ruta responde lo que diga `rutas` (por inicio de la ruta); lo demás, 404. */
export function fetchFalso(rutas: Record<string, unknown | ((init?: RequestInit) => { estado: number; cuerpo: unknown })>) {
  return async (url: string, init?: RequestInit) => {
    const clave = Object.keys(rutas).sort((a, b) => b.length - a.length).find((k) => url.startsWith(k));
    const r = clave === undefined ? { estado: 404, cuerpo: { detail: "no existe" } }
      : typeof rutas[clave] === "function" ? (rutas[clave] as (i?: RequestInit) => { estado: number; cuerpo: unknown })(init)
        : { estado: 200, cuerpo: rutas[clave] };
    return { ok: r.estado < 400, status: r.estado, json: async () => r.cuerpo } as Response;
  };
}
