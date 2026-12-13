package mx.oterorealm.tab;

import net.minecraft.entity.effect.StatusEffects;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.text.MutableText;
import net.minecraft.text.Text;
import net.minecraft.util.Formatting;

/** Iconos de estado que se agregan al nombre en la lista: envenenado, wither, en llamas, congelado. */
public final class Estado {
    private Estado() {}

    /** Clave corta para saber si el estado cambió ("" = nada). */
    public static String clave(ServerPlayerEntity p) {
        StringBuilder s = new StringBuilder(4);
        if (p.hasStatusEffect(StatusEffects.POISON)) s.append('P');
        if (p.hasStatusEffect(StatusEffects.WITHER)) s.append('W');
        if (p.isOnFire()) s.append('F');
        if (p.isFrozen()) s.append('C');
        return s.toString();
    }

    /** Texto a la derecha del nombre, o null si no hay nada que mostrar. */
    public static Text sufijo(ServerPlayerEntity p) {
        String c = clave(p);
        if (c.isEmpty()) return null;
        MutableText t = Text.empty();
        for (char k : c.toCharArray()) {
            switch (k) {
                case 'P' -> t.append(Text.literal(" ☣").formatted(Formatting.GREEN));
                case 'W' -> t.append(Text.literal(" ☠").formatted(Formatting.DARK_GRAY, Formatting.BOLD));
                case 'F' -> t.append(Text.literal(" ♨").formatted(Formatting.GOLD));
                case 'C' -> t.append(Text.literal(" ❄").formatted(Formatting.AQUA));
                default -> { }
            }
        }
        return t;
    }
}
