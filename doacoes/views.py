from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.paginator import Paginator
from django.db.models import Count, Q, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView

from .forms import DoacaoForm, FiltroDoacoesForm
from .models import Categoria, Doacao, PontoColeta, Status, formatar_quantidade

GUIA_CATEGORIAS = {
    Categoria.LIVROS: "Didáticos, literatura, infantis e gibis. Sem páginas soltas ou mofo.",
    Categoria.ROUPAS: "Peças limpas, sem rasgos. Agasalhos e roupas de criança são os mais pedidos.",
    Categoria.SAPATOS: "Pares completos, amarrados juntos, com sola firme.",
    Categoria.ALIMENTOS: "Arroz, feijão, óleo, enlatados, leite em pó. Embalagens fechadas e na validade.",
}


def home(request):
    totais = {
        linha["categoria"]: linha["itens"]
        for linha in Doacao.objects.values("categoria").annotate(itens=Sum("quantidade"))
    }
    categorias = [
        {
            "valor": valor,
            "rotulo": rotulo,
            "guia": GUIA_CATEGORIAS[valor],
            "itens": totais.get(valor) or 0,
            "itens_formatados": formatar_quantidade(valor, totais.get(valor) or 0),
        }
        for valor, rotulo in Categoria.choices
    ]
    contexto = {
        "categorias": categorias,
        "total_itens": sum(c["itens"] for c in categorias),
        "total_doadores": Doacao.objects.values("doador").distinct().count(),
        "total_pontos": PontoColeta.objects.filter(ativo=True).count(),
    }
    return render(request, "doacoes/home.html", contexto)


def pontos_de_coleta(request):
    pontos = PontoColeta.objects.filter(ativo=True)
    categoria = request.GET.get("categoria", "")
    busca = request.GET.get("q", "").strip()
    if categoria in Categoria.values:
        pontos = pontos.filter(**{f"aceita_{categoria}": True})
    else:
        categoria = ""
    if busca:
        pontos = pontos.filter(
            Q(cidade__icontains=busca) | Q(bairro__icontains=busca) | Q(nome__icontains=busca)
        )
    return render(
        request,
        "doacoes/pontos.html",
        {
            "pontos": pontos,
            "categorias": Categoria.choices,
            "categoria_ativa": categoria,
            "busca": busca,
        },
    )


class DoacoesDoDoadorMixin(LoginRequiredMixin):
    """Cada doador só enxerga e altera as próprias doações (outras dão 404)."""

    model = Doacao

    def get_queryset(self):
        return Doacao.objects.filter(doador=self.request.user).select_related("ponto_coleta")


class AlteravelMixin:
    """Bloqueia edição e exclusão de doações já recebidas."""

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            doacao = self.get_object()
            if not doacao.pode_alterar:
                messages.error(
                    request,
                    "Esta doação já foi recebida e faz parte do seu histórico. "
                    "Use 'Doar de novo' para registrar outra igual.",
                )
                return redirect(doacao)
        return super().dispatch(request, *args, **kwargs)


class MinhasDoacoesView(DoacoesDoDoadorMixin, ListView):
    template_name = "doacoes/minhas.html"
    context_object_name = "doacoes"
    paginate_by = 10

    def get_queryset(self):
        qs = super().get_queryset()
        self.filtro = FiltroDoacoesForm(self.request.GET or None)
        if self.filtro.is_valid():
            if self.filtro.cleaned_data["categoria"]:
                qs = qs.filter(categoria=self.filtro.cleaned_data["categoria"])
            if self.filtro.cleaned_data["status"]:
                qs = qs.filter(status=self.filtro.cleaned_data["status"])
        return qs

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        todas = Doacao.objects.filter(doador=self.request.user)
        resumo = todas.aggregate(
            total=Count("id"),
            itens=Sum("quantidade"),
            abertas=Count("id", filter=~Q(status=Status.RECEBIDA)),
            recebidas=Count("id", filter=Q(status=Status.RECEBIDA)),
        )
        contexto.update(
            filtro=self.filtro,
            resumo=resumo,
            filtrando=bool(self.request.GET.get("categoria") or self.request.GET.get("status")),
            categorias=Categoria.choices,
        )
        return contexto


class DoacaoDetailView(DoacoesDoDoadorMixin, DetailView):
    template_name = "doacoes/detalhe.html"
    context_object_name = "doacao"


class DoacaoCreateView(LoginRequiredMixin, CreateView):
    model = Doacao
    form_class = DoacaoForm
    template_name = "doacoes/form.html"

    def get_initial(self):
        inicial = super().get_initial()
        categoria = self.request.GET.get("categoria")
        if categoria in Categoria.values:
            inicial["categoria"] = categoria
        return inicial

    def form_valid(self, form):
        form.instance.doador = self.request.user
        form.instance.status = Status.REGISTRADA
        resposta = super().form_valid(form)
        messages.success(self.request, "Doação registrada. Obrigado por doar!")
        return resposta

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        contexto.update(modo="nova", guia=GUIA_CATEGORIAS)
        return contexto


class RefazerDoacaoView(DoacaoCreateView):
    """'Doar de novo': abre o formulário já preenchido com os dados de uma doação antiga."""

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            self.original = get_object_or_404(Doacao, pk=kwargs["pk"], doador=request.user)
        return super().dispatch(request, *args, **kwargs)

    def get_initial(self):
        inicial = self.original.dados_para_refazer()
        ponto = self.original.ponto_coleta
        if ponto is not None and not ponto.ativo:
            inicial["ponto_coleta"] = None
        return inicial

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        contexto.update(modo="refazer", original=self.original)
        return contexto


class DoacaoUpdateView(DoacoesDoDoadorMixin, AlteravelMixin, UpdateView):
    form_class = DoacaoForm
    template_name = "doacoes/form.html"

    def form_valid(self, form):
        resposta = super().form_valid(form)
        messages.success(self.request, "Alterações salvas.")
        return resposta

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        contexto.update(modo="editar", guia=GUIA_CATEGORIAS)
        return contexto


class DoacaoDeleteView(DoacoesDoDoadorMixin, AlteravelMixin, DeleteView):
    template_name = "doacoes/excluir.html"
    context_object_name = "doacao"
    success_url = reverse_lazy("doacoes:minhas")

    def form_valid(self, form):
        titulo = self.object.titulo
        resposta = super().form_valid(form)
        messages.success(self.request, f"Doação “{titulo}” apagada.")
        return resposta
