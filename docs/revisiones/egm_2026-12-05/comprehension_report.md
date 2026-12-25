# Etapa 6: prueba de comprensión

**Revisado:** `PLAN_MAESTRO.md`, leído solo, sin más contexto. Las líneas 1–147 forman la especificación; desde la 148 empiezan las fases.
**Revisor:** `egm-comprehension`, con Sonnet y el contexto vacío.

## Qué propone

Un laboratorio económico de España para 2027–2046. Parte de los datos observados de 2025 y usa 2026 como año puente, con el motor 0.8.3. Siempre hay dos economías, A y B, idénticas salvo en las decisiones de gobierno. Esas decisiones salen de los programas del PSOE y del PP o de palancas elegidas por el usuario, y el gobierno puede cambiar en cada legislatura.

Los resultados se presentan como un contrafactual `experimental_no_validado`: sin ganador, sin puntuación y con rangos.

Fases:

| Fase | Contenido |
|---|---|
| 0 | Gobernanza |
| 1 | Ramas inmutables y `ejecutar_escenario` |
| 2 | Interfaz local |
| 3 a 6 | Gasto por partidas, impuestos y cotizaciones, pensiones, mercado laboral |
| 7 | Programas como paquetes |
| 8 | Auditoría con Codex |
| 9 | v2 |

La v1 termina cuando se cumplen cuatro condiciones:
- la interfaz permite elegir gobiernos y decisiones;
- las ramas son inmutables y reproducibles;
- los paquetes del PSOE y del PP están integrados, aunque el resultado pueda ser «no concluyente»;
- la auditoría no deja ningún P0 pendiente.

## Cómo funciona el sistema actual, según el documento

- **Palancas por economía:** cinco, `iva`, `irpf`, `is`, `g` e `ig`, con límites.
- **Comunes a las dos economías:** cotizaciones, pensiones, edad de jubilación, transferencias extraordinarias y series laborales.
- **Lo que el motor no calcula:** gasto por funciones, salario mínimo, vivienda, pobreza, colectivos ni autónomos.
- **Programas:** 302 fichas del PSOE y 168 del PP, ninguna representada en el motor.
- **Tests:** pasan 498 de 499.

Lo que el revisor no pudo parafrasear con seguridad:
- cómo se obtiene el efecto de un programa sobre el motor;
- qué son la batería, las etiquetas de conclusión y los niveles E1 a E5, que se remiten a un protocolo externo.

## Hallazgos

### Bloqueante

1. **La Fase 7 se define con términos que el plan no explica:** batería, etiquetas de conclusión, matriz de canales, «no concluyente», cobertura y congelación. Remite al §7 y al §8 del protocolo sin enlace ni versión.

### Importantes

2. **Niveles E1, E2, E4 y E5 sin definir.** E3 no aparece y «7 cifras E4» no se puede interpretar.
3. **Términos centrales sin definir:** «huella» y «sellar» (¿qué se resume en el hash?), «originales», `core_v2` y baseline.
4. **Estado de la Fase 0 y del 1.2 confuso.**
   - La cabecera dice «aprobado», pero la Fase 0 dice «aprobar» y el fichero se llama BORRADOR.
   - No se dice qué es EGM.
   - No se sabe si el E5 y las reglas F0 a F2 ya son vinculantes.
5. **Frontera entre paquete y escenario de usuario.**
   - No queda claro cómo se aplica un programa fuera de su legislatura.
   - La herencia de medidas puede favorecer a quien gobierna primero, y el efecto sobre la neutralidad no se explica.
6. **El orden de las fases no encaja.** El selector de gobierno llega en las Fases 1 y 2, pero los paquetes no existen hasta la Fase 7. ¿Qué hace el selector mientras tanto?
7. **Pila de la Fase 2 contradictoria.** La tabla dice «definida en el plan» y la Fase 2 dice «se decide al empezar».
8. **Referencias al protocolo sin versión ni enlace** (F0 a F2, §4.2.4). La conversión de importes fijos y el denominador propio no se explican.
9. **«Protección social no contributiva» no tiene canal:** son transferencias, que quedan fuera de `g` e `ig`.
10. **El test en rojo choca con el criterio de cierre.**
    - La suite completa no puede pasar entre las Fases 0 y 7.
    - El arreglo no figura en la lista de pasos de la Fase 7.
    - El §7 dice «los tests pasan».
11. **La Fase 8 llega «antes de interpretar», pero la Fase 7 ya aplica etiquetas.** No queda claro qué se considera interpretar.
12. **Unidades de §2 sin explicar.**
    - No se aclara «recaudación ex ante, pp del PIB sin cuña de IVA».
    - Se usan PIB y PIB potencial sin distinguirlos.
    - «IRPF +1 pp» es recaudación, no tipo impositivo.
13. **Defensa: «seguramente supera los límites»** sin dar el nivel actual ni la cuenta.
14. **Variantes poco claras.** Las tres de pensiones (`v2`) y los parámetros `v1` y `v3` del exterior no se explican, ni por qué falta `v2`.
15. **Horas trabajadas contradictorias.** §2 dice que no salen del motor y la Fase 6 usa «horas por ocupado del bloque laboral».
16. **Contexto electoral ausente:** 29N, las elecciones y el corte del 28-11-2026 aparecen sin explicar, ni por qué importa la fecha de un PDF.

### Menores

17. **Contradicción en «`docs/` no se divide en subcarpetas»:** ya existen `historico/` y `revisiones/`.
18. **Siglas sin definir:** COFOG, IGAE, SEC 2010, AEAT, ECV, ficha, perfil_v2, entorno, Codex y `/effort`.
19. **Rutas de ficheros sin presentar** y sin un mapa del repositorio.
20. **«Base 2025» de COFOG es ambiguo.**
21. **«Claude», Opus y Sonnet:** no se aclara que son el mismo agente en distintas configuraciones.
