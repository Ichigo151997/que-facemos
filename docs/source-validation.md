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

