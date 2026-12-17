# Que Facemos?
Axenda bilingüe (galego/castelán) de cursos, obradoiros e plans na provincia de Lugo e formación en liña.

## Executar localmente
```sh
python -m http.server 8000
# abrir http://localhost:8000
```
A web non precisa backend nin paquetes JavaScript. O cambio de idioma é local; nos cursos importados consérvase o título oficial se non hai tradución revisada.

## Datos
- `events.json`: só eventos comprobados, con datas ISO e fonte. Un evento de varias sesións usa unha ficha por sesión confirmada; un curso con datas de inicio e fin usa un rango, non sesións diarias inventadas.
- `directory.json`: directorio de entidades públicas, privadas, asociacións e todos os 67 concellos; selección de fontes e enlaces de directorio. Non é unha lista de eventos confirmados.
- `sources.json`: adaptadores activos e fontes candidatas.
- `review.json`: candidatos non publicables ata verificación; non confundir co calendario.
- `import-report.json`: último rexistro de importación, incluíndo fontes e erros.

## Miniaturas das actividades
Cada ficha ten unha imaxe pequena, optimizada en WebP e cargada de forma diferida. As miniaturas de `images/activities/` son imaxes ilustrativas xeradas con IA; o título e a categoría seleccionan a máis axeitada tamén para as novas importacións. Non son fotografías dos eventos reais e así se indica na ficha.

Cando haxa unha fotografía específica autorizada, gardar unha copia WebP en `images/events/` e engadir ao evento `image_path`, `image_credit` (autoría/licenza ou permiso) e opcionalmente `image_alt` (descrición bilingüe). Non copiar imaxes oficiais sen permiso ou licenza verificable. A compilación comproba a existencia do ficheiro.

## Importación
```sh
pip install -r requirements.txt
python -m unittest discover -s tests -v
python scripts/import_events.py --dry-run --center-limit 0
python scripts/import_events.py
python scripts/validate_events.py
python collect.py
```
O RSS de Cultura filtra a provincia e contrasta pubDate coa data visible. UNED consulta o índice nacional e Lugo e rota por centros (8 por día), valida título, data e modalidade na ficha individual e require ligazón de matrícula. O límite de 35 fichas por execución evita sobrecarga; as demais quedan anotadas. Non elimina datos preexistentes se unha web falla. Os horarios e prezos que non constan non se inventan. A web oculta datas rematadas; a dispoñibilidade debe confirmarse coa entidade. Ver `docs/source-validation.md`.

## Probas de navegador
```sh
pip install playwright
python -m playwright install chromium
python scripts/build_site.py
python tests/browser_smoke.py
```
A proba fixa o reloxo no 17/12/2026 para comprobar os rexistros iniciais en escritorio e móbil.

## Despregamento estático (Cloudflare Pages)
```sh
python scripts/build_site.py
```
Entrega só os arquivos públicos e as miniaturas de `dist/`, excluíndo a cola de revisión e scripts. En Cloudflare Pages, conectar este repositorio e seleccionar:
- Production branch: `main`
- Framework preset: None
- Build command: `python3 scripts/build_site.py`
- Build output directory: `dist`

Non se confirmou unha publicación xa existente. Precísase acceso á conta Cloudflare para conectar o proxecto. Documentación: https://developers.cloudflare.com/pages/configuration/git-integration/ .

