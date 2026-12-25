"use strict";
// Las cuentas en euros se hacen aqui; los efectos los calcula el servidor con el motor.

const $ = (s) => document.querySelector(s);
const PAISES = ["A", "B"], ANIOS = [2030, 2038, 2046], GUARDADO = "dos-espanas-juego-1", MAX_PRIORIDADES = 3;
const vacio = () => ({ gasto: {}, impuestos: {} });
let C, R = null, pedido = false, pendiente = false, reloj, ultima = null;
let S = { pais: "A", paso: "estamos", anio: 2030, indicador: "deuda", prioridades: [], A: vacio(), B: vacio() };

const n = (v, d = 0) => v.toLocaleString("es-ES", { maximumFractionDigits: d, useGrouping: "always" }).replace("-", "−");
const signo = (v) => (v > 0 ? "+" : "") + n(v);
const redondo = (v) => { const p = 10 ** Math.max(0, Math.floor(Math.log10(Math.abs(v) || 1)) - 1); return Math.round(v / p) * p; };
const lista = (t) => t.length < 2 ? t.join("") : `${t.slice(0, -1).join(", ")} y ${t.at(-1)}`;
const cap = (t) => t[0].toUpperCase() + t.slice(1);
const baja = (t) => t[0].toLowerCase() + t.slice(1);

// Cortes en % del nivel sin cambios: por debajo del primero, «casi igual»; luego «un poco», sin adjetivo y «bastante».
const EFECTOS = {
  produccion: { nombre: "Lo que produce el país", frase: ["el país produce", "más", "menos"], cortes: [.1, .5, 1.5], texto: (v) => `${n(redondo(v))} M€`, eje: ["miles de millones de €", 1000] },
  consumo: { nombre: "Lo que consumen los hogares", frase: ["los hogares consumen", "más", "menos"], cortes: [.1, .5, 1.5], texto: (v) => `${n(redondo(v))} M€`, eje: ["miles de millones de €", 1000] },
  empleo: { nombre: "Empleo", frase: ["hay", "más empleo", "menos empleo"], cortes: [.1, .5, 1.5], texto: (v) => `${n(redondo(v * 1000))} empleos`, eje: ["miles de empleos", 1] },
  deuda: { nombre: "Deuda pública", frase: ["se debe", "más", "menos"], cortes: [.3, 1.5, 5], texto: (v) => `${n(redondo(v))} M€`, eje: ["miles de millones de €", 1000] },
};

const comunidades = "La gestionan sobre todo las comunidades autónomas: el Gobierno central no decide solo este gasto.";
const PARTIDAS = {
  sanidad: { nosabe: "si mejora o empeora la atención sanitaria", ley: ["Hay que contar con las comunidades", `${comunidades} El Estado fija las bases y la coordinación (arts. 148.1.21 y 149.1.16).`] },
  educacion: { nosabe: "si los alumnos aprenden más o menos", ley: ["Hay que contar con las comunidades", `${comunidades} El Estado fija las normas básicas (art. 149.1.30).`] },
  administracion: { nosabe: "si los trámites van mejor o peor", ley: ["Cada administración decide lo suyo", "Este gasto se reparte entre Estado, comunidades y ayuntamientos."] },
  economia: { nosabe: "a qué empresas o sectores ayuda o perjudica", ley: ["Se reparte entre Estado y comunidades", "El Estado coordina la planificación general de la economía (art. 149.1.13)."] },
  transporte: { nosabe: "si se viaja mejor o hay menos accidentes", ley: ["Depende de la obra", "El Estado lleva las obras de interés general o que cruzan comunidades; cada comunidad, las suyas (arts. 148.1.4, 148.1.5, 149.1.21 y 149.1.24)."] },
  seguridad: { nosabe: "si cambia la seguridad en la calle o la rapidez de la justicia", ley: ["Sobre todo, el Estado", "La seguridad pública y la justicia son del Estado; algunas comunidades tienen policía propia (arts. 149.1.5 y 149.1.29)."] },
  cultura: { nosabe: "si mejora o empeora la oferta de cultura y deporte", ley: ["Lo comparten Estado y comunidades", "Las dos partes pueden fomentar la cultura (arts. 148.1.17 y 149.2)."] },
  ambiente: { nosabe: "si mejora o empeora el medio ambiente", ley: ["Lo comparten Estado y comunidades", "El Estado pone la ley básica y las comunidades la gestionan (arts. 148.1.9 y 149.1.23)."] },
  defensa: { nosabe: "si el país está mejor o peor defendido", ley: ["Lo decide el Estado", "La defensa es competencia exclusiva del Estado (art. 149.1.4)."] },
  urbanismo: { nosabe: "si hay más vivienda o baja su precio", ley: ["Hay que contar con las comunidades", "El urbanismo y la vivienda pueden ser competencia de las comunidades (art. 148.1.3)."] },
};
const LEY_IMPUESTOS = ["Hace falta una ley", "Los impuestos del Estado se aprueban por ley, y la de Presupuestos solo puede cambiarlos si otra ley tributaria lo prevé (arts. 31.3, 133.1 y 134.7)."];

// ---------- Cuentas ----------

const mio = () => S[S.pais];
const suma = (o) => Object.values(o).reduce((a, b) => a + b, 0);
const cuentas = (p) => ({ gasta: suma(p.gasto), ingresa: suma(p.impuestos), pide: suma(p.gasto) - suma(p.impuestos) });
const tocado = (p) => suma(Object.fromEntries(Object.entries({ ...p.gasto, ...p.impuestos }).map(([k, v]) => [k, Math.abs(v)]))) > 0;
const lineaDe = (bloque, id) => (bloque === "gasto" ? C.partidas : C.impuestos)[id];

function guardar() { try { localStorage.setItem(GUARDADO, JSON.stringify(S)); } catch { /* sin almacenamiento se juega igual */ } }

function recuperar() {
  try {
    const g = JSON.parse(localStorage.getItem(GUARDADO));
    for (const p of PAISES) for (const b of ["gasto", "impuestos"]) for (const [id, v] of Object.entries(g[p][b])) {
      const tope = lineaDe(b, id)?.tope;
      if (tope && Number.isFinite(v)) S[p][b][id] = Math.max(-tope, Math.min(tope, v));
    }
    S.prioridades = g.prioridades.filter((x) => opcionesPrioridad().some(([id]) => id === x)).slice(0, MAX_PRIORIDADES);
    if (PAISES.includes(g.pais)) S.pais = g.pais;
  } catch { /* primera vez */ }
}

function cambiar(bloque, id, valor) {
  const tope = lineaDe(bloque, id).tope, v = Math.max(-tope, Math.min(tope, Math.round(valor / 100) * 100));
  if (v) mio()[bloque][id] = v; else delete mio()[bloque][id];
  ultima = [bloque, id];
  pintarLineas(); pintarCuadre(); pintarLey(); pintarNoSabe(); calcular();
}

function calcular() { guardar(); clearTimeout(reloj); reloj = setTimeout(pedir, 250); $("#calculo").textContent = "calculando…"; }

async function pedir() {
  if (pedido) { pendiente = true; return; }
  pedido = true; pendiente = false;
  try {
    const r = await fetch("/api/presupuesto", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ A: S.A, B: S.B }) });
    const datos = await r.json();
    if (!r.ok) throw new Error(datos.error);
    if (!pendiente) { R = datos; $("#calculo").textContent = ""; pintarResultados(); }
  } catch (error) {
    R = null; $("#calculo").textContent = ""; pintarResultados();
    $("#efectos").textContent = `No se ha podido calcular. Comprueba que el programa sigue abierto y vuelve a mover una línea. (${error.message})`;
  }
  pedido = false;
  if (pendiente) pedir();
}

// ---------- Lectura de resultados ----------

const k = (anio) => R.periodos.indexOf(anio);

function lectura(ind, anio, rango) {
  const [lo, hi] = rango, b = R.base[ind][k(anio)], escala = 200 / (b[0] + b[1]), e = EFECTOS[ind];
  if (Math.max(Math.abs(lo), Math.abs(hi)) * escala < e.cortes[0]) return { signo: 0, tipo: "igual" };
  if (lo < 0 && hi > 0) return { signo: 0, tipo: "depende" };
  const medio = Math.abs(lo + hi) / 2 * escala;
  return { signo: Math.sign(lo + hi), tipo: "claro", grado: medio < e.cortes[1] ? "un poco " : medio > e.cortes[2] ? "bastante " : "" };
}

function describir(ind, [lo, hi], [mas, menos] = ["más", "menos"]) {
  const t = EFECTOS[ind].texto, lado = (v) => `${t(Math.abs(v))} ${v < 0 ? menos : mas}`;
  if (lo < 0 && hi > 0) return `Entre ${lado(lo)} y ${lado(hi)}`;
  const [a, b] = [Math.abs(lo), Math.abs(hi)].sort((x, y) => x - y).map(t), fin = lo + hi < 0 ? menos : mas;
  return a === b ? `Unos ${b} ${fin}` : `Entre ${a.split(" ")[0]} y ${b} ${fin}`;
}

const titular = (l) => l.tipo === "igual" ? "casi igual" : l.tipo === "depende" ? "puede subir o bajar" : `${l.signo > 0 ? "sube" : "baja"} ${l.grado}`.trim();

// Siempre las cuatro lineas, en el mismo orden, tambien lo que no cambia o no esta claro.
function frase(cambio, anio) {
  const dichos = [], iguales = [], dudosos = [];
  for (const [ind, e] of Object.entries(EFECTOS)) {
    const l = lectura(ind, anio, cambio[ind][k(anio)]);
    if (l.tipo === "claro") dichos.push(`${e.frase[0]} ${l.grado}${l.signo > 0 ? e.frase[1] : e.frase[2]}`);
    else (l.tipo === "igual" ? iguales : dudosos).push(e.nombre.toLowerCase());
  }
  const partes = [];
  if (dichos.length) partes.push(cap(lista(dichos)));
  if (iguales.length) partes.push(`${dichos.length ? "Casi no cambia: " : "Casi no cambia "}${lista(iguales)}`);
  if (dudosos.length) partes.push(`No está claro qué pasa con ${lista(dudosos)}`);
  return baja(partes.join(". ")) + ".";
}

function dudas(p) {
  const tocadas = Object.keys(p.gasto), { gasta } = cuentas(p), mueve = tocadas.reduce((a, id) => a + Math.abs(p.gasto[id]), 0), t = [];
  t.push(...tocadas.map((id) => cap(PARTIDAS[id].nosabe) + "."));
  if (tocadas.length > 1 && Math.abs(gasta) < mueve / 2) t.push("Si el cambio entre servicios compensa: el simulador casi no distingue un euro en uno de un euro en otro.");
  t.push("Qué hogares ganan o pierden según su renta.");
  return t;
}

// ---------- Graficos ----------

function grafico(ind, series, anio, H = 190) { // series: [[pais, [[min, max], ...]]]
  const e = EFECTOS[ind], W = 460, I = 44, D = 26, T = 12, B = 22, [unidad, div] = e.eje, nivel = R.base[ind][k(2030)][0] / div;
  const vals = series.flatMap(([, s]) => s.flat()).map((v) => v / div), minimo = nivel * .004; // un cambio minusculo se ve plano
  let lo = Math.min(0, ...vals), hi = Math.max(0, ...vals);
  if (hi - lo < minimo) { const m = (minimo - hi + lo) / 2; lo -= m; hi += m; }
  const bruto = (hi - lo) / 3, p = 10 ** Math.floor(Math.log10(bruto)), paso = [1, 2, 5, 10].find((q) => q * p >= bruto) * p;
  lo = Math.floor(lo / paso + 1e-9) * paso; hi = Math.ceil(hi / paso - 1e-9) * paso;
  const x = (i) => I + i * (W - I - D) / (R.periodos.length - 1), y = (v) => T + (hi - v) * (H - T - B) / (hi - lo);
  let s = "";
  for (let v = lo; v < hi + paso / 2; v += paso) { const c = Math.abs(v) < paso / 1e6; s += `<line x1="${I}" x2="${W - D}" y1="${y(v)}" y2="${y(v)}" class="${c ? "cero" : "malla"}"/><text x="${I - 5}" y="${y(v) + 4}" text-anchor="end" class="eje">${c ? 0 : (v > 0 ? "+" : "") + n(v, 1)}</text>`; }
  for (const a of ANIOS) s += `<text x="${x(k(a))}" y="${H - 6}" text-anchor="middle" class="eje">${a}</text>`;
  s += `<line x1="${x(k(anio))}" x2="${x(k(anio))}" y1="${T}" y2="${H - B}" class="marca"/>`;
  const finales = series.map(([q, serie]) => [q, y((serie.at(-1)[0] + serie.at(-1)[1]) / 2 / div)]);
  if (finales.length > 1 && Math.abs(finales[0][1] - finales[1][1]) < 13) { const alto = finales[0][1] <= finales[1][1] ? 0 : 1; finales[alto][1] -= 7; finales[1 - alto][1] += 7; }
  series.forEach(([q, serie], j) => {
    const punto = (v, i) => `${x(i).toFixed(1)},${y(v / div).toFixed(1)}`;
    s += `<polygon class="banda-${q}" points="${[...serie.map((r, i) => punto(r[1], i)), ...serie.map((r, i) => punto(r[0], i)).reverse()].join(" ")}"/>`;
    if (series.length > 1) s += `<text x="${W - D + 6}" y="${finales[j][1] + 4}" class="rotulo">${q}</text>`;
  });
  return `<figure class="grafico"><svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${e.nombre}, cambio de 2025 a 2046">${s}</svg><figcaption>${e.nombre}: diferencia con no tocar nada, en ${unidad}. La franja va del resultado más bajo al más alto.</figcaption></figure>`;
}

function tablaNumeros(series, ind) {
  const [unidad, div] = EFECTOS[ind].eje, uno = (r) => `de ${n(r[0] / div, 1)} a ${n(r[1] / div, 1)}`;
  return `<details><summary>Ver los números año a año</summary><table><tr><th>Año</th>${series.map(([p]) => `<th class="n">España ${p}</th>`).join("")}</tr>${R.periodos.map((a, i) =>
    `<tr><td>${a}</td>${series.map(([, s]) => `<td class="n">${uno(s[i])}</td>`).join("")}</tr>`).join("")}</table><p class="nota">${EFECTOS[ind].nombre}: diferencia con no tocar nada, en ${unidad}.</p></details>`;
}

// ---------- Pantallas ----------

function cien(valores) { // 100 monedas exactas: los restos mayores se llevan las que faltan
  const total = suma(valores), cuotas = valores.map((v) => 100 * v / total), base = cuotas.map(Math.floor);
  const orden = cuotas.map((c, i) => [c - base[i], i]).sort((a, b) => b[0] - a[0]);
  for (const [, i] of orden.slice(0, 100 - suma(base))) base[i]++;
  return base;
}

function monedas(cuantas) {
  const F = 15, ancho = Math.min(Math.max(cuantas, 1), F) * 13, alto = Math.max(1, Math.ceil(cuantas / F)) * 13;
  return `<svg class="monedas" width="${ancho}" height="${alto}" role="img" aria-label="${cuantas} € de cada 100">${Array.from({ length: cuantas }, (_, i) =>
    `<circle cx="${(i % F) * 13 + 6.5}" cy="${Math.floor(i / F) * 13 + 6.5}" r="5.2"/>`).join("")}</svg>`;
}

const opcionesPrioridad = () => [...Object.entries(C.partidas).filter(([, p]) => p.movil).map(([id, p]) => [id, p.nombre]),
  ["menos_impuestos", "Bajar impuestos"], ["menos_deuda", "Pedir menos prestado"]];

function pintarEstamos() {
  const partidas = Object.values(C.partidas).sort((a, b) => b.serie.at(-1) - a.serie.at(-1)), total = partidas.reduce((s, p) => s + p.serie.at(-1), 0);
  const infl = C.deflactor.at(-1) / C.deflactor[0], m = cien(partidas.map((p) => p.serie.at(-1)));
  $("#entrada").textContent = `Cada moneda es 1 € de cada 100. En 2024 se gastaron ${n(Math.round(total / 1000) * 1000)} millones de euros, unos ${n(Math.round(total * 1e4 / C.poblacion[2024]) * 100)} € por habitante.`;
  $("#monedas-gasto").innerHTML = partidas.map((p, i) => { const real = 100 * (p.serie.at(-1) / p.serie[0] / infl - 1);
    return `<div class="moneda"><span>${p.nombre}</span>${monedas(m[i])}<span>${n(p.serie.at(-1))}</span><span>${signo(Math.round(real))} %</span></div>`; }).join("");
  const ing = Object.entries(C.ingresos), mi = cien(ing.map((i) => i[1]));
  $("#monedas-ingresos").innerHTML = ing.map(([nombre, v], i) => `<div class="moneda"><span>${nombre}</span>${monedas(mi[i])}<span>${n(v)}</span><span></span></div>`).join("");
  pintarPrioridades();
}

function pintarPrioridades() {
  $("#prioridades").innerHTML = opcionesPrioridad().map(([id, t]) => { const si = S.prioridades.includes(id);
    return `<button type="button" data-prioridad="${id}" aria-pressed="${si}"${!si && S.prioridades.length >= MAX_PRIORIDADES ? " disabled" : ""}>${t}</button>`; }).join("");
}

function crearLineas() {
  const linea = (bloque, id, nombre, hoy, tope) => `<div class="linea" data-bloque="${bloque}" data-id="${id}"><span>${nombre}</span><span>${n(hoy)}</span>` +
    `<button type="button" data-paso-linea="-1" aria-label="Bajar ${nombre}">−</button><input type="range" min="${-tope}" max="${tope}" step="100" aria-label="${nombre}">` +
    `<button type="button" data-paso-linea="1" aria-label="Subir ${nombre}">+</button><output></output></div>`;
  const orden = Object.entries(C.partidas).sort((a, b) => b[1].serie.at(-1) - a[1].serie.at(-1)), fijas = orden.filter(([, p]) => !p.movil);
  $("#lineas-gasto").innerHTML = orden.filter(([, p]) => p.movil).map(([id, p]) => linea("gasto", id, p.nombre, p.serie.at(-1), p.tope)).join("");
  $("#lineas-impuestos").innerHTML = Object.entries(C.impuestos).map(([id, i]) => linea("impuestos", id, i.nombre, i.hoy, i.tope)).join("");
  const total = orden.reduce((s, [, p]) => s + p.serie.at(-1), 0), fijo = fijas.reduce((s, [, p]) => s + p.serie.at(-1), 0);
  $("#titulo-fijo").textContent = `Esto aún no se puede mover: ${n(100 * fijo / total)} € de cada 100`;
  $("#lineas-fijas").innerHTML = fijas.map(([, p]) => `<div class="fija"><span>${p.nombre}</span><span>${n(p.serie.at(-1))}</span></div>`).join("");
}

function pintarLineas() {
  document.querySelectorAll(".linea").forEach((f) => {
    const { bloque, id } = f.dataset, v = mio()[bloque][id] ?? 0, tope = lineaDe(bloque, id).tope;
    f.classList.toggle("tocada", v !== 0);
    f.querySelector("input").value = v; f.querySelector("output").textContent = v ? signo(v) : "0";
    f.querySelector("input").setAttribute("aria-valuetext", v ? `${n(Math.abs(v))} millones ${v > 0 ? "más" : "menos"}` : "sin cambios");
    f.querySelector("[data-paso-linea='-1']").disabled = v <= -tope; f.querySelector("[data-paso-linea='1']").disabled = v >= tope;
  });
}

function pintarCuadre() {
  const { gasta, ingresa, pide } = cuentas(mio()), ya = C.ingresos["Dinero prestado"];
  const dicho = pide > 0 ? `Pides prestado <b>${n(pide)}</b> más` : pide < 0 ? `Pides prestado <b>${n(-pide)}</b> menos` : "Pides prestado <b>lo mismo</b>";
  $("#cuadre").innerHTML = `<span>Gastas <b>${signo(gasta)}</b></span><span>Ingresas <b>${signo(ingresa)}</b></span><span>${dicho}</span><span class="tenue">Millones de € cada año. En 2024 ya se pidieron ${n(redondo(ya))}.</span>`;
}

function leyDeuda(p) {
  const { pide } = cuentas(p);
  if (pide <= 0) return null;
  return ["Choca con los límites de deuda", `La ley la limita al 60 % del PIB y en 2025 ya era del ${n(C.deuda_pct_2025, 1)} % (art. 135 y Ley Orgánica 2/2012, art. 13).`];
}
const bloqueLey = ([a, b]) => `<b>${a}</b><p>${b}</p>`;

function pintarLey() {
  const partes = [], deuda = leyDeuda(mio());
  if (ultima) partes.push([`${lineaDe(...ultima).nombre}: ${(ultima[0] === "gasto" ? PARTIDAS[ultima[1]].ley : LEY_IMPUESTOS)[0].replace(/^./, (c) => c.toLowerCase())}`, (ultima[0] === "gasto" ? PARTIDAS[ultima[1]].ley : LEY_IMPUESTOS)[1]]);
  if (deuda) partes.push(deuda);
  $("#ley").innerHTML = partes.length ? partes.map(bloqueLey).join("") : "<p>Mueve una línea y verás quién decide sobre ella y qué ley la limita.</p>";
}

function pintarNoSabe() { const d = dudas(mio()); $("#nosabe").innerHTML = (d.length > 4 ? [...d.slice(0, 3), "Y lo mismo con el resto de servicios que has tocado.", d.at(-1)] : d).map((t) => `<li>${t}</li>`).join(""); }

const botonesAnio = () => ANIOS.map((a) => `<button type="button" data-anio="${a}" aria-pressed="${a === S.anio}">${a}</button>`).join("");

function pintarEfectos() {
  $("#anios").innerHTML = botonesAnio();
  const pais = R?.paises[S.pais], alerta = $("#alerta");
  alerta.hidden = !pais || (pais.viable && !pais.extrapola);
  if (!pais) { $("#efectos").innerHTML = $("#grafico").innerHTML = ""; return; }
  alerta.textContent = pais.viable ? "Has cambiado tanto de golpe que el simulador sale de la zona en la que se ha probado. Fíate todavía menos de estas cifras." : "El simulador no puede calcular un cambio así. Prueba con uno más pequeño.";
  if (!pais.viable) { $("#efectos").innerHTML = $("#grafico").innerHTML = ""; return; }
  $("#efectos").innerHTML = Object.entries(EFECTOS).map(([ind, e]) => {
    const r = pais.cambio[ind][k(S.anio)], l = lectura(ind, S.anio, r), pct = pais.cambio.deuda_pct[k(S.anio)], base = R.base.deuda_pct[k(S.anio)];
    const herencia = pais.cambio.deuda[k(2046)], lh = lectura("deuda", 2046, herencia);
    const extra = ind !== "deuda" ? "" : `${S.anio === 2046 || lh.tipo === "igual" ? "" : `<span>Y lo que heredan en 2046: ${baja(describir("deuda", herencia))}</span>`}<span class="tenue">Sin tocar nada ya sería el ${n((base[0] + base[1]) / 2)} % del PIB${l.tipo === "igual" ? "" : `; con esto, el ${n((base[0] + base[1] + pct[0] + pct[1]) / 2)} %`}.</span>`;
    return `<button type="button" class="efecto" data-ind="${ind}" aria-pressed="${ind === S.indicador}"><b>${e.nombre}: ${titular(l)}</b><span>${l.tipo === "igual" ? "Cambio demasiado pequeño para tenerlo en cuenta" : describir(ind, r)}</span>${extra}</button>`;
  }).join("");
  $("#grafico").innerHTML = grafico(S.indicador, [[S.pais, pais.cambio[S.indicador]]], S.anio);
}

function cumple(id, p) {
  const { pide, ingresa } = cuentas(p), nombre = opcionesPrioridad().find(([x]) => x === id)[1];
  const v = id === "menos_deuda" ? -pide : id === "menos_impuestos" ? -ingresa : p.gasto[id] ?? 0;
  const que = { menos_deuda: ["pides prestados", "menos", "más"], menos_impuestos: ["recaudas", "menos", "más"] }[id] ?? ["gastas", "más", "menos"];
  return v === 0 ? `<b>${nombre}:</b> lo has dejado igual.` : `<b>${nombre}:</b> ${que[0]} ${n(Math.abs(v))} millones ${v > 0 ? que[1] : que[2]} cada año${v > 0 ? "" : ". Va en contra de lo que dijiste"}.`;
}

const cambios = (p) => [...Object.entries(p.gasto).map(([id, v]) => [C.partidas[id].nombre, v]), ...Object.entries(p.impuestos).map(([id, v]) => [C.impuestos[id].nombre, v])];

function pintarBalance() {
  const p = mio(), pais = R?.paises[S.pais], caja = $("#balance"), otra = S.pais === "A" ? "B" : "A";
  const volver = `<button type="button" class="principal" data-paso="presupuesto">Cambiar el presupuesto</button>`;
  if (!tocado(p)) { caja.innerHTML = `<h1>Aún no has cambiado nada en la España ${S.pais}</h1><p>Mueve alguna línea del presupuesto y vuelve para ver cómo acaba la legislatura.</p>${volver}`; return; }
  if (!pais) { caja.innerHTML = "<h1>Calculando…</h1>"; return; }
  if (!pais.viable) { caja.innerHTML = `<h1>El simulador no puede calcular este presupuesto</h1><p>El cambio es demasiado grande. Prueba con uno más pequeño.</p>${volver}`; return; }
  const b = R.base.deuda_pct, medio = (a) => n((b[k(a)][0] + b[k(a)][1]) / 2), leyes = new Map();
  for (const id of Object.keys(p.gasto)) { const [t, d] = PARTIDAS[id].ley; leyes.set(`${C.partidas[id].nombre}: ${baja(t)}`, d); }
  if (Object.keys(p.impuestos).length) leyes.set(`${lista(Object.keys(p.impuestos).map((id) => C.impuestos[id].nombre))}: ${baja(LEY_IMPUESTOS[0])}`, LEY_IMPUESTOS[1]);
  const deuda = leyDeuda(p); if (deuda) leyes.set(...deuda);
  const { pide } = cuentas(p);
  caja.innerHTML = `<h1>España ${S.pais}: así acaba tu legislatura</h1>
    ${pais.extrapola ? `<p class="aviso">Has cambiado tanto de golpe que el simulador sale de la zona en la que se ha probado. Fíate todavía menos de estas cifras.</p>` : ""}
    <p class="lema">En 2030, cuando te vas: ${frase(pais.cambio, 2030)}</p>
    <p class="lema">Lo que heredan en 2046: ${frase(pais.cambio, 2046)}</p>
    <p class="nota">Siempre comparado con no tocar nada, y suponiendo que los gobiernos siguientes mantienen tus decisiones. Sin tocar nada, la deuda ya pasaría del ${n(C.deuda_pct_2025)} % del PIB en 2025 al ${medio(2030)} % en 2030 y al ${medio(2046)} % en 2046.</p>
    <div class="bloques">
      <div><h2>Lo que has decidido</h2><ul>${cambios(p).map(([t, v]) => `<li>${t}: ${n(Math.abs(v))} millones ${v > 0 ? "más" : "menos"} al año</li>`).join("")}<li><b>${pide > 0 ? `Pides prestados ${n(pide)} millones más al año` : pide < 0 ? `Pides prestados ${n(-pide)} millones menos al año` : "Pides prestado lo mismo que antes"}</b></li></ul>
        <h2>Tus prioridades</h2>${S.prioridades.length ? `<ul>${S.prioridades.map((id) => `<li>${cumple(id, p)}</li>`).join("")}</ul>` : "<p>No elegiste ninguna en el paso 1.</p>"}</div>
      <div><h2>Lo que no sabemos</h2><ul>${dudas(p).map((t) => `<li>${t}</li>`).join("")}</ul></div>
      <div><h2>Deuda pública</h2>${grafico("deuda", [[S.pais, pais.cambio.deuda]], 2030, 230)}${tablaNumeros([[S.pais, pais.cambio.deuda]], "deuda")}</div>
      <div class="leyes"><h2>Qué haría falta para hacerlo</h2>${[...leyes].map(bloqueLey).join("")}<p class="nota">Resumen propio de la <a href="https://www.boe.es/buscar/act.php?id=BOE-A-1978-31229" target="_blank" rel="noreferrer">Constitución</a> y la <a href="https://www.boe.es/buscar/act.php?id=BOE-A-2012-5730" target="_blank" rel="noreferrer">Ley Orgánica 2/2012</a>. Orienta, no es asesoramiento jurídico.</p></div>
    </div>
    <div class="acciones">${volver}${tocado(S[otra]) ? `<button type="button" data-paso="comparar">Comparar con la España ${otra}</button>` : `<button type="button" data-otra="copiar">Copiar en la España ${otra} y cambiar algo</button><button type="button" data-otra="cero">Empezar la España ${otra} de cero</button>`}</div>
    <details><summary>Cómo se ha calculado</summary><p>Cada presupuesto se prueba con ${C.variantes} variantes de este mismo simulador, que cambian los supuestos sobre pensiones, el comportamiento de la economía y si la inversión pública hace crecer al país. El rango va del resultado más bajo al más alto. Que las variantes coincidan no significa que acierten: comparten el mismo modelo.</p>
      <p>«Casi igual» es un cambio de menos del 0,1 %; «un poco», de menos del 0,5 %; «bastante», de más del 1,5 %. En la deuda, los cortes son 0,3 %, 1,5 % y 5 %. Los euros son de 2025. El gasto de partida es el de 2024 y los cambios empiezan en 2027 y crecen con la economía. Cada servicio se reparte entre gasto corriente e inversión como en 2022–2024.</p></details>`;
}

function pintarComparar() {
  const caja = $("#comparacion"), listos = PAISES.filter((p) => tocado(S[p]));
  if (!listos.length) { caja.innerHTML = `<p>Haz primero un presupuesto. Luego podrás hacer otro distinto y ver en qué se separan.</p><button type="button" class="principal" data-paso="presupuesto">Hacer el presupuesto</button>`; return; }
  if (!R) { caja.innerHTML = "<p>Calculando…</p>"; return; }
  if (!R.diferencia) { caja.innerHTML = `<p>El simulador no puede calcular uno de los dos presupuestos. Prueba con cambios más pequeños.</p><button type="button" class="principal" data-paso="presupuesto">Cambiar el presupuesto</button>`; return; }
  const i = k(S.anio), lineas = [["gasto", C.partidas], ["impuestos", C.impuestos]].flatMap(([b, t]) => Object.keys(t).filter((id) => S.A[b][id] || S.B[b][id]).map((id) => [t[id].nombre, S.A[b][id] ?? 0, S.B[b][id] ?? 0]));
  const fuera = PAISES.filter((p) => R.paises[p].extrapola), series = PAISES.map((p) => [p, R.paises[p].cambio[S.indicador]]);
  caja.innerHTML = `${listos.length < 2 ? `<p>La España ${listos[0] === "A" ? "B" : "A"} sigue sin cambios: la estás comparando con no tocar nada.</p>` : ""}
    ${fuera.length ? `<p class="aviso">España ${lista(fuera)}: cambios tan grandes que el simulador sale de la zona en la que se ha probado.</p>` : ""}
    <div class="fichas" role="group" aria-label="Año del resultado">${botonesAnio()}</div>
    <table><tr><th>En ${S.anio}</th><th>España A</th><th>España B</th><th>La B, comparada con la A</th></tr>${Object.entries(EFECTOS).map(([ind, e]) => {
      const celda = (p) => { const r = R.paises[p].cambio[ind][i], l = lectura(ind, S.anio, r); return l.tipo === "igual" ? "Casi igual que sin tocar nada" : `${cap(titular(l))}. ${describir(ind, r)}`; };
      const r = R.diferencia[ind][i], l = lectura(ind, S.anio, r);
      return `<tr><td><button type="button" data-ind="${ind}" aria-pressed="${ind === S.indicador}">${e.nombre}</button></td><td>${celda("A")}</td><td>${celda("B")}</td><td><b>${l.tipo === "igual" ? "Casi no se distinguen" : l.tipo === "depende" ? "No está claro" : describir(ind, r)}</b></td></tr>`; }).join("")}</table>
    <div class="bloques"><div>${grafico(S.indicador, series, S.anio, 240)}${tablaNumeros(series, S.indicador)}</div>
      <div><h2>Qué decidió cada una <small>millones de € al año</small></h2><table><tr><th></th><th class="n">España A</th><th class="n">España B</th></tr>${[...lineas, ["Dinero prestado", cuentas(S.A).pide, cuentas(S.B).pide]].map(([t, a, b]) => `<tr><td>${t}</td><td class="n">${signo(a)}</td><td class="n">${signo(b)}</td></tr>`).join("")}</table>
      <p class="nota">Esta tabla no dice cuál es mejor. Eso depende de lo que tú valores y de lo que el simulador no sabe: ${lista([...new Set(PAISES.flatMap((p) => Object.keys(S[p].gasto)))].map((id) => PARTIDAS[id].nosabe).slice(0, 3)) || "la calidad de los servicios"}, o qué hogares ganan o pierden.</p></div></div>`;
}

function pintarResultados() { pintarEfectos(); if (S.paso === "balance") pintarBalance(); if (S.paso === "comparar") pintarComparar(); }

function pintar() {
  document.querySelectorAll(".pantalla").forEach((p) => { p.hidden = p.id !== S.paso; });
  document.querySelectorAll("#pasos button").forEach((b) => { b.dataset.paso === S.paso ? b.setAttribute("aria-current", "step") : b.removeAttribute("aria-current"); });
  document.querySelectorAll("#paises button").forEach((b) => b.setAttribute("aria-pressed", b.dataset.pais === S.pais));
  pintarLineas(); pintarCuadre(); pintarLey(); pintarNoSabe(); pintarResultados();
}

function ir(paso) { S.paso = paso; pintar(); scrollTo(0, 0); }

document.addEventListener("click", (ev) => {
  const b = ev.target.closest("button"); if (!b) return;
  const d = b.dataset, fila = b.closest(".linea");
  if (d.paso) ir(d.paso);
  else if (d.pais) { S.pais = d.pais; ultima = null; guardar(); pintar(); }
  else if (d.pasoLinea) { const { bloque, id } = fila.dataset, salto = Math.max(100, Math.round(lineaDe(bloque, id).tope / 2000) * 100); cambiar(bloque, id, (mio()[bloque][id] ?? 0) + salto * Number(d.pasoLinea)); }
  else if (d.anio) { S.anio = Number(d.anio); pintarResultados(); document.querySelector(`#${S.paso} [data-anio="${d.anio}"]`)?.focus(); }
  else if (d.ind) { S.indicador = d.ind; pintarResultados(); document.querySelector(`#${S.paso} [data-ind="${d.ind}"]`)?.focus(); }
  else if (d.prioridad) { S.prioridades = S.prioridades.includes(d.prioridad) ? S.prioridades.filter((x) => x !== d.prioridad) : [...S.prioridades, d.prioridad]; guardar(); pintarPrioridades(); document.querySelector(`[data-prioridad="${d.prioridad}"]`).focus(); }
  else if (d.otra) { const antes = mio(); S.pais = S.pais === "A" ? "B" : "A"; S[S.pais] = d.otra === "copiar" ? structuredClone(antes) : vacio(); ultima = null; ir("presupuesto"); calcular(); }
  else if (b.id === "cero") { S[S.pais] = vacio(); ultima = null; pintar(); calcular(); }
});
document.addEventListener("input", (ev) => { const f = ev.target.closest(".linea"); if (f) cambiar(f.dataset.bloque, f.dataset.id, Number(ev.target.value)); });

(async () => {
  try {
    const r = await fetch("/api/juego"); C = await r.json(); if (!r.ok) throw new Error(C.error);
  } catch (error) { $("#entrada").textContent = `No se ha podido cargar. Vuelve a abrir el programa y recarga la página. (${error.message})`; return; }
  recuperar(); pintarEstamos(); crearLineas(); pintar(); calcular();
})();
