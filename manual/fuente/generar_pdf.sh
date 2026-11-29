#!/usr/bin/env sh
# Convierte un HTML de manual/fuente/ en un PDF de manual/ con Chrome (o Edge)
# en modo headless, y lo copia a frontend/public/ayuda/ para que la página
# de Ayuda lo ofrezca para descargar. Correr desde la raíz del repo:
#   sh manual/fuente/generar_pdf.sh                      # manual de usuario
#   sh manual/fuente/generar_pdf.sh faq.html Preguntas_Frecuentes_Sistema_Posgrados.pdf
set -e
cd "$(dirname "$0")"
HTML="${1:-manual.html}"
PDF="${2:-Manual_de_Usuario_Sistema_Posgrados.pdf}"

for candidato in \
  "/c/Program Files/Google/Chrome/Application/chrome.exe" \
  "/c/Program Files (x86)/Microsoft/Edge/Application/msedge.exe" \
  "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" \
  "$(command -v google-chrome 2>/dev/null)" \
  "$(command -v chromium 2>/dev/null)"; do
  if [ -n "$candidato" ] && [ -x "$candidato" ]; then CHROME="$candidato"; break; fi
done
[ -n "$CHROME" ] || { echo "No se encontró Chrome/Edge/Chromium." >&2; exit 1; }

# En Git Bash (Windows) Chrome necesita rutas de Windows: `pwd -W` da C:/...
AQUI="$(pwd -W 2>/dev/null || pwd)"
case "$AQUI" in /*) URL="file://$AQUI/$HTML" ;; *) URL="file:///$AQUI/$HTML" ;; esac
rm -f "../$PDF"
"$CHROME" --headless --disable-gpu --no-pdf-header-footer \
  --allow-file-access-from-files --virtual-time-budget=10000 \
  --user-data-dir="$AQUI/.perfil-chrome" --no-first-run \
  --print-to-pdf="$AQUI/../$PDF" "$URL" 2>/dev/null
rm -rf .perfil-chrome
[ -s "../$PDF" ] || { echo "No se generó el PDF." >&2; exit 1; }
mkdir -p ../../frontend/public/ayuda
cp "../$PDF" "../../frontend/public/ayuda/$PDF"
echo "PDF generado: manual/$PDF (copiado a frontend/public/ayuda/)"
