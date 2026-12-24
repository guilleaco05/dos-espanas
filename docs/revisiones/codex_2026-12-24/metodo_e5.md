# Revisión independiente del método E5 (Codex, 24-12-2026)

Revisor: Codex, en modo de solo lectura. El método lo escribió Claude. Se revisó antes de sellar las reglas y sin abrir las fichas de medidas.

## Resolución

| Hallazgo | Qué se hizo |
|---|---|
| P0 banda invertida | Era una ambigüedad: las fórmulas ordenan por tamaño del efecto. Se escribe que baja y alta son por valor absoluto, con un caso negativo y prueba en ambos signos. |
| P0 unidades | Tipos como fracciones, importes en euros, rango comprobado y caso de control. |
| P1 reclasificación de IVA | Solo si toda la categoría COICOP tributa al mismo tipo según la Ley 37/1992, con la correspondencia archivada antes de asignar. |
| P1 deducciones | Se retira `is_deduccion`. `irpf_deduccion` se limita a supresión o cambio del porcentaje, sin topes ni arrastres; la interacción por el margen de cuota queda declarada. |
| P1 selección de reformas | Inventario cerrado desde el análisis jurídico del BOE de las tres leyes, con huella antes de calcular errores; orden de búsqueda y corte fijos. |
| P1 fecha de los datos | Corte a 24-12-2026; versión y huella de cada tabla en el registro. |

Las correcciones no se volvieron a revisar con Codex.

## Informe original

# Codex Adversarial Review

Target: working tree diff
Verdict: needs-attention

No enviar: el método puede invertir la banda de recaudación de las bajadas y deja sin fijar unidades y bases que permiten errores de hasta 100× o cálculos no reproducibles.

Findings:
- [critical] [P0] La banda queda invertida para rebajas tributarias (docs/METODO_E5.md:57-66)
  Las fórmulas etiquetan directamente como `baja` el factor con el menor error y como `alta` el mayor. Si E es negativo, el orden numérico se invierte: con E=-100, e_min=-0,2 y e_max=0,2, resulta baja=-80 y alta=-120. El método trata de forma incorrecta las bajadas frente a las subidas, por lo que la banda publicada no tiene el significado declarado.
  Recommendation: Calcular ambos extremos y asignar `baja=min(candidato_1,candidato_2)` y `alta=max(...)`; añadir pruebas para E positivo y negativo, incluidos errores de ambos signos.
- [critical] [P0] Los tipos no tienen unidad canónica y las fórmulas admiten un error de 100× (docs/METODO_E5.md:20-30)
  Las fórmulas multiplican `(t1-t0)` por una base, pero el método no fija si t se representa como fracción (0,21) o como porcentaje/puntos (21). La misma ambigüedad afecta a T de las escalas. Con tipos habituales expresados en porcentaje, una implementación literal produce una recaudación cien veces mayor; no hay una validación que lo detecte.
  Recommendation: Fijar todos los tipos internamente como fracciones en [0,1], declarar la conversión de puntos porcentuales en la entrada y rechazar valores fuera de rango. Incluir casos resueltos, por ejemplo 21 %→22 % = 0,01·B.
- [high] [P1] El gasto COICOP no identifica la base gravada necesaria para una reclasificación de IVA (docs/METODO_E5.md:26)
  Para `iva_reclasifica` solo se exige gasto de hogares con IVA por categoría COICOP. Ese agregado no garantiza que todo C_c estuviera gravado al tipo t0: una categoría puede mezclar bienes con tipos distintos, operaciones exentas y gasto que no coincide con la base imponible. Aplicar la fórmula a todo C_c convierte una asignación de categorías en una decisión discrecional y puede sesgar sistemáticamente medidas de reclasificación.
  Recommendation: Exigir para cada categoría una correspondencia oficial, archivada y exhaustiva entre COICOP y tratamiento IVA, además de la fracción efectivamente gravada; si no existe una base imponible o una desagregación que excluya mezclas y exenciones, declarar la medida no calculable.
- [high] [P1] La fórmula de deducciones supone información que el importe agregado aplicado no aporta (docs/METODO_E5.md:24)
  `−λ·D` presupone que una variación proporcional de la deducción cambia en igual proporción el importe finalmente aplicado. El agregado D bajo la regla vigente no revela límites de cuota, topes, incompatibilidades, saldos pendientes ni el margen para que otras deducciones pasen a aplicarse. Por tanto, una subida y una supresión pueden tener errores de signo o magnitud distintos pese a usar la misma fórmula.
  Recommendation: Restringir E5 a deducciones para las que se demuestre que no operan topes, arrastres ni interacción con otras deducciones, o exigir la distribución oficial necesaria para recalcularlos. En los demás casos, marcar no calculable.
- [high] [P1] La selección de reformas para calibrar la banda sigue siendo discrecional (docs/METODO_E5.md:48-55)
  El método exige incluir todas las reformas que cumplan las condiciones, pero solo ordena buscarlas “con el mismo procedimiento”; no fija un inventario legal inicial, fuentes cerradas, consultas, fecha de corte ni criterio de búsqueda de memorias. Quien construya la muestra puede omitir reformas difíciles de localizar o elegir cuáles tienen una estimación “estática”, alterando los mínimos y máximos que determinan la banda. Es especialmente sensible porque la tabla previa reconoce cobertura fiscal desigual entre PSOE y PP.
  Recommendation: Prerregistrar una lista exhaustiva de cambios normativos candidatos obtenida de fuentes y consultas concretas, con fecha de corte; registrar cada descarte con URL y motivo verificable; y hacer dos recopilaciones independientes antes de calcular errores.
- [high] [P1] El ejercicio de datos depende de un momento de asignación no congelado (docs/METODO_E5.md:14)
  “El último publicado en el momento de la asignación” no fija una fecha de corte, versión estadística ni una única ejecución de asignación. Las revisiones y calendarios de publicación permiten que medidas del mismo impuesto se asignen en momentos distintos o que impuestos distintos usen vintages elegidos ad hoc. La regla de usar el mismo ejercicio dentro de un impuesto no elimina esa discrecionalidad ni hace reproducible el resultado.
  Recommendation: Fijar antes de asignar una fecha de corte común, el ejercicio y la versión concreta de cada tabla, con URL, fecha de descarga y huella en el registro. Si no hay datos comparables bajo ese corte, la categoría debe quedar no calculable.

Next steps:
- Corregir los dos P0 y sellar unidades, entradas y casos de prueba antes de registrar el método.
- Cerrar las reglas de datos, deducciones y selección de reformas antes de cualquier asignación E5.
