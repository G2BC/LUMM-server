# LUMM-server

## Requisitos

- Python 3.12
- Make para os atalhos locais
- uv (https://docs.astral.sh/uv/getting-started/installation/)
- Docker + Docker Compose (para ambiente completo com API, DB, Redis e MinIO)

### Acesso ao Infisical

Os atalhos com `:infisical` exigem os seguintes pré-requisitos.

- [CLI do Infisical](https://infisical.com/docs/cli/overview) instalada.
- Acesso à organização **G2BC** no Infisical Cloud (US).
- Permissão para ler os segredos da raiz (`/`) do ambiente `dev` no projeto `LUMM-server`.

Se ainda não tiver acesso, peça à equipe responsável pela G2BC um convite para
a organização e a permissão de leitura no projeto. Para trabalhar com o `.env`
local, você pode pular essa configuração.

## Setup local (sem Docker)

### 1. Clonar o repositório

```bash
git clone git@github.com:G2BC/LUMM-server.git
cd LUMM-server
```

### 2. Sincronizar dependências

```bash
uv sync --dev
```

### 3. Ativar ambiente virtual (opcional)

```bash
source .venv/bin/activate       # Linux/macOS
.venv\Scripts\activate          # Windows
```

### 4. Escolher a origem das variáveis

Por padrão, os atalhos leem o arquivo `.env` da raiz. Se ele ainda não existir,
copie `.env.example` para `.env` e preencha os valores locais, incluindo `DATABASE_URL`.

Para usar o Infisical, execute `infisical login` e escolha Infisical Cloud (US)
e a organização G2BC. O arquivo `.infisical.yaml` vincula a CLI ao projeto
`LUMM-server`. Os atalhos com `:infisical` usam a raiz de `dev` e ignoram o arquivo `.env`.

### 5. Aplicar migrações e iniciar a API

Com o banco disponível, escolha uma coluna e execute os comandos na raiz do repositório.

| Operação | Arquivo local | Infisical |
| --- | --- | --- |
| Aplicar migrações | `make migrate` | `make migrate:infisical` |
| Iniciar a API | `make dev` | `make dev:infisical` |
| Subir o Docker | `make up` | `make up:infisical` |
| Encerrar o Docker | `make down` | `make down:infisical` |

Para criar uma migração com o arquivo local, use
`uv run --env-file .env flask db migrate -m "mensagem"`.

## Setup com Docker (recomendado para desenvolvimento)

Para subir ambiente completo com restore de banco e bootstrap de MinIO, siga:

- [docker/dev/README.md](docker/dev/README.md)

## Dev Container (VS Code/Cursor)

1. Siga primeiro o setup de Docker em [docker/dev/README.md](docker/dev/README.md) (incluindo `app-policy.json` e `backup.dump`).
2. Abra o projeto normalmente para usar o `.env`. Para usar o Infisical, feche o editor e abra o projeto com `infisical run --env=dev --path=/ -- code .` para que o Compose herde as variáveis. Execute `Dev Containers: Reopen in Container`.
3. Na primeira criação do container, o comando `uv sync --dev` roda automaticamente.

## Produção

O deploy, o reinício, o snapshot e as sincronizações usam a ação local
[`load-production`](.github/actions/load-production/action.yml). Ela autentica por
[OIDC](https://infisical.com/docs/integrations/cicd/githubactions) e injeta a raiz de
`prod` no ambiente do job. O build da imagem não requer segredos.

1. No GitHub, crie o ambiente `production` e restrinja os deployments à branch
   `main` e às tags de release confiáveis.
2. No Infisical, conceda à Machine Identity do servidor leitura apenas da raiz
   de `prod` em `LUMM-server`. Configure o OIDC do GitHub com estes valores.
   - Discovery URL e issuer — `https://token.actions.githubusercontent.com`
   - Audience — `https://github.com/G2BC`
   - Subject — `repo:G2BC/LUMM-server:environment:production`
3. Em **Settings → Environments → production → Environment variables**, salve
   o ID da identidade em `INFISICAL_IDENTITY_ID`.
4. Confirme `APP_ENV=production`, `DATABASE_URL`, `SECRET_KEY` e `API_KEY` em
   `prod`. Faça o primeiro deploy com uma tag que contenha a integração.

Para atualizar as variáveis da API após uma rotação, execute **Restart Container**.
O workflow verifica se a tag de `APP_DIR` corresponde à imagem do container e
recria o serviço com a imagem local. O reinício manual é imediato por padrão.

Para automatizar, configure o Make para validar a assinatura do webhook do
Infisical e filtrar `secrets.modified` na raiz de `prod` do projeto `LUMM-server`.
Envie `{"ref":"main","inputs":{"refresh":true}}` por POST para
`/repos/G2BC/LUMM-server/actions/workflows/restart-container.yml/dispatches`
na API do GitHub. Cada evento reinicia uma espera de 30 segundos. Os reinícios
e deploys em produção entram na mesma fila.

Ao incluir uma variável da API, atualize `.env.example` e a seção
`services.api.environment` nos dois arquivos Compose.

### ⚠️ Mantenha as regras de Lint e Formatação

Para garantir a consistência e a qualidade do código neste projeto, **antes de mesclar uma PR**, certifique-se de que seu código passou na ferramenta de lint e formatação (`ruff`) durante a execução da action de CI.

### 🛠️ Dicas

Rode `uv run ruff check .` e `uv run ruff format .` antes de commitar.

## 📄 Licença

Distribuído sob a Licença MIT. Veja `LICENSE` para mais informações.
