/* Visor de apuntes: abre los esquemas de una pregunta en una ventana con zoom y arrastre.
   Escritorio: rueda para acercar, arrastrar con el ratón. Móvil: pellizco y arrastre con un dedo.
   En móvil vertical, la ventana se gira un cuarto de vuelta para que el esquema apaisado se vea grande.
   Entre apuntes se pasa deslizando (dedo o ratón), con las flechas, con los botones o con el pie.
   En pantalla táctil, un toque oculta o devuelve la cabecera y el pie para ver el esquema a pantalla completa. */
(function () {
  "use strict";
  var ZOOM_MAX = 6, PASO = 1.35;
  var visor, escenario, pista, lienzo, imagen, titulo, cuenta, bAnt, bSig, pie, barras, pieClave = "";
  var lista = [], pos = 0, opener = null;
  var z = 1, tx = 0, ty = 0, ajuste = 1;          // zoom relativo al ajuste, desplazamiento
  var punteros = {}, gesto = null, giro = false;
  var toque = null, ultimoToque = null, tToque = 0, ultimoTipo = "mouse";   // un toque y el toque doble
  var animando = false, entrada = 0, tRueda = 0;                             // paso de un apunte a otro
  var suave = window.matchMedia && matchMedia("(prefers-reduced-motion: reduce)").matches;

  var CERRAR = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18"/></svg>';
  var MAS = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" aria-hidden="true"><path d="M12 5v14M5 12h14"/></svg>';
  var MENOS = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" aria-hidden="true"><path d="M5 12h14"/></svg>';
  var ANT = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M15 5l-7 7 7 7"/></svg>';
  var SIG = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M9 5l7 7-7 7"/></svg>';

  function crear() {
    visor = document.createElement("dialog");
    visor.className = "visor";
    visor.setAttribute("aria-label", "Apuntes");
    visor.innerHTML =
      '<div class="visor-barra"><div class="visor-barra-in"><div class="visor-cab">' +
        '<div class="visor-tit"><h2 id="visor-titulo"></h2><p id="visor-cuenta"></p></div>' +
        '<div class="visor-herr">' +
          '<button type="button" class="visor-b" data-v="ant" aria-label="Página o apunte anterior">' + ANT + '</button>' +
          '<button type="button" class="visor-b" data-v="sig" aria-label="Página o apunte siguiente">' + SIG + '</button>' +
          '<button type="button" class="visor-b visor-zoom" data-v="menos" aria-label="Alejar">' + MENOS + '</button>' +
          '<button type="button" class="visor-b visor-zoom" data-v="mas" aria-label="Acercar">' + MAS + '</button>' +
        '</div>' +
        '<button type="button" class="visor-x" data-v="cerrar" aria-label="Cerrar apuntes">' + CERRAR + '</button>' +
      '</div></div></div>' +
      '<div class="visor-esc" tabindex="0" role="img" aria-label="Esquema. Con el teclado, flechas para mover, más y menos para el zoom."><div class="visor-pista"><div class="visor-lienzo"><img class="visor-img" alt="" draggable="false"></div></div></div>' +
      '<div class="visor-barra"><div class="visor-barra-in"><nav class="visor-pie" aria-label="Apuntes de esta pregunta" hidden></nav></div></div>';
    document.body.appendChild(visor);
    escenario = visor.querySelector(".visor-esc");
    pista = visor.querySelector(".visor-pista");
    barras = visor.querySelectorAll(".visor-barra");
    lienzo = visor.querySelector(".visor-lienzo");
    imagen = visor.querySelector(".visor-img");
    titulo = visor.querySelector("#visor-titulo");
    cuenta = visor.querySelector("#visor-cuenta");
    bAnt = visor.querySelector('[data-v="ant"]');
    bSig = visor.querySelector('[data-v="sig"]');
    pie = visor.querySelector(".visor-pie");

    visor.addEventListener("click", function (e) {
      var b = e.target.closest("[data-v]");
      if (b) {
        var a = b.getAttribute("data-v");
        if (a === "apunte") { ir(+b.getAttribute("data-i")); return; }
        if (a === "cerrar") cerrar();
        else if (a === "ant") ir(pos - 1);
        else if (a === "sig") ir(pos + 1);
        else if (a === "mas") zoomCentro(PASO);
        else if (a === "menos") zoomCentro(1 / PASO);
        return;
      }
      if (e.target === visor) cerrar();   // clic en la zona oscura de fuera
    });
    visor.addEventListener("close", function () { imagen.removeAttribute("src"); if (opener && opener.focus) opener.focus(); });
    escenario.addEventListener("wheel", rueda, { passive: false });
    escenario.addEventListener("pointerdown", abajo);
    escenario.addEventListener("pointermove", mueve);
    escenario.addEventListener("pointerup", arriba);
    escenario.addEventListener("pointercancel", arriba);
    escenario.addEventListener("dblclick", function (e) { if (ultimoTipo === "touch") return; var p = local(e); if (z > 1.05) ajustar(); else zoomEn(3, p.x, p.y); });
    escenario.addEventListener("keydown", tecla);
    // Si la ventana cambia de tamaño o se gira el móvil, el esquema se vuelve a ajustar.
    if (window.ResizeObserver) new ResizeObserver(function () { if (visor.open && lista.length) { medir(); if (z > 1.02) aplicar(); else ajustar(true); } }).observe(escenario);
    imagen.addEventListener("load", function () { medir(); ajustar(true); entra(); });
  }

  function coarse() { return !!(window.matchMedia && matchMedia("(pointer: coarse)").matches); }

  /* El giro solo ocurre en móvil vertical; el CSS lo decide y aquí se lee el resultado. */
  function medir() {
    giro = getComputedStyle(visor).getPropertyValue("--giro").trim() === "1";
  }
  /* Coordenadas del puntero dentro del escenario, ya con el giro deshecho. */
  function local(e) {
    var r = escenario.getBoundingClientRect(), x, y;
    if (giro) { x = e.clientY - r.top; y = r.right - e.clientX; }   // 90° en sentido horario
    else { x = e.clientX - r.left; y = e.clientY - r.top; }
    return { x: x, y: y };
  }
  /* offsetWidth y offsetHeight no cambian con el giro: ya son el ancho y el alto del escenario girado. */
  function tam() { return { w: escenario.offsetWidth, h: escenario.offsetHeight }; }

  function aplicar() {
    var it = lista[pos], s = ajuste * z;
    var t = tam(), w = it.w * s, h = it.h * s;
    // El esquema no se puede soltar fuera: si cabe, va centrado; si no, se queda pegado a los bordes.
    tx = w <= t.w ? (t.w - w) / 2 : Math.min(0, Math.max(t.w - w, tx));
    ty = h <= t.h ? (t.h - h) / 2 : Math.min(0, Math.max(t.h - h, ty));
    // La imagen se maqueta a su tamaño final en vez de escalar una capa grande: así el navegador la reduce
    // con su filtro de calidad y el texto se ve nítido. Solo se desplaza con transform.
    lienzo.style.width = w + "px"; lienzo.style.height = h + "px";
    lienzo.style.transform = "translate(" + tx + "px," + ty + "px)";
    escenario.classList.toggle("ampliado", z > 1.02);
  }
  function ajustar(sinAviso) {
    var it = lista[pos], t = tam();
    var margen = coarse() ? 4 : 16;
    ajuste = Math.min((t.w - margen) / it.w, (t.h - margen) / it.h);
    z = 1; tx = 0; ty = 0;
    aplicar();
  }
  function zoomEn(nuevo, x, y) {
    nuevo = Math.min(ZOOM_MAX, Math.max(1, nuevo));
    var antes = ajuste * z, despues = ajuste * nuevo;
    // El punto bajo el cursor se queda quieto mientras cambia el tamaño.
    tx = x - (x - tx) * despues / antes;
    ty = y - (y - ty) * despues / antes;
    z = nuevo; aplicar();
  }
  function zoomCentro(factor) { var t = tam(); zoomEn(z * factor, t.w / 2, t.h / 2); }

  function rueda(e) {
    e.preventDefault();
    if (z <= 1.02 && lista.length > 1 && Math.abs(e.deltaX) > Math.abs(e.deltaY) * 1.5) {
      if (!tRueda && Math.abs(e.deltaX) > 8) { ir(pos + (e.deltaX > 0 ? 1 : -1)); tRueda = setTimeout(function () { tRueda = 0; }, 450); }
      return;
    }
    var p = local(e), d = e.deltaMode === 1 ? e.deltaY * 16 : e.deltaY;
    zoomEn(z * Math.exp(-d * 0.0015), p.x, p.y);
  }
  function abajo(e) {
    if (animando) return;
    ultimoTipo = e.pointerType;
    escenario.setPointerCapture(e.pointerId);
    punteros[e.pointerId] = local(e);
    toque = Object.keys(punteros).length === 1 ? { x: punteros[e.pointerId].x, y: punteros[e.pointerId].y, t: Date.now(), movido: false } : null;
    reiniciarGesto();
    escenario.classList.add("agarrado");
  }
  function reiniciarGesto() {
    var ids = Object.keys(punteros);
    if (ids.length === 1) gesto = { tipo: "mover", p: punteros[ids[0]], tx: tx, ty: ty, pasa: false, dx: 0, hist: [] };
    else if (ids.length >= 2) {
      var a = punteros[ids[0]], b = punteros[ids[1]];
      gesto = { tipo: "pellizco", d: Math.hypot(a.x - b.x, a.y - b.y) || 1, z: z, c: { x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 }, tx: tx, ty: ty };
    } else gesto = null;
  }
  function mueve(e) {
    if (!punteros[e.pointerId]) return;
    punteros[e.pointerId] = local(e);
    if (!gesto) return;
    var ids = Object.keys(punteros);
    if (toque && Math.hypot(punteros[e.pointerId].x - toque.x, punteros[e.pointerId].y - toque.y) > 10) toque.movido = true;
    if (gesto.tipo === "mover" && ids.length === 1) {
      var p = punteros[ids[0]];
      // Con el esquema entero a la vista, un gesto horizontal pasa de apunte; si está ampliado, mueve el esquema.
      if (z <= 1.02 && lista.length > 1 && !animando) {
        var dx = p.x - gesto.p.x, dy = p.y - gesto.p.y;
        if (!gesto.pasa && Math.abs(dx) > 10 && Math.abs(dx) > Math.abs(dy)) gesto.pasa = true;
        if (gesto.pasa) {
          var tope = (dx > 0 && pos === 0) || (dx < 0 && pos === lista.length - 1);   // sin apunte al otro lado: tira con resistencia
          gesto.dx = tope ? dx * 0.3 : dx;
          gesto.hist.push({ x: p.x, t: Date.now() }); if (gesto.hist.length > 5) gesto.hist.shift();
          pista.style.transition = "none";
          pista.style.transform = "translateX(" + gesto.dx + "px)";
        }
        return;
      }
      tx = gesto.tx + (p.x - gesto.p.x); ty = gesto.ty + (p.y - gesto.p.y);
      aplicar();
    } else if (gesto.tipo === "pellizco" && ids.length >= 2) {
      var a = punteros[ids[0]], b = punteros[ids[1]];
      var d = Math.hypot(a.x - b.x, a.y - b.y) || 1, c = { x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 };
      var nuevo = Math.min(ZOOM_MAX, Math.max(1, gesto.z * d / gesto.d));
      var antes = ajuste * gesto.z, despues = ajuste * nuevo;
      tx = c.x - (gesto.c.x - gesto.tx) * despues / antes;
      ty = c.y - (gesto.c.y - gesto.ty) * despues / antes;
      z = nuevo; aplicar();
    }
  }
  function arriba(e) {
    var fin = gesto, t0 = toque;
    delete punteros[e.pointerId];
    if (Object.keys(punteros).length) toque = null;
    if (fin && fin.tipo === "mover" && fin.pasa) { toque = null; soltar(fin); }
    else if (t0 && !t0.movido && Date.now() - t0.t < 350 && !Object.keys(punteros).length && e.type === "pointerup") { toque = null; tocar(e, t0); }
    reiniciarGesto();
    if (!Object.keys(punteros).length) escenario.classList.remove("agarrado");
  }
  /* Suelta el dedo tras deslizar: si fue lejos o rápido, cambia de apunte; si no, el esquema vuelve a su sitio. */
  function soltar(g) {
    var w = tam().w, h = g.hist, v = 0;
    if (h.length > 1) { var a = h[0], b = h[h.length - 1]; v = (b.x - a.x) / Math.max(1, b.t - a.t); }   // píxeles por milisegundo
    var dir = g.dx < 0 ? 1 : -1;
    var lejos = Math.abs(g.dx) > w * 0.2 || (Math.abs(v) > 0.5 && Math.sign(v) === Math.sign(g.dx));
    if (lejos && pos + dir >= 0 && pos + dir < lista.length) ir(pos + dir);
    else { pista.style.transition = "transform .22s ease-out"; pista.style.transform = "translateX(0)"; }
  }
  /* Un toque oculta o devuelve las barras; dos toques seguidos acercan o ajustan. Solo con pantalla táctil. */
  function tocar(e, t0) {
    if (e.pointerType !== "touch") return;
    var ahora = Date.now();
    if (ultimoToque && ahora - ultimoToque.t < 300 && Math.hypot(t0.x - ultimoToque.x, t0.y - ultimoToque.y) < 40) {
      clearTimeout(tToque); ultimoToque = null;
      if (z > 1.05) ajustar(); else zoomEn(3, t0.x, t0.y);
    } else {
      ultimoToque = { t: ahora, x: t0.x, y: t0.y };
      tToque = setTimeout(function () { ultimoToque = null; alternarMarco(); }, 290);
    }
  }
  function alternarMarco(forzar) {
    var oculta = typeof forzar === "boolean" ? forzar : !visor.classList.contains("sin-marco");
    visor.classList.toggle("sin-marco", oculta);
    Array.prototype.forEach.call(barras, function (b) { if (oculta) b.setAttribute("inert", ""); else b.removeAttribute("inert"); });
  }

  function tecla(e) {
    var t = tam(), paso = 80;
    if (e.key === "+" || e.key === "=") { e.preventDefault(); zoomCentro(PASO); }
    else if (e.key === "-" || e.key === "_") { e.preventDefault(); zoomCentro(1 / PASO); }
    else if (e.key === "0") { e.preventDefault(); ajustar(); }
    else if (e.key === "ArrowLeft") { e.preventDefault(); if (z > 1.02) { tx += paso; aplicar(); } else ir(pos - 1); }
    else if (e.key === "ArrowRight") { e.preventDefault(); if (z > 1.02) { tx -= paso; aplicar(); } else ir(pos + 1); }
    else if (e.key === "ArrowUp") { e.preventDefault(); ty += paso; aplicar(); }
    else if (e.key === "ArrowDown") { e.preventDefault(); ty -= paso; aplicar(); }
  }

  /* Pasar de un apunte a otro: el actual sale deslizando y el nuevo entra desde el lado contrario. */
  function ir(n) {
    if (n < 0 || n >= lista.length || n === pos || animando) return;
    var dir = n > pos ? 1 : -1;
    if (suave || !visor.open) { pos = n; pintar(); return; }
    animando = true;
    pista.style.transition = "transform .16s ease-in, opacity .16s ease-in";
    pista.style.transform = "translateX(" + (-dir * tam().w * 0.5) + "px)";
    pista.style.opacity = "0";
    setTimeout(function () { pos = n; entrada = dir; pintar(); }, 170);
  }
  function entra() {
    if (!entrada) { pista.style.transition = "none"; pista.style.transform = ""; pista.style.opacity = ""; animando = false; return; }
    var dir = entrada; entrada = 0;
    pista.style.transition = "none";
    pista.style.transform = "translateX(" + (dir * tam().w * 0.35) + "px)";
    pista.style.opacity = "0";
    void pista.offsetWidth;
    pista.style.transition = "transform .24s ease-out, opacity .24s ease-out";
    pista.style.transform = "translateX(0)";
    pista.style.opacity = "1";
    setTimeout(function () { pista.style.transition = ""; pista.style.opacity = ""; animando = false; }, 260);
  }
  function pintar() {
    var it = lista[pos];
    titulo.textContent = it.titulo;
    var partes = [];
    if (it.total > 1) partes.push("Página " + it.n + " de " + it.total);
    var distintos = [];
    lista.forEach(function (x) { if (distintos.indexOf(x.id) < 0) distintos.push(x.id); });
    if (distintos.length > 1) partes.push("Apunte " + (distintos.indexOf(it.id) + 1) + " de " + distintos.length);
    cuenta.textContent = partes.join(" · ");
    pintarPie(distintos, it);
    bAnt.hidden = bSig.hidden = lista.length < 2;
    bAnt.disabled = pos === 0; bSig.disabled = pos === lista.length - 1;
    imagen.alt = it.titulo;
    escenario.setAttribute("aria-label", "Esquema: " + it.titulo + ". Con el teclado, flechas para mover, más y menos para el zoom, cero para ajustar.");
    if (imagen.getAttribute("src") === it.src && imagen.complete) { medir(); ajustar(true); entra(); }
    else imagen.src = it.src;
  }

  /* Abajo a la izquierda: un botón por apunte, solo cuando la pregunta tiene más de uno. */
  function pintarPie(distintos, it) {
    pie.hidden = distintos.length < 2;
    if (pie.hidden) { pieClave = ""; pie.innerHTML = ""; return; }
    var clave = distintos.join("|");
    if (clave !== pieClave) {
      pieClave = clave;
      pie.innerHTML = distintos.map(function (id, n) {
        var primera = lista.findIndex(function (x) { return x.id === id; });
        return '<button type="button" class="visor-ap" data-v="apunte" data-i="' + primera + '" data-id="' + id + '"><b aria-hidden="true">' + (n + 1) + '</b><span>' + lista[primera].titulo.replace(/&/g, "&amp;").replace(/</g, "&lt;") + '</span></button>';
      }).join("");
    }
    Array.prototype.forEach.call(pie.children, function (b) {
      var activo = b.getAttribute("data-id") === it.id;
      if (activo) { b.setAttribute("aria-current", "true"); if (b.scrollIntoView) b.scrollIntoView({ block: "nearest", inline: "nearest", behavior: suave ? "auto" : "smooth" }); }
      else b.removeAttribute("aria-current");
    });
  }

  function cerrar() {
    var cierra = function () { if (visor.close) visor.close(); else visor.removeAttribute("open"); };
    if (window.Mov) window.Mov.dialogoSale(visor, false, cierra); else cierra();
  }

  /* ids: lista de esquemas del catálogo (window.ESQUEMAS). Cada página es una vista distinta. */
  window.abrirVisor = function (ids, quien, inicio) {
    if (!visor) crear();
    lista = [];
    ids.forEach(function (id) {
      var e = window.ESQUEMAS && window.ESQUEMAS[id]; if (!e) return;
      e.paginas.forEach(function (pg, i) {
        lista.push({ id: id, titulo: e.titulo, src: pg.src, w: pg.w, h: pg.h, n: i + 1, total: e.paginas.length });
      });
    });
    if (!lista.length) return;
    opener = quien || null; pos = 0;
    clearTimeout(tToque); ultimoToque = null; animando = false; entrada = 0;
    pista.style.transition = "none"; pista.style.transform = ""; pista.style.opacity = "";
    alternarMarco(false);
    for (var k = 0; k < lista.length; k++) if (lista[k].id === inicio) { pos = k; break; }
    if (!visor.open) { if (visor.showModal) visor.showModal(); else visor.setAttribute("open", ""); }
    if (window.Mov) window.Mov.dialogoEntra(visor, false);
    medir(); pintar();
    escenario.focus({ preventScroll: true });
  };
})();
