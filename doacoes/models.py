from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.urls import reverse


class Categoria(models.TextChoices):
    LIVROS = "livros", "Livros"
    ROUPAS = "roupas", "Roupas"
    SAPATOS = "sapatos", "Sapatos"
    ALIMENTOS = "alimentos", "Alimentos não perecíveis"


# Unidade de contagem de cada categoria (singular, plural).
UNIDADES = {
    Categoria.LIVROS: ("livro", "livros"),
    Categoria.ROUPAS: ("peça", "peças"),
    Categoria.SAPATOS: ("par", "pares"),
    Categoria.ALIMENTOS: ("item", "itens"),
}

CATEGORIAS_COM_TAMANHO = {Categoria.ROUPAS, Categoria.SAPATOS}

# Dias mínimos de validade que um alimento precisa ter na data de entrega.
VALIDADE_MINIMA_DIAS = 30


def formatar_quantidade(categoria, quantidade):
    singular, plural = UNIDADES.get(categoria, ("item", "itens"))
    return f"{quantidade} {singular if quantidade == 1 else plural}"


class Conservacao(models.TextChoices):
    NOVO = "novo", "Novo"
    SEMINOVO = "seminovo", "Seminovo, pouco uso"
    USADO = "usado", "Usado, em bom estado"


class Modalidade(models.TextChoices):
    PONTO = "ponto", "Vou levar a um ponto de coleta"
    RETIRADA = "retirada", "Quero que retirem no meu endereço"


class Status(models.TextChoices):
    REGISTRADA = "registrada", "Registrada"
    CONFIRMADA = "confirmada", "Confirmada"
    RECEBIDA = "recebida", "Recebida"


class PontoColeta(models.Model):
    nome = models.CharField("nome", max_length=120)
    endereco = models.CharField("endereço", max_length=200)
    bairro = models.CharField("bairro", max_length=80)
    cidade = models.CharField("cidade", max_length=100)
    uf = models.CharField("estado", max_length=2)
    horario = models.CharField("horário de atendimento", max_length=120)
    aceita_livros = models.BooleanField("aceita livros", default=True)
    aceita_roupas = models.BooleanField("aceita roupas", default=True)
    aceita_sapatos = models.BooleanField("aceita sapatos", default=True)
    aceita_alimentos = models.BooleanField("aceita alimentos", default=True)
    ativo = models.BooleanField("ativo", default=True)

    class Meta:
        verbose_name = "ponto de coleta"
        verbose_name_plural = "pontos de coleta"
        ordering = ["cidade", "nome"]

    def __str__(self):
        return f"{self.nome} ({self.bairro}, {self.cidade})"

    def aceita(self, categoria):
        return bool(getattr(self, f"aceita_{categoria}", False))

    @property
    def categorias_aceitas(self):
        return [rotulo for valor, rotulo in Categoria.choices if self.aceita(valor)]

    @property
    def codigos_aceitos(self):
        return " ".join(valor for valor, _ in Categoria.choices if self.aceita(valor))


class Doacao(models.Model):
    doador = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="doacoes",
        verbose_name="doador",
    )
    categoria = models.CharField("categoria", max_length=20, choices=Categoria.choices)
    titulo = models.CharField(
        "o que você vai doar",
        max_length=120,
        help_text="Um resumo curto, por exemplo: 'Livros infantis' ou 'Casacos de inverno'.",
    )
    descricao = models.TextField(
        "detalhes",
        blank=True,
        max_length=1000,
        help_text="Opcional. Títulos, marcas, cores, faixa etária, o que ajudar quem recebe.",
    )
    quantidade = models.PositiveSmallIntegerField(
        "quantidade",
        validators=[MinValueValidator(1), MaxValueValidator(999)],
        help_text="Livros, peças de roupa, pares de sapato ou itens de alimento.",
    )
    conservacao = models.CharField(
        "estado de conservação", max_length=20, choices=Conservacao.choices, blank=True
    )
    tamanho = models.CharField(
        "tamanhos",
        max_length=40,
        blank=True,
        help_text="Opcional. Ex.: P, M e G; 38 a 40; infantil 6 anos.",
    )
    data_validade = models.DateField(
        "validade mais próxima",
        null=True,
        blank=True,
        help_text=f"A data de validade que vence primeiro. Precisa faltar pelo menos "
        f"{VALIDADE_MINIMA_DIAS} dias na data da entrega.",
    )
    modalidade = models.CharField(
        "como vai entregar", max_length=20, choices=Modalidade.choices, default=Modalidade.PONTO
    )
    ponto_coleta = models.ForeignKey(
        PontoColeta,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="doacoes",
        verbose_name="ponto de coleta",
    )
    endereco_retirada = models.CharField(
        "endereço para retirada",
        max_length=255,
        blank=True,
        help_text="Rua, número, complemento, bairro e cidade.",
    )
    data_prevista = models.DateField(
        "data prevista",
        help_text="Quando você pretende entregar ou quer que a retirada aconteça.",
    )
    status = models.CharField(
        "situação", max_length=20, choices=Status.choices, default=Status.REGISTRADA
    )
    criado_em = models.DateTimeField("registrada em", auto_now_add=True)
    atualizado_em = models.DateTimeField("atualizada em", auto_now=True)

    class Meta:
        verbose_name = "doação"
        verbose_name_plural = "doações"
        ordering = ["-criado_em", "-id"]
        indexes = [models.Index(fields=["doador", "status"])]

    def __str__(self):
        return f"{self.titulo} ({self.quantidade_formatada})"

    def get_absolute_url(self):
        return reverse("doacoes:detalhe", kwargs={"pk": self.pk})

    @property
    def quantidade_formatada(self):
        return formatar_quantidade(self.categoria, self.quantidade or 0)

    @property
    def pode_alterar(self):
        """Doações já recebidas viram histórico: não podem ser editadas nem apagadas."""
        return self.status != Status.RECEBIDA

    @property
    def usa_tamanho(self):
        return self.categoria in CATEGORIAS_COM_TAMANHO

    @property
    def e_alimento(self):
        return self.categoria == Categoria.ALIMENTOS

    def dados_para_refazer(self):
        """Campos copiados quando o doador escolhe 'Doar de novo'. Datas ficam em branco."""
        return {
            "categoria": self.categoria,
            "titulo": self.titulo,
            "descricao": self.descricao,
            "quantidade": self.quantidade,
            "conservacao": self.conservacao,
            "tamanho": self.tamanho,
            "modalidade": self.modalidade,
            "ponto_coleta": self.ponto_coleta_id,
            "endereco_retirada": self.endereco_retirada,
        }

    def clean(self):
        """Regras que valem para qualquer origem (site ou admin)."""
        erros = {}
        if self.categoria not in Categoria.values:
            return

        if self.categoria == Categoria.ALIMENTOS:
            self.conservacao = ""
            if not self.data_validade:
                erros["data_validade"] = "Informe a validade mais próxima dos alimentos."
        else:
            self.data_validade = None
            if not self.conservacao:
                erros["conservacao"] = "Informe o estado de conservação."

        if self.categoria not in CATEGORIAS_COM_TAMANHO:
            self.tamanho = ""

        if self.modalidade == Modalidade.PONTO:
            self.endereco_retirada = ""
            if not self.ponto_coleta_id:
                erros["ponto_coleta"] = "Escolha o ponto de coleta onde vai entregar."
            elif not self.ponto_coleta.aceita(self.categoria):
                erros["ponto_coleta"] = (
                    f"Este ponto não recebe {Categoria(self.categoria).label.lower()}. "
                    "Escolha outro ponto."
                )
        elif self.modalidade == Modalidade.RETIRADA:
            self.ponto_coleta = None
            if not self.endereco_retirada.strip():
                erros["endereco_retirada"] = "Informe o endereço para a retirada."

        if erros:
            raise ValidationError(erros)
