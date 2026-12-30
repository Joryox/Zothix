"""Une los 6 pasos del análisis de una fotografía del cielo nocturno.

1. Leer la foto              (metadatos.py)       → fecha, lugar y sensores; la imagen de 1024 px
2. Separar el cielo          (segmentacion.py)    → qué cuadritos son cielo y cuáles techo, árbol o edificio
3. Encontrar las estrellas   (deteccion.py)       → los puntos de luz que hay dentro del cielo y las luces grandes
                             (sol.py)             → o, si la foto es de día, la luz que más se parece al Sol
4. Reconocer las estrellas   (reconocimiento.py)  → qué estrella es cada punto y hacia dónde apuntaba la cámara
                             (cuerpos.py)         → la Luna, el Sol y los planetas, con la hora y el lugar (astronomia.py)
5. Dibujar y evaluar         (superposicion.py, calidad.py) → las capas y la calidad del cielo
6. Explicar y recomendar     (explicacion.py)     → qué se ve en la foto, con palabras sencillas
                             (recomendacion.py)   → qué más buscar esta noche y por qué

Son tres verbos: el sistema Ve (pasos 1 y 2), Reconoce (3 y 4) y Explica (5 y 6).

Python puro: no sabe nada de Django ni de Oracle. Recibe el catálogo, el modelo y las fichas ya cargados y devuelve la
respuesta para el navegador y el registro que la capa web guarda en Oracle (nunca la foto).
"""
from __future__ import annotations

import base64
import io
import math
import time
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path

import numpy as np

from sothix.services.ia import (
    astronomia,
    calidad,
    cuerpos,
    deteccion,
    explicacion,
    metadatos,
    recomendacion,
    reconocimiento,
    segmentacion,
    sol,
    superposicion,
)
from sothix.services.ia.camara import Camara, ejes_locales, local_a_cielo, proyectar
from sothix.services.ia.catalogo import Catalogo, constelacion_de, ra_dec

CAMPO_POR_OMISION = 65.0   # grados del lado largo si no se sabe el lente (celular típico: 65–75°)
MAX_RECTAS = 0.01          # más rectas perfectas que esto = captura de pantalla o documento
MAX_FONDO = 0.40           # cielo más claro que esto (0 negro, 1 blanco): quizá es de día, atardecer o hay nubes iluminadas
MAX_AZUL = 0.40            # o con el canal azul así de alto: cielo de día (de noche casi siempre queda entre 0.02 y 0.2)
LUZ_DE_DIA = 5.0           # qué tan claro estaba el cielo (`claridad`): con esto o más era de día
OSCURA = 0.12              # foto casi negra: si el modelo no ve cielo, puede ser todo cielo, sin nada que lo delate
MAX_DETECCIONES = 300      # cuántos puntos de luz viajan al navegador
CALIDAD_JPEG = 85
TITULOS = {1: "Leer la foto", 2: "Separar el cielo", 3: "Encontrar las estrellas", 4: "Reconocer las estrellas",
           5: "Dibujar y evaluar", 6: "Explicar y recomendar"}
VERBOS = {1: "Ve", 2: "Ve", 3: "Reconoce", 4: "Reconoce", 5: "Explica", 6: "Explica"}
MODULOS = {1: [metadatos], 2: [segmentacion], 3: [deteccion], 4: [reconocimiento, cuerpos, astronomia],
           5: [superposicion, calidad], 6: [explicacion, recomendacion]}


@dataclass
class Resultado:
    respuesta: dict   # lo que se envía al navegador
    registro: dict    # lo que se guarda en Oracle (sin la foto)


def _jpeg(img) -> str:
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=CALIDAD_JPEG)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


def _angulo_norte(R: np.ndarray, mirada: np.ndarray) -> float:
    """Hacia dónde queda el norte del cielo en la foto: ángulo entre «arriba de la foto» y el norte celeste, medido
    hacia el este (0° = el norte arriba, 90° = el este arriba). `mirada` es la dirección del centro de la foto."""
    ra, dec = (math.radians(float(v)) for v in ra_dec(mirada))
    norte = np.array([-math.sin(dec) * math.cos(ra), -math.sin(dec) * math.sin(ra), math.cos(dec)])
    este = np.array([-math.sin(ra), math.cos(ra), 0.0])
    arriba = -R[:, 1]
    return round(math.degrees(math.atan2(float(arriba @ este), float(arriba @ norte))) % 360, 1)


class Pasos:
    """Lo que se enseña de cada paso: qué hizo, en qué archivos está y cuánto tardó desde que terminó el anterior."""

    def __init__(self) -> None:
        self.lista: list[dict] = []
        self.inicio = self.anterior = time.perf_counter()

    def agregar(self, n: int, resumen: str, modulos: list | None = None, **datos) -> None:
        ahora = time.perf_counter()
        self.lista.append(dict(n=n, titulo=TITULOS[n], verbo=VERBOS[n], segundos=round(ahora - self.anterior, 2),
                               modulos=[Path(m.__file__).name for m in modulos or MODULOS[n]], resumen=resumen, datos=datos))
        self.anterior = ahora


def _lista(nombres: list[str]) -> str:
    return nombres[0] if len(nombres) == 1 else ", ".join(nombres[:-1]) + " y " + nombres[-1]


def claridad(exposicion: float, fondo: float) -> float:
    """Qué tan claro estaba el cielo de verdad: cerca de -2 en una calle de noche y de 14 en un día soleado. La exposición dice
    cuánta luz había donde midió la cámara; `fondo` (0 negro, 1 blanco), qué tan claro salió el cielo. Se comparan con el
    gris medio (0.18 de la luz), que es el tono que la cámara busca; elevar a 2.2 pasa del brillo de la pantalla a luz.
    La exposición sola no basta: la Luna con zoom se toma con la misma que un paisaje de día, pero el cielo sale negro."""
    return exposicion + math.log2(max(fondo, 0.001) ** 2.2 / 0.18)


def _triangulo(t: reconocimiento.Triangulo, cat: Catalogo) -> dict:
    """Tres puntos de la foto y las tres estrellas del catálogo con las que se compararon."""
    ra, dec = ra_dec(cat.vec[list(t.estrellas)])
    return dict(puntos=[[round(float(v), 1) for v in p] for p in t.puntos], coinciden=t.coinciden,
                estrellas=[dict(hip=int(cat.hip[j]), nombre=cat.etiqueta(j), ra=round(float(a), 3), dec=round(float(d), 3))
                           for j, a, d in zip(t.estrellas, ra, dec, strict=True)])


def _con_el_sol(respuesta: dict, registro: dict, el_sol: cuerpos.Respuesta, cielo: dict | None, pasos: Pasos) -> Resultado:
    """La respuesta cuando la foto es de día y el Sol sale en ella. No se dibujan las constelaciones: no se ven."""
    luz, astros = asdict(el_sol.luz), cuerpos.astros(el_sol)
    del pasos.lista[2:]
    pasos.agregar(3, "De día no se ven estrellas, así que busqué el Sol. Tres redes neuronales pequeñas miraron las luces que "
                  f"más resaltan, de cerca y de lejos. La que más se parece al Sol tiene {luz['parecido']:.2f} de 1.",
                  modulos=[sol], luces_grandes=[luz])
    pasos.agregar(4, f"{el_sol.titulo} Cómo lo supe: {el_sol.porque}", modulos=[cuerpos, astronomia], exito=False,
                  modo=respuesta["modo"], regla=el_sol.regla)
    registro.update(estrellas_detectadas=0, cuerpos=astros)
    respuesta.update(mensaje=f"{el_sol.titulo} De día, su luz no deja ver las demás estrellas.", cuerpos=cielo, astros=astros,
                     sol=dict(el_sol.como_dict(), detalle=cuerpos.describir_sol(cielo)))
    return Resultado(respuesta, registro)


def analizar(contenido: bytes, cat: Catalogo, modelo: segmentacion.Modelo | None = None,
             fecha: datetime | str | None = None, lat: float | None = None, lon: float | None = None,
             alt_m: float | None = None, zona: str | None = None, rumbo: float | None = None,
             altura: float | None = None, giro: float | None = None, campo: float | None = None,
             exposicion: float | None = None, lugar: str | None = None, fichas: dict[str, dict] | None = None,
             ahora: datetime | None = None) -> Resultado:
    """Los 6 pasos. `lugar` es el nombre del lugar, si se eligió de la lista. `fichas` son las que ya revisó una persona.
    `ahora` es el momento en que se pide (sin él, el del reloj): de él sale qué se puede buscar esta noche."""
    pasos = Pasos()
    foto = metadatos.preparar(contenido)
    md = metadatos.combinar(metadatos.leer_metadatos(contenido), fecha=fecha, lat=lat, lon=lon, alt_m=alt_m,
                            nombre_zona=zona, rumbo=rumbo, altura=altura, giro=giro, campo=campo, exposicion=exposicion)
    r = _ver_y_reconocer(foto, md, cat, modelo, pasos)

    # 6 · Explicar y recomendar. Solo usa lo que ya está en la respuesta, así que no puede decir algo que no se midió. Lo que
    # haya tardado una búsqueda de estrellas que no sirvió no es de este paso.
    pasos.anterior = time.perf_counter()
    fichas = fichas or {}
    noche = explicacion.esta_noche(cat, ahora or datetime.now(UTC), md.lat, md.lon, lugar, fichas,
                                   recomendacion.de_la_foto(r.respuesta, cat))
    r.respuesta.update(explicacion=explicacion.explicar(r.respuesta, cat, fichas), recomendacion=noche)
    pasos.agregar(6, explicacion.resumen(noche), probados=noche["probados"])
    segundos = round(time.perf_counter() - pasos.inicio, 2)
    r.respuesta["segundos"] = r.registro["segundos"] = segundos
    r.registro["recomendaciones"] = [{k: x[k] for k in ("nombre", "tipo", "puntaje", "regla", "porque")}
                                     for x in noche["lista"]]
    return r


def _ver_y_reconocer(foto: metadatos.Foto, md: metadatos.Metadatos, cat: Catalogo, modelo: segmentacion.Modelo | None,
                     pasos: Pasos) -> Resultado:
    """Los pasos 1 a 5. Terminan antes si la foto es de día o si no hay cielo en el que buscar."""
    # 1 · Leer la foto
    hay_lugar = md.fecha is not None and md.lat is not None and md.lon is not None
    partes = [f"Foto de {foto.tamano_original[0]} × {foto.tamano_original[1]} px"]
    if md.camara:
        partes.append(f"tomada con {md.camara}")
    partes.append(f"el {md.fecha:%d/%m/%Y a las %H:%M}" if md.fecha else "sin fecha")
    partes.append("con lugar" if md.lat is not None else "sin lugar")
    if md.tiene_sensores():
        partes.append(f"apuntando al {astronomia.direccion(md.rumbo)} a {md.altura:.0f}° de altura")
    pasos.agregar(1, ", ".join(partes) + ".", metadatos=md.como_dict(), ancho=foto.ancho, alto=foto.alto,
                  tamano_original=list(foto.tamano_original))

    # 2 · Separar el cielo
    rectas = segmentacion.rectas_perfectas(foto.rgb)
    sep = segmentacion.separar(foto.rgb, modelo)
    gris = deteccion.gris(foto.rgb)
    # Una foto casi negra en la que el modelo no ve cielo puede ser un cielo completo, sin techo ni árboles que lo
    # delaten. Se busca en toda la foto: si no es cielo, el paso 4 no reconocerá nada.
    todo = sep.fraccion < segmentacion.MIN_CIELO and float(np.median(gris)) < OSCURA
    if todo:
        sep = segmentacion.todo_cielo(sep)
    pasos.agregar(2, ("La foto es casi negra y no se distingue nada que no sea cielo: se busca en toda la foto." if todo
                      else f"El {sep.fraccion:.0%} de la foto es cielo; el resto se ignora para buscar estrellas "
                           f"(modelo: {segmentacion.NOMBRES[sep.modelo]})."), **sep.como_dict())
    respuesta = dict(imagen=_jpeg(foto.imagen), ancho=foto.ancho, alto=foto.alto, metadatos=md.como_dict(),
                     pasos=pasos.lista, reconocida=False, modo="sin reconocer", motivo=None, capas=None, orientacion=None, calidad=None,
                     cuerpos=None, luna=None, sol=None, astros=[], constelaciones=[], estrellas=[], centro=None)
    registro = dict(fecha_foto=md.fecha, lat=md.lat, lon=md.lon, origen=md.origen, rumbo=md.rumbo, altura=md.altura,
                    giro=md.giro, ancho=foto.ancho, alto=foto.alto, fraccion_cielo=round(sep.fraccion, 3),
                    estrellas_detectadas=0, estrellas_reconocidas=0, reconocida=False, modo="sin reconocer",
                    centro_ra=None, centro_dec=None, angulo_norte=None, campo_ancho=None, campo_alto=None,
                    error_px=None, confianza_log10=None, indice_calidad=None, calidad=None, estrellas=[],
                    constelaciones=[], cuerpos=[])
    fondo = float(np.median(gris[sep.mascara])) if sep.mascara.any() else 0.0
    azul = float(np.median(foto.rgb[..., 2][sep.mascara])) if sep.mascara.any() else 0.0
    # ¿Era de día? Con los datos de la cámara se sabe qué tan claro estaba el cielo. Si la foto no los trae (WhatsApp los
    # borra), se ve si salió claro o si a esa hora el Sol estaba arriba.
    cielo = astronomia.cielo(md.fecha, md.lat, md.lon, md.alt_m or 0.0) if md.fecha is not None else None
    sensores = ejes_locales(md.rumbo, md.altura, md.giro or 0.0) if md.tiene_sensores() else None
    supuesta = Camara.con_campo(foto.ancho, foto.alto, md.campo_deg() or CAMPO_POR_OMISION)   # el lente de un celular
    claro = fondo >= MAX_FONDO or azul >= MAX_AZUL
    sol_arriba = hay_lugar and cielo["sol"]["alt"] >= cuerpos.SOL_ARRIBA
    de_dia = claro or sol_arriba if md.exposicion is None else claridad(md.exposicion, fondo) >= LUZ_DE_DIA

    def buscar_el_sol(minimo: float = sol.SE_PARECE) -> Resultado | None:
        el_sol = cuerpos.sol(sol.luz_del_sol(foto.rgb, sep.mascara), supuesta, cielo, sensores, minimo)
        return _con_el_sol(respuesta, registro, el_sol, cielo, pasos) if el_sol else None

    motivo = None
    if rectas > MAX_RECTAS:
        motivo = "captura", "Parece una captura de pantalla o un documento: tiene muchas líneas rectas perfectas."
    elif de_dia and md.exposicion is not None and (con_sol := buscar_el_sol()):
        return con_sol
    elif sep.fraccion < segmentacion.MIN_CIELO:
        motivo = "poco cielo", f"Casi no hay cielo en la foto ({sep.fraccion:.0%}). Apunta la cámara más hacia arriba."
    if motivo:
        respuesta.update(motivo=motivo[0], mensaje=motivo[1], cuerpos=cielo)
        return Resultado(respuesta, registro)

    # 3 · Encontrar las estrellas (solo dentro del cielo)
    det = deteccion.detectar(gris, sep.mascara)
    luces = deteccion.luces_grandes(gris, sep.mascara)
    rech = det.rechazadas
    descartes = ", ".join(f"{v} {k.replace('_', ' ')}" for k, v in rech.items() if v)
    aparte = "" if not luces else (" Aparte hay una luz grande: puede ser la Luna o un foco." if len(luces) == 1 else
                                   f" Aparte hay {len(luces)} luces grandes: pueden ser la Luna o focos.")
    pasos.agregar(
        3, f"{len(det)} puntos de luz dentro del cielo" + (f" (se descartaron {descartes})." if descartes else ".") + aparte,
        detectadas=det.como_lista(MAX_DETECCIONES), total=len(det), ruido=round(det.sigma, 4),
        umbral=round(det.umbral, 4), brillo_fondo=round(det.brillo_fondo, 3), rechazadas=rech,
        luces_grandes=[asdict(luz) for luz in luces])
    registro["estrellas_detectadas"] = len(det)

    # 4 · Reconocer las estrellas, la Luna y los planetas
    local = local_a_cielo(md.fecha, md.lat, md.lon, md.alt_m or 0.0) if hay_lugar else None
    pista = local @ sensores if local is not None and sensores is not None else None
    solucion = reconocimiento.reconocer(det.xy, det.flujo, foto.ancho, foto.alto, cat, campo=md.campo_deg(), pista=pista)
    if not solucion.exito and pista is not None:
        # La brújula del celular puede estar muy equivocada (cerca de metales o sin calibrar): se busca también a
        # ciegas, que no depende de ella.
        ciegas = reconocimiento.reconocer(det.xy, det.flujo, foto.ancho, foto.alto, cat, campo=md.campo_deg())
        ciegas.segundos += solucion.segundos
        ciegas.hipotesis += solucion.hipotesis
        if ciegas.exito:
            solucion = ciegas
    # Sin los datos de la cámara, primero se buscan estrellas: una foto larga de noche también puede salir clara. Si el cielo no
    # salió ni claro ni negro, puede ser el atardecer o la noche: solo se acepta una luz que se parezca mucho al Sol.
    if md.exposicion is None and not solucion.exito and (de_dia or fondo >= OSCURA) and \
            (con_sol := buscar_el_sol(sol.SE_PARECE if de_dia else sol.SE_PARECE_MUCHO)):
        return con_sol
    pares = solucion.pares if solucion.exito else []
    # ¿La fecha y el lugar pueden ser ciertos? ¿Alguna luz grande es la Luna? Si no se reconocieron estrellas, se supone el
    # lente de un celular.
    alturas = np.degrees(np.arcsin(np.clip(cat.vec[[j for _, j in pares]] @ local[:, 2], -1, 1))) if local is not None else []
    luna = cuerpos.datos(cielo, alturas) or cuerpos.luna(
        luces, solucion.camara if solucion.exito else supuesta, solucion.R if solucion.exito else None, cielo, sensores,
        de_noche=not claro and not (de_dia and fondo >= OSCURA))
    if not solucion.exito and claro and not (luna and luna.es_la_luna):
        # Un cielo claro no se descarta de entrada (una foto nocturna de larga exposición también sale clara), pero si
        # además no se reconoce nada, lo más probable es que no se vean estrellas: se explica así y se termina.
        del pasos.lista[2:]
        registro["estrellas_detectadas"] = 0
        arriba = hay_lugar and cielo["luna"]["sobre_horizonte"]
        respuesta.update(motivo="cielo claro", cuerpos=cielo, mensaje=(
            f"El cielo de la foto es muy claro (brillo {fondo:.2f} de 1) y no reconocí ninguna estrella: parece de día, "
            f"del atardecer o con nubes iluminadas." +
            (f" A esa hora la Luna ya había salido: estaba {cuerpos.donde(cielo['luna'])}." if arriba else "")))
        return Resultado(respuesta, registro)
    R, cam, modo = None, None, "sin reconocer"
    if solucion.exito:
        R, cam, modo = solucion.R, solucion.camara, solucion.modo
    elif luna and luna.regla == 5:   # la Luna dice cuánto se equivocó la brújula
        R, cam, modo = local @ cuerpos.corregir(sensores, luna.luz, supuesta, cielo["luna"]), supuesta, "corregida con la Luna"
    elif pista is not None and not (luna and luna.regla == 6):   # si la Luna desmiente a la brújula, no se dibuja con ella
        R, cam, modo = pista, supuesta, "estimada con la brújula"

    estrellas, por_constelacion = [], {}
    if pares:
        xy_pred, _ = proyectar(R, cam, cat.vec[[j for _, j in pares]])
        for (i, j), pred in zip(pares, xy_pred, strict=True):
            err = float(np.hypot(*(pred - det.xy[i])))
            estrellas.append(dict(hip=int(cat.hip[j]), nombre=cat.etiqueta(j), constelacion=str(cat.constelacion[j]),
                                  magnitud=round(float(cat.magnitud[j]), 2), x=round(float(det.xy[i, 0]), 1),
                                  y=round(float(det.xy[i, 1]), 1), error_px=round(err, 2)))
            por_constelacion[str(cat.constelacion[j])] = por_constelacion.get(str(cat.constelacion[j]), 0) + 1
    constelaciones = [dict(abreviatura=ab, nombre=cat.constelaciones.get(ab, {}).get("nombre", ab), estrellas=n)
                      for ab, n in sorted(por_constelacion.items(), key=lambda x: -x[1])]
    log10 = round(solucion.log_posibilidades / math.log(10), 1) if solucion.log_posibilidades else None
    if solucion.exito:
        nombres = [c["nombre"] for c in constelaciones[:3]]
        resumen4 = (f"Reconocí {len(pares)} estrellas ({_lista(nombres)}) con {solucion.intento}. La respuesta es "
                    f"10^{log10:.0f} veces más probable que una coincidencia por casualidad; error medio de "
                    f"{solucion.error_px:.2f} px.")
    else:
        resumen4 = "No pude reconocer las estrellas: " + solucion.motivo[0].lower() + solucion.motivo[1:]
        if modo == "estimada con la brújula":
            resumen4 += " Se dibuja la posición estimada con la brújula del celular (puede fallar de 10 a 20°)."
        elif modo == "corregida con la Luna":
            resumen4 += " Se dibuja lo que dice la brújula del celular, corregida con la Luna."
    if luna:
        resumen4 += f" {luna.titulo} Cómo lo supe: {luna.porque}"
    pasos.agregar(
        4, resumen4, exito=solucion.exito, modo=modo, intento=solucion.intento, pares=[[int(i), int(j)] for i, j in pares],
        hipotesis=solucion.hipotesis, confianza_log10=log10, error_px=solucion.error_px,
        campo=None if cam is None else [round(c, 1) for c in cam.campo()], k1=None if cam is None else round(cam.k1, 4),
        triangulo=_triangulo(solucion.triangulo, cat) if solucion.exito else None,
        descartados=[_triangulo(t, cat) for t in solucion.descartados] if solucion.exito else [],
        regla=luna.regla if luna else None)

    # 5 · Dibujar y evaluar
    lim = calidad.magnitud_limite(det.flujo, [det.flujo[i] for i, _ in pares],
                                  [cat.magnitud[j] for _, j in pares]) if pares else None
    no_cuadra = luna is not None and luna.respuesta == cuerpos.NO_CUADRA
    capas = superposicion.capas(R, cam, cat, None if no_cuadra else local) if R is not None else None
    astros = cuerpos.astros(luna, det, cam, R, cielo, segura=modo != "estimada con la brújula",
                            usados={i for i, _ in pares}, cero=lim["cero"] if lim else None)
    # Sin estrellas reconocidas no se califica el cielo: los puntos de luz pueden ser nubes iluminadas o ruido.
    q = None
    if lim:
        q = calidad.evaluar(det.brillo_fondo, lim["magnitud"], cielo["fase_clave"] if cielo else None,
                            cielo["luna"] if cielo else None)
        q["calibracion"] = lim
    dibujado = []
    if capas:
        dibujado.append(f"{len(capas['lineas'])} líneas de constelaciones")
        if capas["horizonte"]:
            dibujado.append("el horizonte")
    vistos, calculados = ([cuerpos.con_articulo(a["nombre"]) for a in astros if a["visto"] == v] for v in (True, False))
    resumen5 = (("Dibujé " + _lista(dibujado) + ". " if dibujado else "") +
                (f"Con círculo lleno, lo que vi: {_lista(vistos)}. " if vistos else "") +
                (f"Con círculo punteado, lo que solo calculé: {_lista(calculados)}. " if calculados else "") +
                (q["mensaje"] if q else "No califico qué tan oscuro es el cielo porque no reconocí sus estrellas."))
    pasos.agregar(5, resumen5, calidad=q)

    centro = None
    if R is not None:
        mirada = R @ cam.mirada()
        ra, dec = (float(v) for v in ra_dec(mirada))
        ab = constelacion_de(ra, dec)
        centro = dict(ra=round(ra, 3), dec=round(dec, 3), constelacion=ab,
                      constelacion_nombre=cat.constelaciones.get(ab, {}).get("nombre", ab),
                      angulo_norte=_angulo_norte(R, mirada))
    if solucion.exito:
        mensaje = (f"Reconocí {len(pares)} estrellas de {_lista([c['nombre'] for c in constelaciones[:3]])}. "
                   f"La cámara apuntaba hacia {centro['constelacion_nombre']}.")
    elif modo == "corregida con la Luna":
        mensaje = "No reconocí estrellas; muestro lo que debería verse según la brújula, corregida con la Luna."
    elif modo == "estimada con la brújula":
        mensaje = "No reconocí suficientes estrellas; muestro lo que debería verse según la brújula del celular."
    elif luna and luna.es_la_luna:
        mensaje = "No reconocí estrellas en esta foto."
    else:
        mensaje = ("No pude reconocer las estrellas. Prueba con una foto más oscura y nítida (modo noche, celular "
                   "apoyado) que muestre al menos 10 estrellas.")
    if luna:   # lo primero que se dice es qué es la luz grande, que es lo que más llama la atención
        mensaje = f"{luna.titulo} {mensaje}"
        respuesta["luna"] = dict(luna.como_dict(), detalle=cuerpos.describir(cielo["luna"])
                                 if cielo and luna.es_la_luna else None)
    # Hacia dónde apuntaba la cámara y su lente (camara.py): con esto el navegador dibuja cualquier punto del cielo.
    orientacion = None if R is None else dict(R=[[round(float(v), 6) for v in fila] for fila in R], f=round(cam.f, 2),
                                              k1=round(cam.k1, 5), dx=round(cam.dx, 2), dy=round(cam.dy, 2))
    respuesta.update(reconocida=solucion.exito, modo=modo, mensaje=mensaje, capas=capas, orientacion=orientacion, calidad=q,
                     cuerpos=cielo, astros=astros, constelaciones=constelaciones, estrellas=estrellas, centro=centro)
    registro.update(
        estrellas_reconocidas=len(pares), reconocida=solucion.exito, modo=modo,
        centro_ra=centro["ra"] if centro else None, centro_dec=centro["dec"] if centro else None,
        angulo_norte=centro["angulo_norte"] if centro else None,
        campo_ancho=round(cam.campo()[0], 1) if cam else None, campo_alto=round(cam.campo()[1], 1) if cam else None,
        error_px=solucion.error_px, confianza_log10=log10,
        indice_calidad=q["indice"] if q else None, calidad=q["categoria"] if q else None, estrellas=estrellas,
        constelaciones=constelaciones, cuerpos=astros)
    return Resultado(respuesta, registro)
