from django.contrib import admin, messages

from .models import Doacao, PontoColeta, Status


@admin.register(PontoColeta)
class PontoColetaAdmin(admin.ModelAdmin):
    list_display = ("nome", "bairro", "cidade", "uf", "horario", "ativo")
    list_filter = ("ativo", "uf", "aceita_livros", "aceita_roupas", "aceita_sapatos", "aceita_alimentos")
    search_fields = ("nome", "bairro", "cidade", "endereco")
    list_editable = ("ativo",)


@admin.register(Doacao)
class DoacaoAdmin(admin.ModelAdmin):
    list_display = (
        "titulo",
        "categoria",
        "quantidade_formatada",
        "doador",
        "modalidade",
        "ponto_coleta",
        "data_prevista",
        "status",
    )
    list_filter = ("status", "categoria", "modalidade", "ponto_coleta")
    search_fields = ("titulo", "descricao", "doador__email", "doador__first_name")
    date_hierarchy = "data_prevista"
    list_select_related = ("doador", "ponto_coleta")
    readonly_fields = ("criado_em", "atualizado_em")
    actions = ("marcar_confirmada", "marcar_recebida")

    @admin.display(description="quantidade", ordering="quantidade")
    def quantidade_formatada(self, obj):
        return obj.quantidade_formatada

    @admin.action(description="Marcar como confirmada")
    def marcar_confirmada(self, request, queryset):
        total = queryset.exclude(status=Status.RECEBIDA).update(status=Status.CONFIRMADA)
        self.message_user(request, f"{total} doação(ões) confirmada(s).", messages.SUCCESS)

    @admin.action(description="Marcar como recebida")
    def marcar_recebida(self, request, queryset):
        total = queryset.update(status=Status.RECEBIDA)
        self.message_user(request, f"{total} doação(ões) marcada(s) como recebida(s).", messages.SUCCESS)
