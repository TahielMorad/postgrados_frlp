# Manual de usuario

**[Manual_de_Usuario_Sistema_Posgrados.pdf](Manual_de_Usuario_Sistema_Posgrados.pdf)**: manual para quienes usan el sistema, organizado por rol (aspirante, coordinación, docente, CPR y alumno), con capturas reales y anexos de estados, semáforo, emails automáticos y preguntas frecuentes.

**[Preguntas_Frecuentes_Sistema_Posgrados.pdf](Preguntas_Frecuentes_Sistema_Posgrados.pdf)**: preguntas frecuentes para resolver dudas puntuales mientras se usa el sistema. El mismo contenido está dentro de la app, en el menú **Ayuda** (`/ayuda`), con buscador y filtrado por rol; desde ahí también se descargan ambos PDFs.

## Contenido de la carpeta

| Archivo | Qué es |
|---------|--------|
| `Manual_de_Usuario_Sistema_Posgrados.pdf` | El manual (A4, 24 páginas) |
| `Preguntas_Frecuentes_Sistema_Posgrados.pdf` | Las preguntas frecuentes (A4, 11 páginas) |
| `fuente/manual.html` | Texto del manual: editar acá y regenerar el PDF |
| `fuente/capturas/` | Capturas de pantalla usadas en el manual |
| `fuente/generar_capturas.py` | Vuelve a sacar las capturas desde la app local (Playwright) |
| `fuente/generar_pdf.sh` | Convierte un HTML en PDF con Chrome/Edge headless y lo copia a `frontend/public/ayuda/` |
| `fuente/generar_faq_pdf.py` | Arma `fuente/faq.html` desde las preguntas de la app y genera su PDF |

## Preguntas frecuentes: agregar o editar una pregunta

Las preguntas tienen **una sola fuente**: [`frontend/src/features/ayuda/data/preguntas.json`](../frontend/src/features/ayuda/data/preguntas.json). La página Ayuda las toma de ahí, así que el cambio se ve en la app enseguida. Para actualizar el PDF:

```sh
python manual/fuente/generar_faq_pdf.py
```

Cada pregunta tiene:
- `categoria`: uno de los `id` de `categorias`.
- `roles`: quién la ve. `PUBLICO` son los aspirantes sin cuenta y `TODOS` es cualquiera; también `COORDINADOR`, `DOCENTE`, `CPR` o `ALUMNO`.
- `pregunta`.
- `respuesta`: lista de párrafos, que admiten `**negrita**`.
- Opcionales:
  - `pasos: true` para mostrar la respuesta como pasos numerados.
  - `lista: true` para mostrarla con viñetas.
  - `ver: "/ruta"` para agregar un link a esa pantalla.

Un test de Vitest (`filtrarPreguntas.test.ts`) controla que los ids no se repitan y que las categorías y los roles sean válidos.

## Regenerar el PDF

Si solo cambió el texto del manual:

```sh
sh manual/fuente/generar_pdf.sh
```

El PDF queda en `manual/` y se copia a `frontend/public/ayuda/`, desde donde lo descarga la página Ayuda.

Necesita Google Chrome, Microsoft Edge o Chromium instalado.

## Regenerar las capturas

Hacelo si cambió la interfaz.

1. Levantá la app con los datos semilla: `docker compose up -d`.
2. Instalá Playwright en un entorno **fuera del repo**. Usa el Chrome instalado, así que no descarga navegadores:
   ```sh
   uv venv ../manual-venv
   uv pip install --python ../manual-venv playwright
   ```
3. Sacá las capturas y generá el PDF:
   ```sh
   ../manual-venv/Scripts/python manual/fuente/generar_capturas.py   # en Linux/macOS: ../manual-venv/bin/python
   sh manual/fuente/generar_pdf.sh
   ```

El script crea, solo la primera vez, datos ficticios en la base **local**:
- La aspirante "Lucía Demo" (DNI 39999001), que se aprueba, se matricula y sube su TFI.
- El aspirante "Martín Demo" (DNI 39999002), que queda en borrador.

La captura del primer ingreso con contraseña provisoria se saca solo mientras Lucía no haya cambiado su contraseña. Para rehacerla desde cero, borrá esos dos legajos o recreá la base con `docker compose down -v`.
