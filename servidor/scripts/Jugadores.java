// Genera/actualiza whitelist.json y ops.json con UUID offline (servidores no premium).
// Uso: java Jugadores.java <dir> <online-mode> <jugadores,coma> <admins,coma>
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;
import java.util.regex.*;

public class Jugadores {
    static String uuid(String n) {
        return UUID.nameUUIDFromBytes(("OfflinePlayer:" + n).getBytes(StandardCharsets.UTF_8)).toString();
    }

    static Map<String, String> leer(Path p) throws IOException {
        Map<String, String> m = new LinkedHashMap<>();
        if (!Files.exists(p)) return m;
        String s = Files.readString(p);
        Matcher mt = Pattern.compile("\"uuid\"\\s*:\\s*\"([^\"]+)\"\\s*,\\s*\"name\"\\s*:\\s*\"([^\"]+)\"").matcher(s);
        while (mt.find()) m.put(mt.group(2).toLowerCase(), mt.group(1) + "|" + mt.group(2));
        return m;
    }

    public static void main(String[] a) throws Exception {
        Path dir = Paths.get(a[0]);
        if (Boolean.parseBoolean(a[1])) {
            System.out.println("online-mode=true: agrega jugadores con /whitelist add <nombre> en la consola.");
            return;
        }
        escribir(dir.resolve("whitelist.json"), a.length > 2 ? a[2] : "", false);
        escribir(dir.resolve("ops.json"), a.length > 3 ? a[3] : "", true);
    }

    static void escribir(Path f, String lista, boolean ops) throws IOException {
        Map<String, String> m = leer(f);
        for (String n : lista.split(",")) {
            n = n.trim();
            if (n.isEmpty()) continue;
            m.put(n.toLowerCase(), uuid(n) + "|" + n);
        }
        StringBuilder sb = new StringBuilder("[\n");
        Iterator<String> it = m.values().iterator();
        while (it.hasNext()) {
            String[] v = it.next().split("\\|", 2);
            sb.append("  {\n    \"uuid\": \"").append(v[0]).append("\",\n    \"name\": \"").append(v[1]).append("\"");
            if (ops) sb.append(",\n    \"level\": 4,\n    \"bypassesPlayerLimit\": true");
            sb.append("\n  }").append(it.hasNext() ? ",\n" : "\n");
        }
        Files.writeString(f, sb.append("]\n").toString());
    }
}
