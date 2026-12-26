-- Consultas guiadas de SothiX (solo lectura): scripts/sql.sh scripts/sql/consultas.sql
-- Cada una dice qué responde. Las tablas son del esquema SOTHIX; el usuario lector solo puede leerlas.

-- 1. ¿Cuántas filas tiene cada tabla?
SELECT 'constelacion' tabla, COUNT(*) filas FROM sothix.constelacion UNION ALL
SELECT 'estrella', COUNT(*) FROM sothix.estrella UNION ALL
SELECT 'linea_constelacion', COUNT(*) FROM sothix.linea_constelacion UNION ALL
SELECT 'analisis', COUNT(*) FROM sothix.analisis UNION ALL
SELECT 'estrella_reconocida', COUNT(*) FROM sothix.estrella_reconocida UNION ALL
SELECT 'constelacion_reconocida', COUNT(*) FROM sothix.constelacion_reconocida UNION ALL
SELECT 'foto_entrenamiento', COUNT(*) FROM sothix.foto_entrenamiento UNION ALL
SELECT 'bloque_etiquetado', COUNT(*) FROM sothix.bloque_etiquetado UNION ALL
SELECT 'modelo', COUNT(*) FROM sothix.modelo;

-- 2. Las 10 estrellas más brillantes del catálogo y su constelación (llave foránea estrella → constelacion).
SELECT e.hip, e.nombre, e.magnitud, c.nombre constelacion
FROM sothix.estrella e JOIN sothix.constelacion c ON c.abreviatura = e.constelacion
ORDER BY e.magnitud FETCH FIRST 10 ROWS ONLY;

-- 3. Las constelaciones con más líneas en su figura.
SELECT c.nombre, COUNT(*) lineas FROM sothix.linea_constelacion l
JOIN sothix.constelacion c ON c.abreviatura = l.constelacion
GROUP BY c.nombre ORDER BY lineas DESC FETCH FIRST 10 ROWS ONLY;

-- 4. Los últimos análisis: cómo se reconocieron, cuántas estrellas y la calidad del cielo (nunca la foto).
SELECT id, TO_CHAR(creado, 'YYYY-MM-DD HH24:MI') creado, modo, estrellas_detectadas, estrellas_reconocidas,
       ROUND(error_px, 2) error_px, calidad, ROUND(segundos, 1) segundos
FROM sothix.analisis ORDER BY id DESC FETCH FIRST 10 ROWS ONLY;

-- 5. ¿Qué constelaciones se han reconocido más veces?
SELECT c.nombre, COUNT(*) veces FROM sothix.constelacion_reconocida r
JOIN sothix.constelacion c ON c.abreviatura = r.constelacion
GROUP BY c.nombre ORDER BY veces DESC FETCH FIRST 10 ROWS ONLY;

-- 6. Fotos de entrenamiento por tipo de escena y conjunto (entrenamiento o prueba).
SELECT escena, conjunto, COUNT(*) fotos FROM sothix.foto_entrenamiento GROUP BY escena, conjunto ORDER BY escena, conjunto;

-- 7. ¿Hay fuga de datos? Grupos (mismo autor o misma noche) con fotos en los dos conjuntos: debe dar 0.
SELECT COUNT(*) grupos_repartidos FROM (SELECT grupo FROM sothix.foto_entrenamiento
  GROUP BY grupo HAVING COUNT(DISTINCT conjunto) > 1);

-- 8. Cuadritos marcados: cuántos son cielo (1) y cuántos no (0).
SELECT clase, COUNT(*) cuadritos FROM sothix.bloque_etiquetado GROUP BY clase ORDER BY clase;

-- 9. Los modelos entrenados, con sus métricas en las fotos de prueba, y cuál está activo.
SELECT tipo, version, ROUND(exactitud, 4) exactitud, ROUND(iou, 4) iou, activo,
       DBMS_LOB.GETLENGTH(parametros) bytes FROM sothix.modelo ORDER BY exactitud DESC;
