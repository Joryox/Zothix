"""Los diagramas del documento en PlantUML (notación UML estándar), dibujados con la imagen oficial de Docker
plantuml/plantuml (trae Graphviz). Cada diagrama tiene como máximo unos 12 elementos.

El entidad-relación se genera del esquema real de Oracle (docgen/esquema.py), así siempre coincide con la base.
Las fuentes .puml quedan junto a las imágenes en docs/generado/diagramas/ para revisarlas o editarlas."""
from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

GEN = Path(__file__).resolve().parents[2] / "docs" / "generado"
DIAG = GEN / "diagramas"
IMAGEN = "plantuml/plantuml:latest"

ESTILO = """skinparam shadowing false
skinparam defaultFontName "DejaVu Sans"
skinparam defaultFontSize 12
skinparam backgroundColor white
skinparam roundCorner 10
skinparam ArrowColor #0b2a4a
skinparam ArrowFontSize 11
skinparam ArrowThickness 1.2
skinparam ActorBorderColor #0b2a4a
skinparam ActorBackgroundColor #eef5fc
skinparam UsecaseBorderColor #0a5c9e
skinparam UsecaseBackgroundColor #eef5fc
skinparam RectangleBorderColor #0b2a4a
skinparam ComponentBorderColor #0a5c9e
skinparam ComponentBackgroundColor #eef5fc
skinparam NodeBorderColor #0b2a4a
skinparam NodeBackgroundColor #f8fafc
skinparam DatabaseBorderColor #0a5c9e
skinparam DatabaseBackgroundColor #eef5fc
skinparam PackageBorderColor #0b2a4a
skinparam ParticipantBorderColor #0a5c9e
skinparam ParticipantBackgroundColor #eef5fc
skinparam SequenceLifeLineBorderColor #9ca3af
skinparam SequenceGroupBorderColor #9ca3af
skinparam ActivityBorderColor #0a5c9e
skinparam ActivityBackgroundColor #eef5fc
skinparam ActivityDiamondBorderColor #0b2a4a
skinparam ActivityDiamondBackgroundColor #fff7e6
skinparam StateBorderColor #0a5c9e
skinparam StateBackgroundColor #eef5fc
skinparam ClassBorderColor #0a5c9e
skinparam ClassBackgroundColor #f8fafc
skinparam ClassHeaderBackgroundColor #eef5fc
skinparam NoteBorderColor #b45309
skinparam NoteBackgroundColor #fff7e6
"""


def _uml(nombre: str, cuerpo: str) -> str:
    return f"@startuml {nombre}\n{ESTILO}{cuerpo.strip()}\n@enduml\n"


CASOS_USO = _uml("casos_uso", """
left to right direction
actor "Usuario" as U
actor "Equipo\\n(con sesión)" as E
actor "Operador" as O
E -up-|> U
rectangle "SothiX" {
  usecase "CU-01 Descubrir qué hay\\nen una foto" as CU1
  usecase "CU-02 Tomar la fotografía\\ncon el celular" as CU2
  usecase "CU-03 Saber qué buscar\\nesta noche" as CU3
  usecase "CU-04 Ver cómo lo supo" as CU4
  usecase "CU-05 Subir y marcar\\nfotos de entrenamiento" as CU5
  usecase "CU-06 Entrenar y\\ncomparar los modelos" as CU6
  usecase "CU-07 Consultar la base\\nen el admin de Django" as CU7
  usecase "CU-08 Desplegar y\\nrespaldar el servidor" as CU8
}
U --> CU1
U --> CU2
U --> CU3
U --> CU4
E --> CU5
O --> CU6
O --> CU7
O --> CU8
CU2 .> CU1 : "                      <<extend>>"
""")

COMPONENTES = _uml("componentes", """
node "Cliente: navegador (computadora o celular)" as cliente {
  component "Interfaz React\\n(6 pantallas: solo pide y dibuja)" as UI
}
node "Servidor (AWS EC2)                                            " as servidor {
  component "Caddy\\n(HTTPS e interfaz compilada)" as W
  component "API: Django + Django Ninja\\n(sothix/routers)" as API
  component "Admin de Django\\n(/api/admin)" as ADM
  component "Inteligencia: los 6 pasos (sothix/services/ia)\\n1 metadatos · 2 segmentacion · 3 deteccion\\n4 reconocimiento y cuerpos · 5 superposicion y calidad\\n6 explicacion y recomendacion" as IA
  database "Oracle\\n(12 tablas)" as DB
}
UI --> W : HTTPS
W --> API : /api/v1
W --> ADM : /api/admin
API --> IA : analizar(foto)
API --> DB : ORM de Django
ADM --> DB : ORM
""")

DESPLIEGUE = _uml("despliegue", """
skinparam nodesep 90
node "Celular o computadora" as dispositivo {
  artifact "Navegador\\n(interfaz React)" as nav
}
cloud "Internet" as internet {
  component "DuckDNS\\n(dice la IP del dominio)" as dns
  component "Let's Encrypt\\n(da el certificado HTTPS)" as le
}
node "AWS EC2 m7i-flex.large · Ubuntu 24.04 · IP elástica" as ec2 {
  node "Docker Compose (red privada)" as docker {
    component "web: Caddy\\npuertos 80 y 443" as web
    component "api: Django + uvicorn\\npuerto 8000" as api
    database "oracle23c: Oracle AI Database Free\\npuerto 1521 solo en 127.0.0.1" as ora
  }
}
nav -right-> web : "   HTTPS 443"
nav -down-> dns
web -down-> api : HTTP 8000
api -down-> ora : SQL 1521
le <-left- web
""")

ACTIVIDAD = _uml("actividad", """
start
:Recibir la fotografía
(y los sensores, si vienen del celular);
partition "1. Leer la foto" {
  if (¿Imagen JPEG, PNG\\no WebP válida?) then (no)
    :Responder con el motivo
    (no se guarda nada);
    stop
  else (sí)
  endif
  :Fecha, hora y lugar
  (EXIF, formulario o sensores);
}
partition "2. Separar el cielo" {
  :Clasificar cada cuadrito de 32 × 32 píxeles
  como cielo o no cielo, con el modelo activo;
}
if (¿Es una captura o hay\\nmenos de 8 % de cielo?) then (sí)
  :Decir por qué
no se buscan
estrellas;
elseif (¿Es de día y\\nse ve el Sol?) then (sí)
  :Encerrar el Sol
y decir cómo
se supo;
else (no)
  partition "3. Encontrar las estrellas" {
    :Resaltar los puntos de luz que hay dentro del cielo
y quedarse solo con los que parecen estrellas;
    :Apartar las luces grandes
(la Luna o un foco);
  }
  partition "4. Reconocer las estrellas" {
    :Comparar triángulos con el
catálogo y decidir con Bayes;
    if (¿Respuesta segura?) then (sí)
      :Último ajuste por
mínimos cuadrados;
    else (no)
      if (¿Hay brújula y el\\ncielo es oscuro?) then (sí)
        :Posición estimada
        con la brújula
        (marcada);
      else (no)
        :«No pude reconocer» o
        «el cielo es muy claro»;
      endif
    endif
    :Decidir con reglas si una luz
grande es la Luna, y con ella
corregir la brújula;
  }
  partition "5. Dibujar y evaluar" {
    :Constelaciones, planetas, Luna y horizonte
    (si se conoce la orientación de la cámara),
    separando lo visto de lo calculado;
    :Calidad del cielo con lógica difusa
    (si se reconocieron las estrellas);
  }
endif
partition "6. Explicar y recomendar" {
  :Decir qué se ve, o qué pasó
  y qué hacer, sin inventar;
  :Probar las 8 reglas con lo que habrá en el
  cielo esta noche y recomendar hasta tres cosas;
}
:Guardar el resultado en Oracle (nunca la foto);
stop
""")

SECUENCIA_ANALIZAR = _uml("secuencia_analizar", """
autonumber
hide footbox
actor "Usuario" as U
participant "Interfaz\\n(navegador)" as UI
participant "Caddy" as W
participant "API\\nrouters/analisis.py" as API
participant "Inteligencia\\nservices/ia/analisis.py" as IA
database "Oracle" as DB
U -> UI : elige o toma la fotografía
UI -> W : POST /analisis (foto, fecha, lugar, sensores)
W -> API : reenvía por la red privada
API -> DB : modelo activo y catálogo (se quedan en\\nmemoria) y las fichas aprobadas
API -> IA : analizar(foto, catálogo, modelo)
IA -> IA : pasos 1 a 6
IA --> API : respuesta (capas, resumen, pasos, explicación\\ny recomendaciones) y registro
API -> DB : INSERT analisis, estrella_reconocida, constelacion_reconocida,\\ncuerpo_reconocido y recomendacion (sin la foto)
API --> W : JSON
W --> UI : JSON por HTTPS
UI -> U : dibuja la foto con las capas
""")

SECUENCIA_RECONOCER = _uml("secuencia_reconocer", """
autonumber
hide footbox
participant "analisis.py" as A
participant "reconocimiento.py" as R
participant "Índice de triángulos\\n(KD-tree)" as K
participant "camara.py" as C
A -> R : reconocer(puntos, brillos, pista de la brújula)
loop hasta 7 intentos con distintas estrellas, mientras no haya una respuesta segura
  R -> R : triángulos con las 12\\nestrellas más brillantes
  loop por cada campo del lente (22 a 110°)
    R -> K : ¿qué triángulos del catálogo\\nse parecen a estos?
    K --> R : candidatos parecidos
    R -> R : rotación de cada candidato (Kabsch con\\nSVD) y cuántas estrellas coinciden
  end
  R -> C : ajuste fino de las 8 mejores\\n(mínimos cuadrados)
  C --> R : dónde cae cada estrella del catálogo
  R -> R : probabilidad contra la casualidad (Bayes)
end
alt al menos mil millones de veces más probable (con brújula, un millón)
  R -> C : último ajuste con todas las estrellas:\\norientación, foco, distorsión y centro
  C --> R : cámara calibrada
  R --> A : reconocida: estrellas, orientación, error
else no alcanza
  R --> A : «no pude reconocer»
end
""")

SECUENCIA_ENTRENAR = _uml("secuencia_entrenar", """
autonumber
hide footbox
actor "Operador" as O
participant "manage.py\\nentrenar_segmentacion" as M
participant "segmentacion.py" as S
database "Oracle" as DB
O -> M : make entrenar
M -> DB : fotos revisadas y sus cuadritos\\n(foto_entrenamiento, bloque_etiquetado)
DB --> M : fotos de entrenamiento y de prueba
M -> M : ¿algún grupo de fotos está en los dos\\nconjuntos? Si es así, no entrena
loop regla, regresión logística, bosque aleatorio, red convolucional
  M -> S : validacion_cruzada(tipo, fotos de entrenamiento)
  S --> M : exactitud de cada vuelta
  M -> S : entrenar(tipo, fotos de entrenamiento)
  S --> M : modelo
  M -> S : evaluar(modelo, fotos de prueba)
  S --> M : exactitud, IoU, matriz de confusión
end
M -> DB : INSERT modelo (4 filas con sus bytes)\\ny activar el mejor de la validación cruzada
M -> O : tabla comparativa y segmentacion.json
""")

ESTADOS = _uml("estados", """
hide empty description
state "Leída" as Leida
state "Cielo separado" as CieloSeparado
state "No apta" as NoApta
state "Estrellas encontradas" as EstrellasEncontradas
state "Sol reconocido" as SolReconocido
state "No reconocida" as NoReconocida
state "Explicada" as Explicada
state "Guardada en Oracle" as Guardada
Leida : fecha, lugar y sensores
CieloSeparado : cuadritos de cielo y de no cielo
Explicada : qué se ve y qué\\nbuscar esta noche
NoApta : captura, menos del 8 %\\nde cielo o cielo muy claro
[*] --> Recibida
Recibida --> Rechazada : no es una imagen válida
Recibida --> Leida : paso 1
Leida --> CieloSeparado : paso 2
CieloSeparado --> NoApta
CieloSeparado --> EstrellasEncontradas : paso 3
CieloSeparado --> SolReconocido : de día, pasos 3 y 4
SolReconocido --> Explicada : no se dibujan\\nconstelaciones
EstrellasEncontradas --> Reconocida : paso 4, estrellas\\no Luna reconocidas
EstrellasEncontradas --> NoReconocida : paso 4, sin seguridad
EstrellasEncontradas --> NoApta : paso 4, sin seguridad\\ny con el cielo muy claro
Reconocida --> Dibujada : paso 5
NoReconocida --> Dibujada : paso 5 con brújula\\n(marcada como estimada)
NoReconocida --> Explicada : sin brújula\\n(no se dibuja ni se califica)
Dibujada --> Explicada : paso 6
NoApta --> Explicada : dice por qué
Explicada --> Guardada
Rechazada --> [*] : no se guarda
Guardada --> [*]
""")

CLASES = _uml("clases", """
hide empty members
class Metadatos <<metadatos.py>> {
  fecha, lat, lon, origen
  rumbo, altura, giro
}
class Foto <<metadatos.py>> {
  imagen, rgb
  ancho, alto
}
class Modelo <<segmentacion.py>> {
  tipo, version
  probabilidad(rgb)
  a_bytes()
}
class Separacion <<segmentacion.py>> {
  probabilidad, bloques
  mascara, fraccion
}
class Deteccion <<deteccion.py>> {
  xy, flujo, snr
  brillo_fondo
}
class LuzGrande <<deteccion.py>> {
  x, y, diametro
  redonda, rodeada, parecido
}
class Respuesta <<cuerpos.py>> {
  regla, respuesta
  porque, pregunta
}
class Catalogo <<catalogo.py>> {
  hip, magnitud, vec
  constelaciones, lineas
}
class Indice <<reconocimiento.py>> {
  tri, lados, paridad
  arbol
}
class Camara <<camara.py>> {
  ancho, alto, f, k1, dx, dy
  con_campo(), campo(), pixeles()
}
class Solucion <<reconocimiento.py>> {
  exito, modo, intento, R, pares
  log_posibilidades, error_px
}
class Hechos <<recomendacion.py>> {
  estrellas, salieron
  astros, fecha, oscuridad
}
class Candidato <<recomendacion.py>> {
  clave, nombre, tipo
  magnitud, alt, az
}
class Flecha <<recomendacion.py>> {
  estrellas, hacia
  texto
}
class Resultado <<analisis.py>> {
  respuesta
  registro
}
Resultado ..> Metadatos : "      paso 1"
Resultado ..> Separacion : "      paso 2"
Resultado ..> Deteccion : "   paso 3"
Resultado ..> Solucion : "   paso 4"
Resultado ..> Respuesta : "   paso 4 (Luna o Sol)"
Resultado ..> Hechos : "   paso 6"
Hechos ..> Candidato : " puntúan a"
Flecha ..> Candidato : " apunta a"
Respuesta ..> LuzGrande : " habla de"
Metadatos -- Foto : " describe"
Modelo ..> Separacion : " la produce"
Solucion *-- Camara
Solucion ..> Indice : "      busca en"
Indice ..> Catalogo : " se arma con"
""")

SECUENCIAS = {"secuencia_analizar": SECUENCIA_ANALIZAR, "secuencia_reconocer": SECUENCIA_RECONOCER,
              "secuencia_entrenar": SECUENCIA_ENTRENAR}


# Nivel de cada tabla en el entidad-relación (de arriba hacia abajo). Con este orden ninguna línea se cruza:
# arriba las líneas de las constelaciones, luego el catálogo, lo reconocido, el análisis y, abajo, el aprendizaje
# con las cuentas de Django.
COLUMNA_ER = {"linea_constelacion": 0, "ficha": 0, "constelacion": 1, "estrella": 1, "constelacion_reconocida": 2,
              "estrella_reconocida": 2, "cuerpo_reconocido": 2, "recomendacion": 2, "analisis": 3, "modelo": 4, "auth_user": 4, "foto_entrenamiento": 5,
              "bloque_etiquetado": 6}


def er(esq: dict, grupo: str | None = None) -> str:
    """Entidad-relación con pata de gallo desde el esquema real de Oracle. Sin `grupo`: la vista general con las 12
    tablas en sus 3 grupos y solo sus llaves. Con `grupo`: el detalle de ese grupo con todas sus columnas y tipos; las
    tablas de otros grupos a las que apunta aparecen solo con su llave. auth_user es la tabla de cuentas de Django.
    «*» = la columna no puede quedar vacía."""
    from docgen.esquema import GRUPOS
    propias = set(GRUPOS[grupo]) if grupo else set(esq)
    vecinas = set()
    for t in propias:
        for c in esq[t]["columnas"]:
            if c["fk"] and c["fk"][0] not in propias:
                vecinas.add(c["fk"][0])
    if grupo:  # también las de otros grupos que apuntan a este (por ejemplo, analisis → modelo)
        for t, v in esq.items():
            if t not in propias and any(c["fk"] and c["fk"][0] in propias for c in v["columnas"]):
                vecinas.add(t)
    # De arriba hacia abajo: cabe en una página vertical con letra legible.
    lineas = ["hide circle", "top to bottom direction", "skinparam linetype polyline",
              "skinparam nodesep 40", "skinparam ranksep 45", "skinparam ClassFontSize 11",
              "skinparam packageStyle rectangle"]   # el nombre del grupo va al centro: ninguna línea pasa encima

    def entidad(t: str, completa: bool) -> list[str]:
        nombre = "auth_user (Django)" if t == "auth_user" else t
        out = [f'entity "{nombre}" as {t} {{']
        if t == "auth_user":
            return out + ["  * id : number(11) <<PK>>", "}"]
        cols = esq[t]["columnas"]
        for c in [c for c in cols if c["pk"]]:
            out.append(f"  * {c['nombre']} : {c['tipo'].lower()} <<PK>>")
        if not completa and not any(c["fk"] for c in cols):
            return out + ["}"]
        out.append("  --")
        for c in [c for c in cols if not c["pk"] and (completa or c["fk"])]:
            marca = " <<FK>>" if c["fk"] else ""
            tipo = f" : {c['tipo'].lower()}" if completa else ""
            out.append(f"  {'' if c['nulo'] else '* '}{c['nombre']}{tipo}{marca}")
        resto = sum(1 for c in cols if not c["pk"] and not c["fk"])
        if not completa and resto:
            out.append(f"  ({resto} {'columna' if resto == 1 else 'columnas'} más)")
        return out + ["}"]

    for g, tablas in GRUPOS.items():
        de_aqui = [t for t in tablas if t in propias]
        if de_aqui:
            lineas.append(f'package "{g}" {{')
            for t in de_aqui:
                lineas += entidad(t, completa=bool(grupo))
            lineas.append("}")
    for t in sorted(vecinas):
        lineas += entidad(t, completa=False) if t == "auth_user" else [f'entity "{t}" as {t} <<otro grupo>> {{',
                                                                         *[f"  * {c['nombre']} <<PK>>" for c in esq[t]["columnas"] if c["pk"]], "}"]
    dentro = propias | vecinas
    dobles: dict = {}
    for t, v in esq.items():
        for c in v["columnas"]:
            if c["fk"]:
                dobles[(t, c["fk"][0])] = dobles.get((t, c["fk"][0]), 0) + 1
    for t, v in esq.items():
        if t not in dentro:
            continue
        for c in v["columnas"]:
            if not c["fk"] or c["fk"][0] not in dentro or (t not in propias and c["fk"][0] not in propias):
                continue
            uno = c["fk"][0]
            lado_uno = "o|" if c["nulo"] else "||"   # el lado «uno»: opcional si la llave foránea puede ser nula
            muchos = "|" if c["unico"] else "{"      # si la llave foránea no se repite, hay una como máximo
            etiqueta = f' : "  {c["nombre"]}"' if dobles[(t, uno)] > 1 else ""
            if COLUMNA_ER[t] == COLUMNA_ER[uno]:
                lineas.append(f"{uno} {lado_uno[::-1]}-[norank]-o{muchos} {t}{etiqueta}")
            elif COLUMNA_ER[t] < COLUMNA_ER[uno]:
                lineas.append(f"{t} {'|' if c['unico'] else '}'}o--{lado_uno} {uno}{etiqueta}")
            else:
                lineas.append(f"{uno} {lado_uno[::-1]}--o{muchos} {t}{etiqueta}")
    nombre = "er" if grupo is None else "er_" + {"Catálogo": "catalogo", "Análisis": "analisis", "Aprendizaje": "aprendizaje"}[grupo]
    return _uml(nombre, "\n".join(lineas))


def fuentes(esq: dict | None = None) -> dict[str, str]:
    d = {"casos_uso": CASOS_USO, "componentes": COMPONENTES, "despliegue": DESPLIEGUE, "actividad": ACTIVIDAD,
         "estados": ESTADOS, "clases": CLASES, **SECUENCIAS}
    if esq is not None:
        d["er"] = er(esq)
        for g, n in (("Catálogo", "er_catalogo"), ("Análisis", "er_analisis"), ("Aprendizaje", "er_aprendizaje")):
            d[n] = er(esq, g)
    return d


def dibujar(nombres: list[str]) -> None:
    """Dibuja los .puml indicados en PNG (para el PDF) y SVG (para la entrega) con PlantUML en Docker."""
    archivos = [f"{n}.puml" for n in nombres]
    for formato in ("png", "svg"):
        subprocess.run(["docker", "run", "--rm", "-u", f"{os.getuid()}:{os.getgid()}", "-v", f"{DIAG}:/data",
                        "-w", "/data", IMAGEN, f"-t{formato}", "-charset", "UTF-8", *archivos],
                       check=True, capture_output=True, timeout=600)


def todos() -> list[str]:
    from docgen.esquema import esquema_db
    DIAG.mkdir(parents=True, exist_ok=True)
    esq = esquema_db()
    (GEN / "er.json").write_text(json.dumps(esq, indent=1, ensure_ascii=False, default=str))
    d = fuentes(esq)
    for nombre, texto in d.items():
        (DIAG / f"{nombre}.puml").write_text(texto, encoding="utf-8")
    dibujar(list(d))
    return list(d)


if __name__ == "__main__":
    print(todos())
