# Protocolo de investigación asistida por IA

**Objetivo:** convertir fuentes oficiales y primarias en un inventario verificable de políticas y parámetros para el modelo. La IA ayuda a localizar, resumir y estructurar documentos; no decide qué ideología es mejor ni inventa efectos causales.

## A. Fuentes admitidas

1. **Fuentes primarias del partido:** programa electoral general PSOE 29N 2026 y PP 2026, documentos estatutarios y ponencias oficiales. Se utilizan solo para describir compromisos declarados.
2. **Fuentes estadísticas:** INE, Banco de España, IGAE, AEAT, Eurostat, MITECO, Red Eléctrica, ministerios y organismos públicos competentes.
3. **Evaluación y supervisión:** AIReF, Banco de España, Comisión Europea, OCDE, FMI y evaluaciones oficiales de políticas. Estas fuentes ayudan a estimar mecanismos/impactos, pero hay que registrar población, periodo, contexto y limitaciones.
4. No usar blogs partidistas, prensa, think tanks vinculados a partidos ni páginas comerciales como evidencia principal de una política o parámetro. Pueden señalar pistas, nunca sustituir el documento primario.

## B. Ficha de extracción de cada propuesta

Cada medida extraída del programa debe tener: `policy_id`, partido, área, título breve, texto literal breve o paráfrasis fiel, página/sección exacta, URL, fecha del documento, instrumento, población/sector objetivo, escala/intensidad explícita, calendario, coste/financiación si aparece, dependencias legales, competencia administrativa, indicador al que apunta y nivel de concreción.

Clasificar la propuesta como:
- `specific_commitment`: propuesta operativa y verificable;
- `directional_commitment`: orientación general sin magnitud ni calendario;
- `aspiration`: objetivo deseado sin instrumento claro;
- `not_specified`: no hay propuesta identificable en el material revisado.

No inferir que el partido apoya una medida porque no aparezca en el programa. No inferir un coste fiscal sin cálculo documentado.

## C. Historial de gobierno

Separar programas y actuaciones. Para cada actuación histórica registrar: norma o decisión, fecha, nivel de administración, partido/gobierno responsable, vigencia, ámbito, ejecución presupuestaria y evidencia oficial. La responsabilidad de una política puede ser compartida entre Administración central, CCAA y ayuntamientos; documentar las competencias en lugar de atribuir todo al Gobierno central.

## D. Evidencia de impacto

Para cada mecanismo (por ejemplo, inversión pública, cambios tributarios, regulación del alquiler, permisos de construcción, cotizaciones o transferencias) buscar evaluaciones y estudios institucionales. Registrar: diseño de evaluación, población, periodo, contexto, estimación central, intervalo/error estándar, limitaciones y si se puede trasladar al contexto español.

Jerarquía orientativa: evaluación causal de una política comparable; estudio cuasi-experimental; modelo estructural/documento técnico; correlación descriptiva; juicio experto. No convertir correlaciones descriptivas en coeficientes causales.

Cuando solo exista evidencia débil o no comparable, marcar el parámetro como `uncalibrated` y correr sensibilidad con intervalos amplios, o dejarlo fuera del motor.

## E. Entregables de la investigación

1. `research/party_policy_matrix.csv`: medidas comparables PSOE/PP por área, con página y URL.
2. `research/policy_evidence_register.csv`: estudios/evaluaciones que respaldan mecanismos y parámetros, con metodología y límites.
3. `research/data_inventory.csv`: series oficiales necesarias, frecuencia, unidad, periodo disponible, descarga y transformaciones.
4. `research/open_questions.md`: lagunas, ambigüedades, propuestas sin coste estimable y competencias descentralizadas.
5. `research/research_log.md`: fecha, herramienta/modelo usado, búsquedas, fuentes consultadas y decisiones de inclusión/exclusión.

## F. Prompt de investigación reutilizable

> Investiga el tema asignado exclusivamente con fuentes primarias oficiales o evaluaciones institucionales identificables. Para cada afirmación, proporciona URL exacta, organismo, fecha, periodo de referencia, página/tabla/sección y una nota sobre metodología/limitaciones. Distingue dato observado, previsión, propuesta partidista, norma aprobada, medida ejecutada y estimación de impacto. No inventes datos ni costes; marca los huecos como no disponibles. Para PSOE y PP, utiliza sus programas generales oficiales de noviembre de 2026 como fuentes primarias de propuestas y no sustituyas sus textos por resúmenes periodísticos. Extrae medidas simétricamente usando el mismo esquema para ambos. No puntúes ni ordenes a los partidos. Devuelve tablas estructuradas y un apartado explícito de lagunas y riesgos de sesgo.
