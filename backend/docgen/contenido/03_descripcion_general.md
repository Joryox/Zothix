# 3. Descripción general

## 3.1 Contexto del sistema

SothiX es un sistema independiente que consulta un servicio externo (ALeRCE), guarda lo que recibe en su propia base de datos y presenta resultados a una persona. La Ilustración siguiente muestra ese contexto, que se detalla en el capítulo 5.

{{ figura('c4_contexto', 'Contexto del sistema (nivel 1 del modelo C4)', 'Elaboración propia con el modelo C4 (Brown, s. f.).', 'Los observatorios aportan solo sus coordenadas públicas.') }}

## 3.2 Usuarios

{{ tabla('Usuarios del sistema', ['Usuario', 'Qué necesita', 'Cómo lo atiende el sistema'], [['Revisor humano (astrónomo o estudiante)', 'Saber qué mirar primero y por qué', 'Panel, detalle con evidencia y plan de observación'], ['Operador técnico', 'Cargar datos y entrenar', 'Comandos make y bitácora de ingesta'], ['Profesor evaluador', 'Comprobar el trabajo', 'Métricas medidas, pruebas y documentación regenerable']]) }}

## 3.3 Supuestos

- ALeRCE seguirá ofreciendo su API pública y gratuita en las condiciones observadas el 17 de noviembre de 2026.
- Las etiquetas disponibles públicamente no son verdad de campo: son las clases que los clasificadores del propio broker asignan. Los modelos de SothiX son por tanto «estudiantes» que se miden contra esas etiquetas, y así se dice siempre.
- El valor de interés científico de cada familia de objetos (por ejemplo, que un transitorio importe más que un asteroide) es un supuesto experto, declarado en la base de conocimiento y fácil de cambiar.

## 3.4 Restricciones

- **Equipo:** computadora personal sin GPU y con espacio limitado en disco; por eso se guarda solo una muestra y no el archivo completo.
- **Servicio externo:** ALeRCE limita las peticiones; la ingesta usa pocas conexiones, pausas y esperas crecientes.
- **Tiempo:** el proyecto se construyó en una sola jornada, por lo que se priorizó un sistema completo y pequeño sobre uno grande y a medias.
- **Ética:** ningún candidato se reporta a catálogos oficiales.

## 3.5 Datos utilizados y licencias

{{ tabla('Conjuntos de datos del sistema', ['Conjunto', 'Origen', 'Contenido', 'Licencia o condición'], [['Alertas, detecciones y curvas de luz', 'ALeRCE sobre ZTF (API pública)', d.detecciones ~ ' detecciones de ' ~ d.objetos ~ ' objetos', 'Datos públicos de ZTF distribuidos por ALeRCE; se cita la fuente y se respetan sus condiciones'], ['Recortes de imagen', 'ALeRCE (servicio de recortes)', d.recortes ~ ' recortes FITS de 63 × 63 píxeles', 'Igual que lo anterior'], ['Clases del broker', 'ALeRCE (stamp_classifier y lc_classifier)', 'Probabilidades por clase y objeto', 'Igual que lo anterior'], ['Coordenadas de observatorios', 'UNAM (San Pedro Mártir) e INAOE (Cananea)', '2 sitios', 'Información pública con fuente indicada']], 'Elaboración propia a partir de la base Oracle y de ' ~ cita('forster2021') ~ '.', 'Las condiciones exactas de uso están en el sitio de ALeRCE y de ZTF; el proyecto es académico y no redistribuye los datos.') }}
