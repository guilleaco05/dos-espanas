# Diseño de la Fase 2: interfaz local

Bloque 9. La interfaz pide ejecuciones a `comparacion/laboratorio.py` y pinta lo que recibe. No calcula indicadores ni diferencias.

## 1. Alcance

Una página estática servida por `http.server` en `127.0.0.1` (D9), con gráficos en SVG propio y sin dependencias. Sin usuarios, sin base de datos y sin publicación.

Fuera: plantillas de programa (bloque 21), partidas y zonas de extrapolación (se añaden en el bloque 13), cotizaciones por economía (bloque 16).

## 2. Pantalla

Una sola página, de arriba abajo:

1. **Aviso fijo:** `DISCLAIMER` de `motor/outputs.py` y «estado: experimental, no validado».
2. **Entorno:** variante de pensiones y parámetros (`motor_parametros_v1` por defecto).
3. **Gobiernos:** dos columnas, A y B, con las cinco legislaturas. Cada una muestra «sin cambios» o las decisiones del usuario.
4. **Añadir decisión:** economía, palanca (`iva`, `irpf`, `is`, `g`, `ig`), valor en pp, año de inicio, año final (vacío = sin fin) y financiación. La legislatura sale del año de inicio. Las combinaciones prohibidas (`g` con F1, `irpf` con F2) las rechaza el servidor con su mensaje.
5. **Revocar:** decisión y año desde el que deja de aplicarse.
6. **Acciones:** ejecutar, guardar (id y nombre), cargar, duplicar, exportar.
7. **Estado de cada economía:** ejecutable, `fuera_de_rango`, `no_convergente` o `fuera_de_dominio`, con motivo, instrumento y año.
8. **Gráficos**, selector de año y **tabla de diferencias**.
9. **Hogares: no evaluable** (renta disponible por hogar, pobreza y llegar a fin de mes), siempre visible hasta la v2.
10. **Desigualdades conocidas del motor** (plan §6), siempre visibles.
11. **Ficha del indicador** al pulsar su nombre.

Antes de los paquetes solo hay dos tipos de gobierno: «sin cambios» y «usuario» (`docs/DISENO_FASE_1.md` §2.1).

**Origen de una rama.** Al abrir, el origen es el neutral. Al cargar una rama guardada, el origen es esa rama: lo que se añada se compara con ella y al guardar queda como `padre`.

## 3. Gráficos

Cada gráfico lleva tres líneas, 2025–2046: A, B y neutral. El neutral usa el mismo entorno. El eje vertical cubre las tres series y marca el 0 cuando hay valores de ambos signos.

| Gráfico | Clave | Unidad | Diferencia | Si falta o el divisor es 0 |
|---|---|---|---|---|
| PIB real | `gdp_real_meur_2025` | millones EUR de 2025 | % | «n/d» |
| PIB por habitante | `gdp_per_capita_eur_2025` | EUR de 2025 | % | sin población en el entorno: «no disponible» |
| Empleo | `employment_ths` | miles de personas | % | «n/d» |
| Paro | `unemployment_pct` | % de activos | pp | — |
| Salario real por asalariado | `wage_real_eur_2025` | EUR de 2025 | % | «n/d» |
| Inflación | `inflation_cpi_pct` | % | pp | — |
| Saldo público | `balance_gdp_pct` | % PIB (negativo = déficit) | pp | — |
| Deuda | `debt_gdp_pct` | % PIB | pp | — |
| Gasto en pensiones | `gasto_pensiones_pct_pib` (`pension_table`) | % PIB | pp | sin bloque de pensiones: «no disponible» |

Un valor ausente nunca se pinta como 0: la línea se corta.

## 4. Tabla de diferencias

Para el año elegido, todos los indicadores de `laboratorio.INDICADORES`, con cuatro columnas de diferencia: B − A, A − origen, B − origen y, si el origen no es el neutral, frente al neutral. La unidad de cada diferencia la marca `comparar`: `diferencia_pct` si existe; si no, pp para los indicadores en %. Si una economía no es ejecutable, B − A no se muestra y se dice por qué.

**Rango (opcional, un botón).** Repite la ejecución con las tres variantes de pensiones y con los parámetros `v1` y `v3` (6 ejecuciones) y muestra mínimo y máximo de cada diferencia frente al neutral de su propio entorno. `v3` se etiqueta como experimental. Las combinaciones no ejecutables se cuentan y se nombran: no se quitan en silencio.

## 5. Transparencia

`interfaz/indicadores.json` tiene una entrada por indicador de `INDICADORES`: nombre, cómo se calcula (`DISENO_FASE_1.md` §7), ficha de `DICCIONARIO_INDICADORES.md` cuando existe (`null` si no), origen del dato de partida y limitaciones. La unidad no se copia: sale de `motor/outputs.py` y de las tablas de pensiones y trabajo.

El diccionario es un documento histórico (P0.1): se enlaza como definición estadística, y manda la unidad del motor.

A la ficha se añaden los datos de la ejecución: variante, parámetros, huella de la rama, huella del entorno, `definicion_sha256` y estado. Todo dato simulado se marca como tal; el único observado es 2025.

## 6. Paleta y neutralidad visual

Sin colores, para no coincidir con ningún partido: A en negro y línea continua (`#111111`), B en gris y línea de trazos (`#5f5f5f`), neutral en gris claro y punteada (`#8a8a8a`, contraste 3,4:1 sobre blanco).

Lista de comprobación (se prueba en el bloque 10):

- A y B con la misma escala, el mismo grosor y la misma leyenda.
- Sin verde ni rojo para «mejor» o «peor»; el signo va escrito.
- Sin ganador, puntuación ni orden por resultado.
- Las economías se llaman A y B, nunca por un partido.
- Orden fijo de gráficos e indicadores, igual para cualquier rama.
- Los errores y avisos se muestran igual en A y en B.

## 7. Guardar, duplicar y exportar

- **Guardar:** `ramas.guardar` en `ramas/<id>.json` (`rama_v1`). No sobrescribe.
- **Duplicar:** carga la rama y la guarda con otro id y nombre.
- **Exportar:** `laboratorio.exportar` a una carpeta temporal, entregada como un `.zip` descargable.

## 8. Servidor

`python -m interfaz [--puerto 8765]`. Escucha solo en `127.0.0.1`.

| Método y ruta | Devuelve |
|---|---|
| `GET /`, `/app.js`, `/estilo.css` | Los tres ficheros de `interfaz/static/`, y ninguno más |
| `GET /api/config` | Instrumentos y límites, variantes, parámetros, legislaturas, fichas y ramas guardadas |
| `GET /api/rama/<id>` | La rama guardada |
| `POST /api/ejecutar` | Estados, series, diferencias y financiación |
| `POST /api/rango` | Mínimos y máximos |
| `POST /api/guardar` | Id y huella de la rama guardada |
| `POST /api/exportar` | El `.zip` |

El cliente manda un **borrador** (entorno, nombre y gobiernos); la huella la calcula el servidor.

Protecciones: se rechaza cualquier `Host` que no sea `127.0.0.1` o `localhost` en ese puerto; los `POST` exigen `Content-Type: application/json` y un cuerpo de 64 KiB como máximo; los textos del usuario se insertan con `textContent`.

## 9. Ficheros y pruebas

| Fichero | Contenido |
|---|---|
| `interfaz/servidor.py`, `interfaz/__main__.py` | Servidor y traducción JSON ↔ laboratorio |
| `interfaz/static/index.html`, `app.js`, `estilo.css` | Página |
| `interfaz/indicadores.json` | Fichas |
| `comparacion/ramas.py` | `rama_desde_dict(datos, sellada=True)`: con `False` calcula la huella de un borrador |
| `tests/test_interfaz.py` | Rutas y protecciones; la respuesta coincide con `ejecutar_escenario` y `comparar`; guardar no sobrescribe; una ficha por indicador y cada id del diccionario existe; la página no contiene colores de partido ni nombres de partido |
