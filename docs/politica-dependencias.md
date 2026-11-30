# Política de dependencias, modelos y recursos

Aplica este procedimiento a código, herramientas, bibliotecas nativas, modelos, voces, conjuntos de datos, corpus de prueba, traducción, visión, iconos, fuentes y sonidos. Repite la revisión al cambiar una versión, proveedor, conversión de pesos o plataforma de compilación.

## Antes de aprobar una incorporación

1. Define el uso previsto y el canal de distribución. Distingue una evaluación local, una dependencia de compilación, una dependencia instalada en el equipo, una descarga opcional y un recurso que se entrega a usuarios. La distribución gratuita e interna también puede activar obligaciones.
2. Registra identificador, versión o commit, titular, fuente oficial, SHA-256 del artefacto, plataforma y origen del código, los pesos y los recursos asociados. Para modelos convertidos, registra la revisión original, la herramienta de conversión, los parámetros y el hash del resultado. Sigue las dependencias nativas y transitivas hasta el ejecutable.
3. Conserva los textos aplicables, `NOTICE`, atribuciones y avisos originales. Resuelve por separado los permisos de uso profesional y comercial, modificación, entrega del original y entrega de derivados. Comprueba las condiciones de puesta a disposición del código fuente, patentes, marca, cláusulas de uso y avisos exigidos en la interfaz o documentación.
4. Revisa pesos, voz, datos de entrenamiento y datos de evaluación por separado. Anota qué acredita la ficha y qué sigue sin documentarse. Para voces, identifica la voz y su titular y verifica derechos de distribución y de uso de grabaciones o audio generado para el propósito previsto. Para corpus de personas reales, conserva evidencia del consentimiento, el alcance y las condiciones de tratamiento. Guarda la evidencia sin incorporar muestras privadas ni firmas biométricas al repositorio.
5. Prioriza una licencia con permiso comercial, ejecución local y paquetes compatibles con equipos sin GPU. Verifica la instalación automática, hashes, consumo y funcionamiento sin conexión. Si hay copyleft, condiciones de uso específicas, fuentes incompletas o condiciones contractuales incompatibles, mantén la evaluación fuera del paquete hasta tener evidencia y una resolución documentada. Guardar un aviso no sustituye una autorización, oferta de fuente o permiso contractual.
6. Revisa el binario exacto que se pretende entregar y sus descargas opcionales. Conserva inventario, hashes, textos y fuente correspondiente cuando aplique. Haz accesibles los avisos desde la distribución y coteja el tamaño con los clientes antiguos del actualizador. Ante una novedad en el inventario, registra la decisión y revisa las diferencias antes de la publicación.

## Datos mínimos en una propuesta

| Campo | Evidencia |
| --- | --- |
| Artefacto, versión, formato, plataforma y hash | Enlace oficial y copia verificable de la versión. |
| Rol y canal de entrega | Entrada en el inventario y ruta en la compilación, actualización o descarga. |
| Código, pesos, voz, datos y otros recursos | Licencias separadas y fichas de cada artefacto aplicable. |
| Uso comercial, modificaciones y distribución | Permisos y condiciones con referencia a la cláusula correspondiente. |
| Avisos, marcas, fuente y plazos | Textos y responsable de mantenerlos durante el periodo exigido. |
| Observaciones y decisión | Aprobado, limitado a evaluación o pendiente de evidencia. |
| Validación de la entrega | SHA-256, registro de CI, avisos extraídos y diferencias frente a la última auditoría. |

## Cierre de una distribución

Revisa [el inventario](licencias.md) y [los avisos](../THIRD_PARTY_NOTICES.md) con la persona responsable de distribución. Conserva evidencia de fuentes y permisos para el artefacto exacto. Revisa también el contenido de modelos que la aplicación pueda descargar después de instalarse. Una incidencia de licencia o de procedencia abierta impide dar el visto bueno a la distribución afectada. Un análisis automatizado confirma presencia y trazabilidad, y la autorización final se decide a partir de las licencias aplicables.
