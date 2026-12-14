# Doaê

Plataforma web para doar **livros, roupas, sapatos e alimentos não perecíveis**.
A pessoa cria um perfil de doador, registra o que vai doar, escolhe entre levar
a um ponto de coleta ou pedir a retirada, e acompanha cada doação até ela ser
recebida. Dá para **editar**, **apagar** ou **doar de novo** (refazer uma doação
antiga com os dados já preenchidos).

Feito com Django 6.1, sem frameworks de front-end. CSS e JavaScript próprios.

## Funcionalidades

**Perfil de doador**
- Cadastro com nome, e-mail, cidade e estado. Telefone e CPF são opcionais.
  O CPF é validado pelos dígitos verificadores e não pode se repetir.
- Login por e-mail, troca de senha, edição do perfil.
- Página de perfil com o resumo das doações por categoria.
- Exclusão da conta (pede a senha e apaga também as doações).

**Doações**
- Quatro categorias: livros, roupas, sapatos e alimentos não perecíveis.
- O formulário se adapta à categoria:
  - livros, roupas e sapatos pedem o estado de conservação;
  - roupas e sapatos aceitam tamanhos;
  - alimentos pedem a validade mais próxima, que precisa ter pelo menos
    30 dias de folga na data da entrega.
- Entrega em ponto de coleta (a lista só mostra pontos que recebem a
  categoria escolhida) ou retirada no endereço.
- A data prevista precisa estar entre hoje e daqui a 90 dias.
- Lista "Minhas doações" com filtros por categoria e situação, e paginação.
- Andamento de cada doação: **Registrada → Confirmada → Recebida**.
- **Editar** e **Apagar** ficam disponíveis até a doação ser recebida. Depois
  disso ela vira histórico.
- **Doar de novo** abre uma nova doação já preenchida com os dados da antiga.
  Só as datas ficam em branco.
- Cada doador vê e altera só as próprias doações. As de outras pessoas dão 404.

**Área pública**
- Página inicial com as categorias, como funciona e números da comunidade.
- Pontos de coleta com busca por cidade, bairro ou nome, e filtro por categoria.

**Administração** (`/admin/`)
- Gestão de doações com filtros, busca e ações em lote para marcar como
  *confirmada* ou *recebida*.
- Cadastro de pontos de coleta, com o que cada um aceita e se está ativo.
- Perfis de doador, também dentro da tela de usuários.

## Como rodar

Requer Python 3.12 ou mais novo.

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate           # cria o banco e 5 pontos de coleta de exemplo
python manage.py dados_demo        # opcional: doador de demonstração
python manage.py createsuperuser   # opcional: acesso ao /admin/
python manage.py runserver
```

Abra http://127.0.0.1:8000. O doador de demonstração entra com
`demo@doae.local` / `doar-faz-bem-2026`.

> Ao criar o superusuário, use o e-mail também como nome de usuário. Assim
> você consegue entrar pela tela de login do site, além do `/admin/`.

## Testes

```bash
python manage.py test
```

São 50 testes, cobrindo cadastro, login, perfil, exclusão de conta, validações
da doação por categoria, isolamento entre doadores e o fluxo de criar, editar,
apagar e doar de novo.

## Produção

Configure por variáveis de ambiente:

| Variável | Padrão | Descrição |
|---|---|---|
| `DJANGO_DEBUG` | `True` | Use `False` em produção. |
| `DJANGO_SECRET_KEY` | chave de dev | Obrigatória quando `DEBUG=False`. |
| `DJANGO_ALLOWED_HOSTS` | `localhost,127.0.0.1,[::1]` | Domínios separados por vírgula. |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | vazio | Ex.: `https://doae.exemplo.org` |
| `DJANGO_DB_PATH` | `db.sqlite3` | Caminho do banco SQLite. |
| `DJANGO_SECURE_SSL_REDIRECT` | `True` | Redireciona HTTP para HTTPS. |
| `DJANGO_HSTS_SECONDS` | `0` | Ative depois de confirmar que o HTTPS funciona. |

```bash
export DJANGO_DEBUG=False DJANGO_SECRET_KEY="$(python -c 'import secrets; print(secrets.token_urlsafe(50))')"
python manage.py collectstatic --noinput
python manage.py migrate
gunicorn doae.wsgi
```

Os arquivos estáticos são servidos pelo WhiteNoise.

## Estrutura

```
doae/        configurações, URLs e WSGI/ASGI
contas/      perfil de doador: cadastro, login, perfil, exclusão de conta
doacoes/     doações e pontos de coleta: modelos, regras, telas, admin, testes
templates/   HTML (base, includes, contas, doacoes)
static/      css/doae.css e js/doacao-form.js
```

## O que foi corrigido do projeto anterior

O repositório tinha uma lista de tarefas em Django com estes erros, todos
resolvidos na reescrita:

- `tarefas_form.html`: `{ %endif%}` malformado quebrava a página de criação
  (`TemplateSyntaxError`).
- `tarefas_list.html`: tags `{% url 'tarefa_update pk = tarefa.id %'}` inválidas
  quebravam a lista assim que existisse uma tarefa.
- `TarefaUpdateView` usava o campo inexistente `Terminado_em` (`FieldError`).
- Faltava o template `tarefas_confirm_delete.html`, então excluir dava erro.
- `TarefaCompleteView` usava a variável indefinida `tarefa` e não tinha rota.
- `terminado_em` sem `blank=True` tornava obrigatório um campo opcional.
- `Responsavel` sem `__str__` aparecia como "Responsavel object (1)".
- A rota `create` não tinha nome, então não dava para usá-la em `{% url %}`.
- `SECRET_KEY` fixa no código, `ALLOWED_HOSTS` vazio, idioma `en-us`, e
  `db.sqlite3` e `__pycache__` versionados.
