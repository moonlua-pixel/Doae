from django import forms
from django.contrib.auth import get_user_model, password_validation
from django.contrib.auth.forms import AuthenticationForm

from .models import UF, PerfilDoador
from .validators import somente_digitos, validar_cpf, validar_telefone

User = get_user_model()


def _email_em_uso(email, exceto=None):
    qs = User.objects.filter(email__iexact=email) | User.objects.filter(username__iexact=email)
    if exceto is not None:
        qs = qs.exclude(pk=exceto.pk)
    return qs.exists()


def _cpf_em_uso(cpf, exceto=None):
    qs = PerfilDoador.objects.filter(cpf=cpf)
    if exceto is not None:
        qs = qs.exclude(pk=exceto.pk)
    return bool(cpf) and qs.exists()


class CamposPerfilMixin(forms.Form):
    """Limpezas compartilhadas entre cadastro e edição de perfil."""

    def clean_nome(self):
        nome = " ".join(self.cleaned_data["nome"].split())
        if len(nome) < 3:
            raise forms.ValidationError("Informe seu nome completo.")
        return nome

    def clean_cpf(self):
        cpf = somente_digitos(self.cleaned_data.get("cpf"))
        validar_cpf(cpf)
        perfil = getattr(self, "perfil_atual", None)
        if _cpf_em_uso(cpf, exceto=perfil):
            raise forms.ValidationError("Este CPF já está ligado a outro perfil de doador.")
        return cpf

    def clean_telefone(self):
        telefone = somente_digitos(self.cleaned_data.get("telefone"))
        validar_telefone(telefone)
        return telefone

    def clean_cidade(self):
        return " ".join(self.cleaned_data["cidade"].split())


class CadastroForm(CamposPerfilMixin):
    nome = forms.CharField(label="Nome completo", max_length=150)
    email = forms.EmailField(label="E-mail", help_text="Você vai usar este e-mail para entrar.")
    telefone = forms.CharField(
        label="Telefone (opcional)",
        required=False,
        max_length=20,
        help_text="Com DDD. Usamos só para combinar retiradas.",
    )
    cidade = forms.CharField(label="Cidade", max_length=100)
    uf = forms.ChoiceField(label="Estado", choices=[("", "Selecione")] + list(UF.choices))
    cpf = forms.CharField(
        label="CPF (opcional)",
        required=False,
        max_length=14,
        help_text="Só se quiser receber comprovante de doação.",
    )
    senha1 = forms.CharField(
        label="Senha",
        strip=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
        help_text="Pelo menos 8 caracteres, sem ser só números.",
    )
    senha2 = forms.CharField(
        label="Repita a senha",
        strip=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["nome"].widget.attrs["autocomplete"] = "name"
        self.fields["email"].widget.attrs["autocomplete"] = "email"
        self.fields["telefone"].widget.attrs.update(autocomplete="tel", inputmode="tel")
        self.fields["cidade"].widget.attrs["autocomplete"] = "address-level2"
        self.fields["cpf"].widget.attrs["inputmode"] = "numeric"

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if _email_em_uso(email):
            raise forms.ValidationError("Já existe uma conta com este e-mail. Tente entrar.")
        return email

    def clean(self):
        dados = super().clean()
        senha1, senha2 = dados.get("senha1"), dados.get("senha2")
        if senha1 and senha2 and senha1 != senha2:
            self.add_error("senha2", "As senhas não são iguais.")
        elif senha1:
            usuario_temp = User(
                username=dados.get("email", ""),
                email=dados.get("email", ""),
                first_name=dados.get("nome", ""),
            )
            try:
                password_validation.validate_password(senha1, usuario_temp)
            except forms.ValidationError as erro:
                self.add_error("senha1", erro)
        return dados

    def save(self):
        dados = self.cleaned_data
        partes = dados["nome"].split(" ", 1)
        usuario = User.objects.create_user(
            username=dados["email"],
            email=dados["email"],
            password=dados["senha1"],
            first_name=partes[0][:150],
            last_name=(partes[1] if len(partes) > 1 else "")[:150],
        )
        PerfilDoador.objects.create(
            usuario=usuario,
            telefone=dados["telefone"],
            cpf=dados["cpf"],
            cidade=dados["cidade"],
            uf=dados["uf"],
        )
        return usuario


class EntrarForm(AuthenticationForm):
    username = forms.EmailField(
        label="E-mail", widget=forms.EmailInput(attrs={"autofocus": True, "autocomplete": "email"})
    )

    error_messages = {
        "invalid_login": "E-mail ou senha incorretos. Confira e tente de novo.",
        "inactive": "Esta conta está desativada.",
    }

    def clean_username(self):
        return self.cleaned_data["username"].strip().lower()


class PerfilForm(CamposPerfilMixin, forms.ModelForm):
    nome = forms.CharField(label="Nome completo", max_length=150)
    email = forms.EmailField(label="E-mail", help_text="Também é o seu login.")

    class Meta:
        model = PerfilDoador
        fields = ["telefone", "cidade", "uf", "cpf", "sobre"]
        labels = {"telefone": "Telefone (opcional)", "cpf": "CPF (opcional)"}
        widgets = {"sobre": forms.Textarea(attrs={"rows": 4})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.perfil_atual = self.instance
        usuario = self.instance.usuario
        self.fields["nome"].initial = usuario.get_full_name()
        self.fields["email"].initial = usuario.email
        self.order_fields(["nome", "email", "telefone", "cidade", "uf", "cpf", "sobre"])
        self.fields["cpf"].widget.attrs["inputmode"] = "numeric"
        self.fields["telefone"].widget.attrs["inputmode"] = "tel"

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if _email_em_uso(email, exceto=self.instance.usuario):
            raise forms.ValidationError("Este e-mail já é usado por outra conta.")
        return email

    def save(self, commit=True):
        perfil = super().save(commit=False)
        usuario = perfil.usuario
        partes = self.cleaned_data["nome"].split(" ", 1)
        usuario.first_name = partes[0][:150]
        usuario.last_name = (partes[1] if len(partes) > 1 else "")[:150]
        usuario.email = self.cleaned_data["email"]
        usuario.username = self.cleaned_data["email"]
        if commit:
            usuario.save()
            perfil.save()
        return perfil


class ExcluirContaForm(forms.Form):
    senha = forms.CharField(
        label="Sua senha",
        strip=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "current-password"}),
    )

    def __init__(self, usuario, *args, **kwargs):
        self.usuario = usuario
        super().__init__(*args, **kwargs)

    def clean_senha(self):
        senha = self.cleaned_data["senha"]
        if not self.usuario.check_password(senha):
            raise forms.ValidationError("Senha incorreta.")
        return senha
