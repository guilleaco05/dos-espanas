# Diseño de la Fase 1: laboratorio de decisiones

- **Fecha:** 24-12-2026
- **Estado:** aprobado por el responsable el 24-12-2026.
- **Se implementa en:** bloques 6 y 7 del [registro](REGISTRO_EJECUCION.md).
- **Reglas de partida:** [`PLAN_MAESTRO.md`](../PLAN_MAESTRO.md) §4 (Fase 1) y [protocolo 1.2](PROTOCOLO_COMPARACION_POLITICA.md).

Las reglas marcadas **[S]** son supuestos del laboratorio, no evidencia. Toda salida es `experimental_no_validado`.

## 1. Alcance

Una capa en `comparacion/` que convierte decisiones de gobierno en los cinco instrumentos del motor (`iva`, `irpf`, `is`, `g`, `ig`), ejecuta las dos economías y las compara. El motor 0.8.3 no cambia.

**Fuera de esta fase:**

| Qué | Dónde se hará |
|---|---|
| Paquetes de programa y plantillas | Fases 7 y 8 |
| Importes fijos en euros | Fase 7 (§5.5) |
| Partidas de gasto, `ig` dividido y las tres zonas de validez | Fase 3 |
| Cotizaciones por economía | Fase 4 |
| Shocks | Sin fase asignada. `Environment.with_shocks` ya existe, pero la rama no los ofrece |

## 2. Conceptos

| Término | Definición |
|---|---|
| **Rama** | Escenario completo e inmutable: entorno, economías A y B y procedencia. Cambiarla crea otra rama |
| **Decisión** | Un nivel en pp de un instrumento, con año de inicio, año final opcional y financiación |
| **Gobierno** | Quien decide en una economía durante una legislatura: su nombre, sus decisiones y sus revocaciones |
| **Base** | Las dos economías sin decisiones. Es el escenario neutral |
| **Nivel** | Suma de las decisiones vigentes de un instrumento en un año, más las compensaciones |

### 2.1. Qué es un gobierno antes de los paquetes

Hay cinco legislaturas fijas **[S]**: 2027–2030, 2031–2034, 2035–2038, 2039–2042 y 2043–2046. Cada economía tiene un gobierno en cada una, de uno de estos dos tipos:

| Tipo | Qué hace |
|---|---|
| `sin_cambios` | No decide ni revoca nada. **Lo heredado sigue vigente** |
| `usuario` | Toma las decisiones y revocaciones que escriba el usuario. Admite un nombre libre |

- `sin_cambios` no significa volver a 2025. Para eso, un gobierno `usuario` tiene que revocar lo heredado.
- Una decisión pertenece al gobierno de la legislatura en la que empieza. Puede durar más que él.
- El nombre es un rótulo: no cambia el resultado ni la huella. El laboratorio no ofrece nombres de partidos y ningún gobierno trae medidas puestas.
- Las plantillas de programa no aparecen hasta el bloque 21. Si un fichero declara procedencia, se rechaza (§3.2).

### 2.2. Entorno

Es común a A y B, siempre. La rama elige dos cosas:

| Campo | Valores | Por defecto |
|---|---|---|
| `variante_pensiones` | Los cuatro `id` de `comparacion/referencia_v1.json` | `cohortes_moderada_v2` |
| `parametros` | `motor_parametros_v1`, `motor_parametros_v3` | `motor_parametros_v1` (referencia de desarrollo) |

**El valor por defecto no es el central.** La referencia neutral es el rango de tres variantes (`moderada`, `salarios` y `contenida`). Se necesita una para ejecutar, y se propone la `moderada` porque calcula la pensión inicial con la base reguladora legal, sin añadir otro supuesto. No se elige por la deuda que produce. La salida nombra siempre la variante usada y avisa de que es una de tres.

`cohortes_moderada_demanda_coherente_v2` y `v3` se rotulan como sensibilidad y experimental. `motor_parametros_v2` no se ofrece: no tiene senda de crecimiento equilibrado.

## 3. Rama: esquema `rama_v1`

### 3.1. Ejemplo completo

```json
{
  "schema": "rama_v1",
  "id": "ejemplo-irpf-2028",
  "nombre": "IRPF +1 pp y su revocación",
  "padre": null,
  "huella": "<sha256, §3.3>",
  "entorno": {
    "variante_pensiones": "cohortes_moderada_v2",
    "parametros": "motor_parametros_v1"
  },
  "economias": {
    "A": [
      {
        "legislatura": 2027,
        "tipo": "usuario",
        "nombre": "Gobierno 1",
        "decisiones": [
          {"id": "d1", "instrumento": "irpf", "valor_pp": 1.0, "inicio": 2028, "fin": null, "financiacion": "F0"}
        ],
        "revocaciones": []
      },
      {
        "legislatura": 2031,
        "tipo": "usuario",
        "nombre": "Gobierno 2",
        "decisiones": [
          {"id": "d2", "instrumento": "g", "valor_pp": 0.5, "inicio": 2032, "fin": 2038, "financiacion": "F2"}
        ],
        "revocaciones": []
      },
      {
        "legislatura": 2035,
        "tipo": "usuario",
        "nombre": "Gobierno 3",
        "decisiones": [],
        "revocaciones": [{"decision": "d1", "desde": 2035}]
      },
      {"legislatura": 2039, "tipo": "sin_cambios", "nombre": null, "decisiones": [], "revocaciones": []},
      {"legislatura": 2043, "tipo": "sin_cambios", "nombre": null, "decisiones": [], "revocaciones": []}
    ],
    "B": [
      {"legislatura": 2027, "tipo": "sin_cambios", "nombre": null, "decisiones": [], "revocaciones": []},
      {"legislatura": 2031, "tipo": "sin_cambios", "nombre": null, "decisiones": [], "revocaciones": []},
      {"legislatura": 2035, "tipo": "sin_cambios", "nombre": null, "decisiones": [], "revocaciones": []},
      {"legislatura": 2039, "tipo": "sin_cambios", "nombre": null, "decisiones": [], "revocaciones": []},
      {"legislatura": 2043, "tipo": "sin_cambios", "nombre": null, "decisiones": [], "revocaciones": []}
    ]
  },
  "procedencia": []
}
```

Una rama derivada lleva `"padre": {"id": "...", "huella": "..."}`.

### 3.2. Validación

Un fichero que incumple algo se rechaza con `ValidationError`, que nombra el campo. No hay valores por defecto al leer: faltar una clave o sobrar otra es un error.

- `id`: de 1 a 64 caracteres entre `a-z`, `0-9`, `-` y `_`. Es también el nombre del fichero, así que no admite rutas.
- `economias`: exactamente `A` y `B`, cada una con las cinco legislaturas en orden.
- `sin_cambios`: sin nombre, decisiones ni revocaciones.
- `valor_pp`: número finito distinto de 0. Positivo es recaudar más en los impuestos y gastar más en `g` e `ig`.
- `inicio`: dentro de la legislatura del gobierno. 2026 no admite cambios.
- `fin`: último año vigente, **incluido**, entre `inicio` y 2046; `null` es sin fecha final.
- `id` de decisión: único en su economía.
- Revocación: `desde` cae en la legislatura de quien revoca, y la decisión existe en esa economía, ya ha empezado y sigue vigente ese año. No se revoca dos veces.
- `financiacion`: `F0`, `F1` o `F2`, sin compensar un instrumento consigo mismo (§5.3).
- `procedencia`: en `rama_v1` tiene que ser una lista vacía. La divulgación que exige el protocolo §0 no existe todavía, y sin ella una plantilla no se puede usar.
- `huella`: coincide con la calculada. Un fichero editado a mano se detecta.

El rango de los instrumentos **no** se valida aquí: depende de la suma y de la compensación, y es un resultado (§6), no un error de formato.

### 3.3. Huella

`sha256` del contenido económico en JSON canónico (`sort_keys=True`, separadores sin espacios, UTF-8):

- `schema`, `entorno` y `procedencia`;
- por economía, la lista ordenada de `[instrumento, valor_pp, inicio, fin_efectivo, financiacion]`, donde `fin_efectivo` ya incluye la revocación.

**No entran** `id`, `nombre`, `padre`, los nombres de los gobiernos ni los `id` de las decisiones. Tampoco se distingue si una decisión acabó por vencer o por ser revocada: el resultado es el mismo.

La huella identifica la rama, no la versión del código. La salida guarda además `entorno_sha256` y el `definicion_sha256` del motor de cada economía.

### 3.4. Guardar y derivar

- Las ramas se guardan en `ramas/<id>.json`. Guardar sobre un `id` que existe es un error: no se sobrescribe.
- Derivar crea una rama con otro `id`, `padre` apuntando al origen y la `procedencia` heredada.

## 4. Herencia entre legislaturas [S]

Para cada economía, instrumento y año:

`decidido = suma de valor_pp de las decisiones vigentes`

Una decisión está vigente entre `inicio` y `fin_efectivo`, ambos incluidos. `fin_efectivo` es el menor entre `fin` y el año anterior a su revocación; sin ninguno de los dos, 2046.

- **No mencionar una decisión no la revoca.** Cambiar de gobierno no altera nada por sí solo.
- **Al vencer** una decisión se vuelve a la suma de las demás, no a 0. Por eso no se usa `PolicyChange.duration`, que vuelve a 0.
- **Revocar** quita también la compensación de esa decisión.
- **Una subida gradual** se escribe con varias decisiones que se acumulan.
- **El orden no importa.** Se suma con `math.fsum`, que da el mismo resultado exacto en cualquier orden.

En el ejemplo de §3.1, el nivel de IRPF de A es:

| Años | Vigente | Nivel de `irpf` |
|---|---|---|
| 2027 | Nada | 0 |
| 2028–2031 | d1 | 1 |
| 2032–2034 | d1 y la compensación de d2 | 1 + 0,5/ρ |
| 2035–2038 | La compensación de d2 | 0,5/ρ |
| 2039–2046 | Nada | 0 |

ρ convierte los denominadores y vale cerca de 1 (§5.2).

El laboratorio calcula la senda completa y la entrega al motor como niveles anuales sin duración. El motor aplica después sus retardos: por ejemplo, `g` actúa al 80 % el primer año.

## 5. Financiación

### 5.1. Qué compensa a qué

Cada decisión lleva la suya. Se compensa **cada año en que está vigente**, sobre los niveles decididos y en los dos sentidos, igual que en el protocolo §5.

| Código | Decisión que empeora el saldo | Decisión que lo mejora |
|---|---|---|
| **F0** | Va a déficit y deuda | Reduce déficit y deuda |
| **F1** | Baja `g` | Sube `g` |
| **F2** | Sube `irpf` | Baja `irpf` |

Es una compensación ex ante. No garantiza el equilibrio ex post: la actividad, el paro y los intereses cambian después, y eso lo calcula el motor.

### 5.2. Fórmula

Los impuestos se miden en pp del PIB sin cuña de IVA (`PIB_d`) y el gasto en pp del PIB potencial nominal (`POT`), los dos de la propia economía. Para que coincidan los **euros**:

`ρ[t] = PIB_d[t] / POT[t] = 1 + brecha[t]/100`, con `brecha` = `output_gap_pct`

Con `z` = `valor_pp` de la decisión:

| Decisión | Saldo ex ante, en pp de `POT` | F1: se añade a `g` | F2: se añade a `irpf` |
|---|---|---|---|
| `iva`, `irpf`, `is` | `+z·ρ` | `+z·ρ` | `−z` |
| `g`, `ig` | `−z` | `−z` | `+z/ρ` |

### 5.3. La decisión usa el mismo instrumento que la compensa

`g` con F1 e `irpf` con F2 se anularían a sí mismas: la rama daría el resultado de no decidir nada. **Se rechazan al validar**, con un mensaje que propone las otras dos opciones. No es una inviabilidad económica, sino una decisión vacía.

Sí se admite que la compensación de una decisión se sume a otra decisión distinta sobre el mismo instrumento.

### 5.4. Iteración

ρ depende de la propia política. Se resuelve por economía, con la tolerancia del protocolo §4.2.4:

1. Se empieza con `ρ = 1` todos los años.
2. Se calculan los niveles, se simula y se obtiene un ρ nuevo con la brecha simulada.
3. Se repite hasta que ningún nivel cambie más de 0,000001 pp, con un máximo de 50 simulaciones.
4. Sin convergencia, la economía es `no_convergente`.

Si no hay ninguna decisión con F1 o F2, basta una simulación.

En los pasos intermedios, un nivel fuera del rango se acota solo para poder simular y obtener el siguiente ρ. **El rango se juzga al final, sobre el nivel sin acotar.** Si se sale, no hay resultado: ninguna trayectoria acotada se publica.

### 5.5. Importes fijos

La iteración entra en esta fase solo para la financiación. Convertir importes en euros se deja para la Fase 7, que es donde se necesita y donde el protocolo exige empezar por la senda común. La función de iteración recibe los niveles como función de ρ para poder reutilizarla allí.

### 5.6. Caso resuelto

«`g` +1 pp desde 2028 en A, financiado con F2», con el entorno por defecto. Calculado el 24-12-2026 con un prototipo sobre el motor 0.8.3; converge en 4 simulaciones.

| Año | ρ | `g` decidido (pp) | `irpf` = 1/ρ (pp) | Gasto decidido (M€) | IRPF decidido (M€) |
|---|---|---|---|---|---|
| 2027 | 0,978639 | 0 | 0 | 0 | 0 |
| 2028 | 0,981115 | 1 | 1,019248 | 18.792 | 18.792 |
| 2029 | 0,983357 | 1 | 1,016924 | 19.306 | 19.306 |
| 2036 | 1,006532 | 1 | 0,993511 | 22.827 | 22.827 |
| 2046 | 1,013895 | 1 | 0,986295 | 30.211 | 30.211 |

- **Los euros decididos coinciden cada año.** Los pp no, porque los denominadores son distintos.
- **Desfase por retardos:** en 2028 el gasto efectivo es el 80 % (15.034 M€) y el IRPF actúa entero, así que sobran 3.758 M€. La salida informa de este desfase por año.
- **Ex post no hay equilibrio exacto:** frente al neutral, el saldo mejora 0,34 pp del PIB en 2028 y empeora 0,15 pp en 2046.

Estas cifras sirven para comprobar el código. No describen lo que ocurriría en España.

## 6. Inviabilidad

| Estado de una economía | Cuándo | Qué se informa |
|---|---|---|
| `ejecutable` | El motor termina y todos los niveles están en rango | El texto de `motor.sensitivity.viability` y los avisos del motor |
| `fuera_de_rango` | Algún nivel final supera los límites de `INSTRUMENTS` | Cada instrumento y año, con su nivel y su límite |
| `no_convergente` | `NoSolutionError` del motor, o la financiación no converge en 50 pasadas | Cuál de los dos casos y el año, si se conoce |
| `fuera_de_dominio` | Otro `AccountingError` del motor (deuda no positiva, tipo implícito negativo, paro imposible) | El texto de `classify_error`, el mensaje original y el año, si se conoce |

- El plan pide distinguir los estados segundo y tercero. Se añade `fuera_de_dominio` porque el prototipo encontró casos que no son ninguno de los dos.
- **Si una economía es inviable, lo es la comparación:** no se calculan diferencias. La otra economía se puede consultar por separado.
- Nunca se recorta un nivel para que quepa.
- «Senda de deuda explosiva» es ejecutable, con el aviso visible: el motor no tiene reacción fiscal.
- Los límites actuales son duros. La zona de extrapolación marcada (D6) llega en la Fase 3.

**Convergencia comprobada con el prototipo:** 84 casos en cada una de las seis combinaciones de variante principal y parámetros (504 en total). Incluyen cada instrumento en sus límites, permanente y durante dos años, con cada financiación admitida, y las 32 combinaciones de los cinco instrumentos en sus extremos.

- Ninguno dejó de converger; el máximo fue de 5 simulaciones.
- De 6 a 7 por entorno salen `fuera_de_rango`. Por ejemplo, `iva` −2 con F1 necesita un `g` algo por debajo de −2 cuando ρ supera 1.
- Uno por entorno sale `fuera_de_dominio`: con todos los impuestos al máximo y el gasto al mínimo, la deuda deja de ser positiva en 2042 o 2043.

## 7. Indicadores

No se calcula ninguno nuevo: se leen de la trayectoria. Un valor ausente es `null` y se muestra como no disponible, nunca como 0.

**Diferencias:** `alternativa − base` en la unidad del indicador (`differences`). Para los niveles se añade `100·(alternativa/base − 1)`, que es `null` si la base es 0. Los indicadores en % se comparan solo en pp.

| Indicador | Clave | Fórmula de referencia | Diferencia |
|---|---|---|---|
| PIB real | `gdp_real_meur_2025` | Volumen, euros de 2025 | % |
| PIB nominal | `gdp_nominal_meur` | Volúmenes por sus precios | % |
| Crecimiento | `gdp_real_growth_pct` | Variación anual del PIB real | pp |
| PIB por habitante | `gdp_per_capita_eur_2025` | PIB real / población | % |
| Consumo de los hogares | `consumption_real_meur_2025` | Volumen | % |
| Inversión privada | `private_investment_real_meur_2025` | Volumen | % |
| Inversión pública | `government_investment_real_meur_2025` | Volumen | % |
| Consumo público | `government_consumption_real_meur_2025` | Volumen | % |
| Productividad | `productivity_per_hour_eur_2025` | PIB real / (ocupados × horas) | % |
| Empleo | `employment_ths` | Activos × (1 − paro) | % |
| Paro | `unemployment_pct` | % de los activos | pp |
| Población activa | `labour_force_ths` | Serie común y respuesta al IRPF | % |
| Salario nominal | `wage_nominal_eur` | Por asalariado | % |
| **Salario real** | `wage_real_eur_2025` | Salario nominal **por asalariado** / nivel de precios de consumo | % |
| Inflación | `inflation_cpi_pct` | Variación anual del precio de consumo | pp |
| Nivel de precios | `price_level_consumption` | Índice, 2025 = 1 | % |
| Deflactor del PIB | `gdp_deflator` | Índice, 2025 = 1 | % |
| Exportaciones | `exports_real_meur_2025` | Volumen | % |
| Importaciones | `imports_real_meur_2025` | Volumen | % |
| Competitividad | `relative_price_domestic_foreign` | Precio interior / exterior; si sube, empeora | % |
| Ingresos públicos | `revenue_gdp_pct` | % del PIB | pp |
| Gasto público | `expenditure_gdp_pct` | % del PIB | pp |
| Saldo público | `balance_gdp_pct` | % del PIB; negativo = déficit | pp |
| Saldo primario | `primary_balance_gdp_pct` | Saldo sin intereses, % del PIB | pp |
| Intereses | `interest_gdp_pct` | % del PIB | pp |
| Deuda | `debt_gdp_pct` | % del PIB | pp |
| Horas por ocupado y totales | `horas_por_ocupado`, `horas_totales_modelo_millones` (`labour_table`) | Serie común; ocupados × horas | % |
| Gasto en pensiones | `gasto_pensiones_pct_pib` (`pension_table`) | % del PIB | pp |
| Renta por hogar, pobreza, llegar a fin de mes | — | **No evaluable** hasta la v2 | — |

**Por qué el salario real se lee por asalariado:** es lo que publica `results.csv`. Las horas por ocupado son comunes a A y B, así que la diferencia en % es la misma por asalariado que por hora. El nivel no: si las horas cambian en el futuro, su evolución difiere, y se declara.

## 8. Módulos y firmas

### `comparacion/ramas.py` (nuevo, bloque 6)

Datos y reglas. No simula.

```python
LEGISLATURAS = (2027, 2031, 2035, 2039, 2043)

@dataclass(frozen=True)
class Decision:      # id, instrumento, valor_pp, inicio, fin, financiacion
@dataclass(frozen=True)
class Revocacion:    # decision, desde
@dataclass(frozen=True)
class Gobierno:      # legislatura, tipo, nombre, decisiones, revocaciones
@dataclass(frozen=True)
class Rama:          # id, nombre, padre, variante_pensiones, parametros, economias, procedencia
    @property
    def huella(self) -> str: ...

def neutral(id: str, nombre: str) -> Rama
def derivar(origen: Rama, id: str, nombre: str, economia: str, *gobiernos: Gobierno) -> Rama
def rama_desde_dict(datos: Mapping) -> Rama          # valida §3.2
def rama_a_dict(rama: Rama) -> dict
def guardar(rama: Rama, carpeta: Path = RAMAS) -> Path   # falla si el id existe
def cargar(id: str, carpeta: Path = RAMAS) -> Rama
def vigentes(rama: Rama, economia: str) -> tuple[Decision, ...]   # con fin_efectivo
def niveles(decisiones: Sequence[Decision], rho: Sequence[float]) -> dict[str, tuple[float, ...]]
```

`derivar` sustituye las legislaturas indicadas de una economía y conserva las demás. `niveles` devuelve un valor por periodo de `PERIODS`, con el puente a 0.

### `comparacion/laboratorio.py` (nuevo, bloques 6 y 7)

```python
@dataclass(frozen=True)
class ResultadoEconomia:   # estado, detalle, fuera_de_rango, world | None, viabilidad, financiacion, pasadas
@dataclass(frozen=True)
class Resultado:           # rama, huella, entorno_sha256, economias, comparable

def entorno(variante_pensiones: str, parametros: str) -> Environment
def resolver_financiacion(env, niveles_de: Callable, financiada: bool) -> ResultadoEconomia   # §5.4
def ejecutar_escenario(rama: Rama) -> Resultado
def comparar(base: Resultado, economia_base: str, otro: Resultado, economia: str,
             variables: Sequence[str] = INDICADORES) -> list[dict]
def exportar(resultado: Resultado, carpeta: Path) -> None
def main(argv: list[str] | None = None) -> int
```

- `ejecutar_escenario` es la **entrada única**: la usan la línea de comandos y, en la Fase 2, la interfaz.
- Cada economía se ejecuta con su propio `run_world`, para que la inviabilidad de una no impida ver la otra. El entorno es el mismo objeto.
- `comparar` usa `differences`, que rechaza entornos distintos, y rechaza una economía inviable. Sirve para A frente a B, para una economía frente al neutral y para una rama frente a su origen.
- La etiqueta que recibe el motor es `neutral` si no hay cambios y `laboratorio` si los hay. Nunca es `A`, `B` ni el nombre de un gobierno.

**Caché:** un diccionario en memoria por huella, con 64 resultados como máximo. Una simulación tarda unas 0,2 s y una rama con financiación en las dos economías, entre 1 y 2 s, así que no hace falta caché en disco. Dentro de un proceso el código no cambia, y por eso la huella basta como clave. El bloque 7 mide el tiempo definitivo.

### `comparacion/escenarios.py` (se modifica)

Se extrae de `override_years` la conversión de niveles anuales a `PolicyInputs` como `policy_from_path(path, label)`, y las dos capas la comparten. Su comportamiento no cambia.

### Salida de `exportar`

```text
<carpeta>/
  rama.json           la rama completa
  resultado.json      huellas, entorno, estados, avisos, viabilidad, pasadas y tiempo
  financiacion.csv    por economía y año: saldo decidido, compensación y desfase por retardos (M€)
  diferencias.csv     B − A por indicador y año; no se escribe si la comparación es inviable
  A/  B/              los ficheros de motor.outputs.write_trajectory
```

La carpeta tiene que estar vacía: no se sobrescribe. El tiempo va solo en `resultado.json`. Los demás ficheros son reproducibles byte a byte.

### Línea de comandos (bloque 7)

```bash
# El entregable: IRPF +1 pp desde 2028 en A, con deuda, frente al neutral
/opt/homebrew/bin/python3.14 -m comparacion.laboratorio \
    --economia A --instrumento irpf --valor 1 --desde 2028 --financiacion F0

# Una rama guardada, con salida a ficheros
/opt/homebrew/bin/python3.14 -m comparacion.laboratorio --rama ejemplo-irpf-2028 --salida <carpeta>
```

Opciones restantes: `--hasta`, `--variante` y `--parametros`. Sin `--salida` no escribe nada. Imprime el aviso `DISCLAIMER`, la variante usada, el estado y una tabla con las diferencias en 2030, 2036 y 2046. Termina con código 0 si es ejecutable y 1 si no lo es.

**Valores de control del entregable** (prototipo, A frente al neutral):

| Año | PIB real (%) | Saldo (pp del PIB) | Deuda (pp del PIB) |
|---|---|---|---|
| 2028 | −0,668 | +0,692 | +0,072 |
| 2036 | −0,286 | +1,080 | −5,301 |
| 2046 | −0,105 | +1,711 | −16,760 |

## 9. Pruebas

Las decisiones de las pruebas son impulsos artificiales, sin relación con ningún partido.

### `tests/test_laboratorio_ramas.py` (bloque 6)

| Prueba | Comprueba |
|---|---|
| Ejemplo | El JSON de §3.1 se lee, se guarda y se relee igual |
| Validación | Cada regla de §3.2 rechaza su caso |
| Huella | No cambia con el nombre, el `id`, el padre ni los `id` de las decisiones; sí con el valor, el año, la financiación o el entorno |
| Huella editada | Un fichero modificado a mano se rechaza |
| Inmutabilidad | Derivar no altera el origen; guardar no sobrescribe |
| Vencimiento | Al vencer una decisión se vuelve a la suma de las demás |
| Revocación | Quita la decisión y su compensación desde el año indicado |
| Silencio | Un gobierno `sin_cambios` conserva lo heredado |
| Simetría | Con dos decisiones vigentes, el nivel no depende de qué gobierno aprobó cada una primero |
| Compensación | La tabla de §5.2, con ρ distinto de 1 |

### `tests/test_laboratorio_ejecucion.py`

| Bloque | Prueba | Comprueba |
|---|---|---|
| 6 | Neutral | `results.csv` idéntico byte a byte al de `resultados/motor_0.8.3/` |
| 6 | Intercambio | Cambiar A por B intercambia los `results.csv`, byte a byte |
| 6 | Mismo puente | 2026 es idéntico en A, B y neutral |
| 7 | Caso resuelto | Las cifras de §5.6 y la igualdad de los euros decididos |
| 7 | Entregable | Los valores de control de §8 |
| 7 | Fuera de rango | Nombra instrumento, año, nivel y límite, y no devuelve trayectoria |
| 7 | Suma en rango | Una decisión fuera de rango es válida si la suma con otras cabe |
| 7 | Dominio | El caso extremo de §6 da `fuera_de_dominio` con su año |
| 7 | No convergente | Con un máximo de pasadas insuficiente, da `no_convergente` |
| 7 | Comparación inviable | Si A es inviable, no hay diferencias y B se puede leer |
| 7 | Extremos | Un caso por instrumento y financiación converge |
| 7 | Caché | La segunda ejecución de la misma huella no vuelve a simular |
| 7 | Etiquetas | Ningún nombre de gobierno llega al motor |
| 7 | Línea de comandos | El entregable termina con código 0 y no escribe ficheros |

## 10. Ficheros

| Crear | Modificar | No tocar |
|---|---|---|
| `comparacion/ramas.py` | `comparacion/escenarios.py` (extraer `policy_from_path`) | `motor/`, `nucleo_contable/`, `parametros/`, `escenarios/` |
| `comparacion/laboratorio.py` | `README.md` (una línea de uso) | `comparacion/referencia_v1.json` |
| `ramas/ejemplo-irpf-2028.json` | `docs/REGISTRO_EJECUCION.md` | `comparacion/perfiles.py`, `politicas/` |
| `tests/test_laboratorio_ramas.py` | | `resultados/motor_0.8.3/` |
| `tests/test_laboratorio_ejecucion.py` | | |

**Reparto:** en el bloque 6, `ejecutar_escenario` admite solo F0 y rechaza las demás con un mensaje. El bloque 7 añade la iteración, los estados de inviabilidad, los indicadores, la caché, la exportación y la línea de comandos.

## 11. Limitaciones que se muestran con cualquier resultado

- Las del motor: `experimental_no_validado`, sin reacción fiscal y con efectos de oferta distintos según el instrumento. `ig` eleva el potencial y `g` no; el IRPF afecta a la oferta de trabajo; Sociedades y el IVA absorbido por márgenes afectan a la inversión.
- La financiación se calcula sobre lo decidido, no sobre lo que ocurre después.
- La herencia supone que nada se revoca salvo que se diga. No es una previsión de lo que haría un gobierno.
- La variante de pensiones es una de tres.

## 12. Lo que aprueba el responsable

1. **Entorno por defecto:** la variante `moderada`, rotulada como una de tres (§2.2).
2. **Gobierno sin decisiones:** conserva lo heredado; no vuelve a 2025 (§2.1).
3. **Financiación:** por decisión, año a año y en euros decididos. Se rechaza financiar un instrumento consigo mismo (§5).
4. **Inviabilidad:** si una economía es inviable, no se muestran diferencias (§6).
5. **Importes en euros:** se dejan para la Fase 7. Hasta entonces, las decisiones se escriben en pp (§5.5).
