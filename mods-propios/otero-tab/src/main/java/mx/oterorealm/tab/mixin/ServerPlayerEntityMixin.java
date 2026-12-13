package mx.oterorealm.tab.mixin;

import mx.oterorealm.tab.Estado;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.text.Text;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

/**
 * Agrega los iconos de estado al nombre de la lista. Solo actúa cuando hay algún estado; si no, el nombre lo decide
 * Minecraft / Essential Commands como siempre. Con estado se parte de getDisplayName(), que ya trae el [AFK] y el apodo de
 * Essential Commands (es lo mismo que hace ese mod con nicknames_in_player_list=true).
 */
@Mixin(ServerPlayerEntity.class)
public abstract class ServerPlayerEntityMixin {
    @Inject(method = "getPlayerListName", at = @At("HEAD"), cancellable = true)
    private void oteroTab$estado(CallbackInfoReturnable<Text> cir) {
        ServerPlayerEntity yo = (ServerPlayerEntity) (Object) this;
        Text sufijo = Estado.sufijo(yo);
        if (sufijo != null) {
            cir.setReturnValue(yo.getDisplayName().copy().append(sufijo));
        }
    }
}
