// Cliente RCON minimo. Uso: java Rcon.java <puerto> <clave> <comando...>
import java.io.*;
import java.net.*;
import java.nio.*;
import java.nio.charset.StandardCharsets;

public class Rcon {
    static void enviar(OutputStream o, int id, int tipo, String cuerpo) throws IOException {
        byte[] b = cuerpo.getBytes(StandardCharsets.UTF_8);
        ByteBuffer bb = ByteBuffer.allocate(14 + b.length).order(ByteOrder.LITTLE_ENDIAN);
        bb.putInt(10 + b.length).putInt(id).putInt(tipo).put(b).put((byte) 0).put((byte) 0);
        o.write(bb.array());
        o.flush();
    }

    static int[] leer(DataInputStream in, StringBuilder out) throws IOException {
        byte[] h = new byte[12];
        in.readFully(h);
        ByteBuffer bb = ByteBuffer.wrap(h).order(ByteOrder.LITTLE_ENDIAN);
        int len = bb.getInt(), id = bb.getInt(), tipo = bb.getInt();
        byte[] body = new byte[len - 10 + 2 - 2];
        in.readFully(body);
        in.readFully(new byte[2]);
        out.append(new String(body, StandardCharsets.UTF_8));
        return new int[]{id, tipo};
    }

    public static void main(String[] a) throws Exception {
        try (Socket s = new Socket("127.0.0.1", Integer.parseInt(a[0]))) {
            s.setSoTimeout(8000);
            DataInputStream in = new DataInputStream(s.getInputStream());
            enviar(s.getOutputStream(), 1, 3, a[1]);
            int[] r = leer(in, new StringBuilder());
            if (r[0] == -1) { System.err.println("RCON: clave incorrecta"); System.exit(2); }
            StringBuilder cmd = new StringBuilder();
            for (int i = 2; i < a.length; i++) cmd.append(i > 2 ? " " : "").append(a[i]);
            enviar(s.getOutputStream(), 2, 2, cmd.toString());
            StringBuilder out = new StringBuilder();
            leer(in, out);
            System.out.println(out);
        }
    }
}
