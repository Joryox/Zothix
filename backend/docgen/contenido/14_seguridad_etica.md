# 14. Seguridad, ética y limitaciones

## 14.1 Seguridad

{{ tabla('Medidas de seguridad', ['Riesgo', 'Medida', 'Verificación'], [['Credenciales en el repositorio', 'Todo secreto vive en .env, que está en .gitignore; .env.example solo trae marcadores', 'test_secretos_fuera_de_git'], ['Escritura accidental en la base', 'Usuario SOTHIX_LECTOR con permiso solo de lectura', 'test_lector_no_puede_escribir'], ['Entradas inválidas en la API', 'Validación con Pydantic y rangos; error 422', 'test_api_resumen_y_candidatos'], ['Inyección SQL', 'Consultas con SQLAlchemy y parámetros enlazados', 'Revisión de código'], ['Acceso desde otros sitios web', 'CORS limitado a la interfaz local', 'Configuración en api.py'], ['Abuso del servicio externo', 'Concurrencia baja, pausa y espera creciente ante 429', 'test_reintenta_ante_429'], ['Base expuesta a la red', 'Puerto de Oracle publicado solo en el equipo local en el archivo de desarrollo', 'infra/docker-compose.yml']], 'Elaboración propia.') }}

## 14.2 Ética

Un **candidato no es un descubrimiento.** SothiX nunca reporta a catálogos oficiales (Transient Name Server o Minor Planet Center); solo prepara objetos para que una persona decida. Cada detalle muestra ese aviso. Los datos son públicos y se cita su origen y condiciones (capítulo 3). No se guardan datos personales. La ingesta respeta los límites del servicio. El estilo visual es una interpretación propia, sin marcas de terceros.

## 14.3 Limitaciones

- Las etiquetas de entrenamiento no son verdad de campo: son reglas explícitas (visión) o clases de otro clasificador (curvas). Los resultados miden qué tan bien se reproducen, no la precisión científica real.
- La muestra es pequeña ({{ d.objetos }} objetos) y reciente; las métricas pueden cambiar con otra muestra. Las diferencias pequeñas entre modelos no son concluyentes.
- El agente usa supuestos expertos (interés por familia, razones de verosimilitud de la anomalía) que no se calibraron con astrónomos.
- La temporalidad: los recortes «falsos» son recientes y de una sola detección, lo que puede mezclar rasgos de época con rasgos de forma.
- El sistema no se probó con alertas de Rubin; su uso con ellas requiere nueva ingesta y reentrenamiento.
- La interfaz no se validó con usuarios reales.
