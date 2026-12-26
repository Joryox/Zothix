"""python manage.py entrenar_segmentacion — entrena y compara los modelos que separan el cielo, y activa el mejor.

1. Junta las fotos de entrenamiento con sus marcas ya revisadas (tablas foto_entrenamiento y bloque_etiquetado).
2. Las separa por grupo: las del conjunto «prueba» nunca se usan para entrenar, y las fotos parecidas (mismo autor o
   misma noche) están todas del mismo lado. Si hubiera una de cada lado, el modelo «se sabría» la respuesta y la medida
   saldría inflada: a eso se le llama fuga de datos, y si el comando encuentra una, no entrena.
3. Elige el mejor de los cuatro con validación cruzada, usando solo las de «entrenamiento»: las de «prueba» tampoco
   sirven para elegir, porque entonces dejarían de ser fotos nuevas.
4. Entrena la regresión logística, el bosque aleatorio y la red convolucional con todas las de «entrenamiento» y mide
   los tres, y la regla escrita a mano, con las de «prueba».
5. Guarda cada modelo con sus métricas en la tabla modelo, activa el elegido en el punto 3 y escribe
   docs/generado/segmentacion.json (de ahí salen las cifras del documento y de «Cómo funciona»)."""
from __future__ import annotations

import json
import time

import numpy as np
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.db.models import Max

from sothix.core.config import RAIZ, get_settings
from sothix.services.ia import metadatos, segmentacion
from sothix_web import models as m

SALIDA = RAIZ / "docs" / "generado" / "segmentacion.json"


def ejemplos(fotos) -> list[segmentacion.Ejemplo]:
    base = get_settings().entrenamiento_dir
    salida = []
    for f in fotos:
        foto = metadatos.preparar((base / f.archivo).read_bytes())
        filas, cols = segmentacion.rejilla(foto.alto, foto.ancho)
        etiquetas = np.zeros((filas, cols), dtype=np.int8)
        for i, j, c in f.bloques.values_list("fila", "columna", "clase"):
            etiquetas[i, j] = c
        salida.append(segmentacion.Ejemplo(foto.rgb, etiquetas, f.escena, f.archivo, f.grupo))
    return salida


class Command(BaseCommand):
    help = "Entrena y compara los modelos de separación del cielo y activa el mejor."

    def add_arguments(self, parser):
        parser.add_argument("--sin-red", action="store_true", help="no entrena la red convolucional (más rápido)")
        parser.add_argument("--epocas", type=int, default=40)
        parser.add_argument("--partes", type=int, default=4, help="grupos de la validación cruzada")
        parser.add_argument("--incluir-sin-revisar", action="store_true",
                            help="usa también las fotos cuyas marcas no ha revisado nadie (no recomendado)")

    def handle(self, *args, sin_red: bool, epocas: int, partes: int, incluir_sin_revisar: bool, **opciones):
        arranque = time.perf_counter()
        fotos = m.FotoEntrenamiento.objects.all() if incluir_sin_revisar else \
            m.FotoEntrenamiento.objects.filter(revisada__isnull=False)
        de_un_lado, del_otro = (set(fotos.filter(conjunto=c).exclude(grupo="").values_list("grupo", flat=True))
                                for c in ("entrenamiento", "prueba"))
        if de_un_lado & del_otro:
            raise CommandError("Hay fotos del mismo grupo en entrenamiento y en prueba (fuga de datos): "
                               f"{', '.join(sorted(de_un_lado & del_otro))}. Ponlas en el mismo conjunto desde el admin.")
        entrenamiento = ejemplos(fotos.filter(conjunto="entrenamiento").order_by("archivo"))
        prueba = ejemplos(fotos.filter(conjunto="prueba").order_by("archivo"))
        if len(entrenamiento) < max(4, partes) or len(prueba) < 2:
            raise CommandError(f"Hacen falta al menos {max(4, partes)} fotos de entrenamiento y 2 de prueba revisadas "
                               f"(hay {len(entrenamiento)} y {len(prueba)}).")
        n_cuadritos = sum(e.etiquetas.size for e in entrenamiento)
        self.stdout.write(f"Entrenamiento: {len(entrenamiento)} fotos ({n_cuadritos} cuadritos). "
                          f"Prueba: {len(prueba)} fotos ({sum(e.etiquetas.size for e in prueba)} cuadritos).")
        tipos = [t for t in segmentacion.TIPOS if not (sin_red and t == "red_convolucional")]
        resultados, filas = {}, []
        for tipo in tipos:
            vueltas = segmentacion.validacion_cruzada(tipo, entrenamiento, partes, epocas=epocas)
            inicio = time.perf_counter()
            modelo = segmentacion.entrenar(tipo, entrenamiento, epocas=epocas)
            segundos_entrenar = time.perf_counter() - inicio
            inicio = time.perf_counter()
            met = segmentacion.evaluar(modelo, prueba)
            met["segundos_entrenar"] = round(segundos_entrenar, 1)
            met["segundos_por_foto"] = round((time.perf_counter() - inicio) / len(prueba), 3)
            met["en_entrenamiento"] = {k: v for k, v in segmentacion.evaluar(modelo, entrenamiento).items()
                                       if k in ("exactitud", "iou")}
            met["validacion"] = dict(exactitud=round(float(np.mean(vueltas)), 4), vueltas=vueltas)
            if modelo.perdidas:
                met["perdidas"] = modelo.perdidas
            resultados[tipo] = met
            version = (m.Modelo.objects.filter(tipo=tipo).aggregate(v=Max("version"))["v"] or 0) + 1
            filas.append(m.Modelo(tipo=tipo, version=version, exactitud=met["exactitud"], iou=met["iou"],
                                  precision=met["precision"], sensibilidad=met["sensibilidad"],
                                  fotos_entrenamiento=len(entrenamiento), fotos_prueba=len(prueba), metricas=met,
                                  parametros=modelo.a_bytes() or None))
            self.stdout.write(f"  {segmentacion.NOMBRES[tipo]:28s} validación {met['validacion']['exactitud']:.1%} "
                              f"({', '.join(f'{v:.1%}' for v in vueltas)})  prueba {met['exactitud']:.1%}, IoU "
                              f"{met['iou']:.3f}  (en entrenamiento {met['en_entrenamiento']['exactitud']:.1%}; "
                              f"{segundos_entrenar:.0f} s)")
        mejor = max(filas, key=lambda x: x.metricas["validacion"]["exactitud"])
        with transaction.atomic():
            m.Modelo.objects.filter(activo=True).update(activo=False)
            for x in filas:
                x.activo = x is mejor
                x.save()
        SALIDA.parent.mkdir(parents=True, exist_ok=True)
        SALIDA.write_text(json.dumps(dict(
            fotos_entrenamiento=len(entrenamiento), fotos_prueba=len(prueba), cuadritos_entrenamiento=n_cuadritos,
            escenas_prueba=sorted({e.escena for e in prueba}), activo=mejor.tipo, partes_validacion=partes,
            epocas=epocas, minutos=round((time.perf_counter() - arranque) / 60, 1), modelos=resultados,
            medidas=segmentacion.MEDIDAS), ensure_ascii=False, indent=1), encoding="utf-8")
        self.stdout.write(self.style.SUCCESS(
            f"Activo: {segmentacion.NOMBRES[mejor.tipo]}, el mejor en la validación cruzada. Acierta {mejor.exactitud:.1%} "
            f"en las fotos de prueba. Métricas en {SALIDA.relative_to(RAIZ)}"))
