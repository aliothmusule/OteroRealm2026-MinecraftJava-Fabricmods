/* Otero Realm · Panel 2026 — sin dependencias, sin estilos ni manejadores en línea (CSP estricta). */
'use strict';
const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const TOKEN = $('meta[name="token"]').content;
const esc = s => String(s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const norm = s => String(s).normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase();
const ico = (n, cls = '') => `<svg class="i ${cls}"><use href="#i-${n}"/></svg>`;
const DIAS = ['Lun', 'Mar', 'Mié', 'Jue', 'Vie', 'Sáb', 'Dom'];

const S = { api: null, view: 'inicio', jug: null, hor: null, disp: null, dispT: 0, interactuo: false, ultimaClave: '', cool: {} };

/* ---------- utilidades ---------- */
const fmtMs = v => v == null ? '—' : (v >= 100 ? Math.round(v) : v.toFixed(1)) + ' ms';
const pad = n => String(n).padStart(2, '0');
function fmtCuenta(s) { s = Math.max(0, Math.round(s)); const h = Math.floor(s / 3600), m = Math.floor(s % 3600 / 60); return (h ? h + ':' + pad(m) : pad(m)) + ':' + pad(s % 60); }
function fmtDur(s) { s = Math.round(s); if (s < 90) return s + ' s'; if (s < 5400) return Math.round(s / 60) + ' min'; if (s < 172800) return (s / 3600).toFixed(s % 3600 ? 1 : 0) + ' h'; return Math.round(s / 86400) + ' días'; }
const FMT = new Intl.DateTimeFormat('es-MX', { weekday: 'short', day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' });
const fmtFecha = iso => iso ? FMT.format(new Date(iso)).replace(',', ' ·') : '—';
function toast(msg, err) {
  const t = document.createElement('div'); t.className = 'toast' + (err ? ' err' : ''); t.textContent = msg;
  $('#toasts').append(t); setTimeout(() => t.remove(), err ? 9000 : 5000);
}
async function api(path, body) {
  try {
    const r = await fetch(path, body === undefined ? { cache: 'no-store' } : { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-Token': TOKEN }, body: JSON.stringify(body) });
    return await r.json();
  } catch (e) { return { ok: false, salida: 'Sin conexión con el panel' }; }
}
function confirmar(texto, ok = 'Confirmar') {
  return new Promise(res => {
    const d = document.createElement('dialog');
    d.innerHTML = `<form method="dialog" class="dlg"><h3>¿Seguro?</h3><p>${esc(texto)}</p><div class="dlg-actions"><button class="btn ghost" value="no">Cancelar</button><button class="btn primary" value="si">${esc(ok)}</button></div></form>`;
    d.addEventListener('close', () => { res(d.returnValue === 'si'); d.remove(); });
    document.body.append(d); d.showModal();
  });
}

/* ---------- tema ---------- */
function setTema(t) {
  document.documentElement.dataset.theme = t;
  $('#btnTheme use').setAttribute('href', t === 'dark' ? '#i-sun' : '#i-moon');
  try { localStorage.setItem('tema', t); } catch (e) { /* sin almacenamiento */ }
}
(() => { let t; try { t = localStorage.getItem('tema'); } catch (e) { /* nada */ } setTema(t || (matchMedia('(prefers-color-scheme: light)').matches ? 'light' : 'dark')); })();
$('#btnTheme').onclick = () => setTema(document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark');

/* ---------- navegación ---------- */
function ir(v) {
  S.view = v;
  $$('.nav').forEach(b => b.classList.toggle('on', b.dataset.view === v));
  $$('.view').forEach(s => s.classList.toggle('on', s.id === 'v-' + v));
  try { history.replaceState(null, '', '#' + v); } catch (e) { /* nada */ }
  cargarVista();
}
$('#rail').addEventListener('click', e => { const b = e.target.closest('.nav'); if (b) ir(b.dataset.view); });

/* ---------- avisos (solo en el panel) ---------- */
let audioCtx;
function beep(grave) {
  if (!S.interactuo) return;
  try {
    audioCtx = audioCtx || new AudioContext(); const o = audioCtx.createOscillator(), g = audioCtx.createGain();
    o.frequency.value = grave ? 330 : 880; g.gain.value = 0.06; o.connect(g); g.connect(audioCtx.destination); o.start(); o.stop(audioCtx.currentTime + 0.18);
  } catch (e) { /* sin audio */ }
}
function alertar(clave, titulo, cuerpo, tono) {
  const ahora = Date.now(); if (S.cool[clave] && ahora - S.cool[clave] < 60000) return; S.cool[clave] = ahora;
  beep(tono === 'bad');
  if ('Notification' in window && Notification.permission === 'granted') { try { new Notification(titulo, { body: cuerpo, icon: '/static/logo.png', tag: clave }); } catch (e) { /* nada */ } }
}
$('#btnNotif').onclick = async () => {
  S.interactuo = true;
  if (!('Notification' in window)) return toast('Este navegador no soporta notificaciones', true);
  const p = await Notification.requestPermission();
  toast(p === 'granted' ? 'Avisos del navegador activados' : 'Avisos bloqueados (puedes cambiarlo en el candado de la barra de direcciones)', p !== 'granted');
  beep(false);
};
document.addEventListener('pointerdown', () => { S.interactuo = true; }, { once: true });

/* ---------- gráficas ---------- */
const css = n => getComputedStyle(document.documentElement).getPropertyValue(n).trim();
function lienzo(cv) { const dpr = devicePixelRatio || 1, w = cv.clientWidth, h = cv.clientHeight; if (!w) return null; cv.width = w * dpr; cv.height = h * dpr; const g = cv.getContext('2d'); g.scale(dpr, dpr); return { g, w, h }; }
const niceMax = v => { v = Math.max(v, 10); const p = Math.pow(10, Math.floor(Math.log10(v))); return Math.ceil(v / p) * p; };
function lineas(cv, series, max, ejes) {
  const c = lienzo(cv); if (!c) return; const { g, w, h } = c, pl = ejes ? 36 : 0, pb = ejes ? 18 : 2, pt = 4;
  if (ejes) {
    g.font = '11px system-ui'; g.fillStyle = css('--muted'); g.strokeStyle = css('--line'); g.lineWidth = 1;
    for (let i = 0; i <= 4; i++) { const y = pt + (h - pt - pb) * i / 4; g.beginPath(); g.moveTo(pl, y); g.lineTo(w, y); g.stroke(); g.fillText(Math.round(max * (1 - i / 4)), 2, y + 4); }
  }
  series.forEach(s => {
    g.strokeStyle = s.color; g.lineWidth = ejes ? 2 : 1.6; g.lineJoin = 'round'; g.beginPath(); let on = false;
    s.data.forEach((v, i) => {
      if (v == null) { on = false; return; }
      const x = pl + (w - pl - 2) * i / Math.max(1, s.data.length - 1), y = pt + (h - pt - pb) * (1 - Math.min(v, max) / max);
      on ? g.lineTo(x, y) : g.moveTo(x, y); on = true;
    }); g.stroke();
    if (!ejes && s.data.length) { g.lineTo(w, h); g.lineTo(pl, h); g.closePath(); g.globalAlpha = .12; g.fillStyle = s.color; g.fill(); g.globalAlpha = 1; }
  });
}

/* ---------- rendimiento en el tiempo (datos de SQLite: /api/metricas) ---------- */
const MET = {
  cpu: { u: '%', max: () => 100, series: [{ k: 'cpu_srv', nom: 'Servidor', c: '--brand-a', cls: 'c', f: p => p.cpu_srv }, { k: 'cpu_pc', nom: 'PC completa', c: '--info', cls: 'd', f: p => p.cpu_pc }] },
  ram: {
    u: ' GB', max: (pts) => Math.ceil(Math.max(...pts.map(p => p.ram_total || 0), 4)),
    series: [{ k: 'ram_srv', nom: 'Servidor (usada)', c: '--brand-a', cls: 'c', f: p => p.ram_srv == null ? null : +(p.ram_srv / 1024).toFixed(2) },
      { k: 'ram_pc', nom: 'PC (usada)', c: '--info', cls: 'd', f: p => p.ram_total == null || p.ram_libre == null ? null : +(p.ram_total - p.ram_libre).toFixed(2) }]
  },
  jug: { u: '', max: (pts) => Math.max(4, ...pts.map(p => p.jugadores || 0)), series: [{ k: 'jugadores', nom: 'Jugadores conectados', c: '--brand-b', cls: 'a', f: p => p.jugadores }] }
};
S.metM = 'cpu'; S.metR = '24h'; S.met = null; S.metT = 0;
function fmtEje(t, rango) {
  const d = new Date(t * 1000);
  return (rango === '7d' || rango === '30d') ? d.toLocaleDateString('es-MX', { day: '2-digit', month: 'short' }) : d.toLocaleTimeString('es-MX', { hour: '2-digit', minute: '2-digit' });
}
function dibujarMet(hover) {
  const cv = $('#cvMet'), d = S.met; if (!cv || !d) return;
  const c = lienzo(cv); if (!c) return; const { g, w, h } = c, m = MET[S.metM], pl = 44, pb = 22, pt = 6, pr = 8;
  const pts = d.puntos, max = m.max(pts), span = Math.max(1, d.hasta - d.desde);
  const X = t => pl + (w - pl - pr) * (t - d.desde) / span, Y = v => pt + (h - pt - pb) * (1 - Math.min(v, max) / max);
  g.font = '11px system-ui'; g.fillStyle = css('--muted'); g.strokeStyle = css('--line'); g.lineWidth = 1;
  for (let i = 0; i <= 4; i++) { const y = pt + (h - pt - pb) * i / 4; g.beginPath(); g.moveTo(pl, y); g.lineTo(w - pr, y); g.stroke(); g.fillText((max * (1 - i / 4)).toFixed(max < 10 ? 1 : 0), 4, y + 4); }
  for (let i = 0; i <= 5; i++) { const t = d.desde + span * i / 5; g.textAlign = i === 0 ? 'left' : i === 5 ? 'right' : 'center'; g.fillText(fmtEje(t, S.metR), X(t), h - 6); }
  g.textAlign = 'left';
  m.series.forEach((s, si) => {
    const col = css(s.c), tramos = []; let seg = null, prev = null;
    pts.forEach(p => {
      const v = s.f(p);
      if (v == null || (prev != null && p.t - prev > d.tramo * 3)) { seg = null; }
      if (v == null) { prev = null; return; }
      if (!seg) { seg = []; tramos.push(seg); }
      seg.push([X(p.t), Y(v)]); prev = p.t;
    });
    tramos.forEach(t => {     // relleno aparte (solo la primera serie) y luego la línea, para no dibujar bordes verticales
      if (si === 0 && t.length > 1) { g.beginPath(); g.moveTo(t[0][0], Y(0)); t.forEach(q => g.lineTo(q[0], q[1])); g.lineTo(t[t.length - 1][0], Y(0)); g.closePath(); g.save(); g.globalAlpha = .12; g.fillStyle = col; g.fill(); g.restore(); }
      g.beginPath(); g.strokeStyle = col; g.lineWidth = 2; g.lineJoin = 'round'; t.forEach((q, i) => i ? g.lineTo(q[0], q[1]) : g.moveTo(q[0], q[1])); if (t.length === 1) g.lineTo(t[0][0] + .1, t[0][1]); g.stroke();
    });
  });
  if (hover != null && pts[hover]) {
    const p = pts[hover], x = X(p.t); g.strokeStyle = css('--line-strong'); g.beginPath(); g.moveTo(x, pt); g.lineTo(x, h - pb); g.stroke();
    m.series.forEach(s => { const v = s.f(p); if (v == null) return; g.fillStyle = css(s.c); g.beginPath(); g.arc(x, Y(v), 4, 0, 7); g.fill(); });
  }
  S.metGeo = { X, pl, pr, w };
}
function resumenMet() {
  const r = S.met && S.met.resumen, leg = $('#metLeg'), sum = $('#metSum'); if (!r) return;
  leg.innerHTML = MET[S.metM].series.map(s => `<span><i class="sw ${s.cls}"></i>${s.nom}</span>`).join('');
  if (!r.muestras) { sum.textContent = 'Todavía no hay datos en este rango: el panel guarda una medición cada 15 s mientras está abierto.'; return; }
  const f = (v, u = '') => v == null ? '—' : v + u, gb = v => v == null ? '—' : (v / 1024).toFixed(1) + ' GB';
  sum.textContent = S.metM === 'cpu' ? `CPU del servidor: promedio ${f(r.cpu_srv_prom, ' %')}, pico ${f(r.cpu_srv_max, ' %')} · pico de toda la PC ${f(r.cpu_pc_max, ' %')}`
    : S.metM === 'ram' ? `RAM del servidor: promedio ${gb(r.ram_srv_prom)}, pico ${gb(r.ram_srv_max)} · mínimo libre en la PC ${f(r.ram_libre_min, ' GB')}`
      : `Máximo de jugadores a la vez: ${f(r.jugadores_max)} · ${r.muestras} mediciones en el rango`;
}
async function cargarMetricas(forzar) {
  if (!forzar && Date.now() - S.metT < 30000) return; S.metT = Date.now();
  const d = await api('/api/metricas?rango=' + S.metR); if (d && d.puntos) { S.met = d; dibujarMet(); resumenMet(); }
}
$('#metM').addEventListener('click', e => { const b = e.target.closest('button'); if (!b) return; S.metM = b.dataset.m; $$('#metM button').forEach(x => x.classList.toggle('on', x === b)); dibujarMet(); resumenMet(); });
$('#metR').addEventListener('click', e => { const b = e.target.closest('button'); if (!b) return; S.metR = b.dataset.r; $$('#metR button').forEach(x => x.classList.toggle('on', x === b)); cargarMetricas(true); });
(() => {
  const cv = $('#cvMet'), tip = $('#metTip');
  cv.addEventListener('mousemove', e => {
    if (!S.met || !S.metGeo || !S.met.puntos.length) return; const r = cv.getBoundingClientRect(), x = e.clientX - r.left, d = S.met, t = d.desde + (x - S.metGeo.pl) / (S.metGeo.w - S.metGeo.pl - S.metGeo.pr) * (d.hasta - d.desde);
    let mejor = 0, dist = Infinity; d.puntos.forEach((p, i) => { const k = Math.abs(p.t - t); if (k < dist) { dist = k; mejor = i; } });
    if (dist > d.tramo * 2) { tip.hidden = true; dibujarMet(); return; }
    const p = d.puntos[mejor], m = MET[S.metM];
    tip.innerHTML = `<b>${new Date(p.t * 1000).toLocaleString('es-MX', { day: '2-digit', month: 'short', hour: '2-digit', minute: '2-digit' })}</b>` + m.series.map(s => `${s.nom}: ${s.f(p) == null ? '—' : s.f(p) + m.u}`).join('<br>');
    tip.hidden = false; const ancho = tip.offsetWidth; tip.style.left = Math.min(Math.max(0, S.metGeo.X(p.t) + 12), r.width - ancho - 4) + 'px'; dibujarMet(mejor);
  });
  cv.addEventListener('mouseleave', () => { tip.hidden = true; dibujarMet(); });
})();

/* ---------- estado principal ---------- */
const FASE = {
  encendido: ['ok', 'En línea'], arrancando: ['info', 'Arrancando…'], cuenta_atras: ['warn', 'Cuenta atrás'], apagando: ['warn', 'Apagando…'],
  apagado: ['bad', 'Apagado'], cerrado: ['info', 'Cerrado por horario']
};
function activoDesde(h) {
  let ini = null; for (let i = h.length - 1; i >= 0; i--) { if (h[i].up === 1) ini = h[i].ts; else break; }
  return ini;
}
function renderTop(d) {
  const c = d.control, a = d.actual || {}, fase = c.fase;
  let [tono, texto] = FASE[fase] || ['mute', fase];
  if (fase === 'encendido') texto += ' · ' + (a.jugadores ?? 0) + ' jugando';
  if (fase === 'cuenta_atras' && c.cuenta) texto = ({ apagar: 'Apagado', reiniciar: 'Reinicio', cerrar: 'Cierre' }[c.cuenta.tipo]) + ' en ' + fmtCuenta(c.cuenta.restante);
  if (fase === 'apagado' && c.caida_inesperada) { tono = 'bad'; texto = 'Caído · ' + c.caida_inesperada; }
  $('#statusChip').dataset.tone = tono; $('#statusText').textContent = texto;
  document.title = ({ bad: '🔴 ', warn: '🟡 ', info: '🔵 ', ok: '🟢 ' }[tono] || '') + 'Otero Realm · Panel';
  const main = $('#btnPowerMain'), label = $('#btnPowerLabel'), p = $('#power');
  main.disabled = false; p.dataset.tone = '';
  if (fase === 'apagado' || fase === 'cerrado') { label.textContent = 'Encender'; main.dataset.p = 'iniciar'; }
  else if (fase === 'encendido') { label.textContent = 'Apagar…'; main.dataset.p = 'apagar'; }
  else if (fase === 'cuenta_atras') { label.textContent = 'Cancelar cuenta atrás'; main.dataset.p = 'cancelar'; p.dataset.tone = 'bad'; }
  else { label.textContent = fase === 'arrancando' ? 'Arrancando…' : 'Apagando…'; main.dataset.p = ''; main.disabled = true; }
  const cx = d.conexion || {};
  const java = cx.playit_java, voz = cx.playit_voz;
  for (const [id, v] of [['addrJava', java], ['addrVoz', voz]]) { const b = $('#' + id); b.hidden = !v; if (v) { b.dataset.copy = v; $('span', b).textContent = (id === 'addrVoz' ? 'voz · ' : '') + v; } }
}
function renderBanner(d) {
  const c = d.control, a = d.actual || {}, s = a.sys || {}, el = $('#banner'); let tono, html, clave;
  const acc = (txt, p, cls = 'soft') => `<button class="btn ${cls} sm" data-p="${p}">${txt}</button>`;
  if (c.cuenta) {
    const t = { apagar: 'se apagará', reiniciar: 'se reiniciará', cerrar: 'se cerrará' }[c.cuenta.tipo];
    tono = 'warn'; clave = 'cuenta-' + c.cuenta.tipo;
    html = `<div class="b-text"><b>El servidor ${t}</b><span class="muted">${esc(c.cuenta.motivo || 'Los jugadores ya recibieron aviso en pantalla')}${c.cuenta.regreso ? ' · vuelve ' + esc(c.cuenta.regreso) : ''}</span></div>
      <div class="b-count" id="bCount">${fmtCuenta(c.cuenta.restante)}</div><div class="b-actions">${acc('Posponer 10 min', 'posponer')}${acc('Cancelar', 'cancelar', 'primary')}</div>`;
  } else if (c.caida_inesperada) {
    tono = 'bad'; clave = 'caida'; html = `<div class="b-text"><b>El servidor se cayó a las ${esc(c.caida_inesperada)}</b><span class="muted">Dejó de responder sin que lo apagaras. ${s.free !== undefined && s.free < 1 ? 'La PC se quedó sin memoria libre. ' : ''}Revisa el Registro.</span></div><div class="b-actions">${acc('Encender', 'iniciar', 'primary')}</div>`;
  } else if (c.fase === 'cerrado') {
    tono = 'info'; clave = 'cerrado'; html = `<div class="b-text"><b>Cerrado por horario</b><span class="muted">${esc(c.motivo_cierre)} · abre ${esc(fmtFecha(c.proximo_cambio))}. Los jugadores ven el aviso "Cerrado" en la lista de servidores.</span></div><div class="b-actions">${acc('Encender de todos modos', 'iniciar')}</div>`;
  } else if (c.fase === 'apagado') {
    tono = 'warn'; clave = 'apagado'; html = `<div class="b-text"><b>Servidor apagado</b><span class="muted">${c.retencion ? 'Lo apagaste a mano: el horario no lo volverá a encender solo.' : 'Los jugadores ven el aviso de "apagado".'}</span></div><div class="b-actions">${acc('Encender', 'iniciar', 'primary')}</div>`;
  } else if (c.fase === 'arrancando') {
    tono = 'info'; clave = 'arrancando'; html = `<div class="b-text"><b>Arrancando el servidor…</b><span class="muted">Carga ~270 mods: tarda de 1 a 3 minutos en esta PC.</span></div>`;
  } else if (a.consola_ms > 500 || a.lag_10min >= 3) {
    tono = 'warn'; clave = 'sobrecarga'; html = `<div class="b-text"><b>Servidor sobrecargado</b><span class="muted">${a.consola_ms ? 'La consola tarda ' + fmtMs(a.consola_ms) + '. ' : ''}${a.lag_10min} retraso(s) en 10 min${s.free !== undefined && s.free < 1 ? ' · casi sin RAM libre en la PC' : ''}${s.load > 90 ? ' · CPU de la PC al ' + Math.round(s.load) + '%' : ''}.</span></div>`;
  }
  if (!html) { el.hidden = true; S.ultimaClave = ''; return; }
  el.hidden = false; el.dataset.tone = tono; el.innerHTML = html;
  if (clave !== S.ultimaClave) {
    S.ultimaClave = clave;
    const tit = { caida: 'Servidor caído', apagado: 'Servidor apagado', cerrado: 'Servidor cerrado por horario', sobrecarga: 'Servidor sobrecargado', arrancando: 'Servidor arrancando' }[clave] || 'Cuenta atrás de apagado';
    if (clave !== 'arrancando') alertar(clave, 'Otero Realm: ' + tit, el.textContent.replace(/\s+/g, ' ').trim().slice(0, 160), tono);
  }
}

/* ---------- Inicio ---------- */
function tile(id, valor, tono, serie, color, max) {
  const t = $('#' + id); t.dataset.tone = tono || ''; $('.num', t).textContent = valor; lineas($('.spark', t), [{ data: serie, color }], max, false);
}
function renderInicio(d) {
  const c = d.control, a = d.actual || {}, s = a.sys || {}, h = d.historial || [];
  const titulos = { encendido: 'En línea', arrancando: 'Arrancando', cuenta_atras: 'Apagado programado', apagando: 'Apagando', apagado: 'Apagado', cerrado: 'Cerrado por horario' };
  $('#heroTitle').textContent = titulos[c.fase] || c.fase;
  const desde = c.fase === 'encendido' ? activoDesde(h) : null;
  $('#heroSub').textContent = c.fase === 'encendido'
    ? `Minecraft ${a.version || ''} · ${a.jugadores ?? 0} de ${a.max ?? '—'} jugadores${desde ? ' · activo desde las ' + new Date(desde * 1000).toLocaleTimeString('es-MX', { hour: '2-digit', minute: '2-digit' }) : ''}`
    : (c.fase === 'cerrado' ? c.motivo_cierre : 'Usa el botón de energía para encenderlo');
  const pct = a.max ? Math.min(100, 100 * (a.jugadores || 0) / a.max) : 0;
  $('#ringPlayers').style.setProperty('--v', pct); $('#ringNum').textContent = a.jugadores ?? 0; $('#ringMax').textContent = '/' + (a.max ?? 0);
  const lag = h.map(x => x.consola_ms), ping = h.map(x => x.ping_ms), cpu = h.map(x => x.sys && x.sys.cpu_pct), ram = h.map(x => x.sys && x.sys.free != null ? x.sys.free : null);
  const cl = (v, w, b) => v == null ? '' : v > b ? 'bad' : v > w ? 'warn' : 'ok';
  tile('tileLag', fmtMs(a.consola_ms), cl(a.consola_ms, 150, 500), lag, css('--warn'), niceMax(Math.max(...lag.filter(v => v != null), 10)));
  tile('tilePing', fmtMs(a.ping_ms), cl(a.ping_ms, 60, 150), ping, css('--brand-b'), niceMax(Math.max(...ping.filter(v => v != null), 10)));
  tile('tileCpu', s.cpu_pct == null ? '—' : s.cpu_pct + ' %', cl(s.cpu_pct, 70, 90), cpu, css('--brand-a'), 100);
  tile('tileRam', s.free == null ? '—' : s.free + ' GB', s.free == null ? '' : s.free < .5 ? 'bad' : s.free < 1.5 ? 'warn' : 'ok', ram, css('--info'), niceMax(s.total || 16));
  lineas($('#cvLat'), [{ data: ping, color: css('--brand-b') }, { data: lag, color: css('--warn') }], niceMax(Math.max(...[...ping, ...lag].filter(v => v != null), 10)), true);
  // próximo evento
  const t = $('#nextTitle'), sub = $('#nextSub'), cnt = $('#nextCount');
  if (c.cuenta) { t.textContent = ({ apagar: 'Apagado', reiniciar: 'Reinicio', cerrar: 'Cierre' }[c.cuenta.tipo]) + ' en curso'; sub.textContent = c.cuenta.motivo || 'Con aviso a los jugadores'; cnt.hidden = false; cnt.textContent = fmtCuenta(c.cuenta.restante); }
  else if (c.horario_activo && c.proximo_cambio) { const abre = !c.deseado_abierto; t.textContent = abre ? 'Abre el servidor' : 'Cierra el servidor'; sub.textContent = fmtFecha(c.proximo_cambio); cnt.hidden = false; cnt.textContent = fmtDur((new Date(c.proximo_cambio) - Date.now()) / 1000); }
  else { t.textContent = c.horario_activo ? 'Abierto sin cambios próximos' : 'Horario automático apagado'; sub.textContent = c.horario_activo ? 'No hay cierres en las próximas semanas.' : 'Actívalo en la sección Horario.'; cnt.hidden = true; }
  // recomendaciones
  const tips = [];
  if (s.free !== undefined && s.free < 1) tips.push(['alert', `Solo quedan ${s.free} GB de RAM libre en la PC. Cierra Chrome u otros programas, o baja RAM_MAX.`]);
  if (s.load > 90) tips.push(['alert', `La CPU de la PC está al ${Math.round(s.load)} %. Servidor y juego compiten: para jugar con fluidez usa la laptop como servidor.`]);
  if (a.consola_ms > 150) tips.push(['alert', `El servidor responde lento (${fmtMs(a.consola_ms)}). Baja VIEW_DISTANCE/SIMULATION_DISTANCE o pre-genera el mapa con Chunky.`]);
  if (a.errores > 0) tips.push(['alert', `${a.errores} error(es) en el registro desde el arranque: mira la sección Registro.`]);
  const rb = d.respaldo; if (rb && !rb.ultimo) tips.push(['alert', 'Todavía no hay ningún respaldo del mundo. Pulsa Respaldos → Respaldar ahora.']); else if (rb && rb.ultimo && Date.now() / 1000 - rb.ultimo > 86400 && (a.jugadores || rb.actividad_min > 5)) tips.push(['alert', 'El último respaldo tiene más de 24 h y ha habido actividad.']);
  if (rb && rb.nube && !rb.llave_propia) tips.push(['alert', 'Pendiente: crear tu propia llave de Google (client_id) para rclone. La llave compartida se retira en 2026 y entonces los respaldos dejarían de subirse a Drive (los locales siguen). Es gratis, ~10 min: docs/GUIA-SERVIDOR.md, sección 6.']);
  const pg = d.pregen;
  if (pg && pg.estado === 'desactualizada') tips.push(['alert', `La pre-generación (radio ${pg.radio}, ${pg.fecha}) quedó desactualizada: los mods cambiaron y el terreno ya generado no los incluye.`]);
  else if (pg && pg.estado === 'sin') tips.push(['clock', pg.candado_cerrado ? 'El mundo aún no está pre-generado: con el modpack ya cerrado, ejecuta PREGENERAR.bat de noche.' : 'Candado de pre-generación cerrado: aún cambias mods. Cuando quede definitivo pon MODPACK_CERRADO=true en config.env.']);
  if (!c.horario_activo) tips.push(['clock', 'El horario automático está apagado: el servidor solo cambia cuando tú lo pides.']);
  $('#tips').innerHTML = tips.length ? tips.map(([i, t]) => `<li>${ico(i)}<span>${esc(t)}</span></li>`).join('') : `<li class="good">${ico('check')}<span>Todo en orden, sin recomendaciones.</span></li>`;
  $('#feed').innerHTML = (d.eventos || []).slice().reverse().map(e => `<li><time>${esc(e.t)}</time><span class="tag ${esc(e.n)}">${esc(e.n)}</span><span>${esc(e.m)}</span></li>`).join('') || '<li><span></span><span></span><span class="muted">Sin actividad todavía.</span></li>';
  pintarTimeline(); cargarMetricas();
}
async function pintarTimeline() {
  if (Date.now() - S.dispT > 60000) { const r = await api('/api/disponibilidad'); if (r && r.buckets) { S.disp = r.buckets; S.dispT = Date.now(); } }
  const tl = $('#timeline'); if (!S.disp) return;
  if (!tl.children.length) tl.innerHTML = '<i></i>'.repeat(96);
  [...tl.children].forEach((el, i) => { const v = S.disp[i]; el.className = v === 1 ? 'up' : v === 0 ? 'down' : ''; });
}

/* ---------- energía ---------- */
async function poder(body, okMsg) {
  const r = await api('/api/poder', body); toast(r.salida || okMsg || 'Hecho', !r.ok); S.dispT = 0; setTimeout(tick, 500); return r;
}
let dpModo = 'apagar', dpDur = 3600;
function abrirPoder(modo) {
  dpModo = modo; const d = $('#dlgPoder');
  $('#dpTitle').textContent = { apagar: 'Apagar el servidor', reiniciar: 'Reiniciar el servidor', cerrar: 'Cerrar por un tiempo' }[modo];
  $('#dpHelp').textContent = { apagar: 'Se apaga y se queda apagado hasta que lo enciendas.', reiniciar: 'Se apaga y vuelve a encender solo (1–3 min).', cerrar: 'Se apaga y los jugadores ven "Cerrado" con la hora de regreso; abre solo al terminar.' }[modo];
  $('#dpFor').hidden = modo !== 'cerrar'; $('#dpOk').textContent = modo === 'cerrar' ? 'Cerrar el servidor' : 'Confirmar';
  $$('#dpDur button').forEach(b => b.classList.toggle('on', +b.dataset.s === dpDur));
  d.showModal();
}
$('#dpDur').addEventListener('click', e => { const b = e.target.closest('button'); if (!b) return; dpDur = +b.dataset.s; $$('#dpDur button').forEach(x => x.classList.toggle('on', x === b)); });
$('#dpCancel').onclick = () => $('#dlgPoder').close();
$('#dpForm').addEventListener('submit', async e => {
  e.preventDefault();
  const v = new FormData($('#dpForm')).get('cuando'); const seg = v === 'custom' ? Math.max(1, +$('#dpCustom').value || 1) * 60 : +v;
  const motivo = $('#dpWhy').value.trim(); $('#dlgPoder').close();
  if (dpModo === 'cerrar') await poder({ accion: 'cerrar_por', duracion: dpDur, segundos: seg || 60, motivo }, 'Cierre programado');
  else await poder({ accion: dpModo, segundos: seg, motivo });
});
async function accionPoder(p) {
  $('#powerMenu').hidden = true; $('#btnPowerMenu').setAttribute('aria-expanded', 'false');
  if (p === 'iniciar') return poder({ accion: 'iniciar' });
  if (p === 'cancelar') return poder({ accion: 'cancelar' });
  if (p === 'posponer') return poder({ accion: 'posponer', segundos: 600 });
  if (p === 'apagar' || p === 'reiniciar' || p === 'cerrar') return abrirPoder(p);
  if (p === 'apagar-ahora' && await confirmar('Se expulsa a todos los jugadores y el servidor se apaga (el mundo se guarda).', 'Apagar ahora')) return poder({ accion: 'apagar', segundos: 0 });
  if (p === 'reiniciar-ahora' && await confirmar('Se expulsa a todos los jugadores y el servidor se reinicia (1–3 min).', 'Reiniciar ahora')) return poder({ accion: 'reiniciar', segundos: 0 });
  if (p === 'forzar' && await confirmar('Termina el proceso de Java a la fuerza SIN guardar. Úsalo solo si el servidor está congelado: puedes perder los últimos minutos del mundo.', 'Forzar cierre')) return poder({ accion: 'forzar' });
}
$('#btnPowerMain').onclick = () => { const p = $('#btnPowerMain').dataset.p; if (p) accionPoder(p); };
$('#btnPowerMenu').onclick = e => { e.stopPropagation(); const m = $('#powerMenu'); m.hidden = !m.hidden; e.currentTarget.setAttribute('aria-expanded', String(!m.hidden)); };
document.addEventListener('click', e => { if (!e.target.closest('#power')) { $('#powerMenu').hidden = true; $('#btnPowerMenu').setAttribute('aria-expanded', 'false'); } });
$('#powerMenu').addEventListener('click', e => { const b = e.target.closest('[data-p]'); if (b) accionPoder(b.dataset.p); });
$('#banner').addEventListener('click', e => { const b = e.target.closest('[data-p]'); if (b) accionPoder(b.dataset.p); });

/* ---------- acciones genéricas (data-a) ---------- */
async function accion(a, j, v, extra) {
  const r = await api('/api/accion', { accion: a, jugador: j, valor: v, extra }); toast(r.salida || (r.ok ? 'Hecho' : 'Error'), !r.ok);
  if (S.view === 'conexion') $('#cxOut').textContent = r.salida || ''; setTimeout(cargarVista, 600); return r;
}
document.addEventListener('click', async e => {
  const go = e.target.closest('[data-go]'); if (go) return ir(go.dataset.go);
  const cp = e.target.closest('[data-copy]'); if (cp && cp.dataset.copy) { try { await navigator.clipboard.writeText(cp.dataset.copy); toast('Copiado: ' + cp.dataset.copy); } catch (x) { toast('No se pudo copiar', true); } return; }
  const b = e.target.closest('[data-a]'); if (!b) return;
  if (b.dataset.confirm && !await confirmar(b.dataset.confirm)) return;
  accion(b.dataset.a, b.dataset.j, b.dataset.v, b.dataset.x);
});

/* ---------- Jugadores ---------- */
const MODOS = [['survival', 'Superviv.'], ['creative', 'Creativo'], ['adventure', 'Aventura'], ['spectator', 'Espectador']];
function pcard(n, ops) {
  const e = esc(n), b = (a, t, extra = '') => `<button class="btn soft sm ${extra}" data-a="${a}" data-j="${e}">${t}</button>`;
  return `<div class="pcard" data-n="${e}"><div class="p-head"><div class="avatar">${esc(n[0].toUpperCase())}</div><b>${e}</b>${ops.includes(n) ? '<span class="badge">OP</span>' : ''}</div>
    <div class="seg" role="group" aria-label="Modo de juego">${MODOS.map(([m, t]) => `<button data-a="gamemode" data-j="${e}" data-v="${m}">${t}</button>`).join('')}</div>
    <div class="p-actions">${b('heal', 'Curar')}${b('feed', 'Alimentar')}${b('equipo_unir', 'Al equipo')}</div>
    <details><summary class="muted small">Más acciones</summary>
      <div class="stack"><div class="inline"><input data-f="tp" placeholder="TP hacia jugador" maxlength="32"><button class="btn soft sm" data-do="tp">TP</button></div>
      <div class="inline"><input data-f="item" placeholder="minecraft:diamond" maxlength="80"><input data-f="cant" type="number" min="1" max="6400" value="1"><button class="btn soft sm" data-do="give">Dar</button></div>
      <div class="inline"><input data-f="msg" placeholder="Mensaje privado" maxlength="200"><button class="btn soft sm" data-do="tell">Enviar</button></div>
      <div class="inline"><input data-f="why" placeholder="Motivo (expulsar/banear)" maxlength="80"><button class="btn soft sm danger" data-do="kick">Expulsar</button><button class="btn soft sm danger" data-do="ban">Banear</button></div>
      <div class="p-actions">${b('op', 'Dar OP')}${b('deop', 'Quitar OP', 'danger')}${b('clear', 'Vaciar inventario', 'danger')}${b('kill', 'Matar', 'danger')}</div></div></details></div>`;
}
document.addEventListener('click', async e => {
  const b = e.target.closest('[data-do]'); if (!b) return; const c = b.closest('.pcard'), n = c.dataset.n, f = k => $(`[data-f="${k}"]`, c).value.trim();
  const k = b.dataset.do;
  if (k === 'tp') return accion('tp', n, f('tp'));
  if (k === 'give') return accion('give', n, f('item'), f('cant'));
  if (k === 'tell') return accion('tell', n, f('msg'));
  if ((k === 'kick' || k === 'ban') && await confirmar(`${k === 'kick' ? 'Expulsar' : 'Banear'} a ${n}?`)) return accion(k, n, '', f('why'));
});
document.addEventListener('click', async e => {   // confirmaciones de acciones peligrosas de jugador
  const b = e.target.closest('.pcard [data-a]'); if (!b || !['deop', 'clear', 'kill'].includes(b.dataset.a) || b.dataset.ok) return;
  e.stopImmediatePropagation(); if (await confirmar(`${b.textContent.trim()} a ${b.dataset.j}?`)) accion(b.dataset.a, b.dataset.j);
}, true);
function lista(id, arr, a, txt, cls) {
  $(id).innerHTML = arr.length ? arr.map(n => `<li><span>${esc(n)}</span><button class="btn soft sm ${cls || ''}" data-a="${a}" data-j="${esc(n)}">${txt}</button></li>`).join('') : '<li class="muted">Vacío</li>';
}
async function jugadores() {
  const d = await api('/api/jugadores'); S.jug = d;
  // solo se tocan las tarjetas que cambian: rehacerlas todas cerraba "Más acciones" y borraba lo escrito
  const caja = $('#online'), clave = n => n + (d.ops.includes(n) ? '|op' : ''), hay = new Map([...caja.children].filter(c => c.dataset.k).map(c => [c.dataset.k, c]));
  if (!d.online.length) caja.innerHTML = '<p class="muted">Nadie conectado ahora.</p>';
  else {
    const van = new Set(d.online.map(clave)); [...caja.children].forEach(c => { if (!van.has(c.dataset.k)) c.remove(); });
    d.online.forEach(n => { if (hay.has(clave(n))) return; const t = document.createElement('template'); t.innerHTML = pcard(n, d.ops); t.content.firstElementChild.dataset.k = clave(n); caja.append(t.content); });
  }
  lista('#wlList', d.whitelist, 'wl_rem', 'Quitar', 'danger'); lista('#opsList', d.ops, 'deop', 'Quitar OP'); lista('#banList', d.baneados, 'pardon', 'Perdonar');
}
$('#wlForm').addEventListener('submit', e => { e.preventDefault(); const n = $('#wlName').value.trim(); if (n) { accion('wl_add', n); $('#wlName').value = ''; } });
$('#teamBtn').onclick = () => accion('equipo_crear');

/* ---------- Mundo ---------- */
const REGLAS = [['keepInventory', 'Conservar inventario al morir'], ['mobGriefing', 'Mobs destruyen bloques'], ['doDaylightCycle', 'Ciclo día/noche'], ['doWeatherCycle', 'Cambio de clima'],
  ['doMobSpawning', 'Aparición de mobs'], ['doFireTick', 'Propagación del fuego'], ['doInsomnia', 'Phantoms'], ['fallDamage', 'Daño por caída'], ['doImmediateRespawn', 'Reaparición inmediata'], ['showDeathMessages', 'Mensajes de muerte']];
$('#rules').innerHTML = REGLAS.map(([r, t]) => `<div class="rule"><span>${t}</span><div class="seg"><button data-a="gamerule" data-v="${r}" data-x="true">Sí</button><button data-a="gamerule" data-v="${r}" data-x="false">No</button></div></div>`).join('');
$('#sayForm').addEventListener('submit', e => { e.preventDefault(); const t = $('#sayText').value.trim(); if (t) { accion('say', '', t); $('#sayText').value = ''; } });

/* ---------- Horario ---------- */
const OPC_AVISOS = [[1800, '30 min'], [900, '15 min'], [600, '10 min'], [300, '5 min'], [120, '2 min'], [60, '1 min'], [30, '30 s'], [10, '10 s'], [5, '5 s'], [4, '4'], [3, '3'], [2, '2'], [1, '1']];
let sem = [], cierres = [], avisosSel = new Set();
function rangosAGrid(r) { const row = new Array(48).fill(false); (r || []).forEach(([a, b]) => { const ia = hm(a) / 30, ib = hm(b) / 30; for (let i = ia; i < ib; i++) row[i] = true; }); return row; }
const hm = t => { const [h, m] = t.split(':'); return +h * 60 + +m; };
const mh = m => (m >= 1440 ? '24:00' : pad(Math.floor(m / 60)) + ':' + pad(m % 60));
function gridARangos(row) { const out = []; let ini = null; row.forEach((v, i) => { if (v && ini === null) ini = i; if ((!v || i === 47) && ini !== null) { const fin = v && i === 47 ? 48 : i; out.push([mh(ini * 30), mh(fin * 30)]); ini = null; } }); return out; }
function construirGrid() {
  $('#gridHours').innerHTML = '<span></span>' + Array.from({ length: 24 }, (_, h) => `<span>${h % 3 === 0 ? pad(h) : ''}</span>`).join('');
  $('#grid').innerHTML = sem.map((row, d) => `<div class="wk-row"><b>${DIAS[d]}</b>${row.map((on, i) => `<div class="cell${on ? ' on' : ''}" data-d="${d}" data-i="${i}" title="${DIAS[d]} ${mh(i * 30)}"></div>`).join('')}</div>`).join('');
}
let pintando = null;
$('#grid').addEventListener('pointerdown', e => { const c = e.target.closest('.cell'); if (!c) return; pintando = !sem[+c.dataset.d][+c.dataset.i]; pintar(c); e.preventDefault(); });
$('#grid').addEventListener('pointermove', e => { if (pintando === null) return; const c = document.elementFromPoint(e.clientX, e.clientY); if (c && c.classList && c.classList.contains('cell')) pintar(c); });
addEventListener('pointerup', () => { pintando = null; });
function pintar(c) { const d = +c.dataset.d, i = +c.dataset.i; sem[d][i] = pintando; c.classList.toggle('on', pintando); }
$$('[data-preset]').forEach(b => b.onclick = () => {
  const p = b.dataset.preset;
  sem = sem.map((_, d) => new Array(48).fill(0).map((__, i) => p === 'todo' ? true : p === 'nada' ? false : p === 'noches' ? i >= 32 : p === 'finde' ? d >= 5 : false));
  construirGrid();
});
function pintarCierres() {
  $('#cierres').innerHTML = cierres.length ? cierres.map((c, i) => `<li><div><b>${esc(c.motivo || 'Cierre')}</b><small>${esc(fmtFecha(c.desde))} → ${esc(fmtFecha(c.hasta))}</small></div><button class="btn ghost sm" data-del="${i}" aria-label="Quitar cierre">${ico('trash')}</button></li>`).join('') : '<li class="muted">Sin cierres programados.</li>';
}
$('#cierres').addEventListener('click', e => { const b = e.target.closest('[data-del]'); if (b) { cierres.splice(+b.dataset.del, 1); pintarCierres(); } });
$('#ciForm').addEventListener('submit', e => {
  e.preventDefault(); const d = $('#ciDesde').value, h = $('#ciHasta').value;
  if (!d || !h || new Date(h) <= new Date(d)) return toast('La fecha de fin debe ser posterior al inicio', true);
  cierres.push({ desde: d, hasta: h, motivo: $('#ciMotivo').value.trim() }); $('#ciMotivo').value = ''; pintarCierres(); toast('Cierre agregado: recuerda Guardar horario');
});
$('#avisos').addEventListener('click', e => { const b = e.target.closest('[data-s]'); if (!b) return; const s = +b.dataset.s; avisosSel.has(s) ? avisosSel.delete(s) : avisosSel.add(s); b.classList.toggle('on'); });
$('#closeFor').addEventListener('click', async e => {
  const b = e.target.closest('[data-s]'); if (!b) return; const lead = +$('#closeLead').value;
  if (await confirmar(`Se avisará a los jugadores y el servidor se cerrará por ${fmtDur(+b.dataset.s)} (aviso previo: ${fmtDur(lead)}). Después abre solo.`, 'Cerrar')) {
    await poder({ accion: 'cerrar_por', duracion: +b.dataset.s, segundos: lead, motivo: $('#closeWhy').value.trim() }); cargarHorario();
  }
});
async function cargarHorario() {
  const h = await api('/api/horario'); S.hor = h;
  $('#schActive').checked = !!h.activo; $('#schWeekly').checked = h.semanal_activo !== false;
  sem = Array.from({ length: 7 }, (_, d) => rangosAGrid(h.semanal[String(d)])); construirGrid();
  cierres = (h.cierres || []).map(c => ({ ...c })); pintarCierres();
  avisosSel = new Set(h.avisos || []); $('#avisos').innerHTML = OPC_AVISOS.map(([s, t]) => `<button class="toggle-chip${avisosSel.has(s) ? ' on' : ''}" data-s="${s}">${t}</button>`).join('');
  $('#rdActivo').checked = !!(h.reinicio_diario || {}).activo; $('#rdHora').value = (h.reinicio_diario || {}).hora || '05:00'; $('#respAntes').checked = !!h.respaldo_antes;
}
$('#schSave').onclick = async () => {
  const body = { activo: $('#schActive').checked, semanal_activo: $('#schWeekly').checked, semanal: Object.fromEntries(sem.map((r, d) => [String(d), gridARangos(r)])),
    cierres, reinicio_diario: { activo: $('#rdActivo').checked, hora: $('#rdHora').value || '05:00' }, avisos: [...avisosSel].sort((a, b) => b - a), respaldo_antes: $('#respAntes').checked };
  const r = await api('/api/horario', body); toast(r.ok ? 'Horario guardado' : r.salida, !r.ok); $('#schInfo').textContent = r.ok ? 'Guardado a las ' + new Date().toLocaleTimeString('es-MX') : r.salida; setTimeout(tick, 400);
};

/* ---------- Servidor: consola + registro en un solo lugar ---------- */
const CMDS = ['help', 'list', 'say ', 'tp ', 'give ', 'gamemode creative ', 'gamemode survival ', 'time set day', 'time set night', 'weather clear', 'difficulty normal', 'whitelist add ', 'whitelist remove ', 'whitelist reload', 'op ', 'deop ', 'kick ', 'ban ', 'pardon ', 'save-all flush', 'effect give ', 'summon minecraft:lightning_bolt ~ ~ ~', 'team list', 'chunky progress', 'spark tps', 'seed', 'locate structure '];
$('#cmdList').innerHTML = CMDS.map(c => `<option value="${esc(c)}">`).join('');
const hist = []; let hi = 0, logF = '', cmdLines = [];
const nivel = l => /\/ERROR\]|Exception|Caused by/.test(l) ? 'l-err' : /\/WARN\]|Can't keep up/.test(l) ? 'l-warn' : /joined the game|left the game|logged in/.test(l) ? 'l-join' : '';
async function cargarLog() {
  const d = await api('/api/log?n=300&f=' + encodeURIComponent(logF)); if (!d.lineas) return; const q = norm($('#logSearch').value);
  const ls = (q ? d.lineas.filter(l => norm(l).includes(q)) : d.lineas).map(l => `<span class="${nivel(l)}">${esc(l)}</span>`);
  const p = $('#logOut'), abajo = p.scrollTop + p.clientHeight >= p.scrollHeight - 40;
  p.innerHTML = ls.concat(cmdLines).join('\n') || 'Sin líneas.'; if (abajo) p.scrollTop = p.scrollHeight;
}
$('#cmdForm').addEventListener('submit', async e => {
  e.preventDefault(); const c = $('#cmd').value.trim(); if (!c) return; hist.push(c); hi = hist.length; $('#cmd').value = '';
  const hora = new Date().toLocaleTimeString('es-MX');
  cmdLines.push(`<span class="l-cmd">[${hora}] &gt; ${esc(c)}</span>`); cmdLines = cmdLines.slice(-40); await cargarLog();
  const r = await api('/api/cmd', { cmd: c });
  cmdLines.push(`<span class="l-out">${esc(r.salida || '(sin respuesta)')}${r.ms ? ` <i>(${r.ms} ms)</i>` : ''}</span>`); cmdLines = cmdLines.slice(-40); await cargarLog();
  const p = $('#logOut'); p.scrollTop = p.scrollHeight;
});
$('#cmd').addEventListener('keydown', e => {
  if (e.key === 'ArrowUp' && hi > 0) { $('#cmd').value = hist[--hi]; e.preventDefault(); }
  else if (e.key === 'ArrowDown') { hi = Math.min(hist.length, hi + 1); $('#cmd').value = hist[hi] || ''; }
});
$('#logFilters').addEventListener('click', e => { const b = e.target.closest('button'); if (!b) return; logF = b.dataset.f; $$('#logFilters button').forEach(x => x.classList.toggle('on', x === b)); cargarLog(); });
$('#logSearch').addEventListener('input', cargarLog);
setInterval(() => { if (S.view === 'servidor' && $('#logLive').checked && document.visibilityState === 'visible') cargarLog(); }, 3000);

/* ---------- Respaldos ---------- */
const fmtBytes = b => b > 1073741824 ? (b / 1073741824).toFixed(2) + ' GB' : (b / 1048576).toFixed(1) + ' MB';
const hace = ts => { if (!ts) return 'nunca'; const s = Date.now() / 1000 - ts; return s < 90 ? 'hace un momento' : 'hace ' + fmtDur(s); };
async function respaldos() {
  const d = await api('/api/respaldos'); if (!d.cfg) return; S.resp = d; const c = d.cfg;
  $('#rbTitle').textContent = d.ocupado ? 'Respaldando…' : (d.ultimo ? 'Último respaldo ' + hace(d.ultimo) : 'Aún no hay respaldos');
  $('#rbSub').textContent = `Actividad desde entonces: ${d.actividad_min} de ${c.umbral_jugador_min} jugador-minutos`;
  $('#rbMeter').style.width = Math.min(100, 100 * d.actividad_min / c.umbral_jugador_min) + '%';
  $('#rbWhy').textContent = c.auto ? 'Decisión actual: ' + (d.razon || 'evaluando…') : 'El respaldo automático está apagado.';
  $('#rbResult').textContent = d.resultado || ''; $('#rbNow').disabled = $('#rbFull').disabled = !!d.ocupado;
  $('#rbSize').textContent = fmtBytes(d.bytes); $('#rbDisk').textContent = d.libre_gb != null ? `Libre en el disco: ${d.libre_gb} GB` : '';
  $('#rbCount').textContent = d.puntos.length + ' punto(s) · tope ' + c.max_gb + ' GB · se conservan ' + c.conservar_dias + ' días';
  if (!S.rcEdit) { $('#rcAuto').checked = c.auto; $('#rcVacio').checked = c.al_vaciarse; $('#rcAvisar').checked = c.avisar !== false; $('#rcUmbral').value = c.umbral_jugador_min; $('#rcMin').value = c.min_minutos; $('#rcMax').value = c.max_horas; $('#rcFull').value = c.completo_cada_dias; $('#rcDias').value = c.conservar_dias; $('#rcGb').value = c.max_gb; }
  const n = d.nube || {}, li = (ok, t) => `<li${ok ? ' class="good"' : ''}>${ico(ok ? 'check' : 'alert')}<span>${esc(t)}</span></li>`;
  if (!S.nubeEdit) { $('#rcNube').checked = !!c.nube; $('#rcNubeDias').value = c.nube_dias; $('#rcNubeGb').value = c.nube_max_gb; }
  $('#nubeEstado').innerHTML = (!n.disponible ? li(false, 'rclone no está configurado con Google Drive (carpeta servidor/_rclone).') : '')
    + (n.subiendo ? li(false, 'Subiendo a Google Drive…') : '')
    + (n.disponible ? li(true, `${n.archivos} respaldo(s) en ${n.destino} · ${fmtBytes(n.bytes)}${n.ultimo ? ' · última revisión ' + hace(n.ultimo) : ''}`) : '')
    + (n.resultado ? li(!/ERROR/.test(n.resultado), n.resultado) : '');
  $('#nubeAhora').disabled = !n.disponible || !!n.subiendo;
  $('#rbList').innerHTML = d.puntos.length ? d.puntos.map(r => `<li><div class="meta"><b>${esc(new Date(r.ts * 1000).toLocaleString('es-MX', { weekday: 'short', day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' }))}<span class="kind ${r.tipo}">${r.tipo}</span></b>
    <small>${fmtBytes(r.bytes)} · ${r.archivos} archivos · ${esc(r.motivo)}</small></div><button class="btn soft sm" data-rest="${esc(r.id)}">Restaurar</button></li>`).join('') : '<li class="muted">Todavía no hay puntos.</li>';
}
$('#v-respaldos').addEventListener('input', e => { if (e.target.closest('.card.s6')) S.rcEdit = true; });
$('#nubeCard').addEventListener('input', () => { S.nubeEdit = true; });
$('#nubeGuardar').onclick = async () => {
  const r = await api('/api/respaldos', { accion: 'config', cfg: { nube: $('#rcNube').checked, nube_dias: +$('#rcNubeDias').value, nube_max_gb: +$('#rcNubeGb').value } });
  toast(r.ok ? 'Copia en Google Drive guardada' : r.salida, !r.ok); S.nubeEdit = false; respaldos();
};
$('#nubeAhora').onclick = async () => { const r = await api('/api/respaldos', { accion: 'nube' }); toast(r.salida, !r.ok); setTimeout(respaldos, 1500); };
$('#rbNow').onclick = async () => { const r = await api('/api/respaldos', { accion: 'ahora' }); toast(r.salida, !r.ok); setTimeout(respaldos, 800); };
$('#rbFull').onclick = async () => { const r = await api('/api/respaldos', { accion: 'completo' }); toast(r.salida, !r.ok); setTimeout(respaldos, 800); };
$('#rcSave').onclick = async () => {
  const cfg = { auto: $('#rcAuto').checked, al_vaciarse: $('#rcVacio').checked, avisar: $('#rcAvisar').checked, umbral_jugador_min: +$('#rcUmbral').value, min_minutos: +$('#rcMin').value, max_horas: +$('#rcMax').value, completo_cada_dias: +$('#rcFull').value, conservar_dias: +$('#rcDias').value, max_gb: +$('#rcGb').value };
  const r = await api('/api/respaldos', { accion: 'config', cfg }); toast(r.salida || 'Guardado', !r.ok); S.rcEdit = false; respaldos();
};
$('#rbList').addEventListener('click', async e => {
  const b = e.target.closest('[data-rest]'); if (!b) return;
  if (!await confirmar('Se reconstruye el mundo de ese momento en una carpeta nueva dentro de respaldos/. No toca tu mundo actual.', 'Restaurar a carpeta nueva')) return;
  b.disabled = true; const r = await api('/api/respaldos', { accion: 'restaurar', id: b.dataset.rest }); b.disabled = false; toast(r.salida, !r.ok);
});

/* ---------- Conexión ---------- */
async function conexion() {
  const d = await api('/api/conexion'); $('#cxMode').textContent = 'Modo: ' + d.modo + ' · playit ' + (d.playit_activo ? 'activo' : 'apagado');
  const fila = (t, v) => v ? `<div class="addr"><b>${t}</b><code>${esc(v)}</code><button class="btn soft sm" data-copy="${esc(v)}">${ico('copy', 's')}Copiar</button></div>` : '';
  $('#cx').innerHTML = fila('Minecraft (playit)', d.playit_java) + fila('Voz (playit, UDP)', d.playit_voz) + fila('En tu casa (LAN)', d.ip_local ? d.ip_local + ':' + d.puerto : '')
    + '<div class="row"><button class="btn soft" data-a="direcciones">Ver direcciones para compartir</button></div>';
}

/* ---------- Actividad de jugadores (datos de SQLite: /api/actividad y /api/actividad/historial) ---------- */
const isoDe = d => d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate());
const hoyISO = () => isoDe(new Date());
const isoMas = (iso, n) => { const d = new Date(iso + 'T12:00:00'); d.setDate(d.getDate() + n); return isoDe(d); };
const fmtDiaLargo = iso => new Date(iso + 'T12:00:00').toLocaleDateString('es-MX', { weekday: 'long', day: 'numeric', month: 'long' });
const fmtHora = ts => new Date(ts * 1000).toLocaleTimeString('es-MX', { hour: '2-digit', minute: '2-digit' });
function fmtMin(m) { m = Math.round(m || 0); return m < 60 ? m + ' min' : Math.floor(m / 60) + ' h' + (m % 60 ? ' ' + pad(m % 60) + ' min' : ''); }
const fmtNum = v => v == null ? '—' : Number(v).toLocaleString('es-MX');
const DIM = { 'minecraft:overworld': 'Superficie', 'minecraft:the_nether': 'Nether', 'minecraft:the_end': 'End' };
const dimNom = d => DIM[d] || (d ? d.split(':').pop().replace(/_/g, ' ') : '—');
const EVT = { entra: ['ENTRÓ', 'Entró al servidor'], sale: ['SALIÓ', 'Salió'], muerte: ['MURIÓ', ''], logro: ['LOGRO', 'Logro: '], inactivo: ['AFK', 'Quedó inactivo'], activo: ['VOLVIÓ', 'Volvió a estar activo'] };
function textoEvento(e) {
  const t = (EVT[e.tipo] || ['', e.tipo])[1];
  if (e.tipo === 'muerte') return e.detalle; if (e.tipo === 'logro') return t + e.detalle;
  return e.tipo === 'sale' && e.detalle ? t + ' (' + e.detalle + ')' : t;
}
const posicionar = root => $$('[data-l],[data-h]', root).forEach(e => {
  if (e.dataset.l) e.style.left = e.dataset.l + '%'; if (e.dataset.w) e.style.width = e.dataset.w + '%'; if (e.dataset.h) e.style.height = e.dataset.h + '%';
});
S.acDia = null; S.acRango = 30; S.acHist = null; S.acT = 0; S.acRefT = 0;

function pintarGantt(d) {
  const span = d.hasta - d.desde, P = t => +Math.max(0, Math.min(100, (t - d.desde) / span * 100)).toFixed(3);
  const hoy = d.dia === hoyISO(), ahora = Date.now() / 1000;
  const eje = Array.from({ length: 9 }, (_, i) => `<span data-l="${i * 12.5}">${pad(i * 3)}:00</span>`).join('');
  const jug = d.jugadores.filter(j => j.tramos.length || j.eventos.length);
  const filas = jug.map(j => {
    const pct = j.online_min ? Math.round(100 * j.activo_min / j.online_min) : 0, ah = d.ahora[j.nombre];
    const segs = j.tramos.map(([a, b, act]) => `<i class="g-seg ${act ? 'act' : 'afk'}" data-l="${P(a)}" data-w="${(P(b) - P(a)).toFixed(3)}" title="${act ? 'Activo' : 'Inactivo'} ${fmtHora(a)}–${fmtHora(b)} (${fmtMin((b - a) / 60)})"></i>`).join('');
    const mks = j.eventos.filter(e => e.tipo === 'muerte' || e.tipo === 'logro').map(e => `<b class="g-mk ${e.tipo}" data-l="${P(e.ts)}" title="${fmtHora(e.ts)} · ${esc(textoEvento(e))}"></b>`).join('');
    const u = j.ultima, donde = u ? `Última posición: ${dimNom(u.dim)}${u.x == null ? '' : ' ' + Math.round(u.x) + ', ' + Math.round(u.y) + ', ' + Math.round(u.z)} (${fmtHora(u.ts)})` : '';
    const estado = ah ? ` <small class="${ah.activo ? 'st-on' : 'st-afk'}" title="${ah.activo ? 'En línea' : 'En línea, inactivo'}">●</small>` : '';
    return `<div class="g-row"><div class="g-who" title="${esc(donde)}"><div class="avatar sm">${esc(j.nombre[0].toUpperCase())}</div><div><b>${esc(j.nombre)}${estado}</b>`
      + `<small>${fmtMin(j.online_min)} · ${pct} % activo${j.sesiones > 1 ? ' · ' + j.sesiones + ' sesiones' : ''}</small></div></div>`
      + `<div class="g-track">${segs}${mks}${hoy ? `<i class="g-now" data-l="${P(ahora)}"></i>` : ''}</div></div>`;
  });
  const g = $('#acGantt');
  g.innerHTML = filas.length ? `<div class="g-row g-head"><div class="g-who"></div><div class="g-track g-axis">${eje}</div></div>` + filas.join('')
    : `<p class="muted">Nadie jugó este día${hoy ? ' todavía' : ''}. El panel registra a cada jugador mientras el panel está abierto.</p>`;
  posicionar(g);
  const total = jug.reduce((a, j) => a + j.online_min, 0);
  $('#acSub').textContent = `${fmtDiaLargo(d.dia)} · ${jug.length} jugador(es) · ${fmtMin(total)} conectados en total · inactivo = ${d.afk_min} min sin moverse ni escribir`;
  $('#acFeed').innerHTML = d.eventos.slice().reverse().map(e => `<li><time>${fmtHora(e.ts)}</time><span class="tag ${esc(e.tipo)}">${esc((EVT[e.tipo] || [e.tipo])[0])}</span><span><b>${esc(e.jugador)}</b> · ${esc(textoEvento(e))}</span></li>`).join('')
    || '<li><span></span><span></span><span class="muted">Sin eventos este día.</span></li>';
  $('#acFeedInfo').textContent = d.eventos.length ? d.eventos.length + ' evento(s)' : '';
}

const nivelHeat = m => !m ? '' : m < 30 ? 'h1' : m < 90 ? 'h2' : m < 180 ? 'h3' : 'h4';
function pintarHist(h) {
  const dias = h.dias, n = dias.length, paso = n <= 7 ? 1 : n <= 30 ? 5 : 15;
  const etiqueta = (dia, i) => (i % paso === 0 || i === n - 1) ? new Date(dia + 'T12:00:00').toLocaleDateString('es-MX', n <= 7 ? { weekday: 'short', day: 'numeric' } : { day: 'numeric', month: 'short' }) : '';
  const tot = dias.map(dia => {
    let a = 0, f = 0, k = 0;
    h.jugadores.forEach(j => { const p = j.por_dia[dia]; if (p && p.min) { a += p.activo || 0; f += p.min - (p.activo || 0); k++; } });
    return { dia, a, f, k };
  });
  const max = Math.max(60, ...tot.map(t => t.a + t.f));
  $('#acBars').innerHTML = tot.map(t => `<button type="button" class="b${t.dia === S.acDia ? ' sel' : ''}" data-dia="${t.dia}" title="${esc(fmtDiaLargo(t.dia))}: ${t.k} jugador(es) · ${fmtMin(t.a)} activos · ${fmtMin(t.f)} inactivos">`
    + `<i class="f" data-h="${(t.f / max * 100).toFixed(2)}"></i><i class="a" data-h="${(t.a / max * 100).toFixed(2)}"></i></button>`).join('');
  $('#acBarsX').innerHTML = dias.map((d, i) => `<span>${etiqueta(d, i)}</span>`).join('');
  posicionar($('#acBars'));
  const enRango = h.jugadores.map(j => ({ j, min: dias.reduce((a, d) => a + ((j.por_dia[d] || {}).min || 0), 0) })).filter(x => x.min > 0).sort((a, b) => b.min - a.min);
  const heat = $('#acHeat');
  heat.style.gridTemplateColumns = `minmax(90px, 160px) repeat(${n}, minmax(${n > 30 ? 6 : 10}px, 1fr))`;
  heat.innerHTML = enRango.length ? '<span></span>' + dias.map((d, i) => `<span class="hd">${i % paso === 0 || i === n - 1 ? new Date(d + 'T12:00:00').getDate() : ''}</span>`).join('')
    + enRango.map(({ j }) => `<span class="hn" title="${esc(j.nombre)}">${esc(j.nombre)}</span>` + dias.map(d => {
      const p = j.por_dia[d] || {};
      return `<button type="button" class="hc ${nivelHeat(p.min)}${d === S.acDia ? ' sel' : ''}" data-dia="${d}" title="${esc(j.nombre)} · ${esc(fmtDiaLargo(d))}: ${p.min ? fmtMin(p.min) + ' (' + fmtMin(p.activo) + ' activo)' + (p.muertes ? ' · ' + p.muertes + ' muerte(s)' : '') + (p.logros ? ' · ' + p.logros + ' logro(s)' : '') : 'no jugó'}"></button>`;
    }).join('')).join('')
    : '<p class="muted">Todavía no hay actividad registrada en este rango.</p>';
  const totRango = tot.reduce((a, t) => a + t.a + t.f, 0), diasCon = tot.filter(t => t.k).length;
  $('#acHistSub').textContent = `${fmtMin(totRango)} jugados entre todos en ${diasCon} de ${n} días · ${enRango.length} jugador(es) distintos`;
  pintarTabla(h, dias);
}

function pintarTabla(h, dias) {
  const filas = h.jugadores.map(j => {
    const r = { dias: 0, min: 0, act: 0, ses: 0, mu: 0, lo: 0 };
    dias.forEach(d => { const p = j.por_dia[d]; if (!p) return; if (p.min) r.dias++; r.min += p.min || 0; r.act += p.activo || 0; r.ses += p.sesiones || 0; r.mu += p.muertes || 0; r.lo += p.logros || 0; });
    const ah = h.ahora[j.nombre], st = j.stats || {};
    const estado = ah ? `<small class="${ah.activo ? 'st-on' : 'st-afk'}">En línea · ${ah.activo ? 'activo' : 'inactivo ' + fmtDur(ah.quieto_s)}</small>` : `<small>Visto ${hace(j.ultima_vez)}</small>`;
    return `<tr><td><div class="who"><div class="avatar sm">${esc(j.nombre[0].toUpperCase())}</div><div><b>${esc(j.nombre)}</b>${estado}</div></div></td>`
      + `<td class="grp">${r.dias}</td><td>${fmtMin(r.min)}</td><td>${r.min ? Math.round(100 * r.act / r.min) + ' %' : '—'}</td><td>${r.ses}</td><td>${r.mu}</td><td>${r.lo}</td>`
      + `<td class="grp">${fmtMin(j.total_min)}</td><td>${j.dias_jugados}</td>`
      + `<td class="grp">${st.horas == null ? '—' : st.horas.toFixed(1) + ' h'}</td><td>${st.km == null ? '—' : st.km.toFixed(1)}</td><td>${fmtNum(st.minados)}</td><td>${fmtNum(st.mobs)}</td><td>${fmtNum(st.crafteados)}</td></tr>`;
  });
  $('#acTabla').innerHTML = filas.length ? `<thead><tr><th>Jugador</th><th class="grp">Días</th><th>Conectado</th><th>Activo</th><th>Sesiones</th><th>Muertes</th><th>Logros</th>`
    + `<th class="grp">Total histórico</th><th>Días totales</th><th class="grp">Horas en el mundo</th><th>Km recorridos</th><th>Bloques minados</th><th>Mobs</th><th>Crafteos</th></tr></thead><tbody>${filas.join('')}</tbody>`
    : '<tbody><tr><td class="muted">Aún no hay jugadores registrados.</td></tr></tbody>';
  $('#acTablaInfo').textContent = `columnas 2–7: últimos ${dias.length} días`;
}

async function actividad(forzar) {
  if (!S.acDia) S.acDia = hoyISO();
  const hoy = hoyISO(); $('#acDia').value = S.acDia; $('#acDia').max = hoy; $('#acNext').disabled = S.acDia >= hoy;
  S.acRefT = Date.now();
  const [d, h] = await Promise.all([api('/api/actividad?dia=' + S.acDia),
    (forzar || !S.acHist || Date.now() - S.acT > 60000) ? api('/api/actividad/historial?dias=' + S.acRango) : null]);
  if (h && h.dias) { S.acHist = h; S.acT = Date.now(); }
  if (d && d.jugadores) pintarGantt(d);
  if (S.acHist) pintarHist(S.acHist);
}
function irDia(dia) { S.acDia = dia > hoyISO() ? hoyISO() : dia; actividad(); }
$('#acPrev').onclick = () => irDia(isoMas(S.acDia || hoyISO(), -1));
$('#acNext').onclick = () => irDia(isoMas(S.acDia || hoyISO(), 1));
$('#acHoy').onclick = () => irDia(hoyISO());
$('#acDia').addEventListener('change', e => { if (e.target.value) irDia(e.target.value); });
$('#acRango').addEventListener('click', e => { const b = e.target.closest('button'); if (!b) return; S.acRango = +b.dataset.d; $$('#acRango button').forEach(x => x.classList.toggle('on', x === b)); actividad(true); });
$('#v-actividad').addEventListener('click', e => { const b = e.target.closest('[data-dia]'); if (!b) return; irDia(b.dataset.dia); $('#v-actividad').scrollIntoView({ behavior: 'smooth', block: 'start' }); });

/* ---------- Modo servidor: candado de energía (/api/energia) ---------- */
const DIAS_CORTOS = ['L', 'M', 'M', 'J', 'V', 'S', 'D'];
let eneDias = new Set([0, 1, 2, 3, 4, 5, 6]);
function pintarModo(activo, apagando) {
  const b = $('#btnModo'); if (activo == null) return;
  b.dataset.on = activo ? '1' : '0';
  $('use', b).setAttribute('href', activo ? '#i-lock' : '#i-unlock');
  $('span', b).textContent = apagando ? 'PC apagándose…' : activo ? 'Modo servidor' : 'Uso personal';
}
async function cargarEnergia() {
  const e = await api('/api/energia'); if (!e || e.apagar == null) return; S.ene = e;
  pintarModo(e.activo, e.apagando_en);
  $('#eneActivo').checked = !!e.activo; $('#eneAccion').value = e.accion || 'suspender'; $('#eneApagar').value = e.apagar; $('#eneEncender').value = e.encender;
  eneDias = new Set(e.dias || []);
  $('#eneDias').innerHTML = DIAS_CORTOS.map((t, i) => `<button type="button" class="toggle-chip${eneDias.has(i) ? ' on' : ''}" data-d="${i}" title="${DIAS[i]}">${t}</button>`).join('');
  const li = (ok, t) => `<li${ok ? ' class="good"' : ''}>${ico(ok ? 'check' : 'alert')}<span>${esc(t)}</span></li>`;
  const filas = [];
  if (!e.instalado) filas.push(li(false, 'Falta instalar: ejecuta MODO-SERVIDOR.bat instalar una sola vez (pide permisos de administrador). Sin eso no se programa el encendido y el panel no arranca solo al encender.'));
  if (e.bios) filas.push(li(!/^ERROR/.test(e.bios), 'Encendido programado: ' + e.bios));
  if (e.activo && e.proximo_apagado) filas.push(li(true, (e.accion === 'apagar' ? 'Próximo apagado: ' : 'Próxima suspensión: ') + fmtFecha(e.proximo_apagado) + (e.espera ? ' · ' + e.espera : '')));
  else if (e.activo && e.espera) filas.push(li(true, e.espera));
  if (!e.activo) filas.push(li(true, 'Uso personal: la PC no se duerme ni se enciende sola y no se cierran tus apps al arrancar el servidor.'));
  if (e.apagando_en) filas.push(li(false, 'La PC se ' + (e.accion === 'apagar' ? 'apaga' : 'suspende') + ' a las ' + new Date(e.apagando_en).toLocaleTimeString('es-MX')));
  $('#eneEstado').innerHTML = filas.join('');
  $('#eneCancelar').hidden = !e.apagando_en;
}
$('#eneDias').addEventListener('click', e => { const b = e.target.closest('[data-d]'); if (!b) return; const d = +b.dataset.d; eneDias.has(d) ? eneDias.delete(d) : eneDias.add(d); b.classList.toggle('on'); });
async function guardarEnergia(extra) {
  const body = Object.assign({ activo: $('#eneActivo').checked, accion: $('#eneAccion').value, apagar: $('#eneApagar').value, encender: $('#eneEncender').value, dias: [...eneDias].sort() }, extra || {});
  const r = await api('/api/energia', body); toast(r.salida || 'Guardado', !r.ok); cargarEnergia(); return r;
}
$('#eneGuardar').onclick = () => guardarEnergia();
$('#eneCancelar').onclick = async () => { const r = await api('/api/energia', { accion: 'cancelar' }); toast(r.salida, !r.ok); cargarEnergia(); };
$('#btnModo').onclick = async () => {
  if (!S.ene) await cargarEnergia(); if (!S.ene) return;
  const activar = !S.ene.activo;
  const txt = activar ? `La PC se ${S.ene.accion === 'apagar' ? 'apagará' : 'suspenderá'} sola desde las ${S.ene.apagar} (cuando el servidor ya cerró y nadie la usa) y volverá a las ${S.ene.encender}. Al arrancar el servidor se cierran las apps de fondo.`
    : 'Uso personal: la PC no se dormirá ni se encenderá sola y no se cerrarán tus apps.';
  if (!await confirmar(txt, activar ? 'Activar modo servidor' : 'Desactivar')) return;
  const r = await api('/api/energia', { activo: activar }); toast(r.salida || 'Hecho', !r.ok); cargarEnergia();
};

/* ---------- carga por vista y bucle ---------- */
function cargarVista() {
  if (S.api) { renderInicio(S.api); }
  if (S.view === 'jugadores') jugadores(); else if (S.view === 'actividad') actividad(); else if (S.view === 'servidor') cargarLog(); else if (S.view === 'respaldos') respaldos(); else if (S.view === 'conexion') conexion(); else if (S.view === 'programacion') { if (!S.hor) cargarHorario(); cargarEnergia(); }
}
async function tick() {
  if (document.visibilityState !== 'visible') return;
  const d = await api('/api'); if (!d || !d.control) { $('#statusChip').dataset.tone = 'bad'; $('#statusText').textContent = 'Panel sin conexión'; return; }
  d.conexion = S.cx || (S.cx = await api('/api/conexion')); S.api = d;
  if (d.energia) pintarModo(d.energia.activo, d.energia.apagando_en);
  renderTop(d); renderBanner(d); if (S.view === 'inicio') renderInicio(d); else if (S.view === 'respaldos') respaldos(); else if (S.view === 'jugadores') jugadores();
  else if (S.view === 'actividad' && Date.now() - S.acRefT > 15000) actividad();
}
setInterval(() => {   // el contador del banner corre cada segundo sin consultar al servidor
  const c = S.api && S.api.control; if (!c || !c.cuenta) return; c.cuenta.restante = Math.max(0, c.cuenta.restante - 1);
  const b = $('#bCount'); if (b) b.textContent = fmtCuenta(c.cuenta.restante); renderTop(S.api);
}, 1000);
setInterval(tick, 5000); document.addEventListener('visibilitychange', tick); addEventListener('resize', () => { if (S.api && S.view === 'inicio') { renderInicio(S.api); dibujarMet(); } });

/* ---------- paleta de acciones (Ctrl+K) ---------- */
const ACC = [
  ['Encender el servidor', 'energía', () => accionPoder('iniciar')], ['Apagar…', 'energía', () => accionPoder('apagar')], ['Reiniciar…', 'energía', () => accionPoder('reiniciar')],
  ['Cerrar por unas horas / días…', 'energía', () => accionPoder('cerrar')], ['Cancelar cuenta atrás', 'energía', () => accionPoder('cancelar')],
  ['Ir a Inicio', 'ir', () => ir('inicio')], ['Ir a Jugadores', 'ir', () => ir('jugadores')], ['Ir a Actividad (línea del tiempo de jugadores)', 'ir', () => ir('actividad')], ['Ir a Servidor (consola y mundo)', 'ir', () => ir('servidor')], ['Ir a Respaldos', 'ir', () => ir('respaldos')], ['Ir a Horario', 'ir', () => ir('programacion')],
  ['Ir a Conexión', 'ir', () => ir('conexion')],
  ['Poner de día', 'mundo', () => accion('dia')], ['Poner de noche', 'mundo', () => accion('noche')], ['Despejar clima', 'mundo', () => accion('despejado')],
  ['Guardar mundo', 'mundo', () => accion('guardar')], ['Respaldar ahora', 'respaldos', () => accion('respaldo')], ['Crear / actualizar equipo de amigos', 'jugadores', () => accion('equipo_crear')],
  ['Cambiar tema claro/oscuro', 'panel', () => $('#btnTheme').click()], ['Modo servidor / uso personal (candado de energía)', 'energía', () => $('#btnModo').click()],
];
let palSel = 0, palItems = [];
function palRender() {
  const q = norm($('#palInput').value); palItems = ACC.filter(a => norm(a[0] + ' ' + a[1]).includes(q)); palSel = Math.min(palSel, Math.max(0, palItems.length - 1));
  $('#palList').innerHTML = palItems.map((a, i) => `<li role="option" data-i="${i}" aria-selected="${i === palSel}">${esc(a[0])}<small>${esc(a[1])}</small></li>`).join('') || '<li class="muted">Sin resultados</li>';
}
function palAbrir() { $('#palInput').value = ''; palSel = 0; palRender(); $('#dlgPalette').showModal(); $('#palInput').focus(); }
function palEjecutar(i) { const a = palItems[i]; if (a) { $('#dlgPalette').close(); a[2](); } }
$('#btnPalette').onclick = palAbrir; $('#palInput').addEventListener('input', () => { palSel = 0; palRender(); });
$('#palInput').addEventListener('keydown', e => {
  if (e.key === 'ArrowDown') { palSel = Math.min(palItems.length - 1, palSel + 1); palRender(); e.preventDefault(); }
  else if (e.key === 'ArrowUp') { palSel = Math.max(0, palSel - 1); palRender(); e.preventDefault(); }
  else if (e.key === 'Enter') { palEjecutar(palSel); e.preventDefault(); }
});
$('#palList').addEventListener('click', e => { const li = e.target.closest('li[data-i]'); if (li) palEjecutar(+li.dataset.i); });
addEventListener('keydown', e => { if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') { e.preventDefault(); palAbrir(); } });

ir((location.hash || '#inicio').slice(1).replace(/[^a-z]/g, '') in { inicio: 1, jugadores: 1, actividad: 1, servidor: 1, respaldos: 1, programacion: 1, conexion: 1 } ? (location.hash || '#inicio').slice(1) : 'inicio');
addEventListener('hashchange', () => { const v = location.hash.slice(1); if (v && v !== S.view && $('#v-' + v)) ir(v); });
tick();
