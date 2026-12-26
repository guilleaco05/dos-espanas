# Licencias y fuentes

## Material propio

| Qué | Licencia |
|---|---|
| Código | [MIT](LICENSE) |
| Textos, documentación, capturas y resultados simulados | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.es), citando «Dos Españas» con un enlace al repositorio |

Estas licencias **no** cubren los datos y documentos de terceros, las citas de los programas electorales ni las herramientas de `.claude/skills/`.

## Datos y documentos de terceros

Los originales están en `data/raw/`, sin modificar. Junto a ellos, los ficheros `*.meta.json` y `manifest.json` recogen la procedencia. Lo que hay en `data/processed/` es **elaboración propia a partir de esos datos**: los errores de transformación son de este proyecto.

Ningún organismo participa en este proyecto, lo patrocina ni lo respalda. Quien reutilice sus datos debe cumplir las condiciones de cada uno, consultadas el 26-12-2026:

| Organismo | Cita | Condiciones |
|---|---|---|
| INE | Elaboración propia con datos extraídos del sitio web del INE: www.ine.es | [CC BY 4.0](https://www.ine.es/dyngs/AYU/index.htm?cid=125) |
| Eurostat | Fuente: Eurostat | [CC BY 4.0, con excepciones](https://ec.europa.eu/eurostat/web/main/help/copyright-notice) |
| Comisión Europea | © European Union | Reutilización autorizada según la Decisión 2011/833/UE, salvo indicación contraria |
| BCE | Fuente: Banco Central Europeo | [Uso libre citando la fuente e indicando los cambios](https://www.ecb.europa.eu/services/using-our-site/disclaimer/html/index.en.html) |
| OCDE | OECD (2026), Economic Outlook, n.º 119 | [Condiciones de la OCDE](https://www.oecd.org/en/about/terms-conditions.html) (1) |
| Banco de España | Elaboración propia con datos del sitio web del Banco de España (www.bde.es) | [Uso gratuito citando la fuente](https://www.bde.es/wbe/en/estadisticas/recursos/terminos/terminos-de-uso.html) (1) |
| BOE | Basado en datos de la Agencia Estatal Boletín Oficial del Estado, www.boe.es | [Reutilización autorizada](https://www.boe.es/informacion/aviso_legal/index.php). Los textos consolidados son informativos, sin carácter oficial |
| Seguridad Social | Fuente: Seguridad Social | [Reutilización autorizada](https://www.seg-social.es/wps/portal/wss/internet/AvisoLegal) |
| Agencia Tributaria | Fuente: Agencia Estatal de Administración Tributaria | [Condiciones de reutilización](https://sede.agenciatributaria.gob.es/Sede/gobierno-abierto/reutilizacion-informacion/condiciones-reutilizacion.html) (1) |
| AIReF | Fuente: AIReF | [Reutilización autorizada](https://www.airef.es/es/aviso-legal/) |
| Ministerio de Hacienda | Origen de los datos: Ministerio de Hacienda | [Aviso legal](https://www.hacienda.gob.es/es-ES/Paginas/Avisolegal.aspx) (1) |
| Ministerio de Transportes | Origen de los datos: Ministerio de Transportes y Movilidad Sostenible | [Aviso legal](https://www.transportes.gob.es/ministerio/aviso-legal) (1) |
| IMSERSO | Origen de los datos: Imserso | [Reutilización](https://sede.imserso.gob.es/en/conozca-nuestra-sede-electronica/reutilizacion-informacion-publica) (1) |

(1) Consultadas en extracto, no en la página completa.

## Programas electorales

Los PDF de los partidos no se incluyen. `politicas/` contiene citas literales con su página para poder comprobar cada ficha. Los derechos son de cada partido, y ninguno tiene relación con este proyecto.

## Herramientas

`.claude/skills/` contiene copias de [firecrawl/skills](https://github.com/firecrawl/skills), con [licencia ISC](.claude/skills/LICENSE).

Si algo de este repositorio no debería estar aquí, abre una incidencia y se revisará.
