-- SothiX · consultas para navegar la base como pro (Oracle AI Database 26ai, esquema SOTHIX).
-- Funcionan con el usuario de SOLO LECTURA (SOTHIX_LECTOR): nada de aquí cambia la base.
--   DBeaver: Archivo → Abrir archivo… → este archivo; pon el cursor en una consulta y pulsa Ctrl+Enter.
--   Consola: scripts/sql.sh scripts/sql/navegacion.sql   (o abre la consola con scripts/sql.sh y pega una)
-- Las fechas de las tablas están en UTC (México centro = UTC − 6 h).

-- 1. ¿Cuántos objetos hay y de qué telescopio? (ZTF ≈ 630 y Rubin ≈ 600)
SELECT s.name AS survey, COUNT(*) AS objetos, SUM(o.n_det) AS detecciones
FROM sothix.astro_object o JOIN sothix.survey s ON s.id = o.survey_id
GROUP BY s.name ORDER BY s.name;

-- 2. Los objetos de Rubin, los más recientes primero (quita la última línea para verlos todos)
SELECT o.oid, ROUND(o.ra_deg, 4) AS ra, ROUND(o.dec_deg, 4) AS dec, o.n_det,
       TO_CHAR(DATE '1858-11-17' + o.last_mjd, 'YYYY-MM-DD HH24:MI') AS ultima_deteccion_utc
FROM sothix.astro_object o WHERE o.survey_id = 2
ORDER BY o.last_mjd DESC
FETCH FIRST 30 ROWS ONLY;

-- 3. Los objetos de ZTF (el nombre trae el año: ZTF26… = 2026)
SELECT o.oid, ROUND(o.ra_deg, 4) AS ra, ROUND(o.dec_deg, 4) AS dec, o.n_det
FROM sothix.astro_object o WHERE o.survey_id = 1
ORDER BY o.oid
FETCH FIRST 30 ROWS ONLY;

-- 4. Mediciones por filtro: la «g» de ZTF y la «g» de Rubin son filtros distintos (tabla band)
SELECT s.name AS survey, b.id AS codigo, b.name AS filtro, b.wavelength_nm AS nm, COUNT(d.id) AS mediciones
FROM sothix.band b JOIN sothix.survey s ON s.id = b.survey_id
LEFT JOIN sothix.detection d ON d.band_id = b.id
GROUP BY s.name, b.id, b.name, b.wavelength_nm ORDER BY s.name, b.wavelength_nm;

-- 5. Los 10 candidatos más prioritarios (lo mismo que muestra el Panel)
SELECT c.id, o.oid, s.name AS survey, ROUND(c.priority, 3) AS prioridad, ROUND(c.p_real, 3) AS p_real,
       JSON_VALUE(c.reasoning, '$.clase_broker') AS clase_broker
FROM sothix.candidate c JOIN sothix.astro_object o ON o.id = c.object_id
JOIN sothix.survey s ON s.id = o.survey_id
WHERE c.status = 'pendiente' ORDER BY c.priority DESC
FETCH FIRST 10 ROWS ONLY;

-- 6. Por qué el agente lo puso primero: resumen y traza (reglas, Bayes y lógica difusa)
SELECT o.oid, JSON_VALUE(c.reasoning, '$.resumen' RETURNING VARCHAR2(1000)) AS resumen,
       JSON_QUERY(c.reasoning, '$.traza' RETURNING CLOB PRETTY) AS traza
FROM sothix.candidate c JOIN sothix.astro_object o ON o.id = c.object_id
WHERE c.status = 'pendiente' ORDER BY c.priority DESC
FETCH FIRST 1 ROWS ONLY;

-- 7. Qué dijo cada modelo del candidato más prioritario (cambia la subconsulta por un oid fijo si quieres)
SELECT m.name AS modelo, m.task AS tarea, p.label AS salida, ROUND(p.score, 3) AS puntaje
FROM sothix.prediction p JOIN sothix.ml_model m ON m.id = p.model_id
WHERE p.object_id = (SELECT c.object_id FROM sothix.candidate c WHERE c.status = 'pendiente'
                     ORDER BY c.priority DESC FETCH FIRST 1 ROWS ONLY);

-- 8. Los modelos, sus métricas de prueba y cuál se eligió con validación
SELECT name AS modelo, task AS tarea, CASE WHEN is_baseline THEN 'línea base' ELSE 'candidato' END AS papel,
       JSON_VALUE(params, '$.principal') AS elegido,
       ROUND(JSON_VALUE(metrics, '$.val_auc' RETURNING NUMBER), 3) AS auc_validacion,
       ROUND(JSON_VALUE(metrics, '$.auc_roc' RETURNING NUMBER), 3) AS auc_prueba,
       ROUND(JSON_VALUE(metrics, '$.f1_macro' RETURNING NUMBER), 3) AS f1_macro_prueba
FROM sothix.ml_model ORDER BY task, id;

-- 9. Rubin: confiabilidad de la detección que dispara una alerta nueva frente al historial
SELECT CASE WHEN o.n_det = 1 THEN 'objetos de una sola detección' ELSE 'detecciones de objetos con historial' END AS grupo,
       COUNT(*) AS detecciones, ROUND(MIN(d.broker_rb), 3) AS minima, ROUND(AVG(d.broker_rb), 3) AS media
FROM sothix.detection d JOIN sothix.astro_object o ON o.id = d.object_id
WHERE o.survey_id = 2
GROUP BY CASE WHEN o.n_det = 1 THEN 'objetos de una sola detección' ELSE 'detecciones de objetos con historial' END;

-- 10. Particiones de entrenamiento, validación y prueba de cada tarea
SELECT task AS tarea, split AS particion, label AS etiqueta, COUNT(*) AS objetos
FROM sothix.dataset_split GROUP BY task, split, label ORDER BY task, split, label;

-- 11. El plan de la noche (horas en UTC; resta 6 h para la hora del centro de México)
SELECT ob.name AS observatorio, o.oid, TO_CHAR(i.start_utc, 'YYYY-MM-DD HH24:MI') AS inicio_utc,
       ROUND(i.altitude_deg) AS altura_grados, ROUND(i.moon_sep_deg) AS grados_de_la_luna
FROM sothix.plan_item i JOIN sothix.observation_plan p ON p.id = i.plan_id
JOIN sothix.observatory ob ON ob.id = p.observatory_id
JOIN sothix.candidate c ON c.id = i.candidate_id JOIN sothix.astro_object o ON o.id = c.object_id
ORDER BY ob.name, i.start_utc;

-- 12. La bitácora del centro en vivo: los últimos 15 eventos
SELECT TO_CHAR(created_at, 'YYYY-MM-DD HH24:MI:SS') AS cuando_utc, kind AS tipo, message AS mensaje
FROM sothix.system_event ORDER BY id DESC
FETCH FIRST 15 ROWS ONLY;

-- 13. «Pregúntale a SothiX»: últimas preguntas, intención detectada y confianza (no hay modelo de lenguaje)
SELECT TO_CHAR(created_at, 'YYYY-MM-DD HH24:MI') AS cuando_utc, question AS pregunta, intent AS intencion,
       ROUND(confidence, 2) AS confianza, mentioned_oid AS objeto
FROM sothix.chat_turn ORDER BY id DESC
FETCH FIRST 10 ROWS ONLY;

-- 14. Imágenes guardadas por telescopio y cuánto pesan
SELECT s.name AS survey, COUNT(*) AS imagenes, ROUND(SUM(DBMS_LOB.GETLENGTH(t.fits_gz)) / 1048576, 1) AS mb
FROM sothix.stamp t JOIN sothix.detection d ON d.id = t.detection_id
JOIN sothix.astro_object o ON o.id = d.object_id JOIN sothix.survey s ON s.id = o.survey_id
GROUP BY s.name ORDER BY s.name;

-- 15. Revisiones humanas: quién marcó qué y cuándo (las cuentas y sesiones no las ve este usuario)
SELECT TO_CHAR(r.created_at, 'YYYY-MM-DD HH24:MI') AS cuando_utc, o.oid, r.status AS decision, r.note AS comentario
FROM sothix.human_review r JOIN sothix.astro_object o ON o.id = r.object_id
ORDER BY r.created_at DESC;

-- Prueba de seguridad (quita los dos guiones y ejecútala): debe fallar con ORA-41900, «falta el privilegio DELETE»
-- (así lo dice Oracle 23ai/26ai; versiones anteriores daban ORA-01031, privilegios insuficientes).
-- DELETE FROM sothix.survey WHERE id = 2;
