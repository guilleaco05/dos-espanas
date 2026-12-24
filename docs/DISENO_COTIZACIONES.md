# Diseño del instrumento de cotizaciones por economía (D4)

Fecha: 24-12-2026. Bloque 16. Versión `instrumento-cot-1`. Se sella antes de asignarle ninguna medida (protocolo 1.2, apartado 14). Redactado sin consultar las fichas de los programas sobre cotizaciones. Revisado antes de sellar por un agente independiente (Claude Opus, esfuerzo alto), también a ciegas: [informe](revisiones/cotizaciones_2026-12-24.md).

Toda salida sigue siendo `experimental_no_validado`.

## 1. Las dos palancas

| Instrumento | Qué es | Unidad | Validado | Guarda técnica | Retardo |
|---|---|---|---|---|---|
| `cot_trab` | Cuotas de trabajadores y autónomos | Recaudación ex ante, pp del PIB sin cuña de IVA | −2 a +2 | −2,2 a +10 | Ninguno |
| `cot_emp` | Cuotas a cargo de los empleadores privados | Igual | −2 a +2 | −8,5 a +10 | Ninguno |

- Positivo = recaudar más. Desviación frente a las reglas del escenario, que ya incluyen lo legislado.
- `z` son las cuotas **antes de su efecto en el IRPF** (ver §5).
- La recaudación de `cot_emp` es **neta para las administraciones**: excluye lo que se pagan a sí mismas como empleadoras.
- **Alcance:** las cotizaciones D61 pagadas: contingencias comunes, MEI, solidaridad, accidentes, desempleo, FOGASA y formación. Quedan fuera las imputadas (D612).
- **Guardas:** el suelo es quitar lo que hoy se recauda, como en `irpf` e `is`. Es una aproximación: D61 (13,2 % del PIB) repartido como el MEI legal (0,83 empleador, 0,17 trabajador) y, en empleadores, sin la parte pública de la remuneración de 2025 (22,2 %).
- **Límites validados:** hipótesis, ±2 como `iva` y `g`. `cot_trab` actúa como `irpf`, que admite ±3; se deja en ±2 porque no se puede bajar más de lo que hay. Las dos palancas suman ±4 y, con `irpf`, hasta ±7 en la oferta de trabajo.
- El MEI, la solidaridad y el tope ya legislados no son niveles de estas palancas y no consumen su rango.

## 2. Ecuaciones

Con `z_t` y `z_e` los niveles efectivos, `Y` el PIB sin cuña de IVA nominal y `rho_emp` ∈ [0, 1] la parte de la cuota empresarial que acaba soportando el trabajador:

```
ingresos por cotizaciones = reglas 2025 + incrementos legislados + (z_t + z_e)/100 · Y
a cargo de los hogares    = reglas 2025 + incrementos legislados + (z_t + rho_emp·z_e)/100 · Y
a cargo de las empresas   = E = (1 − rho_emp)·z_e/100 · Y
carga sobre el excedente  = C = margen de IVA + E
compensación de Sociedades: total = f(C);  del IVA = f(margen);  de E = f(C) − f(margen)
```

- **Renta disponible:** resta lo que va a cargo de los hogares.
- **Empresas:** `C` reduce el excedente. La base de Sociedades usa `C`. La compensación de Sociedades se calcula una vez sobre `C` y se atribuye como arriba, para que sume. El resto de `E` se reparte como el IVA absorbido: hogares propietarios y beneficio retenido. El beneficio retenido perdido por IVA y por `E` baja la inversión privada (`iota_cf`).
- **Oferta de trabajo:** la parte a cargo de los hogares actúa como el IRPF, con el mismo parámetro y retardo:

```
LF[t] = LF_exo · (1 − eps_L · (z_irpf + z_t + rho_emp·z_e)[t−1] / 100) · (1 + shock)
```

- **Identidad de rentas:** `remuneración + E + IVA ex ante + excedente = PIB nominal`. La remuneración del estado no incluye `E`, para que no se componga de un año a otro.
- **Registros:** los ingresos públicos usan el total; `YearRecord.social_contributions` es lo que va a cargo de los hogares. Con las palancas a cero coinciden.

## 3. `rho_emp`

- Parámetro nuevo, hipótesis. El mismo valor para A y B en cada ejecución.
- **Toda decisión con `cot_emp` se presenta con los dos extremos, 1 y 0**, cruzados con los de `theta_ig` si hay inversión, en laboratorio, línea de comandos, interfaz y batería.
- El valor por defecto es 1 solo por compatibilidad con cómo el motor trata el MEI y la solidaridad. **No es un caso central.** El signo de algunos efectos (la inversión privada) cambia de un extremo a otro.
- El rango no acota el efecto real: faltan el canal de precios y el de empleo.
- `load_parameters` lo añade si falta; los ficheros de `parametros/` no se editan. Entra en la clave de la caché.

## 4. Sin doble contabilización y financiación

- **Solo cambios que no alteran la base reguladora:** tipos, MEI y solidaridad. **Topes, bases mínimas y máximas y bases de autónomos quedan `excluida_motor`** (canal plausible: pensiones y deuda). En el motor el tope legislado genera pensión futura; si la palanca lo moviera, subir bases recaudaría sin coste.
- **`motor/contributions.py`:** las palancas son desviaciones sobre lo legislado. Una cifra no puede incluir incrementos ya legislados.
- **Pensiones:** las palancas no cambian directamente derechos ni gasto. Indirectamente sí, por salarios y precios, igual que `irpf`.
- **F2 (compensar con IRPF):** `cot_trab` usa las mismas ecuaciones que `irpf` y compensarla así da efecto nulo: se prohíbe, como `irpf` con F2. `cot_emp` con F2 se admite con aviso: con `rho_emp = 1` también se anula.
- F0 y F1 funcionan como en los demás impuestos.

## 5. Lo que no hace

- No hay canal de coste laboral: la cuota empresarial no cambia directamente salarios, precios ni empleo. Con `rho_emp = 0` su efecto pasa solo por el beneficio y la inversión. Probablemente **infravalora** el efecto sobre el empleo de subirla o bajarla.
- Las cuotas del trabajador reducen la base del IRPF y el motor no lo recoge: **exagera** algo la recaudación de subir `cot_trab` y el coste de bajarla. Al traducir no se añade una entrada de `irpf` para corregirlo.
- No distingue tipos, bonificaciones ni colectivos.
- Cambiar cotizaciones no cambia las pensiones futuras.
- La capa legislada común no tiene efecto en la oferta de trabajo y estas palancas sí. Se deja así para no mover la referencia.

## 6. Reglas de traducción de programas

| Caso | Regla |
|---|---|
| Cifra | La de la fuente, según los niveles de evidencia del protocolo, con senda anual. E5 no cubre cotizaciones. Sin cifra, `excluida_sin_cifra` |
| No dice de quién son las cuotas | `excluida_sin_cifra`: no se supone un reparto. Si la norma que se cambia fija el reparto, se usa |
| Cifra bruta de empleadores (incluye a las administraciones) o no se sabe | `cot_emp` = cifra × (1 − 0,222), anotando que la parte pública es cota superior |
| Bonificaciones | Según su registro SEC 2010: menor D61, va a la palanca; subvención (gasto), queda fuera (protocolo §4.2.9) |
| «Congelar» un incremento legislado | Desviación respecto de la senda legislada desde el año en que se congela, año a año |
| «Suprimir» el MEI o la solidaridad | Incluye además el nivel que ya tenían en 2025. Exige cifra anual propia de esa supresión |
| Autónomos | Cambios de tipo, a `cot_trab`; cambios de base, `excluida_motor` |

## 7. Cambio de motor, pruebas y sellado

Versión `0.10.0`, con el procedimiento de `PLAN_MAESTRO.md` §3.4: con las dos palancas a cero, los resultados salen **idénticos byte a byte** a los de 0.9.0; `referencia_v3.json` y archivo de código nuevos; lo anterior no se toca.

| Fichero | Cambio |
|---|---|
| `motor/inputs.py` | Dos instrumentos y `rho_emp` |
| `motor/engine.py`, `motor/supply.py` (o su llamada), `motor/checks.py` | Ecuaciones del §2 |
| `comparacion/ramas.py` | Las dos palancas cuentan como impuestos; `cot_trab` con F2 prohibida |
| `comparacion/laboratorio.py`, `interfaz/` | Extremos de `rho_emp`, `--rho-emp`, aviso de F2 |
| `politicas/catalogo_v1.json` | Cotizaciones pasan a simulables |

Pruebas: regresión con las palancas a cero; recaudación ex ante igual a `z·Y`; identidades de rentas y de incidencia; `cot_trab` da el mismo PIB, empleo, deuda y gasto en pensiones que `irpf` del mismo tamaño; con `rho_emp = 1`, `cot_emp` igual que `cot_trab`; con `rho_emp = 0`, subirla baja la inversión privada; el mismo paquete en A y B da diferencia cero; intercambio de A y B; cada palanca en sus guardas; los incrementos legislados no cambian de definición.

**Sellado:** `politicas/instrumento_cotizaciones_registro.json` guarda la huella de este documento y del informe de revisión; commit local y etiqueta `instrumento-cotizaciones`, anteriores a la primera asignación de una medida.

**Para la versión nueva del protocolo (bloque 19):** denominador y signo de las dos palancas en el §4.2; `rho_emp` y sus extremos en la batería; y que un paquete que solo mueva `cot_trab` da cero en F2 por construcción, lo que no debe contar como cambio de signo.

## 8. Decisiones tomadas sin consultar

| # | Decisión | Alternativa descartada | Por qué |
|---|---|---|---|
| 1 | Dos palancas | Una sola | La incidencia es distinta y una sola obligaría a fijarla a escondidas |
| 2 | `rho_emp` como rango 1–0 | Un valor intermedio | Sin evidencia; el rango no favorece a ninguna propuesta |
| 3 | La parte que soporta el trabajador afecta a la oferta de trabajo como el IRPF | Sin efecto | Para el trabajador es un impuesto sobre el sueldo |
| 4 | Sin canal de coste laboral | Añadirlo con un parámetro supuesto | El motor no tiene esa ecuación; se declara la limitación |
| 5 | Límites ±2 | ±3 en `cot_trab` | No se puede bajar más de lo que hay y la asimetría sesgaría |
| 6 | Topes y bases fuera | Admitirlos sin derechos de pensión | Regalarían ingresos a quien suba bases |
