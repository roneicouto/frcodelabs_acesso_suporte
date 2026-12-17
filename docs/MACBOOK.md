# Compilar CF Link no MacBook

Para a migração 1.0.20, siga [Migração de servidores](MIGRACAO-SERVIDORES.md):
principal novo no QS, seletor Novo/Antigo no Full, chaves/relays e históricos
separados. Os DMGs existentes 1.0.2 permanecem antigos até recompilar no Mac.

O código do projeto está no repositório `cdlawliet/CFLink`. Clone-o no MacBook
para compilar Full e QS. Os testes de conexão real do piloto Windows continuam
registrados em `docs/VALIDACAO-WINDOWS.md`; a publicação do código não substitui
esses testes. Não foi executada uma compilação macOS no Windows.

## Estado atual e novidades a levar para o Mac

Este guia considera os fontes da personalização **1.0.17**. Os DMGs publicados
até esta revisão continuam em **1.0.2**: eles não recebem recursos novos apenas
porque o código ou a tag de uma release mudou. Recompile e valide no Mac.

| Recurso | Situação nos fontes atuais |
|---|---|
| Marca, dark fixo, servidor/chave bloqueados, versão e Sobre/Licenças | Compartilhados; validar nos dois aplicativos recompilados |
| Senha padrão incorporada + senha temporária de oito caracteres ou aprovação local | Compartilhados; a padrão não aparece na tela principal |
| Full com Lembrar senha opcional, recentes e favoritos | Compartilhados; a senha padrão de recebimento não é enviada automaticamente nas conexões de saída |
| Escala inicial adaptada e preservação de escolhas posteriores | Compartilhado |
| Consulta de nova versão ao iniciar a interface, botão manual e aviso com decisão do usuário | Compartilhados; seleção de pacote macOS implementada para ARM64 |
| Download e aplicação interna da atualização | **Windows implementado; macOS ainda precisa da implementação abaixo** |
| Verificação/início/reparo automático do serviço Full | Implementação atual específica do Windows; não há paridade macOS pronta |

O Full desktop também inclui a alternativa de armazenamento para recentes e
favoritos quando Documentos está indisponível. Isso precisa ser validado no Mac,
assim como a persistência de credenciais e as permissões de captura/controle.
QS continua somente recebendo, disponível com a janela aberta e sem instalação
de serviço permanente. Não transporte o controle de serviço Windows para o QS.

Para outra empresa, siga primeiro
[PERSONALIZAR-OUTRA-EMPRESA.md](PERSONALIZAR-OUTRA-EMPRESA.md): solicite senha
própria e repositório público GitHub próprio, sem reutilizar os valores da CF.

## Preparar o Mac

Use uma versão de macOS compatível com o Xcode instalado, Terminal nativo e
Xcode completo instalado pela App Store. O mínimo configurado para os aplicativos
gerados é macOS 12.3. Abra o Xcode uma vez e conclua a instalação dos componentes solicitados.
O Command Line Tools isolado não substitui o Xcode para compilar a interface.
Se necessário, selecione a instalação:

```bash
sudo xcode-select --switch /Applications/Xcode.app/Contents/Developer
xcodebuild -version
```

Instale o [Homebrew](https://brew.sh/) seguindo as instruções oficiais e abra
um novo Terminal com `brew` disponível. Em Apple Silicon, execute fora do Rosetta.
Reserve espaço para os SDKs, o código e os caches de compilação; a primeira
execução baixa e compila várias dependências e pode demorar bastante.

## Obter e compilar

Clone o repositório e execute a preparação e o build:

```bash
git clone https://github.com/cdlawliet/CFLink.git CF-Link
cd CF-Link
bash scripts/setup-macos.sh
bash scripts/build-macos.sh both
```

Também é possível usar o arquivo de código-fonte: extraia `FRCodeLabs-1.0.17-source.zip`,
entre na pasta `fr-code-labs` e, **antes do setup**, informe na cópia privada os
campos `default_receive_password`, `id_server` e `relay_server` de
`config/client.json` e a chave pública em `assets/id_ed25519.pub`. Os ZIPs
públicos deixam esses valores vazios; siga `LEIA-ANTES-DE-COMPILAR.md` e
solicite os dados autorizados ao responsável, sem pedir a chave privada.
Depois execute os mesmos dois scripts. Não transfira a pasta
`.tools` do Windows: as ferramentas e bibliotecas são específicas de cada sistema.

O setup instala dependências de compilação pelo Homebrew. Mantém Flutter 3.44.9 no Apple Silicon e 3.24.5 no Intel,
Rust 1.81.0, o bridge e o vcpkg fixado dentro de `.tools`, sem substituir os SDKs
Flutter/Rust de outros projetos nem alterar seu perfil do shell. O código RustDesk
é obtido pelo commit fixado em `config/source-lock.json`, com verificação do
submódulo. A configuração e a chave pública são incorporadas à compilação.

A base atual é RustDesk 1.5.5 (CF Link 1.0.21). No Apple Silicon, o SDK fica em
`.tools/flutter-macos-arm64-3.44.9`; o setup instala GNU sed e aplica o script
oficial `.github/patches/apply_flutter_3.44_source_patches.sh`, incluindo o delta
do lockfile, antes de resolver as dependências com `--enforce-lockfile` e gerar
novamente o bridge. O build reaplica a verificação de forma idempotente.
Os antigos patches privados do SDK 3.24 não são aplicados ao SDK 3.44.

Em um Mac já preparado na base antiga, rode `bash scripts/setup-macos.sh`
novamente antes de `bash scripts/build-macos.sh both`. Não copie caches ou
bridges gerados no Windows; cada SDK precisa gerar seus próprios arquivos.
Os DMGs antigos 1.0.2 não passam a ser 1.0.21 por essa alteração dos fontes.

As dependências Dart começam com o lockfile fixado no projeto. As bibliotecas nativas
usam os codecs de software, como nos pacotes Windows/Android preparados.
Cada perfil é compilado separadamente para impedir mistura entre Full e QS.

Para compilar apenas um perfil:

```bash
bash scripts/build-macos.sh full
bash scripts/build-macos.sh qs
```

Saídas para Apple Silicon:

```text
dist/macos/CFLink-1.0.4-arm64.dmg
dist/macos/CFLinkQS-1.0.4-arm64.dmg
```

Em Mac Intel, o sufixo será `x86_64`. Cada DMG tem seu arquivo `.sha256` e um
atalho para Aplicativos. Os pacotes são da arquitetura do computador que os
compila; este fluxo não gera um binário universal. O mínimo configurado é macOS 12.3.

## Validar no Mac

O build verifica o nome e a arquitetura do aplicativo, a assinatura ad hoc
e a integridade do DMG. Isso não comprova funcionamento remoto.

1. Abra o DMG, copie o aplicativo para Aplicativos e abra-o.
2. Autorize Gravação da Tela e Acessibilidade nas configurações do macOS;
   reinicie o aplicativo caso o sistema solicite.
3. Confirme nome, logo, ID e estado de conexão ao servidor da empresa.
4. No Full, realize e receba uma conexão usando outro cliente desse servidor.
5. No QS, receba uma solicitação, recuse-a e confirme que não abre sessão;
   depois aceite uma nova solicitação. Teste também acesso pela senha temporária,
   que dispensa aprovação local. Confirme ausência de conexão de saída
   e encerre a janela para verificar que o suporte deixa de estar disponível.
6. Confirme que nenhum perfil permite editar o servidor ou a chave.

A assinatura ad hoc serve para o teste local e não substitui assinatura
Developer ID e notarização Apple para distribuição. O macOS pode exigir
autorização para abrir o aplicativo nas configurações de Privacidade e Segurança.

## Validar e publicar a atualização interna

Gere **duas versões reais da nova implementação**, por exemplo A e B, com B
maior que A. A precisa já conter o helper macOS para testar A → B internamente.
Os DMGs 1.0.2 existentes, e qualquer build que só tenha download externo,
precisam de instalação manual da primeira versão com o novo mecanismo.
Editar uma release não adiciona código aos apps antigos.

| Cenário no Mac | Resultado a conferir |
|---|---|
| Full e QS A → B | Aviso, progresso, confirmação, fechamento, troca e reabertura na edição/versão corretas |
| Deixar para depois e cancelar download | Sem instalação e sem interrupção indevida do suporte |
| DMG corrompido, hash/assinatura/origem inválidos ou perfil errado | Rejeição antes da troca; instalação anterior preservada |
| Aplicativos com e sem permissão de escrita; autorização recusada | Solicitação apropriada ou falha clara, sem substituição parcial |
| Execução diretamente do DMG | Orientação para instalar/copiar, sem tentativa de alterar volume somente leitura |
| Rede interrompida e falha de substituição/reabertura | Diagnóstico, limpeza controlada e recuperação/backup verificáveis |
| ID, senha temporária/padrão, senha salva, recentes, favoritos e permissões | Dados preservados; verificar captura e controle reais após atualizar |
| QS encerrado e Full com componentes de fundo | QS sem serviço persistente; componentes Full tratados sem afetar outras instalações |
| ARM64 e, se oferecido, Intel | Pacote da arquitetura correta; não publicar suporte não testado |
| B já instalada e pacote antigo mantido na release | Sem oferecer a mesma versão ou apresentar pacote antigo como novo |

Publique no repositório de releases configurado para a marca. Para CF Link,
ele é `cdlawliet/cflink-releases`; para outra empresa, é obrigatório usar o
repositório público próprio informado pelo responsável. Preserve nomes estáveis
compatíveis com o getter `_asset`, labels com a versão real de cada pacote,
tamanho/digest SHA-256 na API GitHub, manifesto, hashes e fontes correspondentes.
Confira os links anonimamente antes de anunciar disponibilidade.

Gere os fontes com `python3 scripts/package-source.py`, preservando
`scripts/source_privacy.py` e sua validação. Não publique senha padrão,
IPs/endereços ID/relay ou chave pública em commits, README, NOTICE, notas,
manifesto ou ZIPs. O exportador limpa o ZIP, mas não os commits da cópia de
compilação. Siga a revisão obrigatória da
[seção 13 do guia de personalização](PERSONALIZAR-OUTRA-EMPRESA.md#13-impedir-dados-operacionais-no-repositório-público).
Os DMGs autorizados mantêm a configuração necessária à conexão.

Não substitua a versão antiga por um DMG recompilado com a mesma versão para
simular atualização. Registre resultados e limitações no manifesto e nas notas.
Atualize também [ATUALIZAR-RUSTDESK.md](ATUALIZAR-RUSTDESK.md) quando o helper
deixar de ser planejado e estiver implementado/validado, identificando a primeira
versão macOS capaz de atualizar internamente.

## Instruções para um agente que trabalhar no Mac

Leia este guia, `docs/ATUALIZAR-RUSTDESK.md` e, se trocar a marca,
`docs/PERSONALIZAR-OUTRA-EMPRESA.md`. Confira o estado real dos fontes antes de
implementar: as novidades compartilhadas não equivalem a um helper macOS pronto.
Implemente o fluxo descrito, compile Full/QS e execute a matriz possível no Mac.
Peça ao responsável os dados de assinatura/publicação que faltarem, explicando
seu uso; nunca solicite senhas de login pelo chat nem copie credenciais da CF.
Em outra marca, peça obrigatoriamente senha padrão e repositório público próprios.
Se os dados do servidor estiverem vazios, peça endereços com portas e chave
pública, explicando por que são necessários. Mantenha-os apenas na cópia privada
de compilação e aplique a revisão da seção 13 antes de publicar qualquer arquivo.
Não declare atualização interna concluída com um simples download no navegador,
um teste estático ou apenas uma nova compilação. Informe testes pendentes e
publique somente quando houver instrução explícita para o destino correto.

## Manter o projeto

Antes de recompilar após atualizar o código, execute o setup novamente.
Ele preserva os caches e reaplica as preparações sem resetar o código existente.
Se detectar uma versão de origem diferente da fixada, interrompe com erro.
Não execute `git reset --hard` em `upstream`: ali ficam as alterações aplicadas.

Para carregar as ferramentas locais em uma sessão de Terminal:

```bash
source scripts/env-macos.sh
```

O repositório privado de compilação inclui configuração e chave pública reais,
identidade visual, overlay, dependência vendorizada e instruções. Na cópia pública,
configuração e arquivo de chave ficam sem os valores operacionais; não faça push
da árvore privada para esse destino. `.tools`, `upstream`, `dist` e chaves privadas
ficam fora do Git. Faça backup privado de `.tools/signing` do Windows, que contém
a identidade usada nos APKs; ela será necessária para atualizações Android.
