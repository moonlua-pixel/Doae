from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth import views as auth_views
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Sum
from django.shortcuts import redirect, render
from django.urls import reverse_lazy
from django.views.decorators.http import require_http_methods

from doacoes.models import Categoria, Doacao

from .forms import CadastroForm, EntrarForm, ExcluirContaForm, PerfilForm
from .models import PerfilDoador


def obter_perfil(usuario):
    """Garante que toda conta tenha um perfil (ex.: superusuários criados pelo terminal)."""
    perfil, _ = PerfilDoador.objects.get_or_create(usuario=usuario)
    return perfil


@require_http_methods(["GET", "POST"])
def cadastro(request):
    if request.user.is_authenticated:
        return redirect("doacoes:minhas")
    form = CadastroForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        usuario = form.save()
        login(request, usuario, backend="django.contrib.auth.backends.ModelBackend")
        messages.success(
            request, f"Perfil de doador criado. Boas-vindas, {usuario.first_name}!"
        )
        return redirect("doacoes:nova")
    return render(request, "contas/cadastro.html", {"form": form})


class EntrarView(auth_views.LoginView):
    template_name = "contas/entrar.html"
    authentication_form = EntrarForm
    redirect_authenticated_user = True


class SairView(auth_views.LogoutView):
    pass


@login_required
def perfil(request):
    perfil = obter_perfil(request.user)
    doacoes = Doacao.objects.filter(doador=request.user)
    totais = doacoes.aggregate(qtd=Count("id"), itens=Sum("quantidade"))
    por_categoria = {
        linha["categoria"]: linha
        for linha in doacoes.values("categoria").annotate(qtd=Count("id"), itens=Sum("quantidade"))
    }
    categorias = [
        {
            "valor": valor,
            "rotulo": rotulo,
            "qtd": por_categoria.get(valor, {}).get("qtd", 0),
            "itens": por_categoria.get(valor, {}).get("itens") or 0,
        }
        for valor, rotulo in Categoria.choices
    ]
    return render(
        request,
        "contas/perfil.html",
        {
            "perfil": perfil,
            "total_doacoes": totais["qtd"] or 0,
            "total_itens": totais["itens"] or 0,
            "categorias": categorias,
            "perfil_incompleto": not (perfil.cidade and perfil.uf),
        },
    )


@login_required
@require_http_methods(["GET", "POST"])
def editar_perfil(request):
    perfil = obter_perfil(request.user)
    form = PerfilForm(request.POST or None, instance=perfil)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Perfil atualizado.")
        return redirect("contas:perfil")
    return render(request, "contas/editar_perfil.html", {"form": form})


class TrocarSenhaView(auth_views.PasswordChangeView):
    template_name = "contas/trocar_senha.html"
    success_url = reverse_lazy("contas:perfil")

    def form_valid(self, form):
        resposta = super().form_valid(form)
        messages.success(self.request, "Senha alterada.")
        return resposta


@login_required
@require_http_methods(["GET", "POST"])
def excluir_conta(request):
    form = ExcluirContaForm(request.user, request.POST or None)
    total = Doacao.objects.filter(doador=request.user).count()
    if request.method == "POST" and form.is_valid():
        usuario = request.user
        logout(request)
        usuario.delete()
        messages.success(request, "Sua conta e suas doações foram apagadas.")
        return redirect("home")
    return render(request, "contas/excluir_conta.html", {"form": form, "total_doacoes": total})
