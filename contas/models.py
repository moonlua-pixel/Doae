from django.conf import settings
from django.db import models
from django.db.models import Q

from .validators import validar_cpf, validar_telefone


class UF(models.TextChoices):
    AC = "AC", "Acre"
    AL = "AL", "Alagoas"
    AP = "AP", "Amapá"
    AM = "AM", "Amazonas"
    BA = "BA", "Bahia"
    CE = "CE", "Ceará"
    DF = "DF", "Distrito Federal"
    ES = "ES", "Espírito Santo"
    GO = "GO", "Goiás"
    MA = "MA", "Maranhão"
    MT = "MT", "Mato Grosso"
    MS = "MS", "Mato Grosso do Sul"
    MG = "MG", "Minas Gerais"
    PA = "PA", "Pará"
    PB = "PB", "Paraíba"
    PR = "PR", "Paraná"
    PE = "PE", "Pernambuco"
    PI = "PI", "Piauí"
    RJ = "RJ", "Rio de Janeiro"
    RN = "RN", "Rio Grande do Norte"
    RS = "RS", "Rio Grande do Sul"
    RO = "RO", "Rondônia"
    RR = "RR", "Roraima"
    SC = "SC", "Santa Catarina"
    SP = "SP", "São Paulo"
    SE = "SE", "Sergipe"
    TO = "TO", "Tocantins"


class PerfilDoador(models.Model):
    usuario = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="perfil"
    )
    telefone = models.CharField(
        "telefone", max_length=20, blank=True, validators=[validar_telefone]
    )
    cpf = models.CharField(
        "CPF",
        max_length=11,
        blank=True,
        validators=[validar_cpf],
        help_text="Opcional. Usado apenas para emitir comprovante de doação.",
    )
    cidade = models.CharField("cidade", max_length=100)
    uf = models.CharField("estado", max_length=2, choices=UF.choices)
    sobre = models.TextField(
        "sobre você",
        max_length=500,
        blank=True,
        help_text="Opcional. Conte por que você doa ou o que costuma ter para doar.",
    )
    criado_em = models.DateTimeField("criado em", auto_now_add=True)
    atualizado_em = models.DateTimeField("atualizado em", auto_now=True)

    class Meta:
        verbose_name = "perfil de doador"
        verbose_name_plural = "perfis de doadores"
        constraints = [
            models.UniqueConstraint(
                fields=["cpf"], condition=~Q(cpf=""), name="perfil_cpf_unico"
            )
        ]

    def __str__(self):
        return self.nome

    @property
    def nome(self):
        return self.usuario.get_full_name() or self.usuario.email or self.usuario.username

    @property
    def primeiro_nome(self):
        return self.usuario.first_name or self.nome

    @property
    def iniciais(self):
        partes = [p for p in self.nome.split() if p]
        if not partes:
            return "?"
        if len(partes) == 1:
            return partes[0][:2].upper()
        return (partes[0][0] + partes[-1][0]).upper()

    @property
    def cpf_formatado(self):
        if len(self.cpf) != 11:
            return ""
        c = self.cpf
        return f"{c[:3]}.{c[3:6]}.{c[6:9]}-{c[9:]}"

    @property
    def telefone_formatado(self):
        d = "".join(ch for ch in self.telefone if ch.isdigit())
        if len(d) == 11:
            return f"({d[:2]}) {d[2:7]}-{d[7:]}"
        if len(d) == 10:
            return f"({d[:2]}) {d[2:6]}-{d[6:]}"
        return self.telefone
