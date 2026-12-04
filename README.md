# Bedrock Seed Explorer

Aplicación de escritorio para Windows y Linux que consulta aldeas Bedrock mediante el motor de estructuras de [SeedFinder](https://github.com/zebedelu/SeedFinder) y su API pública. También permite abrir el mapa de Chunkbase en el navegador.

## Alcance y exactitud

SeedFinder calcula ubicaciones de estructuras para una seed conocida. La búsqueda automática de la app genera seeds aleatorias y las consulta una por una; no es un barrido exhaustivo ni busca a velocidades de GPU. La API alojada limita las consultas a 60 por minuto, por lo que la app espera 1,2 segundos entre peticiones (aprox. 50/minuto). La API ofrece soporte de estructuras para Bedrock 1.18 y posteriores, pero no incluye la versión exacta del juego.

El servicio devuelve aldeas y coordenadas X/Z, no edificios internos. Por ello no puede confirmar si una aldea tiene herrería. Compruébalo dentro de Minecraft antes de confiar en una ubicación. El mapa de Chunkbase es otro servicio externo y puede tener cobertura o versiones distintas.

Al buscar, la seed (introducida o generada automáticamente) y las coordenadas X/Z se envían a `api.mineseedfinder.com`. La app necesita internet; la API alojada está sujeta a disponibilidad y límites de uso. La implementación consume la API y no redistribuye código del motor.

## Usar la app

1. Para buscar sin escribir una seed, pulsa **Buscar seeds automáticamente**. Se generan seeds aleatorias y se consultan alrededor del spawn (X=0, Z=0) en un radio de 300 bloques; pulsa **Detener** para terminar.
2. Para revisar una seed conocida, escríbela junto con X/Z y el radio, y pulsa **Buscar aldeas**.
3. Selecciona un resultado para copiar su seed, abrir Chunkbase o copiar `/tp @s X 100 Z`.
4. **Exportar CSV** guarda los resultados con sus seeds, coordenadas y distancias.
5. El escaneo confirma ubicaciones de aldeas, no herrerías. Verifica los edificios dentro de Minecraft.

El radio manual se filtra en bloques; SeedFinder recibe el radio redondeado hacia arriba a chunks (16 bloques) y la app descarta los resultados fuera del radio exacto. La búsqueda aleatoria siempre usa 300 bloques alrededor de 0,0.

## Instalar en Windows 10/11

Descarga [BedrockSeedExplorer-Setup.exe de la versión 1.0.0](https://github.com/emanuel270/emanuel270w/releases/download/v1.0.0/BedrockSeedExplorer-Setup.exe), ejecútalo y sigue el asistente. Añade el acceso de la app al menú Inicio y permite crear uno en el escritorio.

Para compilar en Windows, instala Python 3.10+ de 64 bits e [Inno Setup 6](https://jrsoftware.org/isdl.php), luego ejecuta `build_windows.bat`. El instalador queda en `dist\BedrockSeedExplorer-Setup.exe`.

## Instalar en Debian/Ubuntu Linux

Descarga [el paquete Debian amd64 de la versión 1.0.0](https://github.com/emanuel270/emanuel270w/releases/download/v1.0.0/bedrock-seed-explorer_1.0.0_amd64.deb) e instala con:

```bash
sudo apt install ./bedrock-seed-explorer_1.0.0_amd64.deb
```

La app aparecerá en el menú de aplicaciones. Para quitarla:

```bash
sudo apt remove bedrock-seed-explorer
```

El paquete es para Linux de 64 bits (amd64). Para construirlo desde el código se necesita Python 3.10+, Tkinter, PyInstaller, Pillow y `dpkg-deb`; ejecuta `bash tools/build_linux_deb.sh`.

## Versión beta

La versión preliminar `1.1.0-beta.1` añade exportación CSV para los resultados de la búsqueda manual y automática. Al ser beta, puede contener errores; pruébala antes de depender de ella:

- [Instalador beta para Windows](https://github.com/emanuel270/emanuel270w/releases/download/v1.1.0-beta.1/BedrockSeedExplorer-Setup.exe)
- [Paquete beta Debian/Ubuntu amd64](https://github.com/emanuel270/emanuel270w/releases/download/v1.1.0-beta.1/bedrock-seed-explorer_1.1.0.beta.1_amd64.deb)

## SeedFinder

- Repositorio y licencia del motor: [zebedelu/SeedFinder (MIT)](https://github.com/zebedelu/SeedFinder).
- API alojada: `https://api.mineseedfinder.com`.
- La búsqueda automática genera seeds aleatorias; no es una búsqueda exhaustiva ni confirma edificios internos como herrerías.

## Pruebas

```bash
python -m unittest -v test_app.py
```

## Enlaces

- [Mi web](https://emanuel270.github.io/)
- [Repositorio de la web](https://github.com/emanuel270/emanuel270.github.io)
- [Canal de YouTube fxbys](https://www.youtube.com/channel/UCc_d9-ur6QAB4CMk6RBo3ig)
