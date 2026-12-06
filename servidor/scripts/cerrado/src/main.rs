// Otero Realm :: "Servidor cerrado". Ocupa el puerto de Minecraft mientras el servidor real esta apagado.
// Responde a la lista de servidores (MOTD + icono) y al intentar entrar muestra el motivo.
// Uso: cerrado <puerto> <archivo_config> [icono.png]
// El archivo de config se lee en CADA conexion (el panel solo lo reescribe): motd1=, motd2=, kick=, version=
use std::fs;
use std::io::{Read, Write};
use std::net::{TcpListener, TcpStream};
use std::sync::atomic::{AtomicUsize, Ordering};
use std::sync::Arc;
use std::thread;
use std::time::Duration;

const MAX_CONEXIONES: usize = 32;
const MAX_PAQUETE: usize = 2048;

fn leer_varint(s: &mut TcpStream) -> Option<i32> {
    let (mut n, mut sh) = (0u32, 0);
    loop {
        let mut b = [0u8; 1];
        s.read_exact(&mut b).ok()?;
        n |= ((b[0] & 0x7F) as u32) << sh;
        if b[0] & 0x80 == 0 {
            return Some(n as i32);
        }
        sh += 7;
        if sh > 28 {
            return None;
        }
    }
}

fn varint(mut n: u32, out: &mut Vec<u8>) {
    loop {
        let mut b = (n & 0x7F) as u8;
        n >>= 7;
        if n != 0 {
            b |= 0x80;
        }
        out.push(b);
        if n == 0 {
            break;
        }
    }
}

/// Lee un paquete: (id, cuerpo). Rechaza tamanos absurdos.
fn leer_paquete(s: &mut TcpStream) -> Option<(i32, Vec<u8>)> {
    let len = leer_varint(s)? as usize;
    if len == 0 || len > MAX_PAQUETE {
        return None;
    }
    let mut buf = vec![0u8; len];
    s.read_exact(&mut buf).ok()?;
    let (mut i, mut id, mut sh) = (0usize, 0u32, 0);
    loop {
        let b = *buf.get(i)?;
        i += 1;
        id |= ((b & 0x7F) as u32) << sh;
        if b & 0x80 == 0 {
            break;
        }
        sh += 7;
        if sh > 28 {
            return None;
        }
    }
    Some((id as i32, buf[i..].to_vec()))
}

fn enviar(s: &mut TcpStream, id: u32, cuerpo: &[u8]) {
    let mut p = Vec::new();
    varint(id, &mut p);
    p.extend_from_slice(cuerpo);
    let mut out = Vec::new();
    varint(p.len() as u32, &mut out);
    out.extend_from_slice(&p);
    let _ = s.write_all(&out);
    let _ = s.flush();
}

fn cadena(txt: &str) -> Vec<u8> {
    let mut v = Vec::new();
    varint(txt.len() as u32, &mut v);
    v.extend_from_slice(txt.as_bytes());
    v
}

fn json_esc(t: &str) -> String {
    let mut o = String::with_capacity(t.len() + 8);
    for c in t.chars() {
        match c {
            '"' => o.push_str("\\\""),
            '\\' => o.push_str("\\\\"),
            '\n' => o.push_str("\\n"),
            '\r' => {}
            c if (c as u32) < 0x20 => o.push(' '),
            c => o.push(c),
        }
    }
    o
}

fn base64(d: &[u8]) -> String {
    const T: &[u8; 64] = b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
    let mut o = String::with_capacity(d.len() * 4 / 3 + 4);
    for c in d.chunks(3) {
        let n = (c[0] as u32) << 16 | (*c.get(1).unwrap_or(&0) as u32) << 8 | *c.get(2).unwrap_or(&0) as u32;
        o.push(T[(n >> 18) as usize & 63] as char);
        o.push(T[(n >> 12) as usize & 63] as char);
        o.push(if c.len() > 1 { T[(n >> 6) as usize & 63] as char } else { '=' });
        o.push(if c.len() > 2 { T[n as usize & 63] as char } else { '=' });
    }
    o
}

struct Config {
    motd1: String,
    motd2: String,
    kick: String,
    version: String,
}

fn cargar_config(ruta: &str) -> Config {
    let mut c = Config {
        motd1: "\u{a7}c\u{a7}lServidor cerrado".into(),
        motd2: "\u{a7}7Vuelve pronto".into(),
        kick: "\u{a7}cServidor cerrado. Vuelve pronto.".into(),
        version: "Cerrado".into(),
    };
    if let Ok(t) = fs::read_to_string(ruta) {
        for l in t.lines() {
            if let Some((k, v)) = l.split_once('=') {
                let v = v.trim().replace("\\n", "\n");
                match k.trim() {
                    "motd1" => c.motd1 = v,
                    "motd2" => c.motd2 = v,
                    "kick" => c.kick = v,
                    "version" => c.version = v,
                    _ => {}
                }
            }
        }
    }
    c
}

fn atender(mut s: TcpStream, cfg_ruta: &str, icono: &str) {
    let _ = s.set_read_timeout(Some(Duration::from_secs(5)));
    let _ = s.set_write_timeout(Some(Duration::from_secs(5)));
    let (id, cuerpo) = match leer_paquete(&mut s) {
        Some(p) => p,
        None => return,
    };
    if id != 0 {
        return;
    }
    // handshake: protocolo, host, puerto, siguiente estado
    let (mut i, mut proto, mut sh) = (0usize, 0u32, 0);
    loop {
        let b = match cuerpo.get(i) {
            Some(b) => *b,
            None => return,
        };
        i += 1;
        proto |= ((b & 0x7F) as u32) << sh;
        if b & 0x80 == 0 {
            break;
        }
        sh += 7;
        if sh > 28 {
            return;
        }
    }
    let estado = *cuerpo.last().unwrap_or(&0);
    let cfg = cargar_config(cfg_ruta);
    if estado == 1 {
        // status request -> respuesta -> ping/pong
        if leer_paquete(&mut s).is_none() {
            return;
        }
        let mut json = format!(
            "{{\"version\":{{\"name\":\"{}\",\"protocol\":{}}},\"players\":{{\"max\":0,\"online\":0}},\"description\":{{\"text\":\"{}\\n{}\"}}",
            json_esc(&cfg.version),
            proto as i32,
            json_esc(&cfg.motd1),
            json_esc(&cfg.motd2)
        );
        if let Ok(img) = fs::read(icono) {
            if img.len() < 30_000 {
                json.push_str(&format!(",\"favicon\":\"data:image/png;base64,{}\"", base64(&img)));
            }
        }
        json.push('}');
        enviar(&mut s, 0, &cadena(&json));
        if let Some((1, ping)) = leer_paquete(&mut s) {
            enviar(&mut s, 1, &ping);
        }
    } else if estado == 2 {
        // login -> desconexion con el motivo
        let _ = leer_paquete(&mut s);
        let json = format!("{{\"text\":\"{}\"}}", json_esc(&cfg.kick));
        enviar(&mut s, 0, &cadena(&json));
    }
}

fn main() {
    let args: Vec<String> = std::env::args().collect();
    if args.len() < 3 {
        eprintln!("uso: cerrado <puerto> <config.txt> [icono.png]");
        std::process::exit(2);
    }
    let puerto = &args[1];
    let cfg = Arc::new(args[2].clone());
    let icono = Arc::new(args.get(3).cloned().unwrap_or_default());
    let l = match TcpListener::bind(format!("0.0.0.0:{}", puerto)) {
        Ok(l) => l,
        Err(e) => {
            eprintln!("no pude abrir el puerto {}: {}", puerto, e);
            std::process::exit(1);
        }
    };
    println!("cerrado escuchando en {}", puerto);
    let activas = Arc::new(AtomicUsize::new(0));
    for conexion in l.incoming() {
        let s = match conexion {
            Ok(s) => s,
            Err(_) => continue,
        };
        if activas.load(Ordering::Relaxed) >= MAX_CONEXIONES {
            continue;
        }
        activas.fetch_add(1, Ordering::Relaxed);
        let (a, c, i) = (activas.clone(), cfg.clone(), icono.clone());
        thread::spawn(move || {
            atender(s, &c, &i);
            a.fetch_sub(1, Ordering::Relaxed);
        });
    }
}
