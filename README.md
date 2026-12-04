# Bedrock Seed Explorer (estimador)

Aplicación de escritorio para Windows 10/11, implementada en Python y Tkinter. Incluye una búsqueda paralela por lotes, puntuación y exportación CSV, un mapa isométrico manipulable y acciones para copiar una seed y preparar un comando `/tp`.

## Limitación importante

Esta versión **no implementa ni reproduce la generación de Minecraft Bedrock 1.21+**. No hay un motor verificado de biomas, aldeas, herrerías ni spawn: las coincidencias, coordenadas, puntuaciones, biomas y alturas son sintéticos/heurísticos. No se debe interpretar un resultado como una seed que tenga una aldea o herrería real. Verifica cada seed creando el mundo en Minecraft.

Del mismo modo, el programa no alcanza ni promete trillones de seeds por segundo. Utiliza procesos de CPU para aprovechar varios núcleos, pero Python, el filtrado y el hardware disponible limitan la velocidad. SIMD/GPU no están implementados. El objetivo es una base funcional para explorar la interfaz y, en el futuro, conectar un motor de generación Bedrock validado.

## Ejecutar desde el código

1. Instala Python 3.10 o posterior para Windows y activa la opción de añadirlo al `PATH`.
2. Descarga o clona este proyecto y abre una terminal en su carpeta.
3. (Opcional) Crea un entorno: `py -m venv .venv` y actívalo con `.venv\Scripts\activate`.
4. Ejecuta `py app.py`.

Tkinter forma parte de la distribución estándar de Python para Windows.

## Crear el ejecutable `.exe` en Windows 10/11

La forma más sencilla en Windows es hacer doble clic en `build_windows.bat`. El script crea un entorno virtual, instala PyInstaller y construye `dist\BedrockSeedExplorer.exe`. Requiere Python 3.10+ de 64 bits instalado y disponible mediante el lanzador `py`.

También puedes compilar manualmente en Windows (PyInstaller no genera un ejecutable Windows al ejecutarse en Linux/macOS):

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
pyinstaller --noconfirm --clean --onefile --windowed --name BedrockSeedExplorer app.py
```

El ejecutable quedará en `dist\BedrockSeedExplorer.exe`. Para una compilación reproducible, usa una versión de Python de 64 bits.

El workflow de GitHub Actions `.github/workflows/build-windows.yml` compila y publica el `.exe` como artefacto descargable en cada ejecución manual. Al publicar una etiqueta `v*`, además lo adjunta automáticamente al GitHub Release correspondiente.

## Uso

- Indica seed inicial, cantidad y radio de búsqueda; pulsa **Buscar**. El proceso usa varios núcleos y permite pausar, reanudar o detener.
- Selecciona una fila para visualizar el terreno sintético. Arrastra para rotar, arrastra con el botón derecho para desplazar y usa la rueda para acercar/alejar.
- La lista muestra las 2.000 mejores estimaciones encontradas y la velocidad aproximada de búsqueda; **Exportar CSV** exporta esa misma lista.
- **Copiar seed** copia el valor seleccionado. **Probar en Minecraft** también copia la seed y presenta un `/tp @s X 100 Z` para pegar en el juego. La coordenada se genera de manera heurística y puede no corresponder a una aldea real.

Las columnas con asterisco y los marcadores del mapa son estimaciones, no resultados contrastados con Bedrock.