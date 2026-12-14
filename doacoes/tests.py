from io import StringIO
from datetime import timedelta

from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from contas.tests import criar_doador

from .models import Categoria, Doacao, PontoColeta, Status, formatar_quantidade


def amanha(dias=1):
    return timezone.localdate() + timedelta(days=dias)


class BaseDoacaoTest(TestCase):
    def setUp(self):
        self.doador = criar_doador()
        self.outro = criar_doador(email="outro@exemplo.com")
        self.ponto_geral = PontoColeta.objects.create(
            nome="Ponto Geral", endereco="Rua 1", bairro="Centro", cidade="Recife", uf="PE",
            horario="9h às 17h",
        )
        self.ponto_livros = PontoColeta.objects.create(
            nome="Só Livros", endereco="Rua 2", bairro="Boa Vista", cidade="Recife", uf="PE",
            horario="9h às 17h", aceita_roupas=False, aceita_sapatos=False, aceita_alimentos=False,
        )
        self.client.force_login(self.doador)

    def dados(self, **extra):
        base = {
            "categoria": "roupas",
            "titulo": "  Casacos   de inverno ",
            "quantidade": 4,
            "conservacao": "usado",
            "tamanho": "M e G",
            "data_validade": "",
            "descricao": "",
            "modalidade": "ponto",
            "ponto_coleta": self.ponto_geral.pk,
            "endereco_retirada": "",
            "data_prevista": amanha(3).isoformat(),
        }
        base.update(extra)
        return base

    def criar(self, doador=None, **extra):
        valores = {
            "doador": doador or self.doador,
            "categoria": "livros",
            "titulo": "Livros de história",
            "quantidade": 3,
            "conservacao": "seminovo",
            "modalidade": "ponto",
            "ponto_coleta": self.ponto_geral,
            "data_prevista": amanha(5),
        }
        valores.update(extra)
        return Doacao.objects.create(**valores)


class PaginasPublicasTests(TestCase):
    def test_home(self):
        resposta = self.client.get(reverse("home"))
        self.assertContains(resposta, "Alimentos não perecíveis")
        self.assertContains(resposta, "Criar perfil de doador")

    def test_pontos_iniciais_da_migracao(self):
        self.assertGreaterEqual(PontoColeta.objects.count(), 5)

    def test_pontos_filtrados(self):
        resposta = self.client.get(reverse("pontos"), {"categoria": "alimentos"})
        self.assertContains(resposta, "Banco de Alimentos Solidário")
        self.assertNotContains(resposta, "Biblioteca Comunitária Vila Nova")
        resposta = self.client.get(reverse("pontos"), {"q": "belo horizonte"})
        self.assertContains(resposta, "Monteiro Lobato")
        self.assertNotContains(resposta, "Jardim Esperança")

    def test_paginas_privadas_exigem_login(self):
        for nome in ["doacoes:minhas", "doacoes:nova"]:
            resposta = self.client.get(reverse(nome))
            self.assertEqual(resposta.status_code, 302)
            self.assertIn(reverse("contas:entrar"), resposta.url)


class QuantidadeTests(TestCase):
    def test_plural_por_categoria(self):
        self.assertEqual(formatar_quantidade(Categoria.SAPATOS, 1), "1 par")
        self.assertEqual(formatar_quantidade(Categoria.SAPATOS, 3), "3 pares")
        self.assertEqual(formatar_quantidade(Categoria.ROUPAS, 2), "2 peças")
        self.assertEqual(formatar_quantidade(Categoria.ALIMENTOS, 10), "10 itens")


class CriarDoacaoTests(BaseDoacaoTest):
    url = reverse("doacoes:nova")

    def test_formulario_com_categoria_pre_selecionada(self):
        resposta = self.client.get(self.url, {"categoria": "sapatos"})
        self.assertEqual(resposta.context["form"].initial["categoria"], "sapatos")

    def test_cria_doacao_de_roupas(self):
        resposta = self.client.post(self.url, self.dados())
        doacao = Doacao.objects.get()
        self.assertRedirects(resposta, doacao.get_absolute_url())
        self.assertEqual(doacao.doador, self.doador)
        self.assertEqual(doacao.titulo, "Casacos de inverno")
        self.assertEqual(doacao.status, Status.REGISTRADA)

    def test_status_enviado_pelo_doador_e_ignorado(self):
        self.client.post(self.url, self.dados(status="recebida"))
        self.assertEqual(Doacao.objects.get().status, Status.REGISTRADA)

    def test_conservacao_obrigatoria_fora_de_alimentos(self):
        resposta = self.client.post(self.url, self.dados(conservacao=""))
        self.assertFormError(resposta.context["form"], "conservacao", "Informe o estado de conservação.")

    def test_alimentos_exigem_validade(self):
        resposta = self.client.post(self.url, self.dados(categoria="alimentos", conservacao=""))
        self.assertFormError(
            resposta.context["form"], "data_validade", "Informe a validade mais próxima dos alimentos."
        )

    def test_alimentos_com_validade_curta(self):
        resposta = self.client.post(
            self.url,
            self.dados(categoria="alimentos", data_validade=amanha(10).isoformat()),
        )
        self.assertFalse(resposta.context["form"].is_valid())
        self.assertIn("data_validade", resposta.context["form"].errors)

    def test_alimentos_validos_limpam_campos_que_nao_se_aplicam(self):
        self.client.post(
            self.url,
            self.dados(categoria="alimentos", data_validade=amanha(120).isoformat()),
        )
        doacao = Doacao.objects.get()
        self.assertEqual(doacao.conservacao, "")
        self.assertEqual(doacao.tamanho, "")
        self.assertEqual(doacao.quantidade_formatada, "4 itens")

    def test_livros_descartam_validade_e_tamanho(self):
        self.client.post(
            self.url,
            self.dados(categoria="livros", data_validade=amanha(60).isoformat()),
        )
        doacao = Doacao.objects.get()
        self.assertIsNone(doacao.data_validade)
        self.assertEqual(doacao.tamanho, "")

    def test_ponto_precisa_aceitar_categoria(self):
        resposta = self.client.post(self.url, self.dados(ponto_coleta=self.ponto_livros.pk))
        self.assertIn("ponto_coleta", resposta.context["form"].errors)
        self.assertFalse(Doacao.objects.exists())

    def test_ponto_inativo_nao_aparece(self):
        self.ponto_geral.ativo = False
        self.ponto_geral.save()
        resposta = self.client.post(self.url, self.dados())
        self.assertIn("ponto_coleta", resposta.context["form"].errors)

    def test_retirada_exige_endereco_e_descarta_ponto(self):
        resposta = self.client.post(self.url, self.dados(modalidade="retirada"))
        self.assertIn("endereco_retirada", resposta.context["form"].errors)
        self.client.post(
            self.url, self.dados(modalidade="retirada", endereco_retirada="Rua das Flores, 10")
        )
        doacao = Doacao.objects.get()
        self.assertIsNone(doacao.ponto_coleta)

    def test_data_prevista_no_passado_ou_longe_demais(self):
        resposta = self.client.post(self.url, self.dados(data_prevista=amanha(-1).isoformat()))
        self.assertIn("data_prevista", resposta.context["form"].errors)
        resposta = self.client.post(self.url, self.dados(data_prevista=amanha(200).isoformat()))
        self.assertIn("data_prevista", resposta.context["form"].errors)

    def test_quantidade_minima(self):
        resposta = self.client.post(self.url, self.dados(quantidade=0))
        self.assertIn("quantidade", resposta.context["form"].errors)


class ListaEDetalheTests(BaseDoacaoTest):
    def test_lista_mostra_apenas_doacoes_do_doador(self):
        self.criar(titulo="Minha doação")
        self.criar(doador=self.outro, titulo="Doação de outra pessoa")
        resposta = self.client.get(reverse("doacoes:minhas"))
        self.assertContains(resposta, "Minha doação")
        self.assertNotContains(resposta, "Doação de outra pessoa")

    def test_filtros(self):
        self.criar(titulo="Livros A")
        self.criar(titulo="Sapatos B", categoria="sapatos", conservacao="novo")
        self.criar(titulo="Livros recebidos", status=Status.RECEBIDA)
        resposta = self.client.get(reverse("doacoes:minhas"), {"categoria": "sapatos"})
        self.assertContains(resposta, "Sapatos B")
        self.assertNotContains(resposta, "Livros A")
        resposta = self.client.get(reverse("doacoes:minhas"), {"status": "recebida"})
        self.assertContains(resposta, "Livros recebidos")
        self.assertNotContains(resposta, "Livros A")

    def test_lista_vazia_convida_a_doar(self):
        resposta = self.client.get(reverse("doacoes:minhas"))
        self.assertContains(resposta, "Você ainda não registrou nenhuma doação")

    def test_detalhe_de_outro_doador_da_404(self):
        alheia = self.criar(doador=self.outro)
        for nome in ["detalhe", "editar", "excluir", "refazer"]:
            resposta = self.client.get(reverse(f"doacoes:{nome}", args=[alheia.pk]))
            self.assertEqual(resposta.status_code, 404, nome)

    def test_paginacao(self):
        for i in range(12):
            self.criar(titulo=f"Doação {i}")
        resposta = self.client.get(reverse("doacoes:minhas"))
        self.assertEqual(len(resposta.context["doacoes"]), 10)
        resposta = self.client.get(reverse("doacoes:minhas"), {"page": 2})
        self.assertEqual(len(resposta.context["doacoes"]), 2)


class EditarDoacaoTests(BaseDoacaoTest):
    def test_editar(self):
        doacao = self.criar()
        resposta = self.client.post(
            reverse("doacoes:editar", args=[doacao.pk]),
            self.dados(categoria="livros", titulo="Livros revisados", quantidade=8),
        )
        self.assertRedirects(resposta, doacao.get_absolute_url())
        doacao.refresh_from_db()
        self.assertEqual(doacao.titulo, "Livros revisados")
        self.assertEqual(doacao.quantidade, 8)

    def test_editar_mantem_status(self):
        doacao = self.criar(status=Status.CONFIRMADA)
        self.client.post(reverse("doacoes:editar", args=[doacao.pk]), self.dados(categoria="livros"))
        doacao.refresh_from_db()
        self.assertEqual(doacao.status, Status.CONFIRMADA)

    def test_nao_edita_doacao_recebida(self):
        doacao = self.criar(status=Status.RECEBIDA)
        resposta = self.client.post(
            reverse("doacoes:editar", args=[doacao.pk]), self.dados(titulo="Mudado")
        )
        self.assertRedirects(resposta, doacao.get_absolute_url())
        doacao.refresh_from_db()
        self.assertEqual(doacao.titulo, "Livros de história")


class ExcluirDoacaoTests(BaseDoacaoTest):
    def test_confirmacao_e_exclusao(self):
        doacao = self.criar()
        resposta = self.client.get(reverse("doacoes:excluir", args=[doacao.pk]))
        self.assertContains(resposta, "Apagar esta doação?")
        resposta = self.client.post(reverse("doacoes:excluir", args=[doacao.pk]))
        self.assertRedirects(resposta, reverse("doacoes:minhas"))
        self.assertFalse(Doacao.objects.filter(pk=doacao.pk).exists())

    def test_nao_exclui_doacao_recebida(self):
        doacao = self.criar(status=Status.RECEBIDA)
        self.client.post(reverse("doacoes:excluir", args=[doacao.pk]))
        self.assertTrue(Doacao.objects.filter(pk=doacao.pk).exists())

    def test_nao_exclui_doacao_alheia(self):
        alheia = self.criar(doador=self.outro)
        resposta = self.client.post(reverse("doacoes:excluir", args=[alheia.pk]))
        self.assertEqual(resposta.status_code, 404)
        self.assertTrue(Doacao.objects.filter(pk=alheia.pk).exists())


class RefazerDoacaoTests(BaseDoacaoTest):
    def test_formulario_vem_preenchido_sem_datas(self):
        original = self.criar(status=Status.RECEBIDA, descricao="Coleção completa")
        resposta = self.client.get(reverse("doacoes:refazer", args=[original.pk]))
        inicial = resposta.context["form"].initial
        self.assertEqual(inicial["titulo"], "Livros de história")
        self.assertEqual(inicial["descricao"], "Coleção completa")
        self.assertEqual(inicial["ponto_coleta"], self.ponto_geral.pk)
        self.assertNotIn("data_prevista", inicial)
        self.assertContains(resposta, "Doar de novo")

    def test_refazer_cria_nova_doacao_e_mantem_original(self):
        original = self.criar(status=Status.RECEBIDA)
        self.client.post(
            reverse("doacoes:refazer", args=[original.pk]), self.dados(categoria="livros")
        )
        self.assertEqual(Doacao.objects.count(), 2)
        nova = Doacao.objects.exclude(pk=original.pk).get()
        self.assertEqual(nova.status, Status.REGISTRADA)
        original.refresh_from_db()
        self.assertEqual(original.status, Status.RECEBIDA)


class DadosDemoTests(TestCase):
    def test_comando_cria_e_e_idempotente(self):
        call_command("dados_demo", stdout=StringIO())
        call_command("dados_demo", stdout=StringIO())
        self.assertEqual(Doacao.objects.count(), 3)
        for doacao in Doacao.objects.all():
            doacao.full_clean()
