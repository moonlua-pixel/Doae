from datetime import timedelta

from django import forms
from django.utils import timezone

from .models import VALIDADE_MINIMA_DIAS, Categoria, Doacao, PontoColeta

# Até quantos dias à frente o doador pode marcar a entrega.
JANELA_ENTREGA_DIAS = 90


class PontoColetaSelect(forms.Select):
    """Select que informa ao navegador quais categorias cada ponto aceita."""

    def create_option(self, name, value, label, selected, index, subindex=None, attrs=None):
        opcao = super().create_option(name, value, label, selected, index, subindex, attrs)
        ponto = getattr(value, "instance", None)
        if ponto is not None:
            opcao["attrs"]["data-aceita"] = ponto.codigos_aceitos
        return opcao


class DoacaoForm(forms.ModelForm):
    class Meta:
        model = Doacao
        fields = [
            "categoria",
            "titulo",
            "quantidade",
            "conservacao",
            "tamanho",
            "data_validade",
            "descricao",
            "modalidade",
            "ponto_coleta",
            "endereco_retirada",
            "data_prevista",
        ]
        widgets = {
            "categoria": forms.RadioSelect,
            "modalidade": forms.RadioSelect,
            "conservacao": forms.RadioSelect,
            "ponto_coleta": PontoColetaSelect,
            "descricao": forms.Textarea(attrs={"rows": 4}),
            "data_validade": forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}),
            "data_prevista": forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}),
            "quantidade": forms.NumberInput(attrs={"min": 1, "max": 999, "inputmode": "numeric"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        hoje = timezone.localdate()
        # Botões de opção não precisam da opção vazia ("---------").
        for nome in ("categoria", "conservacao", "modalidade"):
            self.fields[nome].choices = [c for c in self.fields[nome].choices if c[0]]
        self.fields["ponto_coleta"].queryset = PontoColeta.objects.filter(ativo=True)
        self.fields["ponto_coleta"].empty_label = "Escolha um ponto"
        self.fields["data_prevista"].widget.attrs.update(
            min=hoje.isoformat(), max=(hoje + timedelta(days=JANELA_ENTREGA_DIAS)).isoformat()
        )
        self.fields["data_validade"].widget.attrs["min"] = hoje.isoformat()
        self.fields["endereco_retirada"].widget.attrs["autocomplete"] = "street-address"

    def clean_titulo(self):
        return " ".join(self.cleaned_data["titulo"].split())

    def clean_data_prevista(self):
        data = self.cleaned_data["data_prevista"]
        hoje = timezone.localdate()
        if data < hoje:
            raise forms.ValidationError("A data prevista não pode estar no passado.")
        if data > hoje + timedelta(days=JANELA_ENTREGA_DIAS):
            raise forms.ValidationError(
                f"Escolha uma data dentro dos próximos {JANELA_ENTREGA_DIAS} dias."
            )
        return data

    def clean(self):
        dados = super().clean()
        categoria = dados.get("categoria")
        validade = dados.get("data_validade")
        entrega = dados.get("data_prevista")
        if categoria == Categoria.ALIMENTOS and validade and entrega:
            if validade < entrega + timedelta(days=VALIDADE_MINIMA_DIAS):
                self.add_error(
                    "data_validade",
                    f"Os alimentos precisam ter pelo menos {VALIDADE_MINIMA_DIAS} dias de "
                    "validade na data da entrega. Separe itens com validade mais longa.",
                )
        return dados


class FiltroDoacoesForm(forms.Form):
    categoria = forms.ChoiceField(
        label="Categoria", required=False, choices=[("", "Todas")] + list(Categoria.choices)
    )
    status = forms.ChoiceField(label="Situação", required=False)

    def __init__(self, *args, **kwargs):
        from .models import Status

        super().__init__(*args, **kwargs)
        self.fields["status"].choices = [("", "Todas")] + list(Status.choices)
