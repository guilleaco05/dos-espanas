# Revisión del diseño del instrumento de cotizaciones antes de sellar

24-12-2026. Agente independiente (Claude Opus, esfuerzo alto), sin acceso a las fichas ni a los programas. Probó el diseño con una copia parcheada del motor fuera del repositorio. Lo que sigue es el resumen de sus hallazgos y lo que se hizo con cada uno; el texto revisado era un borrador anterior al sellado.

Veredicto sobre el borrador: no sellar. 1 P0, 8 P1 y 4 P2.

| Id | Hallazgo | Resolución |
|---|---|---|
| P0-1 | Mover el tope con la palanca recaudaría sin generar pensión, a diferencia del tope legislado: favorece a quien sube bases | Corregido: topes y bases, `excluida_motor` (§4) |
| P1-1 | Fórmula conjunta del margen de IVA y la cuota empresarial sin fijar; las compensaciones de Sociedades no sumarían | Corregido (§2) |
| P1-2 | La guarda −10 de `cot_emp` quitaba más de lo que existe | Corregido: −8,5 y −2,2 (§1) |
| P1-3 | F2 anula la medida (`cot_trab` equivale a `irpf`) | Corregido: prohibida en `cot_trab`, aviso en `cot_emp`, y anotado para el protocolo |
| P1-4 | El signo de la inversión privada depende de `rho_emp` y el diseño no decía cómo usarlo | Corregido (§3) |
| P1-5 | Las cuotas del trabajador reducen la base del IRPF y el motor no lo recoge | Declarado (§1 y §5) |
| P1-6 | Sin regla entre cifras brutas y netas de empleadores públicos (cambia un 22 %) | Corregido (§6) |
| P1-7 | «Derogar» era ambiguo: el módulo solo contiene el incremento sobre 2025 | Corregido (§6) |
| P1-8 | Faltaban reglas de asignación (sin destinatario, bonificaciones, alcance) | Corregido (§1 y §6) |
| P2-1 | Las palancas sí mueven el gasto en pensiones indirectamente | Corregido el texto y añadida la prueba |
| P2-2 | `cot_trab` ±2 frente a `irpf` ±3, y la suma hasta ±7 | Declarado (§1) |
| P2-3 | Definir qué es `YearRecord.social_contributions` | Corregido (§2) |
| P2-4 | Faltaban registro, prueba de simetría y avisos al protocolo | Corregido (§7) |

No hubo segunda pasada del revisor sobre el texto corregido.
