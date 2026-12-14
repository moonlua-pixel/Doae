from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.auth.admin import UserAdmin

from .models import PerfilDoador

User = get_user_model()


@admin.register(PerfilDoador)
class PerfilDoadorAdmin(admin.ModelAdmin):
    list_display = ("nome", "email", "cidade", "uf", "telefone_formatado", "criado_em")
    list_filter = ("uf",)
    search_fields = ("usuario__first_name", "usuario__last_name", "usuario__email", "cidade", "cpf")
    readonly_fields = ("criado_em", "atualizado_em")

    @admin.display(description="e-mail", ordering="usuario__email")
    def email(self, obj):
        return obj.usuario.email

    @admin.display(description="telefone")
    def telefone_formatado(self, obj):
        return obj.telefone_formatado


class PerfilInline(admin.StackedInline):
    model = PerfilDoador
    can_delete = False
    verbose_name_plural = "perfil de doador"


admin.site.unregister(User)


@admin.register(User)
class UsuarioAdmin(UserAdmin):
    inlines = [PerfilInline]
