# BedrockSeed3D

Aplicación de escritorio para buscar seeds de Minecraft Bedrock con
`cubiomes-bedrock`, filtrar por biomas y estructuras y explorar un mapa 3D
aproximado.

## Funciones

- Escanea rangos consecutivos de seeds de 64 bits. La búsqueda se reparte entre
  procesos locales y el motor C/C++.
- Los biomas seleccionados usan condición **cualquiera** y las estructuras
  seleccionadas deben aparecer **todas** dentro del radio.
- El filtro de biomas permite elegir el muestreo 1:16, 1:64 o 1:256. Un muestreo
  más fino puede detectar biomas pequeños, pero tarda más.
- Al seleccionar un resultado se genera un mapa de biomas y una estimación de
  altura en el motor nativo. El visor WebGL permite orbitar y acercar/alejar.
- Las coordenadas de estructuras son intentos viables según cubiomes; no son una
  simulación de bloques ni garantizan edificios interiores concretos.

La versión objetivo es Bedrock 1.21.60. El resultado debe verificarse en el
juego, especialmente para estructuras cuya generación depende de terreno o de
detalles de bloques que cubiomes no simula.

## Ejecutar desde el código

Requisitos: Python 3.10+, CMake 3.16+, compilador C/C++ y Qt WebEngine.

```bash
python -m pip install -r requirements.txt
cmake -S src/native -B build/native -DCMAKE_BUILD_TYPE=Release
cmake --build build/native --config Release --parallel
ctest --test-dir build/native --output-on-failure
python -m src.main
```

La primera compilación requiere que el submódulo `lib/cubiomes` esté inicializado:

```bash
git submodule update --init --recursive
```

## Crear los instaladores Windows

El instalador se compila en Windows 10/11 con Python 3.11, CMake, un compilador
MSVC y Inno Setup 6:

```powershell
python -m pip install -r requirements.txt
cmake -S src/native -B build/native -A x64
cmake --build build/native --config Release
ctest --test-dir build/native -C Release --output-on-failure
pyinstaller --noconfirm --clean build.spec
ISCC.exe installer.iss
ISCC.exe /DClassicWizard=1 installer.iss
```

El binding C/C++ se genera como `lib/libcubiomes.dll` en Windows (`.so` en
Linux). Se crean dos instaladores: `dist/BedrockSeed3D-Setup.exe` con el
asistente moderno y `dist/BedrockSeed3D-Classic-Setup.exe` con el asistente
clásico. Ambos instalan la app PyInstaller y los avisos de licencia. El workflow
de GitHub Actions compila ambos en `windows-latest` y, al compilar un tag `v*`,
los publica como activos de la release. El ejecutable portable intermedio es
`dist/BedrockSeed3D.exe`.

## Límites

Una búsqueda de millones de seeds puede tardar mucho, según radio, filtros y
número de procesos. El programa no promete un rendimiento fijo. Las estructuras
del Nether y del End se comprueban en su dimensión correspondiente; el visor
representa únicamente biomas y altura aproximada del Overworld.

## Licencias

Los términos y atribuciones de `cubiomes-bedrock` se incluyen en
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) y en el instalador.
