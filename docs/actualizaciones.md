# Instalar y actualizar JARVIS

## ¿Necesito descargar otro ejecutable?

| Si estás en esta situación | Qué hacer |
| --- | --- |
| Instalas desde cero y quieres la versión estable | Descarga `JARVIS.exe` de **Assets** en [0.6.4.1 (estable)](https://github.com/GTAlex1/Jarvis/releases/tag/v0.6.4.1). |
| Quieres probar el canal experimental desde cero o tu copia no tiene selector de canal (rc.2 o anterior) | Descarga una vez `JARVIS.exe` de **Assets** en [0.6.5-rc.5 (experimental)](https://github.com/GTAlex1/Jarvis/releases/tag/v0.6.5-rc.5). Es una candidata de pruebas, no la versión estable. |
| Ya tienes 0.6.5-rc.3, rc.4 o una versión posterior con selector de canal | No descargues otro archivo: usa el actualizador de la bandeja. Si estás en rc.3 o rc.4, la última candidata compatible publicada es rc.5; no hay que instalar rc.4 como paso intermedio. |

### Si descargas JARVIS.exe manualmente

En GitHub elige el ejecutable `JARVIS.exe`, no los ZIP de código fuente. En una instalación nueva, guárdalo en una carpeta de tu usuario y ábrelo. Si ya tienes JARVIS, selecciona **Salir completamente** desde su icono junto al reloj de Windows: cerrar con la X solo oculta el panel. Sustituye el ejecutable conservando su nombre y ubicación, y vuelve a abrirlo. Así se conservan tus ajustes y perfiles locales y no se rompe el inicio automático.

### Si actualizas desde JARVIS

1. Abre el menú del icono de JARVIS junto al reloj de Windows.
2. Para recibir candidatas, selecciona **Canal experimental**. En **Estable** solo se ofrecen versiones estables compatibles.
3. Pulsa **Buscar actualizaciones**. Si se ofrece una versión, pulsa **Actualizar y reiniciar** y confirma. Si ya tienes rc.5 y no hay una candidata posterior, no necesitas hacer nada más.

## Volver a Estable

La opción **Canal estable** permite pedir un regreso explícito desde una candidata. Cambiar de canal no instala nada sin que lo confirmes. Si JARVIS ofrece un ejecutable anterior, la instalación espera a que se cierre la instancia, conserva una copia local hasta verificar el siguiente arranque y restaura el original si falla. No modifica la configuración ni los perfiles de voz.

Si vuelves a un ejecutable anterior a rc.3, perderás el selector de canal en esa versión. Para volver a probar candidatas, sustituye el ejecutable una vez con el indicado arriba. Cambiar la preferencia a Estable sin instalar una versión antigua no elimina el selector.

El actualizador verifica el tamaño y la huella SHA-256 del ejecutable. Además de su registro incluido, puede consultar [la política de versiones](../assets/release-policy.json); las versiones bloqueadas no se ofrecen. Si la comprobación falla, puedes seguir usando JARVIS y reintentar después. [Registro de versiones y descargas](versiones-defectuosas.md)
