# Auditoría del motor, 25-12-2026

**No la hizo Codex**: su cuota se agotó en la segunda pasada (hasta el 24-01-2027). La hizo un agente Claude (Opus, esfuerzo alto), en solo lectura, con autorización del responsable. **No es una revisión independiente**, porque el código también lo escribió Claude.

**Resultado: ningún P0 ni P1.** Seis P2; ninguno exige cambiar `motor/`.

| P2 | Hallazgo | Decisión |
|---|---|---|
| 1 | La batería no informaba el desfase anual por retardos que exige el protocolo (4.2.4 y 5) | **Corregido** antes de ejecutar: `desfases.csv`, con prueba. No cambia ninguna cifra |
| 2 | Retardos de `ig` (0,4/0,4/0,2) fijos, sin sensibilidad ni mención en las desigualdades del protocolo; el IVA entra de golpe. Con medidas inventadas, 3 de 55 signos únicos se pierden fuera del cruce principal | Declarado en la guía. Cambiarlo exige nueva versión del protocolo |
| 3 | La batería no varía `phi` ni `omega`. Con `phi` 0,35, 7 signos únicos de precios y salarios dejan de serlo (medidas inventadas) | Declarado en la guía. Cambiarlo exige nueva versión de la batería |
| 4 | Las identidades no detectan una medida que no llegue a las cuentas. El código actual es correcto | **Corregido**: prueba de magnitud por instrumento en `tests/test_fase2_motor.py` |
| 5 | El umbral de cero (1e-6) es más fino que el error de iteración en el PIB (hasta 1e-3 M€) | Pendiente. Solo afectaría a una diferencia prácticamente nula |
| 6 | Valores por defecto a cero que hoy no se activan (`pensions.py:236`, `contributions.py:118`, `widowhood.py:79`); una pasada intermedia fuera de rango declara inviable un paquete | Pendiente. No se toca `motor/` (§3.4) |

## Comprobado y correcto

Ecuaciones, unidades, signos, retardos y año base; identidades de PIB, deuda y gasto; simetría A/B (el intercambio de etiquetas es exacto; subir y bajar es casi antisimétrico, con hasta un 7-9 % en `ig` por la concavidad del capital); sin doble contabilidad en pensiones, D62, cotizaciones, IVA y cohortes; reproducibilidad sin estado compartido; convergencia del neutral en todos los entornos.

## Lo que se vio antes de ejecutar

El auditor ejecutó el escenario neutral y medidas **inventadas**, nunca los paquetes ni sus importes. Una de ellas (inversión pública temporal frente a rebaja de IVA, del mismo tamaño) se parece en la forma a los paquetes congelados, así que da una pista cualitativa del resultado.

## Cobertura

- **Entero:** `motor/` salvo `backtest.py` y `__main__.py`; `nucleo_contable/` (cuentas, fiscal, deuda, estado inicial, esquema y comprobaciones); de `comparacion/`, paquetes, batería, ramas, laboratorio, escenarios, PIB nominal, partidas y plantillas.
- **Por encima:** `backtest.py`, `__main__.py`, parámetros v1 y v3, escenarios base y especificaciones.
- **Sin mirar:** `comparacion/{citas,documental,perfiles,programas,segmentos}.py`, `calculadora/`, `interfaz/`, `scripts/`, `matriz_canales.csv`, parámetros v2 y la correspondencia entre datos originales y procesados.
