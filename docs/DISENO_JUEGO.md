# «Te toca gobernar»: diseño de la primera versión

25-12-2026. Resultados **experimentales, no validados**. Se abre con `/opt/homebrew/bin/python3.14 -m interfaz`.

## Qué es

Un juego serio para una persona adulta sin formación económica, en ordenador. Hace el presupuesto de una legislatura (2027–2030), ve qué deja en 2030, 2038 y 2046, y compara dos Españas propias. No hay puntuación ni ganador: se compara con las prioridades que elige quien juega.

## Cómo calcula

- **Partida:** gasto de 2024 de todas las administraciones por función (COFOG, Eurostat) e ingresos de `core_v2`. Es gasto realizado, no presupuestos aprobados.
- **Traducción:** cada cambio en euros se reparte entre consumo e inversión pública con los pesos de 2022–2024 y pasa a puntos del PIB de 2025. Los cambios empiezan en 2027, crecen con la economía y se mantienen hasta 2046.
- **Cuadre:** todo entra sin compensar (`F0`). Lo que no cubren los impuestos es dinero prestado. La barra inferior son cuentas estáticas, antes de la reacción de la economía.
- **Rango:** 12 variantes: tres de pensiones, `v1` y `v3`, y la inversión pública sumando capital o no. No es un intervalo de probabilidad.
- **Deuda:** en euros de 2025 y, en segundo lugar, en % del PIB.

## Reglas de la pantalla

- Siempre las mismas cuatro líneas (producción, consumo, empleo, deuda), también cuando no cambian o no está claro.
- «Lo que no sabemos» va junto a los resultados y depende de lo que se toque.
- Mismo tope para todas las líneas (20 % de lo que mueven hoy). Fuera de la zona validada del motor, se avisa.
- Dorado y grises: ningún color de los partidos comparados.

## Límites

- 47 de cada 100 € no se pueden mover: pensiones, incapacidad, paro, familias e intereses. Las cotizaciones tampoco.
- El motor casi no distingue un euro en un servicio de un euro en otro. La diferencia que queda viene de cuánta inversión lleva cada partida.
- Cada partida incluye subvenciones y ayudas que el motor no trata aparte; en «Apoyo a la economía» pesan mucho.
- Una sola legislatura. No hay freno a la deuda ni reacción de los mercados.
- Los textos legales resumen la Constitución y la Ley Orgánica 2/2012, consultadas en el BOE el 25-12-2026. No son asesoramiento jurídico ni cubren las normas europeas.

## Siguiente, sin autorizar

Pensiones jugables, legislaturas encadenadas, «mi programa» con nombre propio y prueba con cinco personas ajenas al proyecto.
