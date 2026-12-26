# Requisitos

Un requisito dice **qué debe hacer** el sistema (funcional) o **con qué calidad** (no funcional). Cada uno trae su prioridad, el objetivo al que pertenece y cómo se verifica. Los requisitos están en `docs/fuentes/requisitos.yaml`; el generador de este documento revisa que el archivo y la prueba de cada uno existan.

## Requisitos funcionales

{{ tabla("Requisitos funcionales", ["Id", "Requisito", "Prioridad", "Objetivo", "Cómo se verifica"], filas_req("funcional"), clase="req compacta ids") }}

## Requisitos no funcionales

{{ tabla("Requisitos no funcionales", ["Id", "Requisito", "Prioridad", "Objetivo", "Cómo se verifica"], filas_req("no funcional"), clase="req compacta ids") }}

## Historias de usuario

Una historia de usuario dice el requisito funcional desde el punto de vista de quien lo usa: «como … quiero … para …». Los criterios de aceptación dicen cuándo se considera cumplida.

{{ tabla("Historias de usuario y criterios de aceptación", ["Historia", "Requisito", "Historia de usuario", "Criterios de aceptación"], filas_hu(), clase="hist compacta") }}
