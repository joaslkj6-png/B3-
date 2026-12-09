# B3links

**The smarter way to share.** Acortador de enlaces premium (diseño oscuro, minimalista, inspirado en Apple).

> **Estado: Fase 1.** Este repositorio contiene la interfaz (landing + centro de Herramientas). **Todavía no hay backend**: el formulario valida enlaces, pero no los crea. No hay autenticación, base de datos ni pagos.

## Qué funciona hoy

| Herramienta | Estado |
|---|---|
| QR Code (colores, estilo, copiar SVG/PNG) | Disponible |
| Link Preview (vista previa al compartir) | Disponible |
| Shorten, Analytics, Edit Link, Custom Link, Link Vault, Smart Links (Pro), Schedule (Pro), Link Check, Campaigns, Compare (Pro) | Coming Soon |

- Centro **Tools** con búsqueda y categorías (All Tools, Links, QR Codes, Analytics, Marketing).
- 10 idiomas: English, Español, Português (BR), Français, Kreyòl ayisyen, Deutsch, Italiano, 日本語, 简体中文, العربية (con RTL).
- Nota: el texto largo de la landing (hero, precios, FAQ) solo está traducido en EN/ES/PT; en los otros 7 idiomas aparece en inglés. Las traducciones no han sido revisadas por nativos.

## Estructura

```
b3links/
├── index.html        # Toda la app (HTML + CSS + JS, sin build)
├── tests/
│   ├── qa.py         # Pruebas de navegador (Playwright)
│   └── shim.js       # Librería QR local para pruebas sin internet
├── .gitignore
└── README.md
```

## Ejecutar en local

No hay que instalar nada. Sirve la carpeta con cualquier servidor estático:

```bash
python3 -m http.server 8000
# abre http://localhost:8000
```

Usa `http://localhost` (no `file://`): copiar el QR al portapapeles necesita un contexto seguro.

La página carga **Inter** desde Google Fonts y la librería `qrcode-generator@1.4.4` desde cdnjs. Sin internet usa una fuente del sistema y la herramienta QR no generará códigos.

## Subir a GitHub

```bash
cd b3links
git init
git add .
git commit -m "B3links: Fase 1 (landing + Tools hub)"
git branch -M main
git remote add origin https://github.com/TU_USUARIO/b3links.git
git push -u origin main
```
(Primero crea el repositorio vacío `b3links` en github.com → New repository.)

## Publicarlo

- **GitHub Pages:** Settings → Pages → Branch `main` / carpeta `/ (root)`.
- **Cloudflare Pages:** conecta el repo, *Build command* vacío, *Output directory* `/`.

## Pruebas

```bash
pip install playwright opencv-python-headless numpy
playwright install chromium
cd tests && python3 qa.py
```
Resultado esperado: `PASS` en todas las comprobaciones. `qa.py` bloquea las peticiones externas y usa `shim.js` en lugar de cdnjs.

## Hoja de ruta

1. Fase 2: backend (Cloudflare Workers + D1), redirecciones, autenticación.
2. Fase 3: QR con descarga, analíticas, panel.
3. Fase 4: Smart Links, Link Check, Schedule y funciones exclusivas.
4. Fase 5: seguridad, SEO (sitemap, robots, canonical), despliegue.

## Licencia

Aún sin definir: añade un archivo `LICENSE` antes de hacerlo público. `tests/shim.js` incluye código de "QRCode for JavaScript" (Kazuhiko Arase, licencia MIT).
