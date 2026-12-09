#!/usr/bin/env python3
"""Arma build/prueba-e2e/reporte.html con los resultados de prueba_e2e.py: escenarios, forma de onda y espectro del audio
recibido (con el WAV para escucharlo), capturas de la ventana de la V y líneas del servidor. Uso: python herramientas/generar_reporte.py"""
import html, json, math, os, struct, wave

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIR = os.path.join(AQUI, 'build', 'prueba-e2e')
MUESTREO = 48000
FRECS = list(range(100, 1210, 20))


def muestras(nombre):
    if not nombre:
        return []
    with wave.open(os.path.join(DIR, nombre), 'rb') as w:
        b = w.readframes(w.getnframes())
    return list(struct.unpack('<%dh' % (len(b) // 2), b))


def onda(m, n=160):
    """Picos por tramo (0..1) para dibujar la forma de onda."""
    if not m:
        return []
    paso = max(1, len(m) // n)
    return [round(max(abs(x) for x in m[i:i + paso]) / 32768, 3) for i in range(0, len(m), paso)][:n]


def espectro(m):
    """Energía relativa por frecuencia (Goertzel en 100..1200 Hz) en el segundo más fuerte."""
    if not m:
        return []
    tramos = [m[i:i + MUESTREO] for i in range(0, max(1, len(m) - MUESTREO + 1), MUESTREO)] or [m]
    seg = max(tramos, key=lambda t: sum(x * x for x in t))      # el segundo más fuerte (antes y después hay silencio)
    out = []
    for f in FRECS:
        k = 2 * math.cos(2 * math.pi * f / MUESTREO); s1 = s2 = 0.0
        for x in seg:
            s0 = x + k * s1 - s2; s2, s1 = s1, s0
        out.append(s1 * s1 + s2 * s2 - k * s1 * s2)
    mx = max(out) or 1
    return [round(v / mx, 3) for v in out]


def main():
    r = json.load(open(os.path.join(DIR, 'resultados.json'), encoding='utf-8'))
    for e in r['escenarios']:
        for t in ('estatico', 'cercania'):
            m = muestras(e.get('wav_' + t))
            e['onda_' + t], e['espectro_' + t] = onda(m), espectro(m)
    datos = json.dumps(dict(r, frecs=FRECS), ensure_ascii=False)
    pagina = PLANTILLA.replace('/*DATOS*/null', datos)
    open(os.path.join(DIR, 'reporte.html'), 'w', encoding='utf-8').write(pagina)
    print(os.path.join(DIR, 'reporte.html'))


PLANTILLA = r'''<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Otero Altavoz · pruebas</title>
<style>
:root { --bg:#14161c; --bg2:#1b1e26; --card:#20242e; --line:#2f3442; --text:#eef0f5; --muted:#a3a9b8; --oro:#ffc83d; --oro2:#ffe79a;
  --ok:#35e0a1; --bad:#ff6b6b; --info:#5aa9ff; --cer:#8f9bff; }
:root[data-theme="light"] { --bg:#f6f5f1; --bg2:#ecebe6; --card:#fff; --line:#dedbd2; --text:#23252b; --muted:#666b77; --oro:#b77f00; --oro2:#8a5f00; --ok:#0f9f6e; --bad:#d63a3a; --info:#1d6fd1; --cer:#4b55c9; }
@media (prefers-color-scheme: light) { :root:not([data-theme="dark"]) { --bg:#f6f5f1; --bg2:#ecebe6; --card:#fff; --line:#dedbd2; --text:#23252b; --muted:#666b77; --oro:#b77f00; --oro2:#8a5f00; --ok:#0f9f6e; --bad:#d63a3a; --info:#1d6fd1; --cer:#4b55c9; } }
* { box-sizing:border-box } body { margin:0; background:var(--bg); color:var(--text); font:15px/1.5 "Segoe UI",system-ui,sans-serif }
main { max-width:1180px; margin:0 auto; padding:28px 16px 60px }
h1 { margin:0; font-size:clamp(24px,3.4vw,34px); letter-spacing:-.02em } h2 { font-size:19px; margin:36px 0 12px } h3 { margin:0; font-size:15px }
.muted { color:var(--muted) } .small { font-size:13px }
.top { display:flex; flex-wrap:wrap; gap:16px; align-items:center; justify-content:space-between }
.marca { color:var(--oro); font-weight:800; letter-spacing:.08em; font-size:12px; text-transform:uppercase }
.veredicto { padding:10px 18px; border-radius:99px; font-weight:800; border:2px solid } .veredicto.ok { color:var(--ok); border-color:var(--ok) } .veredicto.bad { color:var(--bad); border-color:var(--bad) }
.kpis { display:grid; grid-template-columns:repeat(auto-fit,minmax(170px,1fr)); gap:12px; margin-top:20px }
.kpi { background:var(--card); border:1px solid var(--line); border-radius:14px; padding:14px 16px } .kpi b { display:block; font-size:26px }
.pasos { counter-reset:p; list-style:none; padding:0; display:grid; gap:8px } .pasos li { background:var(--card); border:1px solid var(--line); border-radius:12px; padding:10px 14px 10px 44px; position:relative }
.pasos li::before { counter-increment:p; content:counter(p); position:absolute; left:12px; top:10px; width:22px; height:22px; border-radius:50%; background:var(--oro); color:#1b1400; font-weight:800; display:grid; place-items:center; font-size:12px }
.filtros { display:flex; gap:6px; flex-wrap:wrap; margin-bottom:12px } .filtros button { background:var(--bg2); color:var(--muted); border:1px solid var(--line); border-radius:99px; padding:6px 14px; cursor:pointer; font:inherit }
.filtros button.on { color:var(--text); border-color:var(--oro) }
.grid { display:grid; grid-template-columns:repeat(auto-fit,minmax(340px,1fr)); gap:14px }
.esc { background:var(--card); border:1px solid var(--line); border-radius:16px; padding:16px; display:grid; gap:10px; align-content:start }
.esc.falla { border-color:var(--bad) }
.cab { display:flex; justify-content:space-between; gap:10px; align-items:flex-start } .tag { font-size:11px; font-weight:800; padding:3px 9px; border-radius:99px; white-space:nowrap }
.tag.ok { background:color-mix(in oklab,var(--ok) 18%,transparent); color:var(--ok) } .tag.bad { background:color-mix(in oklab,var(--bad) 18%,transparent); color:var(--bad) }
.tag.on { background:color-mix(in oklab,var(--oro) 20%,transparent); color:var(--oro) } .tag.off { background:var(--bg2); color:var(--muted) }
.canal { display:grid; gap:6px; padding:10px; border-radius:12px; background:var(--bg2); align-content:start }
.canal .linea { display:flex; justify-content:space-between; align-items:center; gap:8px; font-size:13px } .tag { align-self:center; line-height:1.5 } .esp { color:var(--muted) }
svg { width:100%; height:auto; display:block } audio { width:100%; height:34px }
.vacio { font-size:12.5px; color:var(--muted); padding:6px 0 }
.galeria { display:grid; grid-template-columns:repeat(auto-fit,minmax(260px,1fr)); gap:12px }
.galeria figure { margin:0; background:var(--card); border:1px solid var(--line); border-radius:14px; overflow:hidden; cursor:zoom-in }
.galeria img { width:100%; display:block } .galeria figcaption { padding:8px 12px; font-size:13px }
dialog { border:0; padding:0; background:transparent; max-width:96vw } dialog img { max-width:96vw; max-height:90vh; border-radius:10px } dialog::backdrop { background:#000c }
pre { background:var(--bg2); border:1px solid var(--line); border-radius:12px; padding:12px; overflow:auto; font-size:12.5px; white-space:pre-wrap }
.nota { background:var(--card); border:1px solid var(--line); border-left:4px solid var(--oro); border-radius:12px; padding:12px 16px }
.tema { background:var(--card); color:var(--text); border:1px solid var(--line); border-radius:99px; padding:6px 12px; cursor:pointer; font:inherit }
</style>
</head>
<body>
<main>
  <div class="top">
    <div><div class="marca">Otero Realm · Otero Altavoz</div><h1>Resultados de la prueba con audio real</h1><p class="muted" id="fecha"></p></div>
    <div style="display:flex;gap:10px;align-items:center"><button class="tema" id="tema">Tema</button><span class="veredicto" id="veredicto"></span></div>
  </div>
  <div class="kpis" id="kpis"></div>

  <h2>Cómo se probó</h2>
  <ol class="pasos">
    <li>Servidor de prueba real (Fabric 1.20.1 + Simple Voice Chat 2.6.22 + Otero Altavoz) y <b>dos clientes de Minecraft reales</b>: <b>Admin</b> (OP) y <b>Oyente</b> (sin OP).</li>
    <li>El micrófono del Admin se reemplazó por un <b>tono de 440 Hz</b> (nota La). El Oyente guardó lo que le llegó por el chat de voz, separado en <span style="color:var(--oro)">altavoz</span> (sonido estático) y <span style="color:var(--cer)">cercanía</span> (voz normal por distancia).</li>
    <li>Se movió al Oyente (cerca, a 5000 bloques, al Nether) y el Admin encendió y apagó el altavoz con <b>el botón real</b> de la ventana de la V.</li>
    <li>Cada audio se analizó con Goertzel: "tono detectado" = nivel suficiente y más de la mitad de la energía exactamente en 440 Hz.</li>
  </ol>

  <h2>Escenarios</h2>
  <div class="filtros" id="filtros"><button class="on" data-f="todos">Todos</button><button data-f="on">Altavoz encendido</button><button data-f="off">Altavoz apagado</button><button data-f="falla">Solo fallas</button></div>
  <div class="grid" id="escenarios"></div>

  <h2>Capturas del juego</h2>
  <div class="galeria" id="galeria"></div>

  <h2>Lo que registró el servidor</h2>
  <pre id="servidor"></pre>

  <h2>¿Funciona con UPnP?</h2>
  <div class="nota">Sí. El altavoz no abre puertos nuevos: viaja por el mismo canal de Simple Voice Chat (UDP 24454) que ya usa la voz normal y que el panel abre por UPnP al encender el servidor. Si la voz por cercanía se oye desde fuera de casa, el altavoz también.</div>
</main>
<dialog id="zoom"><img id="zoomImg" alt=""></dialog>
<script>
const R = /*DATOS*/null;
const $ = s => document.querySelector(s), esc = s => String(s).replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const NOMBRES = { admin_v_apagado:'Admin (OP) abre la V: aparece el botón del megáfono (gris = apagado)', admin_v_encendido:'Admin pulsa el botón: megáfono dorado = altavoz encendido',
  admin_hud_altavoz:'Aviso en pantalla mientras el altavoz está encendido', oyente_v_sin_boton:'Oyente (no OP) abre la V: no hay botón de altavoz',
  oyente_chat:'Chat del Oyente: aviso "[Altavoz] Admin está hablando a todos" y el comando rechazado para no OP', admin_v_apagado_otra_vez:'Admin vuelve a pulsar: altavoz apagado' };
let tema = localStorage.getItem('tema'); try { if (tema) document.documentElement.dataset.theme = tema; } catch (e) {}
$('#tema').onclick = () => { const t = document.documentElement.dataset.theme === 'light' ? 'dark' : 'light'; document.documentElement.dataset.theme = t; try { localStorage.setItem('tema', t) } catch (e) {} pintar(); };
const css = n => getComputedStyle(document.documentElement).getPropertyValue(n).trim();
$('#fecha').textContent = 'Prueba del ' + R.fecha;
const okN = R.escenarios.filter(e => e.ok).length;
$('#veredicto').textContent = R.todo_ok ? 'TODO FUNCIONA' : 'HAY FALLAS'; $('#veredicto').className = 'veredicto ' + (R.todo_ok ? 'ok' : 'bad');
$('#kpis').innerHTML = [[okN + ' / ' + R.escenarios.length, 'escenarios correctos'], [R.boton_oculto_para_no_op ? 'Sí' : 'No', 'botón oculto para no OP'],
  [R.capturas.length, 'capturas del juego'], ['440 Hz', 'tono de prueba']].map(([v, t]) => `<div class="kpi"><b>${esc(v)}</b><span class="muted small">${esc(t)}</span></div>`).join('');

function svgOnda(o, color) {
  if (!o.length) return '';
  const w = 320, h = 56, bw = w / o.length;
  return `<svg viewBox="0 0 ${w} ${h}" role="img" aria-label="forma de onda">${o.map((v, i) => { const a = Math.max(1, v * (h - 4)); return `<rect x="${(i * bw).toFixed(1)}" y="${((h - a) / 2).toFixed(1)}" width="${Math.max(1, bw - .6).toFixed(1)}" height="${a.toFixed(1)}" rx="1" fill="${color}"/>`; }).join('')}</svg>`;
}
function svgEspectro(s, color) {
  if (!s.length) return '';
  const w = 320, h = 60, bw = w / s.length, i440 = R.frecs.indexOf(440);
  return `<svg viewBox="0 0 ${w} ${h + 14}" role="img" aria-label="espectro 100 a 1200 Hz">${s.map((v, i) => { const a = Math.max(1, v * h); return `<rect x="${(i * bw).toFixed(1)}" y="${(h - a).toFixed(1)}" width="${Math.max(1, bw - 1).toFixed(1)}" height="${a.toFixed(1)}" fill="${i === i440 ? color : css('--muted')}" opacity="${i === i440 ? 1 : .45}"/>`; }).join('')}
    <text x="${(i440 * bw).toFixed(0)}" y="${h + 12}" font-size="10" fill="${color}" text-anchor="middle">440 Hz</text><text x="0" y="${h + 12}" font-size="10" fill="${css('--muted')}">100</text><text x="${w}" y="${h + 12}" font-size="10" fill="${css('--muted')}" text-anchor="end">1200 Hz</text></svg>`;
}
function canal(e, tipo, nombre, color) {
  const a = e[tipo], esperado = e['esperado_' + tipo], bien = a.detectado === esperado;
  const cuerpo = a.rms > 0 ? `${svgOnda(e['onda_' + tipo], color)}${svgEspectro(e['espectro_' + tipo], color)}${e['wav_' + tipo] ? `<audio controls preload="none" src="${esc(e['wav_' + tipo])}"></audio>` : ''}
      <div class="small muted">${a.segundos} s recibidos · nivel ${a.rms} · ${Math.round(a.tono * 100)} % de la energía en 440 Hz</div>` : (a.segundos ? `<div class="vacio">No llegó sonido (solo ${a.segundos} s de paquetes en silencio, al cambiar el altavoz de estado).</div>` : '<div class="vacio">No llegó nada por este canal.</div>');
  return `<div class="canal"><div class="linea"><b style="color:${color}">${nombre}</b><span class="tag ${bien ? 'ok' : 'bad'}">${a.detectado ? 'tono detectado' : 'silencio'} · ${bien ? 'correcto' : 'INCORRECTO'}</span></div>
    <div class="esp small">Esperado: ${esperado ? 'se oye el tono' : 'no debe oírse'}</div>${cuerpo}</div>`;
}
let filtro = 'todos';
function pintar() {
  const lista = R.escenarios.filter(e => filtro === 'todos' || (filtro === 'on' && e.altavoz) || (filtro === 'off' && !e.altavoz) || (filtro === 'falla' && !e.ok));
  $('#escenarios').innerHTML = lista.map(e => `<article class="esc${e.ok ? '' : ' falla'}"><div class="cab"><div><h3>${esc(e.descripcion)}</h3>
    <span class="tag ${e.altavoz ? 'on' : 'off'}">altavoz ${e.altavoz ? 'encendido' : 'apagado'}</span></div><span class="tag ${e.ok ? 'ok' : 'bad'}">${e.ok ? 'OK' : 'FALLA'}</span></div>
    ${canal(e, 'estatico', 'Altavoz (estático)', css('--oro'))}${canal(e, 'cercania', 'Cercanía (voz normal)', css('--cer'))}</article>`).join('') || '<p class="muted">Nada en este filtro.</p>';
}
$('#filtros').addEventListener('click', ev => { const b = ev.target.closest('button'); if (!b) return; filtro = b.dataset.f; document.querySelectorAll('#filtros button').forEach(x => x.classList.toggle('on', x === b)); pintar(); });
pintar();
$('#galeria').innerHTML = R.capturas.map(c => { const k = c.replace(/\.png$/, ''); return `<figure data-src="${esc(c)}"><img src="${esc(c)}" alt="${esc(NOMBRES[k] || k)}" loading="lazy"><figcaption>${esc(NOMBRES[k] || k)}</figcaption></figure>`; }).join('');
$('#galeria').addEventListener('click', ev => { const f = ev.target.closest('figure'); if (!f) return; $('#zoomImg').src = f.dataset.src; $('#zoom').showModal(); });
$('#zoom').addEventListener('click', () => $('#zoom').close());
$('#servidor').textContent = R.servidor.join('\n') || '(sin líneas)';
</script>
</body>
</html>
'''

if __name__ == '__main__':
    main()
