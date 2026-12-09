#!/usr/bin/env python3
"""Prueba de extremo a extremo de Otero Altavoz con un servidor de prueba y DOS clientes de Minecraft reales (Admin = OP, Oyente).

El micrófono del Admin se reemplaza por un tono de 440 Hz; el Oyente guarda lo que recibe por Simple Voice Chat separado en
"estatico" (lo que manda el altavoz) y "cercania" (voz normal por distancia). Se prueban 6 escenarios moviendo al Oyente por RCON,
se pulsa el botón real de la ventana de la V y se toman capturas. Resultado: build/prueba-e2e/resultados.json + .wav + .png.

Requisitos: servidor de prueba en marcha (prueba-servidor/, puerto 25590, RCON 25591) y el mod compilado.
Uso: python herramientas/prueba_e2e.py"""
import json, math, os, shutil, socket, struct, subprocess, sys, time, wave

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = os.path.dirname(os.path.dirname(AQUI))
DIR = os.path.join(AQUI, 'build', 'prueba-e2e')
GRADLE = os.path.join(REPO, '.herramientas', 'gradle-8.7', 'bin', 'gradle.bat')
JAVA_HOME = next(os.path.join(REPO, 'servidor', '_java', d) for d in os.listdir(os.path.join(REPO, 'servidor', '_java')) if d.startswith('jdk17'))
COPIA = os.path.join(AQUI, 'run', 'proyecto-oyente')
MUESTREO, HZ = 48000, 440


# ---------- utilidades ----------
def rcon(cmd):
    s = socket.create_connection(('127.0.0.1', 25591), 5)
    def env(i, t, b):
        b = b.encode(); s.sendall(struct.pack('<iii', 10 + len(b), i, t) + b + b'\0\0')
    def rec():
        n = struct.unpack('<i', s.recv(4))[0]; d = b''
        while len(d) < n:
            d += s.recv(n - len(d))
        return d[8:-2].decode('utf-8', 'replace')
    env(1, 3, 'prueba-altavoz'); rec(); env(2, 2, cmd); r = rec(); s.close()
    return r


def estado(rol):
    try:
        return open(os.path.join(DIR, 'estado-%s.txt' % rol), encoding='utf-8').read()
    except OSError:
        return ''


N = {'admin': 0, 'oyente': 0}


def orden(rol, texto, esperar=True):
    N[rol] += 1
    with open(os.path.join(DIR, 'orden-%s.txt' % rol), 'a', encoding='utf-8') as f:
        f.write('%d %s\n' % (N[rol], texto))
    if esperar:
        hasta(lambda: 'orden %d hecha' % N[rol] in estado(rol), 30, 'orden %s a %s' % (texto, rol))
        time.sleep(1.2)


def fase(etiqueta, modo):
    open(os.path.join(DIR, 'fase.txt'), 'w', encoding='utf-8').write('%s|%s' % (etiqueta, modo))


def hasta(cond, seg, que):
    t = time.time()
    while time.time() - t < seg:
        if cond():
            return
        time.sleep(1)
    raise TimeoutError('Tiempo agotado esperando: ' + que)


def log(t):
    print(time.strftime('%H:%M:%S'), t, flush=True)


# ---------- clientes ----------
def preparar_cliente(rol):
    run = os.path.join(AQUI, 'run', rol)
    os.makedirs(os.path.join(run, 'config', 'voicechat'), exist_ok=True)
    open(os.path.join(run, 'options.txt'), 'w').write('onboardAccessibility:false\nskipMultiplayerWarning:true\npauseOnLostFocus:false\n'
                                                       'tutorialStep:none\njoinedFirstServer:true\nrenderDistance:2\nguiScale:2\n')
    # Simple Voice Chat reescribe su config si no trae config_version: se editan las claves sobre el archivo que él mismo generó.
    # Sin detector de voz y con umbral mínimo, el micrófono transmite siempre (en la prueba su audio se reemplaza por el tono).
    cfg = os.path.join(run, 'config', 'voicechat', 'voicechat-client.properties')
    valores = dict(config_version='1', onboarding_finished='true', microphone_activation_type='VOICE', voice_activation_threshold='-127.0',
                   voice_activity_detection='false', automatic_gain_control='false', denoiser='false', mute_on_join='false')
    lineas = open(cfg, encoding='utf-8').read().splitlines() if os.path.exists(cfg) else []
    vistos = set()
    for i, l in enumerate(lineas):
        k = l.split('=', 1)[0]
        if k in valores:
            lineas[i] = '%s=%s' % (k, valores[k]); vistos.add(k)
    lineas += ['%s=%s' % (k, v) for k, v in valores.items() if k not in vistos]
    open(cfg, 'w', encoding='utf-8').write('\n'.join(lineas) + '\n')


def lanzar(rol):
    usuario = {'admin': 'Admin', 'oyente': 'Oyente'}[rol]
    proyecto = AQUI if rol == 'admin' else COPIA
    env = dict(os.environ, JAVA_HOME=JAVA_HOME)
    return subprocess.Popen([GRADLE, '--no-daemon', '-q', '-PdirPrueba=' + DIR, 'runPrueba' + usuario], cwd=proyecto, env=env,
                            stdout=open(os.path.join(DIR, 'gradle-%s.log' % rol), 'w'), stderr=subprocess.STDOUT)


# ---------- análisis de audio ----------
def leer_raw(etiqueta, tipo):
    try:
        b = open(os.path.join(DIR, 'recibido-%s-%s.raw' % (etiqueta, tipo)), 'rb').read()
    except OSError:
        return []
    return list(struct.unpack('<%dh' % (len(b) // 2), b))


def analizar(m):
    """Segundos con sonido, nivel RMS y qué fracción de la energía está en 440 Hz (Goertzel)."""
    if not m:
        return dict(segundos=0, rms=0, tono=0, detectado=False)
    # el tono se mide en el segundo más fuerte (antes y después de hablar el Admin manda silencio)
    tramos = [m[i:i + MUESTREO] for i in range(0, max(1, len(m) - MUESTREO + 1), MUESTREO)] or [m]
    seg = max(tramos, key=lambda t: sum(x * x for x in t))
    rms = math.sqrt(sum(x * x for x in seg) / len(seg))
    k = 2 * math.cos(2 * math.pi * HZ / MUESTREO); s1 = s2 = 0.0
    for x in seg:
        s0 = x + k * s1 - s2; s2, s1 = s1, s0
    pot = s1 * s1 + s2 * s2 - k * s1 * s2
    total = sum(x * x for x in seg) * len(seg) / 2 or 1
    tono = min(1.0, pot / total)
    return dict(segundos=round(len(m) / MUESTREO, 2), rms=round(rms), tono=round(tono, 3), detectado=rms > 300 and tono > 0.5)


def a_wav(etiqueta, tipo):
    m = leer_raw(etiqueta, tipo)
    if not m:
        return None
    nombre = 'audio-%s-%s.wav' % (etiqueta, tipo)
    with wave.open(os.path.join(DIR, nombre), 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(MUESTREO)
        w.writeframes(struct.pack('<%dh' % len(m), *m))
    return nombre


# ---------- escenarios ----------
ESCENARIOS = [
    # etiqueta, descripción, posición del Oyente, altavoz encendido, se espera estático, se espera cercanía
    ('lejos_apagado', 'Altavoz APAGADO, Oyente a 5000 bloques', 'tp Oyente 5000 -60 5000', False, False, False),
    ('cerca_apagado', 'Altavoz APAGADO, Oyente a 3 bloques (voz normal)', 'tp Oyente 3 -60 0', False, False, True),
    ('lejos_encendido', 'Altavoz ENCENDIDO, Oyente a 5000 bloques', 'tp Oyente 5000 -60 5000', True, True, False),
    ('nether_encendido', 'Altavoz ENCENDIDO, Oyente en el Nether', 'execute in minecraft:the_nether run tp Oyente 0 70 0', True, True, False),
    ('cerca_encendido', 'Altavoz ENCENDIDO, Oyente a 3 bloques (sin eco doble)', 'execute in minecraft:overworld run tp Oyente 3 -60 0', True, True, False),
    ('lejos_apagado_final', 'Altavoz APAGADO de nuevo, Oyente a 5000 bloques', 'tp Oyente 5000 -60 5000', False, False, False),
]


def hablar(etiqueta, seg=6):
    fase(etiqueta, 'silencio'); time.sleep(3)          # deja asentar la posición y el estado
    fase(etiqueta, 'hablar'); time.sleep(seg)
    fase(etiqueta, 'silencio'); time.sleep(2)


def reanalizar():
    """Recalcula resultados.json desde las grabaciones guardadas (sin lanzar los juegos)."""
    r = json.load(open(os.path.join(DIR, 'resultados.json'), encoding='utf-8'))
    for e in r['escenarios']:
        e['estatico'], e['cercania'] = analizar(leer_raw(e['etiqueta'], 'estatico')), analizar(leer_raw(e['etiqueta'], 'cercania'))
        e['ok'] = e['estatico']['detectado'] == e['esperado_estatico'] and e['cercania']['detectado'] == e['esperado_cercania']
        e['wav_estatico'], e['wav_cercania'] = a_wav(e['etiqueta'], 'estatico'), a_wav(e['etiqueta'], 'cercania')
        log('%s: estático=%s cercanía=%s -> %s' % (e['etiqueta'], e['estatico'], e['cercania'], 'OK' if e['ok'] else 'FALLA'))
    r['todo_ok'] = all(e['ok'] for e in r['escenarios']) and r['boton_oculto_para_no_op']
    json.dump(r, open(os.path.join(DIR, 'resultados.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    log('RESULTADO: %s' % ('TODO BIEN' if r['todo_ok'] else 'HAY FALLAS'))
    return 0 if r['todo_ok'] else 1


def main():
    if '--reanalizar' in sys.argv:
        return reanalizar()
    shutil.rmtree(DIR, ignore_errors=True)
    os.makedirs(DIR)
    fase('inicio', 'silencio')
    for rol in ('admin', 'oyente'):
        preparar_cliente(rol)
        for f in os.listdir(os.path.join(AQUI, 'run', rol)):
            if f == 'screenshots':
                shutil.rmtree(os.path.join(AQUI, 'run', rol, f), ignore_errors=True)
    # copia del proyecto para el segundo cliente (Gradle no corre dos juegos desde la misma carpeta)
    shutil.rmtree(os.path.join(COPIA, 'src'), ignore_errors=True)
    os.makedirs(COPIA, exist_ok=True)
    for f in ('build.gradle', 'settings.gradle', 'gradle.properties'):
        shutil.copy(os.path.join(AQUI, f), COPIA)
    shutil.copytree(os.path.join(AQUI, 'src'), os.path.join(COPIA, 'src'))
    shutil.copytree(os.path.join(AQUI, 'run', 'oyente'), os.path.join(COPIA, 'run', 'oyente'), dirs_exist_ok=True)

    log('Servidor de prueba: ' + rcon('list'))
    rcon('gamerule doDaylightCycle false'); rcon('time set noon'); rcon('gamerule doMobSpawning false'); rcon('gamerule doWeatherCycle false')
    procesos = []
    try:
        log('Lanzando cliente Admin…'); procesos.append(lanzar('admin'))
        hasta(lambda: 'voz conectada=true' in estado('admin'), 900, 'Admin conectado a la voz')
        log('Admin conectado. Lanzando cliente Oyente…'); procesos.append(lanzar('oyente'))
        hasta(lambda: 'voz conectada=true' in estado('oyente'), 900, 'Oyente conectado a la voz')
        log('Los dos conectados a la voz')
        rcon('op Admin'); rcon('deop Oyente'); rcon('gamemode creative @a')
        rcon('tp Admin 0 -60 0'); time.sleep(4)

        resultados = []
        for etiqueta, desc, tp, encendido, esp_est, esp_cer in ESCENARIOS:
            if etiqueta == 'lejos_encendido':          # encender con el botón real de la ventana de la V
                orden('admin', 'abrir_v'); orden('admin', 'captura:admin_v_apagado')
                orden('admin', 'boton'); time.sleep(1.5)
                orden('admin', 'captura:admin_v_encendido'); orden('admin', 'cerrar')
                time.sleep(1); orden('admin', 'captura:admin_hud_altavoz')
            if etiqueta == 'cerca_encendido':          # el Oyente (no OP) abre la V: no debe ver el botón
                orden('oyente', 'abrir_v'); orden('oyente', 'botones'); orden('oyente', 'captura:oyente_v_sin_boton'); orden('oyente', 'cerrar')
                orden('oyente', 'comando:altavoz on')  # un no-OP no puede usar el comando
                time.sleep(1); orden('oyente', 'captura:oyente_chat')
            if etiqueta == 'lejos_apagado_final':      # apagar con el mismo botón
                orden('admin', 'abrir_v'); orden('admin', 'boton'); time.sleep(1.5)
                orden('admin', 'captura:admin_v_apagado_otra_vez'); orden('admin', 'cerrar')
            log('Escenario: ' + desc)
            rcon(tp)
            hablar(etiqueta)
            est, cer = analizar(leer_raw(etiqueta, 'estatico')), analizar(leer_raw(etiqueta, 'cercania'))
            ok = est['detectado'] == esp_est and cer['detectado'] == esp_cer
            resultados.append(dict(etiqueta=etiqueta, descripcion=desc, altavoz=encendido, esperado_estatico=esp_est, esperado_cercania=esp_cer,
                                   estatico=est, cercania=cer, ok=ok, wav_estatico=a_wav(etiqueta, 'estatico'), wav_cercania=a_wav(etiqueta, 'cercania')))
            log('  estático=%s cercanía=%s -> %s' % (est, cer, 'OK' if ok else 'FALLA'))
        boton_oyente = 'altavoz=NO' in estado('oyente')
        orden('admin', 'salir', esperar=False); orden('oyente', 'salir', esperar=False)
        time.sleep(8)
    finally:
        for p in procesos:
            try:
                p.wait(60)
            except subprocess.TimeoutExpired:
                p.kill()
        # Gradle lanza el juego en otro proceso: si algo falló, que no quede ningún cliente de prueba abierto
        subprocess.run(['powershell', '-NoProfile', '-Command', "Get-CimInstance Win32_Process -Filter \"Name='java.exe'\" | "
                        "Where-Object { $_.CommandLine -match 'altavoz.prueba.rol=' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }"],
                       capture_output=True)
    capturas = []
    for rol in ('admin', 'oyente'):
        d = os.path.join(AQUI, 'run', rol if rol == 'admin' else os.path.join('proyecto-oyente', 'run', 'oyente'), 'screenshots')
        if rol == 'oyente':
            d = os.path.join(COPIA, 'run', 'oyente', 'screenshots')
        for f in sorted(os.listdir(d)) if os.path.isdir(d) else []:
            shutil.copy(os.path.join(d, f), DIR); capturas.append(f)
    servidor_log = open(os.path.join(AQUI, 'prueba-servidor', 'logs', 'latest.log'), encoding='utf-8', errors='replace').read()
    avisos = [l.strip() for l in servidor_log.splitlines() if 'Altavoz' in l or 'altavoz' in l]
    final = dict(fecha=time.strftime('%Y-%m-%d %H:%M'), escenarios=resultados, boton_oculto_para_no_op=boton_oyente,
                 capturas=capturas, servidor=avisos[-12:], todo_ok=all(r['ok'] for r in resultados) and boton_oyente)
    json.dump(final, open(os.path.join(DIR, 'resultados.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    log('RESULTADO: %s · %d/%d escenarios · botón oculto para no OP: %s' % ('TODO BIEN' if final['todo_ok'] else 'HAY FALLAS',
        sum(r['ok'] for r in resultados), len(resultados), boton_oyente))
    return 0 if final['todo_ok'] else 1


if __name__ == '__main__':
    sys.exit(main())
