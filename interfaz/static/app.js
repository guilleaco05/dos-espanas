"use strict";
// La pagina pide y pinta. Las cifras y las diferencias las calcula el servidor.

const ECONOMIAS = ["A", "B"];
const GRAFICOS = ["gdp_real_meur_2025", "gdp_per_capita_eur_2025", "employment_ths", "unemployment_pct",
  "wage_real_eur_2025", "inflation_cpi_pct", "balance_gdp_pct", "debt_gdp_pct", "gasto_pensiones_pct_pib"];
const COLUMNAS = [["B_A", "B − A"], ["A_origen", "A − origen"], ["B_origen", "B − origen"],
  ["A_neutral", "A − neutral"], ["B_neutral", "B − neutral"]];

let config, resultado = null, origen = null, economias, procedencia = [];

const $ = (selector) => document.querySelector(selector);

function el(nombre, texto, clase) {
  const nodo = document.createElement(nombre);
  if (texto !== undefined && texto !== null) nodo.textContent = texto;
  if (clase) nodo.className = clase;
  return nodo;
}

function svg(nombre, atributos, texto) {
  const nodo = document.createElementNS("http://www.w3.org/2000/svg", nombre);
  for (const [clave, valor] of Object.entries(atributos)) nodo.setAttribute(clave, valor);
  if (texto !== undefined) nodo.textContent = texto;
  return nodo;
}

function numero(valor, decimales = 2) {
  return valor.toLocaleString("es-ES", { maximumFractionDigits: decimales, minimumFractionDigits: 0 });
}

function conSigno(valor) {
  const texto = numero(valor, 3);
  return valor > 0 && texto !== "0" ? "+" + texto : texto;
}

const ficha = (clave) => config.indicadores.find((i) => i.clave === clave);

function mensaje(texto) { $("#mensaje").textContent = texto; }

async function pedir(ruta, cuerpo) {
  const respuesta = await fetch(ruta, cuerpo === undefined ? {} : {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(cuerpo),
  });
  if (!respuesta.ok) throw new Error((await respuesta.json()).error);
  return ruta === "/api/exportar" ? respuesta : respuesta.json();
}

// ---------- Borrador de rama ----------

function vacias() {
  return Object.fromEntries(ECONOMIAS.map((e) => [e, config.legislaturas.map((anio) =>
    ({ legislatura: anio, tipo: "sin_cambios", nombre: null, decisiones: [], revocaciones: [] }))]));
}

const decisiones = (economia) => economias[economia].flatMap((g) => g.decisiones);

function gobiernoDe(economia, anio) {
  return [...economias[economia]].reverse().find((g) => g.legislatura <= anio);
}

function normalizar(economia) {
  const ids = new Set(decisiones(economia).map((d) => d.id));
  for (const g of economias[economia]) {
    g.revocaciones = g.revocaciones.filter((r) => ids.has(r.decision));
    const vacio = !g.decisiones.length && !g.revocaciones.length;
    g.tipo = vacio ? "sin_cambios" : "usuario";
    if (vacio) g.nombre = null;
  }
}

function borrador() {
  const datos = new FormData($("#rama"));
  return {
    id: datos.get("id"), nombre: datos.get("nombre"),
    padre: origen ? { id: origen.id, huella: origen.huella } : null,
    entorno: { variante_pensiones: $("#variante").value, parametros: $("#parametros").value },
    economias, procedencia,
  };
}

function cambiado() {
  if (resultado) $("#obsoleto").hidden = false;
  $("#rango-salida").replaceChildren();
  pintarGobiernos();
}

function quitar(lista, elemento, economia) {
  lista.splice(lista.indexOf(elemento), 1);
  normalizar(economia);
  cambiado();
}

function boton(texto, accion) {
  const nodo = el("button", texto);
  nodo.type = "button";
  nodo.addEventListener("click", accion);
  return nodo;
}

function pintarGobiernos() {
  $("#origen").textContent = (origen ? `Origen: la rama guardada «${origen.id}».` : "Origen: el neutral.") +
    (procedencia.length ? ` Esta rama usa ${procedencia.join(" y ").replaceAll("plantilla:", "la plantilla ")}.` : "");
  const revocables = $("#revocacion [name=decision]");
  revocables.replaceChildren();
  for (const economia of ECONOMIAS) {
    const lista = $(`#gobiernos-${economia}`);
    lista.replaceChildren();
    for (const g of economias[economia]) {
      const fin = Math.min(g.legislatura + 3, config.ultimo_anio);
      const item = el("li", `${g.legislatura}–${fin}: ${g.tipo === "usuario" ? "usuario" : "sin cambios"}`);
      const sub = el("ul");
      for (const d of g.decisiones) {
        const fila = el("li", `${d.id}: ${d.partida ? d.partida + " → " : ""}${d.instrumento} ${conSigno(d.valor_pp)} pp, ${d.inicio}–${d.fin ?? "sin fin"}, ${d.financiacion} `);
        fila.append(boton("quitar", () => quitar(g.decisiones, d, economia)));
        sub.append(fila);
        const opcion = el("option", `${economia} · ${d.id} (${d.instrumento} ${conSigno(d.valor_pp)})`);
        opcion.value = `${economia} ${d.id}`;
        revocables.append(opcion);
      }
      for (const r of g.revocaciones) {
        const fila = el("li", `revoca ${r.decision} desde ${r.desde} `);
        fila.append(boton("quitar", () => quitar(g.revocaciones, r, economia)));
        sub.append(fila);
      }
      if (sub.childElementCount) item.append(sub);
      lista.append(item);
    }
  }
}

function anadirDecision(evento) {
  evento.preventDefault();
  const datos = new FormData(evento.target);
  const economia = datos.get("economia");
  const inicio = Number(datos.get("inicio"));
  const usados = decisiones(economia).map((d) => parseInt(d.id.replace(/^d/, ""), 10) || 0);
  const g = gobiernoDe(economia, inicio);
  const id = `d${Math.max(0, ...usados) + 1}`;
  const palanca = datos.get("instrumento");
  const valor = Number(datos.get("valor"));
  const resto = {
    inicio, fin: datos.get("fin") ? Number(datos.get("fin")) : null, financiacion: datos.get("financiacion"),
  };
  if (palanca.startsWith("partida:")) {
    const partida = palanca.slice(8);
    for (const instrumento of ["g", "ig"]) {
      const parte = valor * config.partidas[partida][`s_${instrumento}`];
      if (parte !== 0) g.decisiones.push({ id: `${id}-${instrumento}`, instrumento, valor_pp: parte, partida, ...resto });
    }
  } else {
    g.decisiones.push({ id, instrumento: palanca, valor_pp: valor, ...resto });
  }
  normalizar(economia);
  cambiado();
}

const sinCanal = (clave) => Boolean(resultado?.divulgacion?.sin_canal.includes(clave));

async function anadirPlantilla(economia, programa) {
  if (decisiones(economia).some((d) => d.id.startsWith(`${programa}-`))) return "Esa plantilla ya está en la economía.";
  const datos = await pedir("/api/plantilla", { programa });
  for (const d of datos.decisiones) gobiernoDe(economia, d.inicio).decisiones.push(d);
  procedencia = [...new Set([...procedencia, datos.procedencia])].sort();
  normalizar(economia);
  cambiado();
  return `${datos.rotulo}. Añadida a la economía ${economia}.`;
}

function revocar(evento) {
  evento.preventDefault();
  const datos = new FormData(evento.target);
  if (!datos.get("decision")) return;
  const [economia, decision] = datos.get("decision").split(" ");
  const desde = Number(datos.get("desde"));
  gobiernoDe(economia, desde).revocaciones.push({ decision, desde });
  normalizar(economia);
  cambiado();
}

// ---------- Graficos y tablas ----------

function series(clave) {
  return [["a", resultado.economias.A.series], ["b", resultado.economias.B.series], ["n", resultado.neutral]]
    .filter(([, s]) => s && s[clave]).map(([clase, s]) => [clase, s[clave]]);
}

function grafico(clave, anio) {
  const caja = el("figure");
  const titulo = el("h3");
  titulo.append(boton(ficha(clave).nombre, () => abrirFicha(clave)), ` (${ficha(clave).unidad})`);
  caja.append(titulo);
  if (sinCanal(clave)) {
    caja.append(el("p", "Efecto no evaluado", "nota"));
    return caja;
  }
  const lineas = series(clave);
  const valores = lineas.flatMap(([, v]) => v).filter((v) => v !== null);
  if (!valores.length) {
    caja.append(el("p", "No disponible", "nota"));
    return caja;
  }
  let minimo = Math.min(...valores), maximo = Math.max(...valores);
  if (minimo === maximo) { minimo -= 1; maximo += 1; }
  const n = resultado.periodos.length, izquierda = 56, ancho = 330, alto = 190;
  const x = (k) => izquierda + k * (ancho - izquierda - 16) / (n - 1);
  const y = (v) => 10 + (maximo - v) * (alto - 34) / (maximo - minimo);
  const lienzo = svg("svg", { viewBox: `0 0 ${ancho} ${alto}`, role: "img", "aria-label": ficha(clave).nombre });
  for (let i = 0; i <= 4; i++) {
    const v = minimo + i * (maximo - minimo) / 4;
    lienzo.append(svg("line", { x1: izquierda, x2: ancho - 16, y1: y(v), y2: y(v), class: "rejilla" }));
    lienzo.append(svg("text", { x: izquierda - 4, y: y(v) + 3, "text-anchor": "end" },
      numero(v, maximo - minimo < 10 ? 2 : 0)));
  }
  if (minimo < 0 && maximo > 0) {
    lienzo.append(svg("line", { x1: izquierda, x2: ancho - 16, y1: y(0), y2: y(0), class: "cero" }));
  }
  resultado.periodos.forEach((p, k) => {
    if ((Number(p) - 2025) % 7 === 0) lienzo.append(svg("text", { x: x(k), y: alto - 6, "text-anchor": "middle" }, p));
  });
  const k = resultado.periodos.indexOf(anio);
  lienzo.append(svg("line", { x1: x(k), x2: x(k), y1: 10, y2: alto - 24, class: "marca" }));
  for (const [clase, v] of lineas) {
    let trazo = "", levantado = true;
    v.forEach((valor, i) => {
      if (valor === null) { levantado = true; return; }
      trazo += `${levantado ? "M" : "L"}${x(i).toFixed(1)} ${y(valor).toFixed(1)}`;
      levantado = false;
    });
    lienzo.append(svg("path", { d: trazo, class: clase }));
  }
  caja.append(lienzo);
  return caja;
}

function celda(fila, k) {
  if (!fila) return "—";
  const relativa = fila.diferencia_pct[k];
  if (relativa !== null) return `${conSigno(relativa)} %`;
  const valor = fila.diferencia[k];
  if (valor === null) return "no disponible";
  return `${conSigno(valor)}${fila.unidad.startsWith("%") ? " pp" : ""}`;
}

function filaTabla(celdas, etiqueta = "td") {
  const fila = el("tr");
  for (const contenido of celdas) {
    const nodo = el(etiqueta);
    nodo.append(contenido);
    fila.append(nodo);
  }
  return fila;
}

function tablaDiferencias(anio) {
  const k = resultado.periodos.indexOf(anio);
  const columnas = COLUMNAS.filter(([clave]) => clave in resultado.diferencias);
  const tabla = $("#tabla");
  tabla.replaceChildren(filaTabla(["Indicador", "Unidad del nivel", ...columnas.map(([, t]) => t)], "th"));
  for (const i of config.indicadores) {
    tabla.append(filaTabla([boton(i.nombre, () => abrirFicha(i.clave)), i.unidad,
      ...columnas.map(([clave]) => sinCanal(i.clave) ? "efecto no evaluado" : celda(resultado.diferencias[clave]?.[i.clave], k))]));
  }
}

function pintarAnio() {
  const anio = $("#anio").value;
  $("#anio-texto").textContent = anio;
  if (!resultado) return;
  $("#graficos").replaceChildren(...GRAFICOS.map((clave) => grafico(clave, anio)));
  tablaDiferencias(anio);
  pintarDivulgacion(anio);
}

function desplegable(titulo, ...contenido) {
  const caja = el("details");
  caja.append(el("summary", titulo), ...contenido);
  return caja;
}

// Sin todo esto a la vista, un resultado con plantilla no se enseña (protocolo, apartado 0).
function pintarDivulgacion(anio) {
  const d = resultado.divulgacion;
  const salida = $("#divulgacion");
  const abiertos = [...salida.querySelectorAll("details")].map((x) => x.open);
  salida.replaceChildren();
  if (!d) return;
  const exclusiones = el("ul");
  exclusiones.append(...d.exclusiones.map((t) => el("li", t)));
  salida.append(...d.rotulos.map((t) => el("p", t, "alerta")),
    el("p", "La segunda revisión de las fichas de los programas no fue independiente.", "alerta"),
    el("p", "El informe de la comparación resta A − B y esta pantalla B − A: los signos salen al revés.", "nota"),
    ...(d.rotulos.some((t) => t.startsWith("Programa PP")) ? [el("p", "La plantilla del PP carga la rebaja del IVA de " +
      "alimentos como temporal, hasta 2030. La lectura permanente solo está en la comparación.", "nota")] : []),
    el("p", `Estado: ${d.estado}. Diferencias frente al neutral: mínimo y máximo, sin valor central.`, "nota"),
    ...tablaRango(d.rango, anio),
    desplegable("Informe de cobertura y balance", el("pre", d.cobertura)),
    desplegable(`Exclusiones (${d.exclusiones.length}), con su canal`, exclusiones),
    desplegable("Desigualdades conocidas del motor", el("p", d.desigualdades)));
  salida.querySelectorAll("details").forEach((x, i) => { x.open = Boolean(abiertos[i]); });
}

function textoEstado(nombre, e) {
  return `Economía ${nombre}: ${e.estado} — ${e.detalle}${e.anio ? ` (año ${e.anio})` : ""}`;
}

function pintarResultado() {
  $("#resultados").hidden = false;
  $("#obsoleto").hidden = true;
  $("#estados").replaceChildren(...ECONOMIAS.map((n) => el("li", textoEstado(n, resultado.economias[n]))));
  for (const n of ECONOMIAS) {
    const filas = resultado.economias[n].extrapolacion;
    for (const instrumento of new Set(filas.map((x) => x.instrumento))) {
      const anios = filas.filter((x) => x.instrumento === instrumento).map((x) => x.anio);
      $("#estados").append(el("li", `Economía ${n}: EXTRAPOLACIÓN en ${instrumento} (${anios[0]}–${anios.at(-1)}), ` +
        "fuera de la zona validada. No sirve para conclusiones.", "alerta"));
    }
  }
  for (const aviso of resultado.avisos_laboratorio) $("#estados").append(el("li", aviso, "nota"));
  if (!resultado.comparable) $("#estados").append(el("li", "B − A no se muestra: una de las economías no es ejecutable."));
  pintarAnio();

  const financiacion = ECONOMIAS.flatMap((n) => resultado.economias[n].financiacion.map((f) => [n, f]));
  const tabla = el("table");
  if (financiacion.length) {
    tabla.append(filaTabla(["Economía", "Año", "Saldo de las decisiones (M€)", "Compensación (M€)", "Desfase por retardos (M€)"], "th"));
    for (const [n, f] of financiacion) {
      tabla.append(filaTabla([n, f.periodo, numero(f.saldo_decisiones_meur, 0), numero(f.compensacion_meur, 0),
        numero(f.desfase_retardos_meur, 0)]));
    }
  }
  $("#financiacion").replaceChildren(financiacion.length ? tabla : el("p", "Sin decisiones compensadas."));

  $("#avisos").replaceChildren(...ECONOMIAS.map((n) => {
    const lista = el("ul");
    const avisos = resultado.economias[n].avisos;
    for (const a of avisos.slice(0, 100)) lista.append(el("li", `${a.periodo} · ${a.codigo}: ${a.mensaje}`));
    if (avisos.length > 100) lista.append(el("li", `y ${avisos.length - 100} más en la exportación`));
    const caja = el("div");
    caja.append(el("h4", `Economía ${n}: ${avisos.length} avisos`), lista);
    return caja;
  }));
  $("#huellas").textContent = `Estado: ${resultado.estado}. Huella de la rama ${resultado.huella.slice(0, 16)}; ` +
    `entorno ${resultado.entorno_sha256.slice(0, 16)}; ${numero(resultado.segundos, 2)} s.`;
}

function tablaRango(datos, anio) {
  const k = resultado.periodos.indexOf(anio);
  const tabla = el("table");
  tabla.append(filaTabla(["Indicador", "A mínimo", "A máximo", "B mínimo", "B máximo"], "th"));
  for (const i of config.indicadores) {
    tabla.append(filaTabla([i.nombre, ...ECONOMIAS.flatMap((n) => ["min", "max"].map((lado) => {
      if (sinCanal(i.clave)) return "efecto no evaluado";
      const v = datos.economias[n][i.clave]?.[lado][k];
      if (v === undefined || v === null) return "—";
      return conSigno(v) + (i.unidad.startsWith("%") ? " pp" : " %");
    }))]));
  }
  const caja = el("div", null, "tabla");
  caja.append(tabla);
  const financiacion = resultado.divulgacion ? " Incluye las tres formas de financiar: F0, F1 y F2." : "";
  const nodos = [el("h3", `Rango frente al neutral en ${anio}`),
    el("p", "Tres variantes de pensiones por parámetros v1 (desarrollo) y v3 (experimental); cada una frente al neutral de su entorno. No es un intervalo de probabilidad." + financiacion +
      (datos.theta_ig.length > 1 ? " Incluye theta_ig = 1 y 0: que la inversión decidida sume todo el capital o nada." : "") +
      (datos.rho_emp.length > 1 ? " Incluye rho_emp = 1 y 0: que la cuota empresarial la soporte el trabajador o la empresa." : ""), "nota"),
    caja];
  if (datos.extrapoladas) {
    nodos.push(el("p", `${datos.extrapoladas} de ${datos.ejecutadas} ejecuciones del rango extrapolan fuera de la zona validada.`, "alerta"));
  }
  for (const x of datos.excluidas) {
    nodos.push(el("p", `Fuera del rango: economía ${x.economia}, ${x.variante}, ${x.parametros}${x.financiacion ? ", " + x.financiacion : ""}: ${x.estado} (${x.detalle})`, "alerta"));
  }
  return nodos;
}

function pintarRango(datos) {
  $("#rango-salida").replaceChildren(...tablaRango(datos, $("#anio").value));
}

function abrirFicha(clave) {
  const i = ficha(clave);
  const dialogo = $("#ficha");
  dialogo.querySelector("h3").textContent = i.nombre;
  const lista = dialogo.querySelector("dl");
  lista.replaceChildren();
  const datos = [["Unidad", i.unidad], ["Cómo se calcula", i.calculo], ["Dato de partida (2025)", i.origen],
    ["Ficha del diccionario", i.diccionario ? `${i.diccionario} (docs/DICCIONARIO_INDICADORES.md)` : "sin ficha"],
    ["Limitaciones", i.limitaciones], ["Tipo de dato", "2025 observado; 2026–2046 simulado"]];
  if (resultado) {
    datos.push(["Entorno", `${$("#variante").value}, ${$("#parametros").value}`],
      ["Supuestos y parámetros", "se exportan en el manifiesto de cada economía"],
      ["definicion_sha256", ECONOMIAS.map((n) => `${n}: ${resultado.economias[n].definicion_sha256?.slice(0, 16) ?? "—"}`).join(" · ")],
      ["Estado", resultado.estado]);
  }
  for (const [termino, valor] of datos) lista.append(el("dt", termino), el("dd", valor));
  dialogo.showModal();
}

// ---------- Acciones ----------

async function con(texto, accion) {
  const botones = document.querySelectorAll("button");
  botones.forEach((b) => { b.disabled = true; });
  mensaje(texto);
  try {
    mensaje(await accion() ?? "");
  } catch (error) {
    mensaje(`Error: ${error.message}`);
  } finally {
    botones.forEach((b) => { b.disabled = false; });
  }
}

async function ejecutar() {
  resultado = await pedir("/api/ejecutar", { rama: borrador(), origen: origen?.id ?? null });
  pintarResultado();
}

async function recargarGuardadas() {
  const { ramas } = await pedir("/api/config");
  $("#guardadas").replaceChildren(...ramas.map((r) => el("option", r)));
}

async function cargar(comoCopia) {
  const id = $("#guardadas").value;
  if (!id) return "No hay ramas guardadas.";
  const rama = await pedir(`/api/rama/${encodeURIComponent(id)}`);
  economias = rama.economias;
  procedencia = rama.procedencia;
  origen = { id: rama.id, huella: rama.huella };
  $("#variante").value = rama.entorno.variante_pensiones;
  $("#parametros").value = rama.entorno.parametros;
  const formulario = $("#rama");
  formulario.id.value = comoCopia ? `${rama.id}-copia`.slice(0, 64) : `${rama.id}-v2`.slice(0, 64);
  formulario.nombre.value = comoCopia ? `${rama.nombre} (copia)` : rama.nombre;
  cambiado();
  if (!comoCopia) return `Cargada «${id}». Se compara con ella.`;
  await pedir("/api/guardar", { rama: borrador() });
  await recargarGuardadas();
  return `Duplicada como «${formulario.id.value}».`;
}

async function exportar() {
  const respuesta = await pedir("/api/exportar", { rama: borrador() });
  const enlace = el("a");
  enlace.href = URL.createObjectURL(await respuesta.blob());
  enlace.download = /filename="([^"]+)"/.exec(respuesta.headers.get("Content-Disposition"))[1];
  enlace.click();
  URL.revokeObjectURL(enlace.href);
  return `Exportado ${enlace.download}.`;
}

function opciones(selector, valores, elegido) {
  const nodo = $(selector);
  nodo.replaceChildren(...valores.map((v) => el("option", v)));
  if (elegido) nodo.value = elegido;
}

async function iniciar() {
  config = await pedir("/api/config");
  $("#aviso").textContent = `Experimental, no validado. ${config.aviso}`;
  opciones("#variante", config.variantes, "cohortes_moderada_v2");
  opciones("#parametros", config.parametros, "motor_parametros_v1");
  opciones("#decision [name=instrumento]", Object.keys(config.instrumentos), "irpf");
  const palancas = $("#decision [name=instrumento]");
  for (const [nombre, motivo] of [...Object.keys(config.partidas).map((n) => [n, null]),
    ...Object.entries(config.partidas_no_evaluables)]) {
    const opcion = el("option", motivo ? `partida: ${nombre} (no evaluable)` : `partida: ${nombre}`);
    opcion.value = `partida:${nombre}`;
    opcion.disabled = Boolean(motivo);
    palancas.append(opcion);
  }
  opciones("#decision [name=financiacion]", config.financiaciones, "F0");
  opciones("#guardadas", config.ramas);
  $("#ayuda").textContent = "Positivo = recaudar o gastar más. " +
    Object.entries(config.instrumentos).map(([n, i]) => `${n}: ${i.descripcion}, validado de ${i.minimo} a ${i.maximo} ` +
      `(extrapolación hasta ${i.guarda_minimo} y ${i.guarda_maximo})`).join("; ") +
    ". Una partida es gasto en bienes, servicios e inversión, repartido entre g e ig." +
    " F0 con deuda, F1 con consumo público, F2 con IRPF; g sin partida no admite F1, y irpf y cot_trab no admiten F2.";
  for (const [selector, lista] of [["#no-evaluable", config.no_evaluable], ["#desigualdades", config.desigualdades]]) {
    $(selector).replaceChildren(...lista.map((t) => el("li", t)));
  }
  economias = vacias();
  pintarGobiernos();

  $("#decision").addEventListener("submit", anadirDecision);
  $("#revocacion").addEventListener("submit", revocar);
  $("#rama").addEventListener("submit", (e) => e.preventDefault());
  $("#variante").addEventListener("change", cambiado);
  $("#parametros").addEventListener("change", cambiado);
  $("#anio").addEventListener("input", pintarAnio);
  $("#ejecutar").addEventListener("click", () => con("Ejecutando…", ejecutar));
  $("#rango").addEventListener("click", () => con("Calculando el rango (varias ejecuciones)…", async () => {
    await ejecutar();
    pintarRango(await pedir("/api/rango", { rama: borrador() }));
  }));
  $("#guardar").addEventListener("click", () => con("Guardando…", async () => {
    const guardada = await pedir("/api/guardar", { rama: borrador() });
    await recargarGuardadas();
    return `Guardada «${guardada.id}».`;
  }));
  $("#exportar").addEventListener("click", () => con("Exportando…", exportar));
  $("#cargar").addEventListener("click", () => con("Cargando…", () => cargar(false)));
  $("#duplicar").addEventListener("click", () => con("Duplicando…", () => cargar(true)));
  $("#vaciar").addEventListener("click", () => { origen = null; procedencia = []; economias = vacias(); cambiado(); });
  if (config.plantillas.length) {
    $("#zona-plantilla").hidden = false;
    $("#plantilla [name=programa]").replaceChildren(...config.plantillas.map((p) => {
      const opcion = el("option", p.nombre);
      opcion.value = p.id;
      return opcion;
    }));
    $("#plantilla").addEventListener("submit", (e) => {
      e.preventDefault();
      const datos = new FormData(e.target);
      con("Calculando la plantilla…", () => anadirPlantilla(datos.get("economia"), datos.get("programa")));
    });
  }
}

iniciar().catch((error) => mensaje(`Error: ${error.message}`));
