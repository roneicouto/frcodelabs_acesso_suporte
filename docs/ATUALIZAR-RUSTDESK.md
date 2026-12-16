# Atualizar a base RustDesk do CF Link

Atualizar o RustDesk original e publicar uma nova versão do CF Link são etapas
distintas. O CF Link incorpora modificações de marca, tema, servidor e permissões;
uma atualização automática do cliente original não reaplica essas modificações.
Por isso, `allow-auto-update` fica desabilitado no cliente personalizado.

## Base preparada em 1.0.21

A base está fixada em [RustDesk 1.5.5](https://github.com/rustdesk/rustdesk/releases/tag/1.5.5),
commit `c8fcee54fa301850cbe22190e0c2dc38ba4f67bf`, com `hbb_common`
`4aa4ed26519b15ede45ca3fa5b955c687b4cd3ae`. Preserve as correções upstream de
autenticação do IPC do serviço portátil (`src/server/portable_service.rs` e
`src/ipc.rs`) ao reaplicar a personalização.

A função de entrada Sciter em 1.5.5 retorna `std::process::ExitCode`.
O hook `cf_qs_x86::run_helper()` deve rodar antes do controle de serviço;
valide o helper real com `scripts/tests/verify-update-windows-x86.ps1`.
Não aceite uma substituição silenciosa sem encontrar o ponto de entrada.

Windows mantém Rust 1.75.0 e Flutter 3.24.5. As bibliotecas x64 ficam em
`.tools/windows-x64-installed`, acessíveis pelo shim `.tools/windows-x64-vcpkg`;
o executável vcpkg permanece em `.tools/vcpkg`. O QS x86 conserva sua instalação
separada em `.tools/vcpkg/installed`. Não execute os dois manifests no mesmo
diretório de instalação: o vcpkg pode remover os pacotes da outra arquitetura.

No macOS Apple Silicon, o upstream usa Flutter 3.44.9 e seus patches oficiais
de fontes e lockfile. Os scripts aplicam esses ajustes somente no Mac ARM64;
Windows e Mac Intel continuam com Flutter 3.24.5. Não copie o lockfile já
adaptado para 3.44 sobre `config/flutter-pubspec.lock`, que é a base 3.24.
Veja [MACBOOK.md](MACBOOK.md). A compilação e o teste real no Mac continuam necessários.

Não publique uma release apenas por atualizar a base. Preserve os DMGs antigos
com sua versão real até receber os novos pacotes compilados no Mac.

### Arquivos e fluxos afetados nesta atualização

- `config/source-lock.json` e `config/client.json`: ativam a base 1.5.5 e o
  domínio do principal, necessários à atualização solicitada. O tráfego de
  registro/relay passa a resolver esse domínio; o legado continua no Full.
- `scripts/prepare-windows-x86.py` → `src/main.rs` Sciter: adapta o helper de
  atualização à entrada que agora retorna `ExitCode`. Sem isso, atualizar e
  reiniciar não chama o helper. O hook usa verificação explícita do trecho.
- `scripts/prepare.py` → `libs/portable/build.rs`: fixa nos wrappers a versão
  CF Link, inclusive os campos numéricos das propriedades Windows, evitando
  apresentar a versão upstream como versão do produto personalizado.
- `scripts/env.ps1`, setup e build x86: separam as bibliotecas x64/x86 para
  preservar ambos os builds; isso altera o ambiente de compilação.
- Scripts macOS e `common.dart`/lockfile adaptados no Mac ARM64: acompanham o
  SDK exigido pelo upstream. A validação em macOS continua pendente.

A troca da base também incorpora os demais caminhos nativos upstream.
Conexão real, captura/controle, clipboard, elevação e serviços precisam do
piloto descrito em `VALIDACAO-WINDOWS.md`; os testes locais não substituem esse atendimento.

## Procedimento

Para versões Windows a partir de 1.0.22, preserve a geração e a validação de
`cf_bundle_manifest.json`, a verificação da extração e a publicação dos metadados
por último. Siga [Validação de atualização Windows](VALIDAR-ATUALIZACAO-WINDOWS.md).
O módulo `scripts/cf_install_copy.rs` é copiado para o núcleo e precisa acompanhar
os fontes públicos sanitizados e a preparação Sciter x86.

Nesta correção, `copy_raw_cmd` do Windows delega a cópia dos perfis CF ao módulo
verificado; os caminhos de instalação e atualização compartilham essa proteção.
O packer verifica o que foi extraído antes de lançar o cliente. O helper
`cf_update_windows.ps1` verifica o destino antes de confirmar sucesso e oferece
auditoria somente leitura. `cf_legal.dart` consulta a base carregada para mostrar
divergências. Essas alterações são necessárias porque metadados novos, isolados,
não comprovavam que os binários antigos haviam sido substituídos.

1. Escolha uma release estável no [repositório oficial](https://github.com/rustdesk/rustdesk/releases)
   e leia as notas, principalmente mudanças de segurança, servidor, Flutter e builds.
2. Crie uma branch/cópia de trabalho independente. Preserve o código e os pacotes
   da versão publicada para poder voltar a ela. Comece com um `upstream/` limpo
   da nova release, sem substituir a pasta de trabalho original.
3. Registre o tag e o commit exatos da nova base, incluindo o commit de
   `libs/hbb_common`. Consulte os workflows da nova release para as versões
   compatíveis de Rust, Flutter, vcpkg, bridge, Xcode e Android NDK/SDK.
4. Atualize os arquivos da tabela abaixo. Não basta trocar o número da versão
   em um JSON: alguns scripts ainda contêm valores fixos.
5. Revise os pontos usados pelo overlay e adapte somente os hooks necessários.
   `replace_once` deve interromper a preparação se encontrar código inesperado;
   investigue o erro, em vez de desativar essa verificação.
6. Gere o bridge novamente e compile Full e QS separadamente em cada plataforma.
   Para macOS, execute no Mac. Reavalie dependências e caches se o compilador,
   SDK, arquitetura ou conjunto de bibliotecas nativas mudar.
7. Execute os testes de política, verifique os pacotes e faça sessões reais
   entre dois dispositivos. Confirme também a compatibilidade com o servidor OSS
   existente; não presuma que toda nova versão de cliente mantém essa compatibilidade.
8. Incremente a versão própria do CF Link, atualize os avisos, gere o pacote de
   fontes correspondente e os hashes. Distribua os pacotes personalizados e as
   fontes. Só publique depois da validação; preserve a versão anterior.

## Arquivos e valores que precisam de revisão

| Arquivo | Revisar ao atualizar a base |
|---|---|
| `config/client.json` | `upstream_tag` e versão própria `version`; conservar servidor, chave, senha de recebimento da marca e repositório público próprio de releases |
| `config/source-lock.json` | Tag, commit, submódulo, Rust/Flutter/bridge/vcpkg, mínimo macOS e hash do engine Windows quando aplicável |
| `config/android-vcpkg/vcpkg.json`, `config/macos-vcpkg/vcpkg.json` | Baseline e dependências de acordo com a nova base |
| `config/flutter-pubspec.lock` | Lockfile Dart resolvido com a versão compatível de Flutter da nova base |
| `scripts/setup-windows.ps1`, `scripts/env.ps1` | Tag, versões de ferramentas, dependências e preparação do SDK privado |
| `scripts/setup-android.ps1`, `scripts/build-android.ps1` | NDK/SDK, ferramentas de assinatura, arquitetura e `--build-number` |
| `scripts/setup-macos.sh`, `scripts/env-macos.sh`, `scripts/build-macos.sh` | Compatibilidade Xcode, CocoaPods, LLVM e versões do lock |
| `scripts/prepare-tools.py`, `scripts/prepare-macos-tools.py` | Patches Flutter: remover somente os que a nova base tornou desnecessários, adaptar os demais |
| `scripts/prepare.py`, `scripts/prepare-android.py`, `scripts/prepare-macos.py` | Trechos originais procurados pelo overlay, hooks e identidade |
| `scripts/cf_link.rs` | APIs de configuração e precedência das opções na nova base |
| `scripts/cf_update*.dart`, `scripts/cf_update_windows.ps1` | Consulta própria, seleção de sistema/perfil/arquitetura, integridade, confirmação, caminho da instalação e aplicação/reabertura |
| `scripts/cf_service*.dart`, `scripts/cf_service_windows.ps1` | Serviço do Full instalado no Windows, reparo nativo e proteção contra ciclos; QS/portátil excluídos |
| Futuro módulo/helper de atualização macOS | Após implementado, revisar integração, identidade/assinatura, destino do bundle, backup e recuperação; especificação em `docs/MACBOOK.md` |
| `scripts/prepare-sodium.py`, `vendor/libsodium-sys` | Se a nova base ainda precisa do patch e usa a mesma versão da dependência |
| `scripts/verify-windows.py` | Versão base lida de `config/client.json`, hoje `1.5.5` |
| `scripts/build-windows-x86.ps1`, `scripts/prepare-windows-x86.py`, `config/windows-x86*` | QS Sciter i686 separado: revisão/ABI do Sciter, runtime com hash, codecs/criptografia x86, Rust e alvo Windows 7 SP1 |
| `scripts/cf_qs_x86.rs`, `scripts/windows-x86/index.html` | Interface e atualizador nativo x86, asset próprio e confirmação/backup; alterações Flutter não são automaticamente portadas |
| `docs/NOTICE.txt`, `README.md`, guias e manifesto | Versões, atribuições e resultados realmente obtidos |

Os workflows e os lockfiles da **release escolhida** são a referência para a
atualização das ferramentas. Não troque tudo pela versão mais recente disponível
sem verificar compatibilidade. A personalização não autoriza alterar o submódulo
compartilhado arbitrariamente: fixe o commit previsto pela nova base.

## Regras a verificar em cada atualização

- Os dois servidores autorizados e suas chaves continuam incorporados, sem edição pela interface ou substituição pelo nome do EXE.
- Full recebe no principal e pode acessar os dois servidores autorizados
  durante a migração. Preserve `prepare_connection`, as chaves/relays por
  sessão, a consulta de presença por servidor e os IDs separados (`@novo`).
  Não reintroduza `validate_peer` com bloqueio indiscriminado de outro servidor
  nem alterne o servidor global ao mudar o seletor. Veja MIGRACAO-SERVIDORES.md.
- Preserve o modo Automático do Full: consulta paralela e limitada aos dois
  servidores, cancelamento e escolha explícita para IDs online em ambos.
  Recentes/favoritos e senhas lembradas fixam o destino. Nunca alterne servidor
  após senha incorreta ou recusa. A integração usa `queryOnlines` e o evento
  `callback_query_onlines` existentes, sem exigir geração de uma nova ponte.
- QS impede conexão de saída e inversão de lados. No modo portátil, encerra
  a disponibilidade ao fechar o aplicativo.
- Full e QS aceitam a senha padrão de recebimento definida pela marca e a senha
  temporária de oito caracteres, sem exibir a padrão na tela principal; a
  aprovação local continua disponível. Não reintroduza a regra antiga que
  proibia senha padrão no QS.
- Full não injeta a senha padrão nas conexões de saída. Lembrar senha é opcional
  por computador, conforme escolha do usuário; recentes e favoritos persistem,
  inclusive quando a pasta Documentos está indisponível.
- Escala inicial adaptada, escolhas manuais posteriores e versão na tela são preservadas.
- Consulta inicial/manual de atualizações usa o repositório da marca; o usuário
  decide se deseja baixar/aplicar. A atualização não troca dados ou identidade.
- O serviço Full instalado no Windows é verificado/iniciado/reparado quando
  necessário, com proteção contra ciclos. Não transformar isso em instalação
  automática de serviço no QS ou Full portátil. O QS Windows 1.0.19 instala
  serviço somente por ação explícita, conforme [QS instalado](QS-INSTALADO-WINDOWS.md).
  Preserve o caminho instalado no atualizador x64 e o fluxo nativo x86
  `--update`; nunca substitua só o EXE instalado pelo wrapper. Não restaure
  os antigos bloqueios QS Windows em `install_me`/`install_service` ou
  `disable-installation`. Não presuma implementação equivalente no Mac.
- Preferências Full/QS ficam separadas; dark permanece fixo em todas as janelas.
- Nome, ícones, notificações e “Sobre / Licenças” mantêm a identidade CF Link.
- A licença e os avisos continuam acessíveis, inclusive no QS; o ZIP distribuído
  contém as fontes da versão modificada, não apenas um link para o RustDesk original.

No Windows, carregue `scripts/env.ps1` e execute os dois testes descritos no guia
de personalização; depois rode `python scripts/verify-windows.py`. Use também
`docs/VALIDACAO-WINDOWS.md` para a sessão real. Testes de política e verificações
estáticas não comprovam captura de tela, controle remoto, permissões ou instalação.

Para o QS x86 adicional, siga [WINDOWS-QS-X86.md](WINDOWS-QS-X86.md) e execute
`python scripts/verify-windows-x86.py`. Preserve os pacotes/builds x64 e o asset
específico x86; teste a atualização nativa com
`scripts/tests/verify-update-windows-x86.ps1`. A intenção de suportar Windows 7
SP1 não substitui testar a versão recompilada nesse sistema.

## Publicação e atualização dos clientes instalados

Preserve as opções QS de inicialização da 1.0.17 ao atualizar a base:
`scripts/cf_qs_startup.rs` (preferências e HKCU/Run), `cf_qs_startup.dart`
(controles Flutter), `cf_qs_tray.rs` (ícone e menu nativos), os hooks de
`main.dart`/FFI e o equivalente Sciter. Desde 1.0.18, o Run passa
`--cf-qs-startup`; o wrapper retira esse argumento e transmite a origem por
`CFLINK_WINDOWS_STARTUP`. Somente o login automático pode ocultar a janela
na bandeja. Aberturas manuais e reinícios do atualizador devem abrir a janela.
Preserve o fallback visível se o ícone falhar e os testes nos dois modos.
`scripts/tests/verify-qs-tray.ps1` exercita o módulo real da bandeja em x64 e
x86 com uma janela isolada, sem modificar HKCU/Run ou conectar ao servidor.
O teste Sciter continua em `scripts/tests/verify-qs-x86-ui.py` nos modos
manual e login automático; complemente com login real no piloto.
As duas opções são ativas por padrão, mas um `N` salvo pelo usuário deve
continuar desativado após atualizar. Não registre o Full, um serviço ou o
executável extraído em temporários. O registro Run inicia na conta ao fazer
login, conforme a [documentação da Microsoft](https://learn.microsoft.com/en-us/windows/win32/setupapi/run-and-runonce-registry-keys).

**Toda release Windows deve incluir Full x64, QS x64 e QS x86**, com a mesma
versão, além dos fontes correspondentes. O QS x86 não deve ficar somente em
um preview separado. Compile os dois fluxos e prepare o conjunto completo:

```text
powershell -ExecutionPolicy Bypass -File scripts/build-windows.ps1 -SkipBridge
powershell -ExecutionPolicy Bypass -File scripts/build-windows-x86.ps1
python scripts/package-source.py
python scripts/package-source.py --variant qs-x86
python scripts/prepare-release.py
```

`prepare-release.py` exige os três executáveis Windows e os dois ZIPs, verifica
arquiteturas e privacidade dos fontes e prepara `dist/releases/<versão>/`.
Publique os arquivos desse diretório juntos, inclusive
`CFLink-Windows-QS-x86.exe`, manifesto e hashes. Os DMGs atuais permanecem
em 1.0.2 com sua versão real nos labels até serem recompilados no Mac.
Não substitua um pacote ausente por um binário antigo apenas renomeado.

Gere os fontes públicos com `scripts/package-source.py`: o exportador deixa
vazios os campos `default_receive_password`, `id_server` e `relay_server`, as
constantes Rust correspondentes e `assets/id_ed25519.pub`. Ele substitui também
referências operacionais na documentação por exemplos, inclui instruções para
definir servidor, chave pública e senha próprios e bloqueia cópias inesperadas
desses valores. Não publique o JSON privado nem um ZIP manual do diretório de
trabalho. Preserve a lógica e os scripts necessários à compilação; a credencial
operacional é configuração local, não uma substituição da oferta de fontes.
Depois de corrigir um ZIP já publicado, atualize também tamanho/SHA-256 no
manifesto e nos checksums, preservando os instaladores e a versão do aplicativo.

Essa limpeza é obrigatória em toda publicação e personalização, incluindo
Windows x64/x86, macOS e Android. Ela não sanitiza commits: mantenha a árvore
com configuração real em ambiente privado e revise separadamente qualquer
conteúdo enviado ao Git público, inclusive README, NOTICE, notas e logs.
Agentes de IA devem pedir os dados de conexão ausentes para compilar, explicar
que serão omitidos da publicação e nunca solicitar a chave privada. Siga a
[revisão obrigatória de publicação](PERSONALIZAR-OUTRA-EMPRESA.md#13-impedir-dados-operacionais-no-repositório-público),
preservando a oferta de fontes e a configuração funcional dos instaladores.

A versão de personalização, atualmente `1.0.21`, e a versão base RustDesk, hoje
`1.5.5`, são números independentes. Um ajuste de interface pode incrementar
somente a versão de personalização. Uma mudança de base exige o processo acima.

No Windows, desde a 1.0.5 o cliente pode baixar, verificar e aplicar a atualização
após confirmação. Para versões anteriores, distribua o novo instalador Full e
o novo portátil QS manualmente. Não reative o atualizador original para tentar
atualizar a marca. Os clientes 1.0.5/1.0.6 precisam da correção de lançamento
descrita ao final deste guia; não são uma origem confiável para testar o fluxo.
Nos fontes atuais, macOS e Android continuam com o download externo.

**Atualização interna macOS é possível, mas ainda não está implementada.**
O trabalho necessário, arquivos de integração e a matriz de testes estão em
[MACBOOK.md](MACBOOK.md#implementar-a-atualização-interna-macos). Recompilar os
fontes atuais não cria esse recurso. Depois de implementá-lo, registre a primeira
versão capaz de baixar, confirmar, substituir o bundle e reabrir internamente;
as versões antigas com download externo exigirão essa primeira instalação manual.
Os DMGs publicados até esta revisão permanecem em 1.0.2.

Para preservar configurações e continuidade de atualização, mantenha os nomes
internos `CFLink`/`CFLinkQS`, os IDs Android e a identidade privada de assinatura
Android. Incremente o versionCode Android (`--build-number`); trocar apenas
`--build-name` não é suficiente para uma atualização Android normal.

Se precisar atualizar o servidor por compatibilidade, planeje essa etapa
separadamente, preservando suas configurações e chaves. Não gere novas chaves
do servidor apenas para atualizar o cliente.

## Aviso de novas versões do CF Link (desde 1.0.3)

O atualizador original do RustDesk continua desabilitado. Uma consulta própria
ao repositório público do CF Link avisa sobre novos pacotes e deixa o usuário
decidir se deseja atualizar. Até a 1.0.4 a instalação é manual. Atualize
`config/client.json` e os labels dos assets a cada publicação para que a
comparação use a versão própria do aplicativo e do pacote realmente disponível.

Desde 1.0.10, iniciar a interface principal faz uma consulta, além da opção
manual. O timer periódico de seis horas respeita intervalo de 24 horas entre
consultas automáticas periódicas; a consulta inicial e a manual não ficam presas
a esse intervalo. Não confunda essa rotina com instalação silenciosa.

Para personalizar para outra empresa, o agente/editor deve pedir ao responsável
**senha padrão própria e URL de repositório público GitHub próprio** e explicar
para que servem. Não reutilizar a senha da CF ou `cdlawliet/cflink-releases` /
`cdlawliet/CFLink` como canal/destino da outra marca. Siga
[PERSONALIZAR-OUTRA-EMPRESA.md](PERSONALIZAR-OUTRA-EMPRESA.md), inclusive os
ajustes dos nomes de assets/executáveis. Não registrar novas funcionalidades
como presentes em pacotes antigos que não foram recompilados.

## Aplicação interna no Windows (1.0.5)

O pacote deve ter `size` e `digest` (`sha256:...`) válidos na API do GitHub.
Além de preservar os nomes dos assets e labels, não publique um novo tag usando
um binário Windows antigo com label novo. O cliente verifica os bytes recebidos
antes de oferecer **Atualizar e reiniciar**. Não há senha enviada na conexão.

O helper usa o comando nativo de atualização para Full/QS instalado e substitui o
lançador original para QS/Full portátil. Mantenha o hook do caminho original no
packer e a identificação da instalação via `main_get_common`. Inclua
`cf_update_windows.ps1` nos assets Flutter e no ZIP das fontes. O Full portátil
deve reiniciar com `--noinstall`, evitando abrir a tela de instalação.

Para testar o fluxo completo é necessário instalar a 1.0.5 e publicar uma versão
superior, com binários recompilados e metadados correspondentes. Não é possível
acrescentar o atualizador interno aos executáveis 1.0.4 já distribuídos sem
atualizá-los primeiro. A confirmação UAC normal não é eliminada.

O piloto Windows identificou que a chamada PowerShell das versões 1.0.5/1.0.6
com `ProcessStartMode.detached` pode falhar antes de iniciar o script. A 1.0.7
usa processo normal com pipes e registra falhas de inicialização. É necessário
instalar a **1.0.7 manualmente uma vez** para corrigir o cliente de origem.
O teste do helper deve usar `scripts/tests/launch-updater.dart`, a mesma função
Dart chamada pelo produto, e encerrar o pai antes de aplicar o pacote isolado.


Na migração 1.0.20, a sanitização também deve esvaziar ID/relay/chave pública
de `legacy_server` e constantes `LEGACY_*`. Preserve o bloqueio de `.env` no
Git/ZIP e os testes de `source_privacy.py`; não basta remover os dados do
servidor principal. O agente deve pedir os dados autorizados de cada servidor,
além da senha e do repositório próprios da nova empresa.
