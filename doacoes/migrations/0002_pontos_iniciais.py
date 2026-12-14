"""Cadastra pontos de coleta de exemplo. Edite ou desative-os no admin."""

from django.db import migrations

PONTOS = [
    {
        "nome": "Biblioteca Comunitária Vila Nova",
        "endereco": "Rua das Acácias, 210",
        "bairro": "Vila Nova",
        "cidade": "São Paulo",
        "uf": "SP",
        "horario": "Seg. a sex., 9h às 18h",
        "aceita_livros": True,
        "aceita_roupas": False,
        "aceita_sapatos": False,
        "aceita_alimentos": False,
    },
    {
        "nome": "Centro Comunitário Jardim Esperança",
        "endereco": "Av. Brasil, 1500",
        "bairro": "Jardim Esperança",
        "cidade": "São Paulo",
        "uf": "SP",
        "horario": "Seg. a sáb., 8h às 17h",
    },
    {
        "nome": "Paróquia São José — Sala de Doações",
        "endereco": "Praça da Matriz, 45",
        "bairro": "Centro",
        "cidade": "Campinas",
        "uf": "SP",
        "horario": "Ter. a sáb., 9h às 16h",
        "aceita_livros": False,
    },
    {
        "nome": "Banco de Alimentos Solidário",
        "endereco": "Rua do Comércio, 980",
        "bairro": "Mercado",
        "cidade": "Rio de Janeiro",
        "uf": "RJ",
        "horario": "Seg. a sex., 7h às 15h",
        "aceita_livros": False,
        "aceita_roupas": False,
        "aceita_sapatos": False,
        "aceita_alimentos": True,
    },
    {
        "nome": "Escola Estadual Monteiro Lobato",
        "endereco": "Rua Professora Maria, 77",
        "bairro": "Savassi",
        "cidade": "Belo Horizonte",
        "uf": "MG",
        "horario": "Seg. a sex., 13h às 18h",
        "aceita_alimentos": False,
    },
]


def criar_pontos(apps, schema_editor):
    PontoColeta = apps.get_model("doacoes", "PontoColeta")
    for dados in PONTOS:
        PontoColeta.objects.get_or_create(nome=dados["nome"], defaults=dados)


def remover_pontos(apps, schema_editor):
    PontoColeta = apps.get_model("doacoes", "PontoColeta")
    PontoColeta.objects.filter(nome__in=[p["nome"] for p in PONTOS], doacoes__isnull=True).delete()


class Migration(migrations.Migration):
    dependencies = [("doacoes", "0001_initial")]

    operations = [migrations.RunPython(criar_pontos, remover_pontos)]
