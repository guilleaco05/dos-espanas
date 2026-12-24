# Diseño de la Fase 4: impuestos y cotizaciones

Fecha: 24-12-2026. Bloque 14. El método de cálculo, que se sella aparte, está en [METODO_E5.md](METODO_E5.md). El instrumento de cotizaciones por economía se diseña y sella en el bloque 16.

## 1. Datos (bloque 15)

| Uso | Fuente | Carpeta |
|---|---|---|
| IRPF por intervalos y deducciones | AEAT, estadística de los declarantes del IRPF | `data/raw/fiscal_v1/` |
| IVA por tipos | AEAT, estadísticas del IVA | |
| Consumo por categoría COICOP | INE | |
| Sociedades por tipos | AEAT, estadísticas del Impuesto sobre Sociedades | |
| Reformas pasadas y su estimación oficial | BOE, memorias y AIReF | |

Derivados en `data/processed/fiscal_v1/`, con huellas. Los originales no se sobrescriben. Si una fuente no se puede descargar, se anota y la categoría queda sin datos.

## 2. Calculadora

Paquete `calculadora/`, funciones puras, solo biblioteca estándar.

```
cuota(escala, base) -> float
efecto(impuesto, categoria, antes, despues, datos) -> Efecto(euros, pp_pib, ejercicio)
banda(efecto, errores) -> (baja, alta)
```

Una escala es una lista de `(limite_inferior, tipo)` creciente, con el tipo como fracción; el último tramo no tiene límite superior. Entrada en JSON:

```json
{"impuesto": "irpf", "categoria": "irpf_escala_general",
 "antes": {"escala": [[0, 0.095], [12450, 0.12]]},
 "despues": {"escala": [[0, 0.095], [12450, 0.13]]}}
```

Errores de validación claros ante categorías, parámetros o ejercicios desconocidos.

## 3. Uso en el laboratorio

El resultado en pp es el valor de una decisión de `iva`, `irpf` o `is`. La orden `python -m calculadora` imprime euros, pp y banda; no crea ramas.

## 4. Pruebas

Cada fórmula con un caso resuelto a mano; escala idéntica da 0; subir un tipo recauda más; la calculadora no importa `comparacion/` ni abre ficheros de `politicas/`; las huellas de los datos coinciden con el registro.

## 5. Ficheros

| Crear | `calculadora/`, `scripts/fiscal_descarga.py`, `scripts/fiscal_normaliza.py`, `data/raw/fiscal_v1/`, `data/processed/fiscal_v1/`, `politicas/metodo_e5_registro.json`, `tests/test_calculadora.py` |
|---|---|
| Modificar | `comparacion/perfiles.py` (nivel E5) |
| No tocar | `core_v2`, `parametros/`, `politicas/perfiles/` |
