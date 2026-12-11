// Abre/cierra puertos en el router por UPnP, sin librerias externas.
// Uso: java Upnp.java info | open tcp:25565 udp:24454 | close tcp:25565 udp:24454
import java.io.*;
import java.net.*;
import java.nio.charset.StandardCharsets;
import java.util.regex.*;

public class Upnp {
    static String control, service;

    static boolean descubrir() throws Exception {
        String[] sts = {"urn:schemas-upnp-org:device:InternetGatewayDevice:1",
                        "urn:schemas-upnp-org:device:InternetGatewayDevice:2", "upnp:rootdevice"};
        for (String st : sts) {
            String msg = "M-SEARCH * HTTP/1.1\r\nHOST: 239.255.255.250:1900\r\nMAN: \"ssdp:discover\"\r\nMX: 2\r\nST: " + st + "\r\n\r\n";
            try (DatagramSocket s = new DatagramSocket(new InetSocketAddress(ipSalida(), 0))) {
                s.setSoTimeout(2500);
                byte[] b = msg.getBytes(StandardCharsets.US_ASCII);
                s.send(new DatagramPacket(b, b.length, InetAddress.getByName("239.255.255.250"), 1900));
                long fin = System.currentTimeMillis() + 3000;
                while (System.currentTimeMillis() < fin) {
                    DatagramPacket r = new DatagramPacket(new byte[2048], 2048);
                    try { s.receive(r); } catch (SocketTimeoutException e) { break; }
                    String resp = new String(r.getData(), 0, r.getLength(), StandardCharsets.US_ASCII);
                    Matcher m = Pattern.compile("(?im)^location:\\s*(\\S+)").matcher(resp);
                    try {
                        if (m.find() && leerDescriptor(m.group(1))) return true;
                    } catch (Exception e) { /* otro aparato (tele, etc.): seguir escuchando */ }
                }
            } catch (IOException e) { /* probar el siguiente ST */ }
        }
        return false;
    }

    /** IP de esta PC en la red que sale a internet (Wi-Fi o cable), para no buscar el router por un adaptador virtual. */
    static InetAddress ipSalida() {
        try (DatagramSocket s = new DatagramSocket()) {
            s.connect(InetAddress.getByName("8.8.8.8"), 53);
            InetAddress ip = s.getLocalAddress();
            if (ip != null && !ip.isAnyLocalAddress()) return ip;
        } catch (IOException e) { /* sin ruta: usar la de siempre */ }
        try { return InetAddress.getByName("0.0.0.0"); } catch (UnknownHostException e) { return null; }
    }

    static boolean leerDescriptor(String loc) throws Exception {
        String xml = http("GET", loc, null, null);
        Matcher m = Pattern.compile("<serviceType>(urn:schemas-upnp-org:service:WAN(?:IP|PPP)Connection:\\d)</serviceType>.*?<controlURL>([^<]+)</controlURL>", Pattern.DOTALL).matcher(xml);
        if (!m.find()) return false;
        service = m.group(1);
        control = new URL(new URL(loc), m.group(2)).toString();
        return true;
    }

    static String http(String met, String url, String body, String soap) throws Exception {
        HttpURLConnection c = (HttpURLConnection) new URL(url).openConnection();
        c.setConnectTimeout(3000);
        c.setReadTimeout(4000);
        c.setRequestMethod(met);
        if (body != null) {
            c.setDoOutput(true);
            c.setRequestProperty("Content-Type", "text/xml; charset=\"utf-8\"");
            c.setRequestProperty("SOAPAction", "\"" + soap + "\"");
            c.getOutputStream().write(body.getBytes(StandardCharsets.UTF_8));
        }
        int code = c.getResponseCode();
        InputStream in = code >= 400 ? c.getErrorStream() : c.getInputStream();
        String r = new String(in.readAllBytes(), StandardCharsets.UTF_8);
        if (code >= 400) {
            Matcher e = Pattern.compile("<errorDescription>(.*?)</errorDescription>").matcher(r);
            throw new IOException("HTTP " + code + (e.find() ? " " + e.group(1) : ""));
        }
        return r;
    }

    static String soap(String accion, String args) throws Exception {
        String body = "<?xml version=\"1.0\"?><s:Envelope xmlns:s=\"http://schemas.xmlsoap.org/soap/envelope/\" s:encodingStyle=\"http://schemas.xmlsoap.org/soap/encoding/\"><s:Body><u:"
                + accion + " xmlns:u=\"" + service + "\">" + args + "</u:" + accion + "></s:Body></s:Envelope>";
        return http("POST", control, body, service + "#" + accion);
    }

    static String ipLocal() throws Exception {
        try (DatagramSocket s = new DatagramSocket()) {
            s.connect(InetAddress.getByName(new URL(control).getHost()), 1);
            return s.getLocalAddress().getHostAddress();
        }
    }

    public static void main(String[] a) throws Exception {
        String modo = a.length > 0 ? a[0] : "info";
        if (!descubrir()) {
            System.out.println("UPNP_NO: el router no responde a UPnP (apagado, otro router o CGNAT).");
            System.exit(2);
        }
        Matcher ip = Pattern.compile("<NewExternalIPAddress>(.*?)</NewExternalIPAddress>").matcher(soap("GetExternalIPAddress", ""));
        System.out.println("Router UPnP: " + control);
        System.out.println("IP WAN del router: " + (ip.find() ? ip.group(1) : "?"));
        if (modo.equals("info")) return;
        String local = ipLocal();
        for (int i = 1; i < a.length; i++) {
            String[] p = a[i].split(":");
            String proto = p[0].toUpperCase(), port = p[1];
            try {
                if (modo.equals("open")) {
                    soap("AddPortMapping", "<NewRemoteHost></NewRemoteHost><NewExternalPort>" + port + "</NewExternalPort><NewProtocol>" + proto
                            + "</NewProtocol><NewInternalPort>" + port + "</NewInternalPort><NewInternalClient>" + local
                            + "</NewInternalClient><NewEnabled>1</NewEnabled><NewPortMappingDescription>Otero Realm</NewPortMappingDescription><NewLeaseDuration>0</NewLeaseDuration>");
                    System.out.println("ABIERTO " + proto + " " + port + " -> " + local);
                } else {
                    soap("DeletePortMapping", "<NewRemoteHost></NewRemoteHost><NewExternalPort>" + port + "</NewExternalPort><NewProtocol>" + proto + "</NewProtocol>");
                    System.out.println("CERRADO " + proto + " " + port);
                }
            } catch (IOException e) {
                System.out.println("FALLO " + proto + " " + port + ": " + e.getMessage());
            }
        }
    }
}
