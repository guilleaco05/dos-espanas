# Guía breve

Dos Españas simula dos economías gemelas, A y B, desde la España de 2025 hasta 2046. Tú decides qué hace el gobierno de cada una y ves cómo se separan. **Es un laboratorio experimental, no validado: no predice qué pasará en España.**

Hace falta Python 3.14 (`/opt/homebrew/bin/python3.14` en este equipo). Los comandos se lanzan desde la carpeta del proyecto.

## Pantalla

```
/opt/homebrew/bin/python3.14 -m interfaz
```

Se abre en `http://127.0.0.1:8765/`, solo en tu ordenador y pensada para pantalla de ordenador.

1. **Cómo estamos:** en qué se van 100 € públicos y de dónde salen. Eliges hasta tres prioridades.
2. **Tu presupuesto:** subes o bajas diez partidas y tres impuestos. Abajo se ve siempre cuánto pides prestado.
3. **Cuatro años después:** qué ha pasado en 2030, qué se hereda en 2046, qué no sabemos y qué haría falta para hacerlo.
4. **Comparar:** tu España A frente a tu España B.

Los cambios se guardan en el navegador. Diseño y límites: [DISENO_JUEGO.md](DISENO_JUEGO.md).

## Modo técnico

En `http://127.0.0.1:8765/laboratorio`, con todas las palancas y variantes:

1. **Añade una decisión:** economía, palanca, cuánto (en puntos del PIB), años y cómo se paga.
   - Positivo = recaudar más o gastar más. Bajar el IVA 0,5 puntos del PIB es `-0,5` en `iva`.
   - `F0`: va a deuda. `F1`: se compensa con consumo público. `F2`: se compensa con IRPF.
2. **Ejecutar.** Verás gráficos y diferencias frente al escenario sin cambios.
3. **Rango de variantes.** Repite con las tres variantes de pensiones y los dos juegos de parámetros. Si el signo cambia dentro del rango, no saques conclusiones.
4. **Guardar** y **Duplicar** para probar cambios sin perder lo anterior. Lo guardado no se sobrescribe.

Cada indicador tiene una ficha (pulsa su nombre) con cómo se calcula y sus límites.

## Consola

```
/opt/homebrew/bin/python3.14 -m comparacion.laboratorio --economia A --instrumento irpf --valor 1 --desde 2028 --financiacion F0
```

Con `--partida defensa` en lugar de `--instrumento` mueves una partida de gasto. `--salida carpeta` escribe los resultados.

## Comparación de programas

La batería compara los paquetes congelados de PP y PSOE:

```
/opt/homebrew/bin/python3.14 -m comparacion.bateria
```

Se niega a ejecutarse si algo cambió desde que se congeló (etiqueta `bateria-congelada`). Los resultados van a `resultados/comparacion_v1/` y no se sobrescriben. Una vez ejecutada, el modo técnico ofrece las plantillas «Programa PP» y «Programa PSOE».

Los resultados de la primera ejecución están explicados en [RESULTADOS_COMPARACION_V1.md](RESULTADOS_COMPARACION_V1.md).

**Antes de leer nada:** solo se ha podido representar una medida pequeña de cada programa (ver [PAQUETES_V1.md](PAQUETES_V1.md)). No es una comparación de los programas y ningún resultado dice quién gobernaría mejor.

En la carpeta de resultados, `conclusiones.csv` da la etiqueta y los rangos, `diferencias.csv` cada ejecución (A − B) y `desfases.csv` cuánto se aparta cada año el saldo por los retardos, aunque las decisiones estén compensadas.

Lo que los rangos **no** cubren:

- La inversión pública entra con retardos fijos (40, 40 y 20 % en tres años) y el IVA de golpe. La batería no los varía.
- No se varían la sensibilidad de los precios a la actividad (`phi`) ni la fracción `omega`. Los rangos de precios y salarios son más estrechos de lo que serían al variarlas.

## Comprobar que todo está bien

```
/opt/homebrew/bin/python3.14 -m unittest discover -s tests
/opt/homebrew/bin/python3.14 scripts/verificar_integridad.py
```
