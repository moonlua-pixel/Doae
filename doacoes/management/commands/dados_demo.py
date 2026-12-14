from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.utils import timezone

from contas.models import PerfilDoador
from doacoes.models import Categoria, Conservacao, Doacao, Modalidade, PontoColeta, Status

EMAIL_DEMO = "demo@doae.local"
SENHA_DEMO = "doar-faz-bem-2026"


class Command(BaseCommand):
    help = "Cria um doador de demonstração com algumas doações (não use em produção)."

    def handle(self, *args, **options):
        User = get_user_model()
        usuario, criado = User.objects.get_or_create(
            username=EMAIL_DEMO,
            defaults={"email": EMAIL_DEMO, "first_name": "Ana", "last_name": "Demonstração"},
        )
        if criado:
            usuario.set_password(SENHA_DEMO)
            usuario.save()
        PerfilDoador.objects.get_or_create(
            usuario=usuario, defaults={"cidade": "São Paulo", "uf": "SP", "telefone": "11987654321"}
        )

        if usuario.doacoes.exists():
            self.stdout.write("O doador de demonstração já tem doações. Nada foi alterado.")
        else:
            hoje = timezone.localdate()
            geral = PontoColeta.objects.filter(
                aceita_livros=True, aceita_roupas=True, aceita_sapatos=True, aceita_alimentos=True
            ).first()
            Doacao.objects.bulk_create(
                [
                    Doacao(
                        doador=usuario,
                        categoria=Categoria.LIVROS,
                        titulo="Coleção de livros infantis",
                        descricao="Contos clássicos e livros ilustrados para 4 a 8 anos.",
                        quantidade=12,
                        conservacao=Conservacao.SEMINOVO,
                        modalidade=Modalidade.PONTO,
                        ponto_coleta=geral,
                        data_prevista=hoje + timedelta(days=3),
                    ),
                    Doacao(
                        doador=usuario,
                        categoria=Categoria.ROUPAS,
                        titulo="Casacos e blusas de frio",
                        quantidade=6,
                        conservacao=Conservacao.USADO,
                        tamanho="M e G",
                        modalidade=Modalidade.RETIRADA,
                        endereco_retirada="Rua Exemplo, 100, ap. 12, Centro, São Paulo",
                        data_prevista=hoje + timedelta(days=7),
                        status=Status.CONFIRMADA,
                    ),
                    Doacao(
                        doador=usuario,
                        categoria=Categoria.ALIMENTOS,
                        titulo="Cesta básica",
                        descricao="Arroz, feijão, óleo e macarrão.",
                        quantidade=15,
                        data_validade=hoje + timedelta(days=200),
                        modalidade=Modalidade.PONTO,
                        ponto_coleta=geral,
                        data_prevista=hoje - timedelta(days=10),
                        status=Status.RECEBIDA,
                    ),
                ]
            )
            self.stdout.write(self.style.SUCCESS("Doações de demonstração criadas."))

        self.stdout.write(f"Entre com {EMAIL_DEMO} / {SENHA_DEMO}")
