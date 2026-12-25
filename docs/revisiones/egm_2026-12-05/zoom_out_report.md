# Etapa 5: visión de conjunto (revisión inicial)

**Revisado:** `PLAN_MAESTRO.md` y `docs/PROTOCOLO_COMPARACION_POLITICA_1.2_BORRADOR.md`.
**Estándar:** `zoom-out-standard.md` (EGM 0.1.1).
**Revisor:** `egm-zoom-out`, en Sonnet y con contexto limpio.

## Revisor `egm-zoom-out`

**Veredicto:** el contexto basta. No hay bloqueos de altitud. Hay seis hallazgos importantes sobre el plan y dos sobre el 1.2 que conviene resolver antes de sellar el 1.2 y de empezar la Fase 1.

### Importantes

1. **La Fase 1 vuelve a construir lo que ya existe en `comparacion/escenarios.py`.**
   - Ya existen:
     - `Environment`, `World` y `run_world(environment, policies)`;
     - `differences(...)`;
     - `PolicyInputs.with_change`, que crea una rama sin tocar la original;
     - `override_years`.
   - Cuatro de las pruebas que la Fase 1 lista ya están en `tests/test_preparacion_escenarios.py`: identidad, intercambio de etiquetas, rama sin alterar la original e independencia. La de reproducibilidad también existe.
   - Lo que falta de verdad:
     - herencia entre legislaturas;
     - financiación F0, F1 y F2;
     - conversión iterativa;
     - serialización de la rama;
     - CLI.
   - Trampa: un cambio con `duration` vuelve a 0 al vencer, no al nivel previo. Eso choca con la regla «las medidas vigentes continúan».
2. **§2, §5 y la Fase 1 dicen que faltan indicadores que el motor ya emite.**
   - `gdp_per_capita_eur_2025` (`motor/engine.py:572`) da `None` si el escenario no declara `population_ths`.
   - `wage_real_eur_2025` (`motor/engine.py:602`).
   - Las horas salen de `labour_table` (`motor/demography.py`).
   - Sobra la «derivación documentada». Basta con que los escenarios declaren `population_ths`.
3. **La Fase 3 trata COFOG como descarga nueva, pero ya hay una parcial.**
   - `gov_10a_exp` (TOTAL, GF02, GF07, GF09, GF10, GF1002) está en `data/raw/core_ext/eurostat/`, a través de `scripts/p0_2_ext_descarga.py` y `scripts/p0_2_core_build_v2.py`. Hay que ampliarla con lo que falte (I+D, desglose por P51g/P2), no crear un flujo nuevo.
   - Hay que declarar cómo se evita la doble contabilización con `motor/pensions.py`.
   - La partida «protección social no contributiva» son transferencias, que quedan fuera de `g` e `ig`, así que no tiene canal en el motor.
4. **La Fase 4 y E5 prevén una calculadora general para un alcance real pequeño.**
   - Las palancas del laboratorio ya están en pp del PIB.
   - E5 afecta a unas 30 fichas, según `cobertura.md` §8:
     - IRPF: 7 del PSOE y 15 del PP;
     - IVA: 4 del PP;
     - IS: 2 y 2.
   - Recomendaciones:
     - acotar E5 a esas fichas;
     - reutilizar el patrón de método con huella (`comparacion/pib_nominal.py`);
     - decir dónde se registra la huella del método, porque `protocolo_registro.json` solo guarda protocolos.
5. **Ruta crítica inflada.**
   - Las Fases 5 y 6 bloquean la auditoría, pero el §7 no las exige.
   - Propuesta: hacerlas diferibles; sus medidas quedan `excluida_motor`.
   - El orden de las Fases 3 a 6 debería salir del informe de cobertura actual. La Fase 3 es la que más fichas con palanca tiene.
6. **El cierre de bloque exige «suite completa», pero hay un test en rojo** (`ExtraccionReal`, por poppler).
   - O se corrige en la Fase 0, o se declara fallo conocido hasta la Fase 7.
   - Hay que fijar Python 3.14.

### Protocolo 1.2

7. **La mitigación de sesgo solo cubre el cambio 1.**
   - El cambio 2 (palancas por país) se decide después de conocer las medidas: cotizaciones 3 y 6, pensiones 8 y 4. Necesita la misma cautela: sellar el instrumento antes de asignarle ninguna medida.
   - El cambio 3 no dice qué ocurre con una rama derivada de una plantilla de programa. Debería pasar a «escenario de usuario» y perder las etiquetas.
8. **Los estados no coinciden** entre el plan, el borrador, la Fase 0.1 y AGENTS.md.
   - La decisión sobre las áreas (12 o 17) sigue abierta y el plan no la menciona. Si se sella sin resolverla, cambiar las áreas exige un 1.3.
   - Falta aclarar si las 17 filas de `cobertura.md` §7 son el desglose interno o la ampliación propuesta.

### Menores

- **«Semilla»:** el motor es determinista y `manifest` escribe `"seed": None`.
- **Principios duplicados:** los del plan repiten las reglas de AGENTS.md.
- **Registro de ejecución:** el plan mezcla estrategia con registro (Fase 0.4, recuento de tests, versión de poppler). `docs/REGISTRO_EJECUCION.md` aún no existe.
- **Reparto de modelos:** una tabla de 18 filas cuando bastan el criterio y las excepciones.
- **Fase 2 amplia:** conviene definir un mínimo (selector, dos gráficos, tabla de diferencias) y diferir el resto.
- **Herencia:** no dice qué pasa con las medidas `ligada_a_mandato`, ni qué modalidad (A, B1) ejecuta la plantilla de programa.
- **Fase 8:** Codex envía contexto fuera del equipo. Conviene autorizarlo de forma explícita, porque AGENTS.md prohíbe «nuevas APIs externas».

## Revisor `egm-inventive-catalyst`

No leyó las ecuaciones del motor. No encuentra compromisos falsos en estos puntos: ramas inmutables, «sin recortes; `excluida_rango`», la idea de tres tipos de escenario, las condiciones de parada y la ausencia de índice de ganador.

### Importantes

1. **La mitigación de sesgo de E5 no es verificable.** El orden «registrar antes de aplicar» lo atestigua solo un JSON local editable, y la regla de no hacer commits elimina la cadena temporal.
   - Propuesta: un commit local, sin push, y una etiqueta anotada por cada hito de prerregistro (método E5, congelación, batería).
   - El registro guardaría el identificador del commit.
   - Una prueba comprobaría que el commit de registro es ancestro del de aplicación.
   - Un sello externo (OpenTimestamps), solo si el responsable lo autoriza.
2. **Auditoría única al final.** Los errores de la Fase 1 y de E5 se descubrirían con seis fases encima.
   - Propuesta: dos revisiones parciales con Codex, una tras la Fase 1 y otra tras fijar E5 y antes de aplicarlo.
   - Cada P0 o P1 resuelto deja una prueba de regresión.
3. **Alcance y rango de E5 a criterio del autor.**
   - E5 solo amplía la cobertura del lado impositivo: PSOE 9 fichas, PP 21.
   - El rango bajo y alto no tiene método definido.
   - Propuesta:
     - separar la calculadora de bases, independiente de partidos, de la asignación de cada medida a un parámetro;
     - validar la calculadora retrocalculando reformas pasadas con cifra E1 o E2, para que la banda salga del error observado;
     - declarar el alcance de E5 por categoría de instrumento antes de asignar medidas;
     - hacer la asignación en dos pasadas independientes.
4. **El tipo de escenario es una etiqueta, no una propiedad.**
   - Propuesta: un paquete es una rama congelada con huella. Cualquier rama derivada pasa a «escenario de usuario» por construcción, y la interfaz no permite editar paquetes.
   - Una sola ruta decisión → instrumento para el laboratorio y para los paquetes.
   - Hay que declarar qué ocurre con un paquete aplicado fuera de 2027–2030.
5. **Límites binarios frente al caso estrella (defensa al 5 %).**
   - Propuesta: tres zonas:
     - validada;
     - extrapolación marcada, que nombra la ecuación fuera de su dominio y queda excluida de conclusiones y paquetes;
     - inviable, cuando fallan las identidades o no hay convergencia.
   - Exige que cada ecuación declare su dominio y una decisión del responsable.
6. **Con un solo `ig` para toda la formación bruta de capital, el armamento tendría efecto de oferta.**
   - Propuesta: dividir `ig` en un canal con efecto de oferta y otro sin efecto modelado.
   - El peso de cada canal sería un parámetro hipotético con un rango que incluya 0, igual para ambas economías y probado en la batería.
7. **Suite con un fallo conocido.**
   - Propuesta: archivar el texto extraído con su huella como entrada determinista del test.
   - La reextracción con `pdftotext` pasa a una prueba condicionada a la versión de poppler.
   - Se puede hacer en la Fase 0.
8. **Coste de la batería y de la conversión iterativa.** El revisor no midió el coste.
   - Propuesta: una caché de resultados indexada por huella, ya que las ramas son inmutables.
   - Arranque en caliente de la iteración, verificado contra el arranque en frío.

### Menores

9. **Estado del 1.2 incoherente.** La decisión sobre las áreas es una regla posterior a la lectura y no tiene mitigación.
   - Propuesta: un único campo de estado en `protocolo_registro.json`.
   - Para las áreas, la misma mitigación que para E5.
10. **Catálogo declarativo de palancas.** La interfaz y la tabla de transparencia leerían de un catálogo que extienda `INSTRUMENTS`, para no tocar la interfaz en cada fase.
