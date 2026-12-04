# Bedrock Seed Explorer

Aplicación de escritorio para buscar aldeas de Minecraft Bedrock mediante el motor local [cubiomes-bedrock](https://github.com/FragrantResult186/cubiomes-bedrock). El motor se compila como una biblioteca nativa (`.dll` en Windows y `.so` en Linux), enlazada desde Python mediante una ABI C.

## Alcance y exactitud

- Usa el modelo de generación de Bedrock **1.21.60** incluido en cubiomes-bedrock, fijado a la revisión [`b790b76`](https://github.com/FragrantResult186/cubiomes-bedrock/commit/b790b76f54fdd3afd1cb99674eb3fea1923a1bd7).
- Busca localmente, sin enviar seeds a una API. La búsqueda automática recorre lotes de seeds de 64 bits, usa hasta 64 hilos de CPU y se detiene al terminar el lote en curso. No ofrece aceleración GPU ni garantiza trillones de seeds por segundo.
- Para cada seed devuelve la aldea viable más cercana al punto de referencia dentro del radio. En la búsqueda automática, el centro se obtiene con el cálculo de spawn del motor; en la búsqueda manual, se usan las coordenadas X/Z introducidas.
- Las coordenadas corresponden al intento de generación de la aldea, no a una simulación bloque por bloque. El motor no confirma la presencia de herrerías ni sustituye la comprobación dentro del juego.
- La generación de aldeas en esta biblioteca utiliza los bits bajos de la seed para ubicar estructuras. Verifica los resultados en la versión concreta de Bedrock que uses.

## Uso

1. Pulsa **Buscar seeds automáticamente** para empezar a escanear sin escribir una seed. El área usa un radio de 300 bloques alrededor del spawn calculado.
2. Pulsa **Detener** para terminar después del lote actual.
3. Para buscar una seed conocida, escribe la seed, las coordenadas X/Z y el radio y pulsa **Buscar aldeas**.
4. Selecciona un resultado para copiar la seed, abrir el mapa de Chunkbase o copiar `/tp @s X 100 Z`.
5. **Exportar CSV** guarda las seeds, coordenadas y distancias encontradas.

## Compilar en Windows 10/11

Instala Python 3.10+, CMake, un compilador C/C++ (por ejemplo Visual Studio con la carga de trabajo **Desarrollo para el escritorio con C++**) e Inno Setup 6.

Para compilar solamente la DLL:

```bat
cmake -S native -B build\native -A x64
cmake --build build\native --config Release
```

La DLL se genera como `build\native\bin\seedfinder_native.dll`. El puente exporta `seedfinder_scan_villages` y su cabecera pública es [native/seedfinder_bridge.h](native/seedfinder_bridge.h), con una ABI C adecuada para ctypes o para clientes C/C++.

Para compilar la aplicación y crear el instalador:

1. Clona o descarga este repositorio.
2. Ejecuta `build_windows.bat`.
3. El instalador queda en `dist\BedrockSeedExplorer-Setup.exe`.

El BAT descarga la revisión fijada del motor durante la configuración CMake; se requiere conexión a GitHub la primera vez.

## Compilar en Linux

En Debian/Ubuntu instala `build-essential`, `cmake`, Python 3.10+, Tkinter, PyInstaller y `dpkg-deb`. Luego ejecuta:

```bash
cmake -S native -B build/native -DCMAKE_BUILD_TYPE=Release
cmake --build build/native --config Release --parallel
ctest --test-dir build/native --output-on-failure
python -m unittest -v test_app.py
bash tools/build_linux_deb.sh
```

La biblioteca se compila como `build/native/bin/libseedfinder_native.so`. El paquete Debian aparece bajo `dist/`.

## Licencia del motor

`cubiomes-bedrock` se distribuye bajo la licencia MIT. Se incluye el aviso requerido en [licenses/cubiomes-bedrock-LICENSE.txt](licenses/cubiomes-bedrock-LICENSE.txt), dentro del instalador de Windows y en el paquete Debian.

## Descargas v1.2.0-beta.1

Esta pre-release incluye el motor local cubiomes-bedrock:

- [Instalador para Windows 10/11](https://github.com/emanuel270/emanuel270w/releases/download/v1.2.0-beta.1/BedrockSeedExplorer-Setup.exe)
- [Paquete Debian/Ubuntu amd64](https://github.com/emanuel270/emanuel270w/releases/download/v1.2.0-beta.1/bedrock-seed-explorer_1.2.0.beta.1_amd64.deb)

Los instaladores de v1.0.0 y v1.1.0-beta.1 son versiones anteriores y todavía usan la búsqueda remota.

## Pruebas

```bash
python -m unittest -v test_app.py
```

Para probar la biblioteca nativa, ejecuta además `ctest --test-dir build/native --output-on-failure` después de compilarla.

## Enlaces

- [Mi web](https://emanuel270.github.io/)
- [Repositorio de la web](https://github.com/emanuel270/emanuel270.github.io)
- [Canal de YouTube fxbys](https://www.youtube.com/channel/UCc_d9-ur6QAB4CMk6RBo3ig)
