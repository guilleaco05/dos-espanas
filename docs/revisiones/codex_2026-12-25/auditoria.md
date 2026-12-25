# Auditoría con Codex (bloque 20), 25-12-2026

Revisión adversarial de solo lectura. **No se ejecutaron la batería ni los paquetes reales.** Informe literal y, al final, su resolución.

## Alcance real

La auditoría está **incompleta**:

- La primera pasada revisó la batería, las plantillas y las ramas. No abrió ningún fichero de `motor/` ni de `nucleo_contable/`.
- La segunda, limitada al motor, leyó parte del código y se interrumpió al agotarse la cuota de Codex (disponible de nuevo el 24-01-2027) sin entregar ningún hallazgo. Que no haya hallazgos del motor no significa que no los haya.

## Informe de la primera pasada

# Codex Adversarial Review

Target: working tree diff
Verdict: needs-attention

No enviar ni ejecutar aún: hay dos P0 de trazabilidad de plantillas y dos P1 en la batería. No se ejecutaron la batería ni paquetes reales.

Findings:
- [critical] P0 — Un manifiesto cualquiera o antiguo habilita plantillas no congeladas (comparacion/plantillas.py:24-33)
  `disponibles()` solo comprueba que exista `resultados/comparacion_v1/manifiesto.json`; no valida su contenido, commit, registro ni huellas. Después, `decisiones()` lee y convierte el `paquetes.json` presente. Caso: queda un manifiesto de una ejecución anterior y cambia el paquete o se cambia de checkout; la interfaz habilita la plantilla y genera decisiones del paquete actual, presentándolas como posteriores a la batería congelada.
  Recommendation: Vincular el manifiesto a SHA-256 del registro/paquete y al commit congelado, verificarlos antes de habilitar o materializar una plantilla y rechazar salidas incompletas o desactualizadas.
- [critical] P0 — La procedencia de programa es un rótulo falsificable (comparacion/ramas.py:241-255)
  La validación solo restringe `procedencia` a dos cadenas permitidas; no demuestra que las decisiones procedan de la plantilla. Un borrador puede declarar `procedencia:["plantilla:pp"]` y contener una decisión inventada, por ejemplo `iva:+0,1 pp`; pasa la validación, entra en la huella y activa la divulgación de PP. Esto contradice que la procedencia no sea editable y permite exportar un escenario arbitrario con apariencia de plantilla de programa.
  Recommendation: Crear instancias de plantilla solo en el servidor a partir del artefacto congelado y conservar una referencia/huella verificable de sus decisiones. Validar esa referencia al ejecutar, guardar y exportar; no aceptar `procedencia` directamente del cliente.
- [high] P1 — La batería no ejecuta ni comprueba el control B0 (politicas/bateria_v1.json:6-17)
  El protocolo exige A, B1 y B0; B0 debe comprobarse una vez por entorno y no entrar en los signos. La lista congelada solo contiene A y B1, y `configurations()` itera exclusivamente esos valores. Aunque `paquetes.ejecutar()` implementa B0, no hay ninguna llamada de batería ni artefacto que certifique que A−B es cero bajo el contrafactual común.
  Recommendation: Añadir una pasada B0 por cada entorno relevante, verificar explícitamente igualdad A/B y escribir su control en el manifiesto o anexo; excluirlo después de los rangos de signo. Al cambiar la batería, versionarla y congelarla de nuevo antes de ejecutar.
- [high] P1 — Una batería totalmente inviable deja una salida parcial o falla sin registrar el diagnóstico (comparacion/bateria.py:207-240)
  `run()` registra ejecuciones inviables, pero `write()` indexa `rows[0]`. Con un paquete inventado cuya única configuración salga de rango, `rows` queda vacío y la primera escritura lanza `IndexError`; con una lectura alternativa totalmente inviable falla al escribir solo su CSV. Además, `main()` sobrescribe archivos secuencialmente en una carpeta existente, por lo que puede dejar `diferencias.csv` nuevo junto a manifiestos/conclusiones antiguos. Esto incumple la obligación de declarar la inviabilidad sin recortar y puede habilitar plantillas mediante un manifiesto residual.
  Recommendation: Construir todos los artefactos en un directorio temporal, admitir CSV vacíos con cabecera y emitir conclusiones/inviables explícitos para cada configuración requerida; publicar mediante renombrado atómico y rechazar una salida ya existente.

Next steps:
- Corregir los P0/P1 con pruebas basadas exclusivamente en paquetes inventados.
- Regenerar el prerregistro, commit y etiqueta de congelación antes de autorizar la primera ejecución real.

## Resolución

| Hallazgo | Corrección | Prueba de regresión |
|---|---|---|
| P0, un manifiesto cualquiera habilita las plantillas | El manifiesto debe coincidir con el registro y el commit etiquetado actuales, y las huellas congeladas deben cuadrar | `test_un_manifiesto_ajeno_o_antiguo_no_habilita_las_plantillas` |
| P0, procedencia declarable sin usar la plantilla | El rótulo dice si la rama no coincide con la plantilla. No se rechaza: una rama derivada puede cambiarla y conserva la procedencia (protocolo, apartado 0) | `test_el_rotulo_dice_si_la_plantilla_se_ha_modificado` |
| P1, el control B0 no se ejecutaba | `control_b0` compara A y B en cada entorno de la batería y queda en el manifiesto | `test_b0_se_comprueba_y_queda_en_el_manifiesto` |
| P1, fallo y salida a medias si todo es inviable | CSV vacíos con cabecera, conclusiones para todo lo exigido, escritura en carpeta aparte y sin sobrescribir resultados | `test_todo_inviable_se_declara_sin_fallar` |

Valoración propia de la gravedad: los dos P0 me parecen P1 (la aplicación es local y el segundo solo puede añadir divulgación) y el de B0, P2 (la diferencia es cero por construcción). Se corrigieron los cuatro igualmente. Las correcciones no se volvieron a revisar con Codex. La batería (`politicas/bateria_v1.json`) y los paquetes no han cambiado.

Comprobación previa al envío: sin `.env`, claves ni correos; los dos avisos de gitleaks son nombres de campos de la API del INE.
