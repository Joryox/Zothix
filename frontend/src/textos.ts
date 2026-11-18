// Textos de la interfaz (un solo lugar; la interfaz no escribe cadenas sueltas).
export const T = {
  marca: "SothiX",
  lema: "Space Object Detection",
  nav: { panel: "Panel", piensa: "Cómo piensa", mapa: "Mapa", plan: "Plan", modelos: "Modelos", reto: "Reto", glosario: "Glosario" },
  panel: {
    titulo: "Lo raro del cielo, primero",
    sub: "Nadie puede revisar millones de alertas por noche. SothiX descarta los defectos, entiende cómo cambia cada objeto y te dice cuáles mirar primero y a qué hora observarlos desde México.",
    objetos: "Objetos analizados", detecciones: "Detecciones", candidatos: "Candidatos pendientes",
    descartados: "Descartados por el agente", lista: "Candidatos priorizados", vacio: "Todavía no hay candidatos.",
    prioridad: "Prioridad", preal: "Prob. real", anomalia: "Anomalía",
  },
  detalle: {
    volver: "Volver al panel", recortes: "Recortes de la alerta", curva: "Curva de luz",
    razon: "Por qué este orden", modelos: "Qué dice cada modelo", broker: "Clasificación del broker",
    ciencia: "Ciencia", plantilla: "Plantilla", diferencia: "Diferencia",
    aviso: "Candidato para revisión humana. No es un descubrimiento ni se reporta a catálogos oficiales.",
  },
  plan: {
    titulo: "Plan de observación de esta noche", observatorio: "Observatorio", regenerar: "Recalcular",
    vacio: "Ningún candidato cumple las restricciones esta noche.", hora: "Hora local",
    altura: "Altura", luna: "Separación de la Luna", voraz: "Estrategia voraz", optimo: "Plan óptimo",
  },
  modelos: {
    titulo: "Modelos y resultados medidos", base: "Línea base", principal: "Modelo principal",
    nota: "Métricas sobre el conjunto de prueba, separado del entrenamiento y la validación.",
  },
  tema: { claro: "Modo claro", oscuro: "Modo oscuro" },
  error: "No se pudo conectar con la API. ¿Está encendido el sistema?",
  cargando: "Cargando…",
};
