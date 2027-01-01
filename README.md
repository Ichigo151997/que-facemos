# Que Facemos?
Axenda bilingüe (galego/castelán) de cursos, obradoiros e plans na provincia de Lugo e formación en liña.

## Executar localmente
```sh
python -m http.server 8000
# abrir http://localhost:8000
```
A web non precisa backend nin paquetes JavaScript. O cambio de idioma é local; nos cursos importados consérvase o título oficial se non hai tradución revisada.

## Datos
- `events.json`: só eventos comprobados, con datas ISO e fonte. As actividades con varias datas indican os días e horarios confirmados na ficha, e o calendario márcaos individualmente. As repeticións dunha mesma actividade enlázanse na ficha sen modificar os rexistros; un curso con só inicio e fin mostra o período e avisa de consultar o programa, non inventa sesións. Os cursos con programa verificado admiten `sessions` (lista de obxectos con `date`, `time` e `end_time` opcionais).
- `directory.json`: directorio de entidades públicas, privadas, asociacións e todos os 67 concellos; selección de fontes e enlaces de directorio. Non é unha lista de eventos confirmados.
- `sources.json`: adaptadores activos e fontes candidatas.
- `review.json`: candidatos non publicables ata verificación; non confundir co calendario.
- `import-report.json`: último rexistro de importación, incluíndo fontes e erros.

## Miniaturas das actividades
Cada ficha ten unha imaxe pequena e carga diferida. A prioridade é:
1. Fotografía ou cartel propio autorizado: `image_path` local WebP ou `image_url` HTTPS coa súa `image_credit` e, para a imaxe externa, `image_permission_url` (condicións de reutilización ou permiso verificable). A imaxe móstrase enteira, sen recortar o cartel.
2. Se a fotografía non está autorizada para inserción, `original_image_url` enlaza cara á imaxe pública ou ficha da fonte que a contén. Non se copia nin se almacena esa fotografía.
3. Imaxe ilustrativa xerada con IA, escollida por título e categoría entre as 16 miniaturas de `images/activities/`; tamén é a alternativa automática se unha fotografía da fonte deixa de cargar.

Os datos de imaxe mantéñense ao actualizar a actividade, incluída a autoría. Pódese engadir `image_alt` (descrición bilingüe). Cultura de Galicia permite reutilización baixo as súas [condicións publicadas](https://www.cultura.gal/es/aviso-legal), salvo indicación contraria; o adaptador só acepta ficheiros específicos de evento do portal. Non se presupón autorización de fontes privadas nin doutros portais; enlázanse ás orixinais mentres non exista permiso. A compilación comproba a existencia da foto local.

## Importación
```sh
pip install -r requirements.txt
python -m unittest discover -s tests -v
python scripts/import_events.py --dry-run --center-limit 0
python scripts/import_events.py
python scripts/validate_events.py
python collect.py
```
O RSS de Cultura filtra a provincia e contrasta pubDate coa data visible. UNED consulta o índice nacional e Lugo e rota por centros (8 por día), valida título, data e modalidade na ficha individual e require ligazón de matrícula. O programa oficial UNED permite extraer datas e franxas exactas de cada sesión, contrastándoas co período. O límite de 35 fichas por execución evita sobrecarga; as demais quedan anotadas. Non elimina datos preexistentes se unha web falla. Os horarios e prezos que non constan non se inventan. A web oculta datas rematadas; a dispoñibilidade debe confirmarse coa entidade. Ver `docs/source-validation.md`.

## Probas de navegador
```sh
pip install playwright
python -m playwright install chromium
python scripts/build_site.py
python tests/browser_smoke.py
```
A proba fixa o reloxo no 17/12/2026 para comprobar os rexistros iniciais en escritorio e móbil.

## Cloudflare Workers

Workers Builds executa `npx wrangler preview` nas ramas de desenvolvemento. O bloque `previews` de `wrangler.json` habilita esta orde. Wrangler executa `python3 scripts/build_site.py` e serve só `dist/`. Para validar a configuración sen publicar, executa `npx wrangler deploy --dry-run`.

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



### Criterios editoriais: cinema e deporte

- Só cinema independente e de autor, cineclubes, filmotecas e ciclos de cinema independente verificados. Excluír as carteleiras comerciais semanais (Yelmo, Cristal etc.). Etiqueta Cine unicamente tras verificar o criterio; manter as proxeccións dubidosas en revisión.
- Priorizar probas gratuítas, iniciación, portas abertas, rutas, carreiras populares e torneos abertos. Incluír copas, finais, campionatos e competicións singulares de calquera deporte en Lugo, así como os partidos na casa de equipos lucenses das máximas categorías nacionais sénior femininas e masculinas (primeira e, cando corresponda, segunda división nacional de alto nivel). Excluír adestramentos habituais e xornadas ordinarias de ligas inferiores salvo cita excepcional. Etiquetar Competicions nos eventos deportivos dirixidos a espectadores.
- Prioridade gratuíta para probar e participar; as citas deportivas especiais poden ser de pago.

- Imaxes deportivas con equipo: primeiro cartel oficial do partido, se está autorizado; se non o hai, escudo/logotipo oficial do club local (con crédito e permiso de uso: club_logo_credit, club_logo_permission_url, club_logo_path ou club_logo_url). Non xerar escudos con IA nin presentalos como carteis. Para rutas, carreiras e iniciación sen club, usar imaxe pertinente da actividade.

- Incorporar festas patronais, romarías, verbenas, sesións vermú, charangas e actuacións públicas de orquestras e grupos en parroquias e concellos de Lugo. Consultar Orquestas de Galicia, axendas de Panorama, París de Noia, Los Satélites e outras formacións, e contrastar con cartelería ou fontes municipais/comisións. Confirmar data, lugar e acceso público, revisar cancelacións e non inventar prezo nin horarios. Etiqueta Festas; Concertos cando corresponda. Expoñer unha ficha por evento ou sesión confirmada sen duplicar o programa.


### Propostas privadas de entidades

O formulario de comunidade envía directamente a Supabase (táboa `activity_submissions`), sen conta. A difusión é gratuíta e sen ánimo de lucro. Os roles públicos só poden inserir campos de proposta; non poden ler, editar ou aprobar. A moderación realízase no panel privado de Supabase, mediante unha conta autorizada; non publicar o correo de contacto. Confirmar fontes e permiso de cartel antes de incorporar a actividade á axenda. Consultar a táboa por `status = 'pending'`. Para administración manual, revisar e actualizar o estado só desde unha conta de administración. Non se gardan os ficheiros de carteis, só ligazóns autorizadas.
