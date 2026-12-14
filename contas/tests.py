from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from doacoes.models import Doacao

from .models import PerfilDoador
from .validators import validar_cpf

User = get_user_model()

CPF_VALIDO = "52998224725"
SENHA = "uma-senha-bem-forte-123"


def criar_doador(email="ana@exemplo.com", senha=SENHA, **perfil):
    usuario = User.objects.create_user(
        username=email, email=email, password=senha, first_name="Ana", last_name="Souza"
    )
    dados = {"cidade": "São Paulo", "uf": "SP"}
    dados.update(perfil)
    PerfilDoador.objects.create(usuario=usuario, **dados)
    return usuario


class ValidadorCpfTests(TestCase):
    def test_cpf_valido_com_e_sem_mascara(self):
        validar_cpf(CPF_VALIDO)
        validar_cpf("529.982.247-25")

    def test_cpf_invalido(self):
        from django.core.exceptions import ValidationError

        for cpf in ["12345678900", "11111111111", "123"]:
            with self.assertRaises(ValidationError):
                validar_cpf(cpf)


class CadastroTests(TestCase):
    url = reverse("contas:cadastro")

    def dados(self, **extra):
        base = {
            "nome": "Bruno Lima",
            "email": "Bruno@Exemplo.com",
            "cidade": "Campinas",
            "uf": "SP",
            "telefone": "(19) 99876-5432",
            "cpf": "529.982.247-25",
            "senha1": SENHA,
            "senha2": SENHA,
        }
        base.update(extra)
        return base

    def test_cria_usuario_e_perfil_e_faz_login(self):
        resposta = self.client.post(self.url, self.dados())
        self.assertRedirects(resposta, reverse("doacoes:nova"))
        usuario = User.objects.get(email="bruno@exemplo.com")
        self.assertEqual(usuario.username, "bruno@exemplo.com")
        self.assertEqual(usuario.first_name, "Bruno")
        self.assertEqual(usuario.perfil.cpf, CPF_VALIDO)
        self.assertEqual(usuario.perfil.telefone, "19998765432")
        self.assertEqual(int(self.client.session["_auth_user_id"]), usuario.pk)

    def test_email_duplicado(self):
        criar_doador(email="bruno@exemplo.com")
        resposta = self.client.post(self.url, self.dados())
        self.assertContains(resposta, "Já existe uma conta com este e-mail")

    def test_senhas_diferentes(self):
        resposta = self.client.post(self.url, self.dados(senha2="outra-coisa-456"))
        self.assertContains(resposta, "As senhas não são iguais")
        self.assertFalse(User.objects.exists())

    def test_senha_fraca(self):
        resposta = self.client.post(self.url, self.dados(senha1="123", senha2="123"))
        self.assertEqual(resposta.status_code, 200)
        self.assertFalse(User.objects.exists())

    def test_cpf_invalido_e_duplicado(self):
        resposta = self.client.post(self.url, self.dados(cpf="111.111.111-11"))
        self.assertContains(resposta, "Informe um CPF válido")
        criar_doador(email="outra@exemplo.com", cpf=CPF_VALIDO)
        resposta = self.client.post(self.url, self.dados())
        self.assertContains(resposta, "Este CPF já está ligado a outro perfil")

    def test_cpf_e_telefone_sao_opcionais(self):
        resposta = self.client.post(self.url, self.dados(cpf="", telefone=""))
        self.assertEqual(resposta.status_code, 302)
        # Dois perfis sem CPF não violam a restrição de CPF único.
        self.client.logout()
        resposta = self.client.post(self.url, self.dados(email="c@exemplo.com", cpf="", telefone=""))
        self.assertEqual(resposta.status_code, 302)


class EntrarSairTests(TestCase):
    def setUp(self):
        self.usuario = criar_doador()

    def test_entrar_com_email_em_qualquer_caixa(self):
        resposta = self.client.post(
            reverse("contas:entrar"), {"username": "ANA@exemplo.com", "password": SENHA}
        )
        self.assertRedirects(resposta, reverse("doacoes:minhas"))

    def test_senha_errada(self):
        resposta = self.client.post(
            reverse("contas:entrar"), {"username": "ana@exemplo.com", "password": "errada"}
        )
        self.assertContains(resposta, "E-mail ou senha incorretos")

    def test_sair(self):
        self.client.force_login(self.usuario)
        resposta = self.client.post(reverse("contas:sair"))
        self.assertRedirects(resposta, reverse("home"))
        self.assertNotIn("_auth_user_id", self.client.session)


class PerfilTests(TestCase):
    def setUp(self):
        self.usuario = criar_doador()
        self.client.force_login(self.usuario)

    def test_perfil_exige_login(self):
        self.client.logout()
        resposta = self.client.get(reverse("contas:perfil"))
        self.assertRedirects(resposta, f"{reverse('contas:entrar')}?next={reverse('contas:perfil')}")

    def test_ver_perfil(self):
        resposta = self.client.get(reverse("contas:perfil"))
        self.assertContains(resposta, "Ana Souza")
        self.assertContains(resposta, "São Paulo – SP")

    def test_editar_perfil_atualiza_email_e_login(self):
        resposta = self.client.post(
            reverse("contas:editar_perfil"),
            {
                "nome": "Ana Maria Souza",
                "email": "nova@exemplo.com",
                "telefone": "",
                "cidade": "Santos",
                "uf": "SP",
                "cpf": "",
                "sobre": "Doo livros todo semestre.",
            },
        )
        self.assertRedirects(resposta, reverse("contas:perfil"))
        self.usuario.refresh_from_db()
        self.assertEqual(self.usuario.username, "nova@exemplo.com")
        self.assertEqual(self.usuario.last_name, "Maria Souza")
        self.assertEqual(self.usuario.perfil.cidade, "Santos")

    def test_superusuario_sem_perfil_ganha_perfil(self):
        admin = User.objects.create_superuser("admin", "admin@exemplo.com", SENHA)
        self.client.force_login(admin)
        resposta = self.client.get(reverse("contas:perfil"))
        self.assertContains(resposta, "Complete seu perfil")
        self.assertTrue(PerfilDoador.objects.filter(usuario=admin).exists())

    def test_trocar_senha(self):
        resposta = self.client.post(
            reverse("contas:trocar_senha"),
            {"old_password": SENHA, "new_password1": "outra-senha-forte-789", "new_password2": "outra-senha-forte-789"},
        )
        self.assertRedirects(resposta, reverse("contas:perfil"))
        self.usuario.refresh_from_db()
        self.assertTrue(self.usuario.check_password("outra-senha-forte-789"))


class ExcluirContaTests(TestCase):
    def setUp(self):
        self.usuario = criar_doador()
        self.client.force_login(self.usuario)

    def test_senha_errada_nao_exclui(self):
        resposta = self.client.post(reverse("contas:excluir"), {"senha": "errada"})
        self.assertContains(resposta, "Senha incorreta")
        self.assertTrue(User.objects.filter(pk=self.usuario.pk).exists())

    def test_exclui_conta_e_doacoes(self):
        from datetime import timedelta

        from django.utils import timezone

        Doacao.objects.create(
            doador=self.usuario,
            categoria="livros",
            titulo="Livros",
            quantidade=2,
            conservacao="usado",
            modalidade="retirada",
            endereco_retirada="Rua A, 1",
            data_prevista=timezone.localdate() + timedelta(days=2),
        )
        resposta = self.client.post(reverse("contas:excluir"), {"senha": SENHA})
        self.assertRedirects(resposta, reverse("home"))
        self.assertFalse(User.objects.filter(pk=self.usuario.pk).exists())
        self.assertFalse(Doacao.objects.exists())
