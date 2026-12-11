# CF Link QS para Windows 32 bits

O QS x86 é um pacote adicional baseado em Sciter, na mesma origem RustDesk
1.5.0. O Full x64 e o QS x64 continuam sendo gerados pelo script existente.
O novo script não converte nem sobrescreve os pacotes x64.

## Compilar

Prepare primeiro o ambiente Windows habitual (`scripts/setup-windows.ps1`).
Depois execute em um processo PowerShell separado:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/build-windows-x86.ps1
```

O build instala os codecs de software para `x86-windows-static`, cria um snapshot
de fontes em `.tools/qs-x86/upstream` e compila `i686-pc-windows-msvc`.
Os fontes/caches x86 ficam separados de `upstream/` e dos bundles x64.
Após preparar as dependências, `-SkipDependencies` evita reinstalá-las.

Usa Rust 1.75.0 com suporte instável `thiscall` habilitado somente no processo
de build x86 (`RUSTC_BOOTSTRAP`), necessário à revisão Sciter x86 usada pelo
workflow oficial. Revisões e SHA-256 do runtime estão em `config/windows-x86.json`.
Não atualize o compilador, o SDK ou os codecs sem reavaliar Windows 7.

Saídas, com a versão atual de `config/client.json`:

```text
dist/windows/qs-x86/CFLinkQS.exe
dist/windows/qs-x86/sciter.dll
dist/windows/CFLinkQS-1.0.13-x86.exe
```

Distribua o executável portátil externo; não entregue apenas o executável interno
sem `sciter.dll`. O wrapper usa cache de extração com sufixo `-x86` para não
sobrescrever o cache do QS x64. Os dois usam a mesma identidade QS e não devem
ser executados simultaneamente no mesmo usuário.

Para os fontes correspondentes, sem substituir o ZIP histórico da versão x64:

```powershell
python scripts/package-source.py --variant qs-x86
```

Isso gera `dist/CFLink-1.0.17-qs-x86-source.zip`, incluindo os scripts, template,
configuração sanitizada e a licença Sciter. Senha padrão, endereços ID/relay,
constantes operacionais e arquivo de chave pública ficam sem os valores reais
no ZIP. A compilação usa o JSON e a chave da cópia privada; o instalador mantém
esses dados incorporados. Não os copie para documentação ou commits públicos.
Preserve o exportador e cumpra a
[revisão obrigatória de publicação](PERSONALIZAR-OUTRA-EMPRESA.md#13-impedir-dados-operacionais-no-repositório-público).

## Comportamento

Desde 1.0.17, o QS x86 e o QS x64 oferecem **Iniciar com o Windows** e **Iniciar
minimizado**, ambas ativas na primeira abertura. Preferências explícitas são
preservadas. A inicialização usa HKCU/Run e o portátil original da conta atual;
ao mover o arquivo, abra-o no novo local. Esse é o modo portátil. Desde
1.0.19, o botão **Instalar QS neste computador** permite usar serviço,
atalhos e bandeja nativos, com UAC explícito; veja
[QS instalado no Windows](QS-INSTALADO-WINDOWS.md). Minimizar mantém
o aplicativo aberto; fechar continua encerrando o suporte. O teste offline
Sciter verifica que as atualizações da tela não restauram a janela minimizada
e que o evento nativo da caixa de seleção salva o desmarque.

- Somente recebe conexões pelo servidor/chave fixados; sem editor de servidor,
  área de acesso de saída. A instalação de serviço Windows é opcional e explícita.
- Tema escuro, marca, versão e Sobre/Licenças próprios da interface Sciter.
- Exibe ID e senha temporária de oito caracteres; aceita também a senha padrão
  configurada ou aprovação local. A senha padrão não aparece na tela principal.
- Ao fechar, libera a memória compartilhada de suporte portátil e encerra o
  processo da janela. Valide o término de uma sessão real e dos componentes
  transitórios; não confunda suporte portátil com serviço instalado.
- Consulta a release da marca ao iniciar e pela ação Verificar. Usa somente o
  asset x86, sem oferecer o pacote Flutter x64 para esse cliente.
- Download interno, tamanho/SHA-256 e verificação PE x86. Após confirmação,
  helper nativo espera o encerramento, substitui o launcher com backup e reabre.
  Esse fluxo não depende do PowerShell/WMF disponível no Windows 7.

A interface é específica desta edição e não é idêntica à Flutter. Não presumir
que um recurso Dart novo será aplicado automaticamente ao QS x86. As mudanças
ficam em `scripts/cf_qs_x86.rs`, `scripts/windows-x86/index.html` e no preparador
específico. Os hooks e recursos são aplicados somente ao snapshot x86.

## Atualizações e publicação

Na 1.0.15, o ícone da janela usa a marca, a altura mínima acompanha o conteúdo
e a confirmação de atualização acontece dentro do QS. Para clientes x86
1.0.13/1.0.14 cujo botão não responde, distribua o novo portátil manualmente
uma vez; a interface antiga não recebe essa correção antes de ser substituída.

O teste `scripts/tests/verify-qs-x86-ui.py` renderiza o HTML real com backend
offline e verifica altura, confirmar/cancelar, chamada do aplicador e fechamento.
O host é compilado de `scripts/tests/sciter-ui-host.rs` com o sciter-rs x86
fixado em `config/windows-x86.json`. Passe `--host <exe>` e `--dll <sciter.dll>`.
Esse teste de interface complementa os testes nativos do helper; não os substitui.

Desde 1.0.14, publique o QS x86 junto de Full x64 e QS x64 na release principal.
O asset estável é `CFLink-Windows-QS-x86.exe`. Depois de gerar os dois ZIPs
de fontes, execute `python scripts/prepare-release.py`; ele recusa o conjunto
se faltar qualquer um dos três pacotes Windows. Não mantenha o x86 apenas
em uma release de preview. O teste real em Windows 7 SP1 permanece obrigatório
para afirmar compatibilidade com esse sistema.

O nome estável esperado nesta marca é **`CFLink-Windows-QS-x86.exe`**.
Mantenha os assets x64 existentes (`CFLink-Windows-QS.exe` e
`CFLink-Windows-Full-install.exe`). Publique uma versão recompilada, tamanho e
digest na API do GitHub, labels com a versão real, manifesto, hashes e fontes.
Não reutilize um pacote x64 como asset x86 nem altere uma release antiga para
apresentar um binário antigo como novo.

Para outra empresa, use senha e repositório público próprios conforme
`docs/PERSONALIZAR-OUTRA-EMPRESA.md`. O nome esperado pelo atualizador x86 é
gerado dos nomes técnicos do JSON; ajuste também publicação e exemplos.

## Windows 7 e validação

**Alvo: Windows 7 SP1. Compatibilidade nesse sistema permanece pendente até
teste real ou em VM.** Compilar PE32, usar ferramentas compatíveis e abrir
no Windows atual via WOW64 não equivale a validar Windows 7.

Confira em Windows 7 SP1 e em um Windows atual:

1. Arquitetura PE32 do wrapper, executável e `sciter.dll`, com subsystem
   compatível e bibliotecas disponíveis no sistema alvo.
2. Abertura sem erro de DLL/API, interface/ícones, ID e conexão ao servidor.
3. Recebimento pelo Full x64 usando senha temporária, senha padrão e aprovação;
   teste também recusa. Confira imagem, teclado, mouse e área de transferência.
4. Servidor bloqueado, inexistência de saída e instalação opcional; fechar
   no modo portátil deve encerrar a disponibilidade e a sessão de suporte.
   No instalado, conferir serviço ativo, atalho, bandeja e atendimento com a
   janela fechada; testar recusa do UAC e desinstalação.
5. Duas versões reais x86 para consulta, download, confirmação, substituição e
   reabertura; preserve ID/configurações e confira o backup.
6. Rede indisponível, pacote corrompido/x64, cancelamento da confirmação e
   destino sem permissão de escrita: instalação anterior preservada e erro claro.
7. Full/QS x64 continuam geráveis e seus pacotes existentes não foram alterados.

Registre resultados reais no manifesto. Não marque Windows 7 como aprovado
apenas por análise dos arquivos. Nenhum build macOS/Android é alterado por isso.

Para o usuário do piloto, use o roteiro curto
[VALIDACAO-WINDOWS-X86.md](VALIDACAO-WINDOWS-X86.md).

Nota de desenvolvimento: nesta rodada, a suíte unitária Rust x86 não foi
aprovada porque o runner de testes herdou o subsistema GUI e falhou na ligação;
uma tentativa de religação manual também não produziu um runner válido.
Não registre esses testes como aprovados. Os cenários de atualização foram
testados diretamente no helper de produção com fixtures isoladas. Ao repetir
`cargo test`, configure o runner de console separadamente dos flags GUI do app.

## Superfície de regressão

A descrição abaixo registra a introdução original do pacote x86. Desde
1.0.19, os módulos compartilhados também habilitam a instalação opcional do
QS Windows e a atualização instalada; siga QS-INSTALADO-WINDOWS.md ao mantê-los.

O preparador específico altera somente o snapshot x86: `Cargo.toml`/lock para
Sciter e criptografia corretos, `lib.rs`/`main.rs` para o módulo/helper nativo,
`ui.rs` para a ponte, carga incondicional do runtime, sincronização de estado e
liberação do suporte ao fechar; HTML/CSS para a interface; recursos Windows
para identidade/versão; e o packer para cache com sufixo x86. Esses caminhos
são necessários à edição Sciter e não são aplicados ao checkout x64.
No código existente da raiz, `package-source.py` recebe somente a opção de ZIP
`--variant qs-x86`; seu comportamento padrão é preservado. Os outros arquivos
existentes alterados são guias/README. `hbb_common`, protocolo, servidor,
instalação/serviço Full e atualizador Flutter x64 não recebem alterações.
