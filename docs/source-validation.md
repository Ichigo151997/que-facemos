# Validación de fontes — 17/12/2026

- Cultura de Galicia: RSS oficial `https://www.cultura.gal/gl/rssaxenda`, HTTP 200 na sesión. Importación de proba: 4 fichas lucenses, 3 novas (unha xa existente). O lugar está nos metadatos visibles do feed, e as datas e horas concordan co pubDate. Sen inferir prezo.
- UNED: índice nacional e índice local `/indice/idcentro/41`, ambos HTTP 200. 25 fichas individuais descargadas e contrastadas; 22 con título, data, modalidade e matrícula comprobados, 3 sen matrícula pasan a revisión. 20 novas. A importación usa a rotación de centros en lugar de depender dunha páxina inicial de só 24 resultados. Non se probou cada centro do país.
- Xuventude Lugo: revisión manual da programación municipal de outono de 2026 e do mapa oficial de Nadal. Datas, modalidades e lugares nas fichas. Non afirmar prazas dispoñibles.
- Vida Láctea / Lug Open Factory: web oficial confirmada; cursos de monitor e director localizados. A formación comezou en outubro/novembro; o intensivo presencial de director comeza o 22/12 pero ten fase previa online. Non incorporar como aberto a novas matrículas sen confirmación. Descubrimento por enlaces do catálogo, non publicación automática.
- Monforte de Lemos e Turismo Lugo: programas oficiais de Nadal. Rexistros editados manualmente a partir de datas/horas publicadas.
- Empresas privadas e asociacións: directorio de fontes, non eventos confirmados. Os obradoiros con reserva sen día concreto quedan no directorio.
- Todas as fontes novas precisan comprobar robots.txt, condicións de reutilización, estrutura real e exemplos antes de activar a publicación. Non automatizamos Instagram nin outras redes que requiren autenticación. O directorio FEGAMP cobre os 67 concellos, pero non equivale a comprobar 67 axendas.
- Os adaptadores publican metadatos breves e enlazan á fonte. Non copian descricións completas nin fotografías sen permiso. As imaxes oficiais específicas de Cultura de Galicia poden enlazarse como miniatura baixo as condicións da fonte; no resto mantense o enlace orixinal cando está localizado e, se non hai permiso, unha miniatura ilustrativa.

- Segunda execución en directo, 17/12/2026, `--dry-run --center-limit 0`: Cultura 4 fichas, UNED 22 fichas comprobadas, 4 pendentes sen matrícula pública; 91 rexistros totais e 0 erros de validación.
- Descubrimento en directo: 25 candidatos de Xuventude, 1 de Lug Open Factory, 25 de Turismo Lugo; Monforte accesible sen novas ligazóns compatibles co patrón. Candidatos só para revisión.


## Comprobación 21/12/2026

- Inventario: 164 entidades (67 concellos), 63 entradas no manifesto de importación (3 adaptadores validados e 60 candidatos). Os medios son fontes de descubrimento, non fontes que publiquen sós.
- Comprobación real de 162 URLs únicas, incluíndo as webs municipais: 119 accesibles, 43 con erros de rede/HTTP/robots; 15 rexistros (9 URLs distintas ou sen URL) requiren revisión manual. Véxase o resultado detallado `source-health-2026-12-21.json`. Unha web accesible non implica importación autorizada nin fiable.
- A Coruña: novo adaptador municipal de concertos do Coliseum. A páxina real da listaxe e a ficha individual de Kase.O concordan en data, recinto, concello e hora. Só citas grandes no Coliseum con sinais de concerto/xira; datas dubidosas, aprazamentos e posibles cancelacións pasan a revisión. Non se asume idade cando a fonte non a facilita.
- Importación real en modo seco Cultura + UNED: 5 e 13 fichas verificadas respectivamente; 16 coincidencias con existentes, 2 novas potenciais, 0 erros de esquema. O RSS tamén descubriu o musical de Tadeo Jones, contrastado con Ataquilla antes de engadilo. As respostas HTTP poden variar entre execucións.
- A detección de duplicados compara títulos bilingües e normalizados, concello, recinto, data e hora; as coincidencias ambiguas pasan a revisión. Non se eliminan eventos históricos. Os IDs persistentes manteñen os favoritos.
- Xeografía: `scope: galicia_major` e provincia separan grandes citas galegas das recomendacións locais. A importación RSS deixa os eventos externos con indicios de gran evento en revisión, non os publica sen confirmación. A Coruña si ten un adaptador probado.
- O fluxo de saúde rota fontes cada día e conserva o informe como artefacto. A publicación automática despacha explicitamente GitHub Pages cando hai cambios de datos, xa que os pushes de GITHUB_TOKEN non activan o workflow de Pages.

- Segunda execución real completa: UNED 13 fichas, Coruña 11, 16 coincidencias con rexistros existentes, 7 altas e 6 actualizacións de metadatos; unha posible duplicidade confirmada manualmente (Sergio Dalma, dúas fichas municipais) e un aprazamento de Camela en revisión. Cultura de Galicia devolveu HTTP 503 nesta execución; consérvanse os datos anteriores.
- Incorporáronse tamén a través de fontes primarias musicais de gran formato en Ourense, Vigo e A Coruña, con asentos, horarios e limitacións de idade cando constan. Book of Mormon: idade mínima de 16 anos segundo o vendedor oficial, non todos os públicos.
