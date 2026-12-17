# FR CODE LABS — Suporte Remoto

Cliente de suporte remoto personalizado da **FR CODE LABS** (versão `1.0.17`), baseado no RustDesk OSS 1.5.5.
Servidor ID, Relay e chave pública Ed25519 injetados em tempo de compilação via GitHub Secrets e ofuscados no binário.

## Perfis

| Perfil | Nome Visível | Nome Interno | Realizar conexão | Receber conexão | Autorização | Windows | macOS | Linux (Debian/Ubuntu/Mint) |
|---|---|---|---|---|---|---|---|---|
| Full | **FR CODE LABS** | `FRCodeLabs` | Sim, usando IDs do servidor | Sim | Senha padrão, senha temporária de 8 dígitos ou aprovação local | Instalável (`.exe`) | App / DMG | Pacote `.deb` (com serviço `systemd`) |
| QS | **FR CODE LABS QS** | `FRCodeLabsQS` | Bloqueado no núcleo | Sim | Senha padrão, senha temporária de 8 dígitos ou aprovação local | Portátil (executável único) | App / DMG | Pacote `.deb` (sem serviço em 2º plano) |

Os perfis possuem diretórios e identificadores próprios (`FRCodeLabs` e `FRCodeLabsQS`), evitando misturar preferências e serviços.
O **Full** permite realizar e receber suporte, suporta salvar a senha nas conexões de saída ("Lembrar senha"), preserva sessões recentes/favoritos mesmo sem a pasta Documentos e monitora/repara automaticamente o serviço do Windows.
O **QS (Quick Support)** é estritamente receptor: não instala serviços em segundo plano, não realiza conexões de saída e encerra totalmente a execução ao fechar a janela.

Ambos os perfis usam exclusivamente o **tema dark** fixo por padrão, com as cores de marca da **FR CODE LABS**.

## Configuração operacional nos fontes públicos

Os ZIPs públicos de fontes omitem a senha padrão, os endereços ID/relay e a
chave pública da operação. O JSON, as constantes Rust e o arquivo de chave
ficam sem esses valores; exemplos na documentação usam domínios fictícios.
Para compilar, informe seu servidor, sua chave pública e uma senha própria
conforme `LEIA-ANTES-DE-COMPILAR.md` dentro do ZIP. Essa proteção de publicação
não altera as credenciais dos executáveis existentes. O empacotador verifica
o conteúdo para impedir que esses valores reapareçam em outro arquivo exportado.

## QS adicional para Windows 32 bits

No QS Windows x64/x86, desde 1.0.17, **Iniciar com o Windows** e **Iniciar
minimizado** vêm marcados por padrão. As escolhas ficam salvas. O início
automático ocorre ao entrar na conta atual e usa o portátil original, que deve
permanecer na pasta. Desde 1.0.18, iniciar minimizado só se aplica ao login
automático do Windows: o QS fica na bandeja de notificações, com Abrir e Sair.
Executar manualmente mostra a janela normalmente. Fechar encerra o QS.
O Full não recebe essas opções.

Desde a release 1.0.14, o QS x86 acompanha sempre o Full x64 e o QS x64 na
release principal. `python scripts/prepare-release.py` exige os três pacotes
Windows e os fontes sanitizados antes de preparar a publicação conjunta.

O build x64 continua em `scripts/build-windows.ps1`. Para gerar somente o QS
x86 baseado em Sciter, use `scripts/build-windows-x86.ps1`, com fontes/cache
isolados e saída `FRCodeLabsQS-<versão>-x86.exe`. O novo pacote não substitui o
Full x64 ou o QS x64. Consulte [WINDOWS-QS-X86.md](docs/WINDOWS-QS-X86.md).

O alvo é Windows 7 SP1, mas a execução nesse sistema permanece pendente até
validação real ou em VM. A atualização x86 usa asset próprio e helper nativo;
recursos da interface Flutter não são automaticamente herdados pela interface Sciter.

## Configuração Fixa de Segurança e Senha Padrão

- Servidor Rendezvous/ID e Relay Server: injetados via Secrets (`FR_ID_SERVER` e `FR_RELAY_SERVER`) e ofuscados no binário (com suporte opcional a `FR_LEGACY_ID_SERVER`, `FR_LEGACY_RELAY_SERVER` e `FR_LEGACY_PUBLIC_KEY` durante migração de servidor).
- Criptografia: Chave pública Ed25519 incorporada no binário.
- Senhas fixas de recebimento (`FR_DEFAULT_PASSWORD` e `FR_SECONDARY_PASSWORD`): permitem acesso de suporte além da senha temporária de 8 dígitos e da aprovação local (sem envio automático nas conexões de saída).
- A tela de configurações de rede e servidor fica oculta para os usuários.
- O Full recusa conexões para servidores externos (`ID@servidor`) e acesso direto por IP.

## Auto-Update Próprio (`roneicouto/frcodelabs-releases`)

Os aplicativos **Full** e **QS** verificam atualizações exclusivamente no repositório público da **FR CODE LABS** configurado em `config/client.json` (`"update_repository": "roneicouto/frcodelabs-releases"`):
- Nunca consultam nem instalam pacotes do repositório oficial do RustDesk nem do CFLink.
- No Windows, validam tamanho e hash `SHA-256` do pacote antes de aplicar a atualização automática (tanto no modo portátil quanto no modo instalado).
- Para publicar uma nova versão no auto-update, crie uma Release (ex.: tag `v1.0.17`) no repositório público `https://github.com/roneicouto/frcodelabs-releases` anexando os pacotes gerados em `dist/`:
  - `FRCodeLabs-Windows-Full-install.exe`
  - `FRCodeLabs-Windows-QS.exe`
  - `FRCodeLabs-Windows-QS-x86.exe`
  - `FRCodeLabs-macOS-Full-arm64.dmg`
  - `FRCodeLabs-macOS-QS-arm64.dmg`
  - `FRCodeLabs-Linux-Full-amd64.deb`
  - `FRCodeLabs-Linux-QS-amd64.deb`
  - `FRCodeLabs-1.0.17-source.zip`, `FRCodeLabs-1.0.17-qs-x86-source.zip`, `SHA256SUMS.txt` e `release-manifest.json`

## Identidade Visual e Paleta

- **Empresa**: FR CODE LABS
- **Produto**: FR CODE LABS / FR CODE LABS QS (Versão `1.0.17`)
- **Símbolo**: [branding/cf-link-symbol.png](branding/cf-link-symbol.png)
- **Wordmark**: [branding/cf-link-wordmark.png](branding/cf-link-wordmark.png)
- **Paleta de Cores**:
  - Azul Primário: `#306BEB` (RGB: 48, 107, 235)
  - Turquesa Secundário: `#06D0D7` (RGB: 6, 208, 215)
  - Ciano: `#04B1D6` (RGB: 4, 177, 214)
  - Verde-água claro: `#B1D9D6` (RGB: 177, 217, 214)
  - Fundo Dark: `#111827`
  - Superfície: `#1F2937`
  - Texto: `#F9FAFB`

## Compilação Automática (GitHub Actions)

O repositório inclui workflows prontos do GitHub Actions em `.github/workflows/`:

- `.github/workflows/build-windows.yml`: compila automaticamente no ambiente Windows os executáveis `FRCodeLabs-1.0.17-install.exe` (`FRCodeLabs-Windows-Full-install.exe`), `FRCodeLabsQS-1.0.17.exe` (`FRCodeLabs-Windows-QS.exe`) e `FRCodeLabsQS-1.0.17-x86.exe` (`FRCodeLabs-Windows-QS-x86.exe`).
- `.github/workflows/build-macos.yml`: compila automaticamente no ambiente macOS os instaladores DMG e pacotes `.app` para Apple Silicon e Intel.
- `.github/workflows/build-linux.yml`: compila automaticamente no ambiente Linux (`ubuntu-22.04` para máxima compatibilidade com Debian, Ubuntu e Linux Mint) os pacotes `.deb` `FRCodeLabs-1.0.17-amd64.deb` (`FRCodeLabs-Linux-Full-amd64.deb`) e `FRCodeLabsQS-1.0.17-amd64.deb` (`FRCodeLabs-Linux-QS-amd64.deb`).

Para disparar a compilação:
Basta acessar a aba **Actions** no GitHub e rodar o workflow desejado via `workflow_dispatch` (manualmente) ou criando uma tag/push.

## Compilação Local

### Windows x64

No Windows com Python, Git, Flutter 3.24.5 e Visual Studio C++ instalados:

```powershell
.\scripts\setup-windows.ps1
.\scripts\build-windows.ps1 -Profile both
```

Saídas geradas em `dist/windows/`:
- `dist/windows/FRCodeLabs-1.0.17-install.exe` e `dist/windows/FRCodeLabs-Windows-Full-install.exe`: instalador Full.
- `dist/windows/FRCodeLabsQS-1.0.17.exe` e `dist/windows/FRCodeLabs-Windows-QS.exe`: executável único QS x64, sem instalação.
- `dist/windows/FRCodeLabsQS-1.0.17-x86.exe` e `dist/windows/FRCodeLabs-Windows-QS-x86.exe`: executável único QS x86 (Sciter).

### macOS (Apple Silicon / Intel)

No macOS com Xcode, Rust, Python e Flutter configurados:

```bash
bash scripts/setup-macos.sh
bash scripts/build-macos.sh both
```

Saídas geradas em `dist/macos/`:
- `dist/macos/FRCodeLabs-1.0.17-<arch>.dmg` e `dist/macos/FRCodeLabs-macOS-Full-<arch>.dmg`
- `dist/macos/FRCodeLabsQS-1.0.17-<arch>.dmg` e `dist/macos/FRCodeLabs-macOS-QS-<arch>.dmg`

### Linux (Debian / Ubuntu / Linux Mint)

No Debian, Ubuntu ou Linux Mint x86_64:

```bash
bash scripts/setup-linux.sh
bash scripts/build-linux.sh both
python3 scripts/verify-linux.py both
```

Saídas geradas em `dist/linux/`:
- `dist/linux/FRCodeLabs-1.0.17-amd64.deb` e `dist/linux/FRCodeLabs-Linux-Full-amd64.deb`: instalador Full com serviço `frcodelabs.service` (`systemd`).
- `dist/linux/FRCodeLabsQS-1.0.17-amd64.deb` e `dist/linux/FRCodeLabs-Linux-QS-amd64.deb`: pacote QS sem serviço em segundo plano.

Para instalar no Debian / Ubuntu / Linux Mint:

```bash
sudo apt install ./dist/linux/FRCodeLabs-Linux-Full-amd64.deb
# ou para o Quick Support:
sudo apt install ./dist/linux/FRCodeLabs-Linux-QS-amd64.deb
```

## Pacote de Fontes Correspondentes (Licença AGPLv3)

Conforme a licença AGPLv3 do RustDesk, ao distribuir os binários executáveis aos clientes, disponibilize também o código-fonte correspondente:

```bash
python3 scripts/package-source.py
```

Gera o arquivo `dist/FRCodeLabs-1.0.17-source.zip` (ou `dist/FRCodeLabs-1.0.17-qs-x86-source.zip` com `--variant qs-x86`).
Créditos preservados em `LICENCE` e `docs/NOTICE.txt`.
