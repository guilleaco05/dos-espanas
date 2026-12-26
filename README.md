# Dos Españas

Un laboratorio para probar decisiones de gobierno. Dos economías gemelas parten de la España real de 2025; tú cambias los presupuestos de cada una y ves cómo se separan hasta 2046.

> **No es una predicción.** El modelo es experimental y no está validado. No dice qué pasará en España, qué partido gobernaría mejor ni a quién votar.

![Primera pantalla: en qué se gastan 100 € de dinero público y de dónde salen](docs/img/como-estamos.png)

## Qué puedes hacer

- **Gobernar una legislatura.** Subes o bajas diez partidas de gasto y tres impuestos, y ves cuánto dinero tienes que pedir prestado.
- **Ver qué dejas** en 2030, 2038 y 2046: producción, consumo, empleo y deuda, siempre con un rango y con lo que no se sabe.
- **Comparar dos Españas** con decisiones distintas.
- **Usar el modo técnico**, con más palancas, variantes y fichas de cada indicador.

![Pantalla del presupuesto, con las partidas y los impuestos que se pueden mover](docs/img/presupuesto.png)

## Cómo abrirlo

Hace falta Python (probado con la versión 3.14) y nada más: no hay que instalar paquetes. Está pensado para pantalla de ordenador.

```
git clone https://github.com/guilleaco05/dos-espanas.git
cd dos-espanas
python3 -m interfaz
```

Después, abre `http://127.0.0.1:8765/`. Funciona solo en tu ordenador. La [guía](docs/GUIA.md) explica cada pantalla y el uso por consola.

## ¿Y los programas de los partidos?

Se leyeron los programas del PP y del PSOE para las generales del 29-11-2026 y se fichó cada medida con su página. Las reglas de comparación se fijaron antes de ejecutarla.

**El resultado no permite concluir nada sobre ninguno de los dos.** Casi ninguna medida trae un coste que se pueda usar: solo se pudo representar 1 de las 169 fichas del PP y 1 de las 307 del PSOE. De 174 conclusiones, 168 salieron «No concluyente por cobertura» y 6 «No evaluable».

- [Resultados completos](docs/RESULTADOS_COMPARACION_V1.md)
- [Qué dice cada programa, lado a lado](docs/COMPARACION_DOCUMENTAL_29N.md)
- [Protocolo de comparación](docs/PROTOCOLO_COMPARACION_POLITICA.md)

## Cómo se intenta que sea justo

- Las dos economías usan las mismas ecuaciones y el mismo punto de partida.
- Cada dato conserva su origen y se distingue de los supuestos y de lo simulado.
- No hay puntuación, índice ni ganador.
- La inteligencia artificial ha ayudado a programar, a fichar los programas y a redactar. Las cifras simuladas las calcula un motor determinista: con las mismas entradas, da siempre lo mismo.

## Límites que conviene conocer

- Muchos parámetros son hipótesis, no estimaciones.
- En el juego no se pueden mover las pensiones, el paro, otras ayudas ni las cotizaciones.
- El motor casi no distingue un euro gastado en un servicio de un euro gastado en otro.
- No hay freno a la deuda ni reacción de los mercados.
- La segunda revisión de las fichas de los programas no fue independiente.

## Para saber más

| Si buscas | Mira |
|---|---|
| Estado de cada parte y comandos | [Estado técnico](docs/ESTADO_TECNICO.md) |
| Objetivo, método y fases | [Plan maestro](PLAN_MAESTRO.md) |
| Cómo funciona el motor | [Motor económico](docs/FASE_2_MOTOR_MVP.md) |
| Qué se ha hecho y decidido, paso a paso | [Registro de ejecución](docs/REGISTRO_EJECUCION.md) |

Para pasar las pruebas:

```
python3 -m unittest discover -s tests
python3 scripts/verificar_integridad.py
```

Los PDF de los programas no se incluyen. Sin ellos se saltan algunas pruebas, y `verificar_integridad.py` termina con error porque los echa en falta; el resto de sus comprobaciones sí se puede leer.

## Proyecto en desarrollo

Sigue cambiando: habrá correcciones, partes nuevas y resultados que se revisen. Las versiones congeladas de la comparación se conservan como etiquetas de Git.

Si encuentras un error o una fuente mejor, abre una [incidencia](https://github.com/guilleaco05/dos-espanas/issues).

## Licencia

Código con licencia [MIT](LICENSE) y textos con [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.es). Los datos oficiales y las citas de los programas conservan las condiciones de sus autores: [licencias y fuentes](LICENCIAS_Y_FUENTES.md).
