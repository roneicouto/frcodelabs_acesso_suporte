# Personalizar este projeto para outra empresa

Este guia parte do CF Link 1.0.23, baseado no RustDesk 1.5.5, e mantém o mesmo servidor RustDesk OSS.
O objetivo é trocar a marca, os identificadores dos aplicativos e os nomes dos
pacotes, preservando as políticas de conexão já implementadas.

Preserve também o manifesto SHA-256 de cada bundle, a verificação da extração
e a instalação que publica os metadados por último. Gere novamente os manifestos
depois de qualquer alteração de nome, ícone ou arquivo; não reaproveite o manifesto
da CF Tecnologia. Ajuste os nomes de executáveis no helper de atualização/auditoria
ao trocar a marca. Veja [Validar atualização Windows](VALIDAR-ATUALIZACAO-WINDOWS.md).

O caminho mais rápido é manter os nomes técnicos dos arquivos e substituir
seu conteúdo visual. **Editar somente `config/client.json` não é suficiente:**
há textos, cores e nomes de saída fixos nos scripts, indicados abaixo.

## 0. Informações obrigatórias antes de personalizar

**Cada empresa deve fornecer sua própria senha padrão e seu próprio repositório
público no GitHub para as releases. Compartilhar o servidor RustDesk não significa
compartilhar senha, aplicativo ou canal de atualizações.**

| Informação | O que o responsável deve fornecer |
|---|---|
| Senha padrão de recebimento | Uma senha própria da nova empresa, diferente da usada pela CF Tecnologia, com pelo menos 12 caracteres |
| Repositório público de releases | URL de um repositório sob controle da nova empresa ou de seu responsável, por exemplo `https://github.com/novaempresa/novalink-releases` |
| Marca e identidade | Empresa, nomes Full/QS, nomes internos, logo e paleta |
| Publicação | Plataformas desejadas e instrução explícita para publicar, quando for o caso |
| Configuração de conexão | Endereços ID/relay com portas e chave pública do servidor autorizado, fornecidos separadamente se estiverem ausentes da cópia recebida; nunca pedir a chave privada |

**Não reutilize `cdlawliet/cflink-releases` nem `cdlawliet/CFLink` como destino
de publicação ou canal de atualização da nova marca. Não mantenha a senha
padrão da CF Tecnologia na cópia personalizada.** As referências a esses
repositórios neste guia servem apenas para identificar o que deve ser trocado.

O repositório de releases deve ser público. Recomenda-se manter a cópia de
compilação com a configuração real em repositório privado e publicar somente
os instaladores, a documentação revisada e os fontes sanitizados no destino
público. Se código e releases estiverem no mesmo repositório público, os commits
também precisam estar sem os dados operacionais, conforme a seção 13.
Sem um repositório próprio configurado, o aplicativo pode consultar as releases
da CF e oferecer um pacote de outra marca. Sem senha própria, quem conhece a
senha da CF também poderá autenticar nos clientes da nova empresa que a aceitem.

### Instrução obrigatória para agentes de IA e editores

Antes de concluir a personalização, **solicite essas duas informações ao
responsável de forma explícita e explique a finalidade de cada uma**. Se elas
não foram informadas, não presuma que os valores atuais podem ser mantidos.
Não invente um repositório, não gere uma senha sem que isso tenha sido solicitado
e não trate exemplos ou campos entre colchetes como dados válidos.

Modelo de pergunta a apresentar ao usuário:

> Para separar seu aplicativo do CF Link, preciso de duas informações:
>
> 1. Qual senha padrão própria da sua empresa devo incorporar no Full e no QS?
>    Use pelo menos 12 caracteres e uma senha diferente da CF Tecnologia. Ela
>    permitirá receber acesso pelo ID e será recuperável dos binários distribuídos.
>    Ela ficará fora dos fontes públicos; a senha temporária e a aprovação local
>    continuarão disponíveis.
> 2. Qual é a URL do seu repositório público no GitHub para as releases? O app
>    consultará esse repositório para avisar e baixar as versões da sua marca.
>    Ele precisa estar sob seu controle; não podemos usar os repositórios da CF.
>    Se você ainda não criou um, posso explicar como criar antes de configurá-lo.

Se a cópia recebida não tiver a configuração de conexão, acrescente:

> Quais são os endereços do servidor ID e do relay, com as portas, e a chave
> pública do servidor autorizado? Os ZIPs públicos omitem esses dados, então
> preciso deles para compilar um aplicativo que conecte ao seu servidor.
> Se for o mesmo servidor da CF, solicite-os ao responsável por um canal separado.
> Não envie a chave privada. Esses valores não serão copiados para o Git público.

O agente pode adiantar marca, documentação e outras tarefas independentes
enquanto aguarda. **Não deve compilar ou distribuir a nova marca com a senha
ou o canal de atualização da CF, nem declarar a personalização concluída sem
esses dados.** Criar ou publicar um repositório exige instrução do responsável;
não solicite tokens ou senhas de login pelo chat, use a autenticação das ferramentas.

## 1. Preparar uma cópia independente

Trabalhe em outra pasta ou repositório. Transfira estes itens da raiz do projeto:

```text
assets/id_ed25519.pub
branding/
config/
docs/
scripts/
vendor/
README.md
LICENCE
.gitignore
.gitattributes
```

Comece essa cópia **sem `upstream/`, `.tools/` e `dist/`**. O setup obterá o
RustDesk original na versão fixada e aplicará a nova marca. Isso também evita
compartilhar as credenciais de assinatura Android da CF Tecnologia.

Se recebeu o ZIP de código-fonte completo, copie os itens acima para uma nova
pasta e trabalhe nela. O `upstream/` desse ZIP já está personalizado para CF Link.

Os scripts usam `replace_once`: são repetíveis para a mesma personalização,
mas não migram automaticamente de uma marca para outra. Mudar os textos de
substituição e reaplicar sobre um `upstream/` já personalizado pode causar
`Unexpected upstream content`. Nesse caso, use uma nova cópia limpa; não
resolva com substituição global, reset ou exclusão da pasta original da CF.

## 2. Configurar o servidor autorizado e manter o comportamento

Na cópia privada de compilação, configure `config/client.json` com os dados
fornecidos pelo responsável. Se usar o mesmo servidor, preserve os valores
autorizados já existentes nessa cópia; não deduza os valores de placeholders
da documentação ou de campos vazios de um ZIP público.

| Campo | Configuração privada de compilação |
|---|---|
| `id_server` | Endereço ID autorizado com a porta, por exemplo `id.example.invalid:21116` (ou via `FR_ID_SERVER`) |
| `relay_server` | Endereço relay autorizado com a porta, por exemplo `relay.example.invalid:21117` (ou via `FR_RELAY_SERVER`) |
| `public_key_file` | `assets/id_ed25519.pub` |
| `upstream_tag` | `1.5.0` |

Preencha `assets/id_ed25519.pub` com a chave pública desse servidor somente
na cópia privada de compilação. Preserve as versões/commits de
`config/source-lock.json`. Os domínios `.invalid` acima são exemplos e não
conectam a um servidor real. O cliente não precisa da chave privada do servidor.

Se existir `legacy_server`, pergunte se a nova empresa usará um ou dois
servidores. Explique que o bloco preserva o antigo para o Full durante a
migração e solicite ID/relay/chave pública de cada destino autorizado. Não
copie o legado CF por suposição. A marca nova com um único servidor deve
omitir esse bloco; clientes CF existentes exigem planejamento antes de removê-lo.
Arquivos `.env` operacionais são locais e nunca devem ser publicados.

A marca pode usar um domínio próprio como ID/relay. Se já houver migração e
for apenas uma troca de endereço do principal, `configure-server-migration.py
--update-primary` importa os endereços locais sem alterar o antigo ou a chave.
Explique que o domínio também é um dado operacional a sanitizar nos fontes
públicos. Veja [Migração de servidores](MIGRACAO-SERVIDORES.md) para configuração,
recompilação e condições de uma futura troca de VPS pelo DNS.

Preserve as regras implementadas em `scripts/cf_link.rs` e nos hooks de preparação:

- Full recebe pelo servidor principal e realiza conexões aos servidores
  autorizados. Com `legacy_server` configurado, preserve o seletor
  Automático/Novo/Antigo e a separação de históricos/senhas por destino.
  Automático consulta os dois servidores antes de conectar e pede escolha se
  o mesmo ID estiver online em ambos. Recentes/favoritos mantêm o destino;
  senha incorreta ou aprovação recusada não permite tentar outro servidor.
  O agente deve explicar a necessidade da porta de consulta TCP (ID menos um)
  em cada servidor. Consulte
  [Migração de servidores](MIGRACAO-SERVIDORES.md). O QS usa somente o principal.
- QS apenas recebe. No Windows 1.0.19, preserve o botão de instalação
  opcional com serviço, atalhos e bandeja. O modo portátil depende do aplicativo
  aberto; no instalado, fechar a janela mantém o serviço. Veja
  [QS instalado no Windows](QS-INSTALADO-WINDOWS.md).
- QS aceita senha temporária de oito caracteres **ou** aprovação local.
- Full e QS também aceitam a senha padrão própria da nova empresa, sem exibi-la
  na tela principal e sem ocultar a senha temporária.
- Full não envia a senha padrão automaticamente. O usuário digita a senha e
  pode marcar **Lembrar senha** para aquele computador; recentes e favoritos
  permanecem disponíveis, inclusive com Documentos indisponível.
- A escala inicial das conexões é adaptada; escolhas manuais posteriores são preservadas.
- A tela principal mostra a versão; a consulta de atualizações usa somente o
  repositório público próprio da nova empresa e respeita a decisão do usuário.
- No Windows, Full instalado verifica o serviço ao iniciar e tenta iniciar ou
  reparar quando necessário, com UAC quando exigido; Full portátil e QS
  portátil não instalam serviço automaticamente. No QS instalado, preserve o
  estado e o botão explícito de reparo de seu próprio serviço.
- Os dois perfis usam dark fixo, sem light ou opção de seguir o sistema.
- Servidor, relay e chave permanecem incorporados e bloqueados na interface.
- Full e QS são compilados separadamente; nunca habilite as duas features juntas.

Usar o mesmo servidor OSS não cria separação de acesso entre as empresas pela
marca do aplicativo. A autorização continua dependendo da senha ou aprovação
do cliente. Não trate a mudança de logo como uma barreira de isolamento.

## 3. Definir nomes e identificadores

Exemplo para uma empresa fictícia chamada **Nova Tecnologia**, com o app
**Nova Link**:

| Campo em `config/client.json` | Exemplo |
|---|---|
| `product` | `Nova Link` |
| `company` | `Nova Tecnologia` |
| `version` | `1.0.0` — versão inicial do novo produto |
| `full_app_name` | `NovaLink` |
| `qs_app_name` | `NovaLinkQS` |
| `android_full_package` | `com.novatecnologia.novalink.full` |
| `android_qs_package` | `com.novatecnologia.novalink.qs` |
| `palette` | Cores da nova marca, em hexadecimal |

Use nomes internos sem espaços, acentos ou caracteres especiais. Escolha nomes
diferentes de `CFLink` e `CFLinkQS`: eles também influenciam diretórios de
configuração e nomes de serviços. Os nomes visíveis podem conter espaços.
Mantenha identificadores Android distintos para Full e QS, em minúsculas.

O `product` do JSON não atualiza todos os textos da interface sozinho.
Faça também as alterações das próximas seções.

## 4. Trocar logo e registrar a identidade

Substitua as imagens, mantendo estes caminhos para reduzir alterações:

| Arquivo | Conteúdo esperado |
|---|---|
| `branding/cf-link-symbol.png` | Símbolo da nova empresa; PNG quadrado RGBA, transparente, preferencialmente 1024 × 1024 ou maior |
| `branding/cf-link-wordmark.png` | Logo horizontal com o novo nome; PNG transparente, proporção próxima de 3:1 |
| `branding/identity.json` | Nomes, empresa, conceito, paleta e origem reais das novas imagens |

O wordmark é reduzido para 96 × 32 no launcher portátil do Windows: use uma
composição legível nesse tamanho. A assinatura na tela principal é formada
pelo símbolo e por texto Flutter, configurado em `prepare.py`.

`scripts/export-icons.py` gera o ICO Windows, o ICNS macOS e os PNGs Android.
Não precisa editar manualmente cada tamanho. O ICO existente será sobrescrito.

`branding/identity.json` documenta a marca, mas não controla automaticamente a
interface. Atualize ou remova os prompts e a indicação de geração por IA se
eles não corresponderem às imagens novas. O logo original em `assets/` não é
a imagem consumida pelos scripts de exportação.

## 5. Alterar os textos e as cores aplicados ao código

### `scripts/prepare.py`

Altere **os textos novos à direita das substituições**, preservando os textos
originais usados para localizar o RustDesk. Exemplo:

```python
# O primeiro texto continua sendo o original do RustDesk.
replace_once(rc, 'VALUE "CompanyName", "Purslane Tech Pte. Ltd."',
             'VALUE "CompanyName", "Nova Tecnologia"')
```

Atualize estes pontos:

- No bloco `loadLogo`, troque `CF Link QS`, `CF Link` e `CF Tecnologia` pelos
  nomes visíveis e pela empresa nova.
- Nas substituições de `Runner.rc`, troque os valores novos de `CompanyName`,
  `FileDescription` e `ProductName`.
- Nas substituições de `libs/portable/Cargo.toml`, troque os valores novos de
  `ProductName` e `FileDescription`.
- Atualize os nomes humanos nas mensagens de bloqueio de configuração,
  serviços QS macOS e na mensagem de compilação separada. No Windows, QS
  permite instalação explícita com serviço; não reintroduza os bloqueios antigos.
  Preserve as condições e os nomes das features nesses mesmos blocos.
- No dicionário `colors`, altere as cores de destino. As chaves continuam sendo
  as cores originais esperadas no RustDesk.
- Opcionalmente atualize a mensagem de conclusão do script.

**A paleta do JSON é descritiva neste projeto.** Para alterar as cores reais,
edite também o dicionário `colors`. Atualmente ele aplica violeta `7C3AED`,
ciano escuro `0891B2` e fundo `111827`. Flutter usa `0xAARRGGBB`: em cores com
prefixos `0x77` ou `0xAA`, preserve o alpha e altere os seis dígitos RGB.

Os campos `surface`, `text` e `success` do JSON não têm aplicação automática
completa. Se precisar mudar esses componentes, adicione substituições
específicas no overlay, a partir do tema em `upstream/flutter/lib/common.dart`.
Preserve o dark fixo e a legibilidade dos textos.

Não faça a personalização principal diretamente em `upstream/`: o resultado
deve poder ser reconstruído com os scripts em uma nova máquina.

A seção “Sobre / Licenças” usa `scripts/cf_legal.dart` e os assets gerados por
`prepare.py`. Nome, empresa e vers?o v?m do JSON. Ajuste o nome do ZIP de fonte
no campo `source_archive` em `prepare.py` quando mudar o prefixo dos pacotes.
Preserve os créditos RustDesk, a licença completa e a informação de acesso
às fontes correspondentes.

### `scripts/cf_link.rs`

Troque somente o nome humano na mensagem de erro
`CF Link only connects to IDs on the company server`, se desejar.
As constantes com os nomes internos são geradas a partir do JSON.

**Não renomeie** features `cf-full`/`cf-qs`, módulos `cf_link`, arquivos
`cf_link_config.rs` ou opções `cf-profile`/`cf-dark-only`. São identificadores
técnicos usados por Rust, Flutter e Android, não textos da marca na interface.

## 6. Ajustar os nomes dos pacotes Windows e a verificação

Em `scripts/build-windows.ps1`, os nomes finais ainda estão fixos em
`CFLink-...-install.exe` e `CFLinkQS-....exe`.
Use o `$AppName` já calculado pelo script:

```powershell
$PackageName = if ($CurrentProfile -eq 'qs') {
    "$AppName-$($ClientConfig.version).exe"
} else {
    "$AppName-$($ClientConfig.version)-install.exe"
}
```

Preserve o sufixo **`-install.exe` do Full**: ele participa do fluxo de
instalação. O QS continua portátil, sem esse sufixo.

Em `scripts/verify-windows.py`, atualize os nomes esperados `CFLink` e
`CFLinkQS` para os nomes internos escolhidos. Preserve a verificação da base
RustDesk `1.5.0` e da instalação opcional habilitada no QS Windows.

### QS adicional para Windows 32 bits

Se também precisar do QS para Windows 32 bits, siga
[WINDOWS-QS-X86.md](WINDOWS-QS-X86.md). Ele tem template próprio em
`scripts/windows-x86/index.html`, preparador `scripts/prepare-windows-x86.py`
e atualizador nativo `scripts/cf_qs_x86.rs`. Ajuste a marca desse template e
publique o asset x86 esperado, além dos x64; editar somente o Flutter não
personaliza essa interface. Use também senha e repositório próprios no JSON.

## 7. Ajustar Android

Em `scripts/prepare-android.py`, atualize:

- O `label` visível: atualmente `CF Link` / `CF Link QS`.
- Os textos novos de `DEFAULT_NOTIFY_TITLE`, `channelName` e `description`.

Os `applicationId` e o bloqueio de boot do QS vêm dos campos Android do JSON.
**Não renomeie o namespace Kotlin/Java `com.carriez.flutter_hbb` nem as classes
JNI para apenas trocar a marca**: eles fazem parte da integração nativa.

Em `scripts/android-signing.py`, atualize o `-dname` para a nova empresa,
por exemplo `CN=Nova Link, O=Nova Tecnologia, C=BR`.
O nome técnico `cf-link.jks` e o alias `cf-link` podem continuar iguais dentro
da cópia independente; se mudar o alias, atualize também `keyAlias`.

O primeiro build cria uma identidade de assinatura própria em `.tools/signing`.
Não copie o keystore ou a senha da CF Tecnologia. Faça backup privado do novo
keystore e da senha: eles serão necessários para atualizar os APKs dessa marca.
Em atualizações Android, incremente também `--build-number`, atualmente fixo
em `1`, em `scripts/build-android.ps1`.

## 8. Ajustar macOS

`scripts/prepare-macos.py` e `scripts/build-macos.sh` leem os nomes internos
do JSON para o aplicativo e o DMG. Eles já se adaptam a `NovaLink`/`NovaLinkQS`.

Para a personalização rápida, preserve o prefixo técnico `com.carriez` dos
bundles. O nome novo do app torna os identificadores distintos. Trocar somente
esse prefixo no bundle não basta: `get_full_name()`, a organização nativa e os
caminhos/labels de LaunchAgents e LaunchDaemons também precisam ser alinhados.
Essa mudança adicional deve ser tratada separadamente e testada em um Mac.

Siga `docs/MACBOOK.md`. A compilação e os testes macOS precisam de um Mac;
este piloto foi compilado e verificado em Windows.

## 9. Atualizar documentação e empacotamento de fonte

| Arquivo | Alterar |
|---|---|
| `docs/NOTICE.txt` | Nova marca, empresa e versão; manter atribuições e licença RustDesk |
| `README.md` | Marca, arquivos de saída, paleta e resultados realmente obtidos pela nova empresa |
| `docs/VALIDACAO-WINDOWS.md` | Nomes dos novos pacotes; registrar a nova rodada de testes |
| `docs/MACBOOK.md` | Nomes ilustrativos dos aplicativos, DMGs e ZIP de fonte |
| `scripts/package-source.py` | Prefixo do ZIP `CFLink-...-source.zip`; opcionalmente a pasta interna `cf-link/` |
| `scripts/release-manifest.py` | Regex que identifica a versão pelo nome `CFLink`, textos e estado real das verificações |

Para o exemplo Nova Link, a regex de versão pode usar
`r'NovaLink(?:QS)?-(\d+\.\d+\.\d+)'`.
Não publique como aprovados testes que não executou. O manifesto contém textos
de validação fixos: precisa refletir a nova rodada, inclusive plataformas ainda
não compiladas. Não apague `LICENCE` nem os créditos e avisos legais da base.

## 10. Compilar e validar

Faça as alterações acima **antes** do primeiro setup na cópia limpa.
Os caminhos abaixo são relativos à raiz do projeto.

Windows x64, com Python, Git e Visual Studio com ferramentas C++/SDK Windows:

```powershell
.\scripts\setup-windows.ps1
.\scripts\build-windows.ps1 -Profile both
python scripts\verify-windows.py
```

Para repetir os testes de política, usando o ambiente local:

```powershell
. .\scripts\env.ps1
cargo test --manifest-path upstream\Cargo.toml --locked --lib --features flutter,cf-full cf_link::tests -- --test-threads=1
cargo test --manifest-path upstream\Cargo.toml --locked --lib --features flutter,cf-qs cf_link::tests -- --test-threads=1
```

Android ARM64, no Windows com o ambiente Windows preparado, Android Studio,
SDK e NDK `28.2.13676358` instalados:

```powershell
.\scripts\setup-android.ps1
.\scripts\build-android.ps1 -BuildProfile both
```

macOS, no Mac com os pré-requisitos de `docs/MACBOOK.md`:

```bash
bash scripts/setup-macos.sh
bash scripts/build-macos.sh both
```

Depois das verificações e do ajuste dos textos do manifesto:

```powershell
python scripts\package-source.py
python scripts\release-manifest.py
```

Confirme a nova marca em tela, ícones, propriedades do executável e notificações.
Teste Full iniciando/recebendo e QS recebendo tanto por senha quanto por aprovação.
Confirme que fechar o QS portátil encerra o suporte e que o instalado mantém
seu serviço; teste instalação pelo botão, atalhos, bandeja, cancelamento do
UAC, atualização instalada e desinstalação. Não permita conexão de saída e
mantenha servidor e tema bloqueados. Faça um teste
real entre dois computadores usando esse mesmo servidor antes de distribuir.

Não use `-SkipFlutter` ao mudar marca/interface nem `-SkipBridge` no primeiro
build de uma cópia limpa. Renomear um instalador antigo não aplica a nova marca.

Para conferir textos e nomes que ainda fazem referência à marca original:

```powershell
rg -n 'CF Link|CFLink|CF Tecnologia|cftecnologia' scripts config docs branding README.md
```

Revise os resultados caso a caso: exemplos deste guia podem continuar citando
CF Link, e identificadores técnicos/nomes de arquivos não precisam ser trocados.

## 11. Configurar a senha padrão própria no código

Os ZIPs públicos de fontes deixam `default_receive_password`, `id_server`,
`relay_server`, as constantes Rust correspondentes e `assets/id_ed25519.pub`
vazios. Informe uma senha própria, os endereços ID/relay e a chave pública do
servidor antes de compilar. Se for usar o mesmo servidor, solicite esses dados
ao responsável por um canal separado; o agente deve explicar por que precisa
deles e nunca solicitar a chave privada. O empacotador remove a configuração
operacional somente da cópia pública, verifica o ZIP e inclui
`LEIA-ANTES-DE-COMPILAR.md`; a configuração privada e os binários em uso não
são modificados. Não desative essa proteção para publicar uma configuração real.

O campo `default_receive_password` de `config/client.json` é a fonte da senha
padrão de recebimento. **Substitua o valor atual pela senha fornecida para a
nova empresa antes de executar o setup/build.** O script `prepare.py` exige
pelo menos 12 caracteres e gera `upstream/src/cf_link_config.rs` com a constante
`DEFAULT_RECEIVE_PASSWORD`. Não edite somente o arquivo gerado: ele será
reescrito na próxima preparação.

- Full e QS aceitam essa senha para receber acesso pelo ID.
- A senha temporária de oito caracteres continua visível e também permite acesso.
- A aprovação local continua sendo uma alternativa quando o usuário não fornece senha.
- A senha padrão não aparece na tela principal, mas está na configuração e nos
  fontes gerados privados e nos binários. Os fontes públicos omitem seu valor;
  ocultá-la na interface não a torna um segredo inacessível nos executáveis.
- Não coloque esse valor em `default-connect-password` e não adicione envio
  automático da senha padrão nas conexões de saída do Full.
- Desde 1.0.13, **Lembrar senha** é opcional: salva a credencial que o usuário
  digitou para aquele computador. Isso é separado da senha padrão incorporada
  para receber acesso e deve continuar sendo uma escolha do usuário.

Não copie a senha real para exemplos deste guia, README, notas de release ou
resumos do agente. Ela deve ser aplicada no campo de configuração necessário.
Como o código e os pacotes serão distribuídos, explique essa característica ao
responsável ao solicitar a senha. Trocar a senha incorporada exige recompilar e
distribuir novos pacotes; alterar somente o JSON no Git não atualiza apps já instalados.

## 12. Configurar atualizações e releases próprias

### Repositório obrigatório e independente

Peça a URL do **repositório público GitHub próprio da nova empresa**. Para
`https://github.com/novaempresa/novalink-releases`, configure:

```json
"update_repository": "novaempresa/novalink-releases"
```

Esse é um trecho ilustrativo de `config/client.json`, não um repositório real
para copiar. A existência e a visibilidade pública devem ser verificadas antes
de publicar. O repositório precisa ter releases com os pacotes anexados; criar
apenas um README ou enviar executáveis como arquivos comuns do Git não basta.

**Não deixe `cdlawliet/cflink-releases` configurado. Não publique novos pacotes
em `cdlawliet/CFLink` ou no repositório de releases da CF.** O mesmo servidor de
conexão pode ser mantido, mas a distribuição e as versões pertencem à nova marca.
As consultas/downloads do app usam acesso público, sem credenciais GitHub
incorporadas. A conta que publica precisa ter permissão no repositório próprio.

### O que a atualização faz atualmente

Ao iniciar a interface principal, o app consulta a última release pública do
repositório configurado. Também há **Verificar atualização** e consultas em
segundo plano: o timer roda a cada seis horas, respeitando intervalo de 24 horas
entre consultas automáticas periódicas; a consulta inicial e a manual ignoram
esse intervalo. Uma falha automática de rede não interrompe o suporte.

O aviso oferece ao usuário atualizar ou deixar para depois. **Verificação
automática não significa instalação silenciosa ou obrigatória.** No Windows,
o app baixa o pacote internamente, confere tamanho/SHA-256 e pede confirmação
para fechar, aplicar e reabrir. O Full instalado usa o fluxo de atualização da
instalação, que pode pedir UAC; o portátil substitui seu launcher e mantém um
backup. O QS portátil continua portátil após atualizar; o QS instalado usa
o fluxo nativo de atualização da instalação e mantém serviço/atalhos.

Para macOS e Android, o código atual abre o download compatível externamente;
não promete a mesma instalação interna do Windows. Essas funções só chegam
a uma plataforma quando seu pacote é recompilado e validado. Os DMGs antigos
do CF Link não devem ser usados como pacotes da nova empresa.

### Arquivos que precisam acompanhar a troca de marca

| Arquivo | Ajuste necessário |
|---|---|
| `config/client.json` | `update_repository` próprio e `version` da nova marca |
| `scripts/prepare.py` | Gera `assets/cf_legal.json` com o repositório/versão; alinhar `source_archive` ao novo ZIP |
| `scripts/cf_update.dart` | Nomes exatos dos assets por sistema/perfil no getter `_asset` e identificação do `User-Agent` |
| `scripts/cf_update_windows.ps1` | Trocar `CFLink.exe`/`CFLinkQS.exe` em `$expectedRuntime`, `CFLink.exe` no filtro dos processos filhos do instalador e textos visíveis |
| `scripts/cf_update_download.dart` | Identificação do `User-Agent`; nomes temporários podem ser mantidos ou alinhados na cópia |
| `scripts/cf_update_panel.dart` | Revisar textos/cores fixos e eventuais referências à marca |
| `scripts/cf_service.dart` | Revisar o texto do diálogo de reparo e referências visíveis à CF; manter a lógica de serviço restrita ao Full instalado |
| `scripts/tests/` | Atualizar nomes de fixtures/expectativas de marca afetados pela personalização e executar os testes aplicáveis |
| Documentação e publicação | Repositório, links, nomes dos pacotes, fontes, manifesto e resultados reais dos testes |

**Trocar apenas `update_repository` não basta se os nomes dos pacotes ou dos
executáveis mudarem.** O helper Windows valida o nome do executável e acompanha
processos específicos; deixar os nomes da CF pode impedir a atualização da nova
marca. Preserve a validação de origem/HTTPS, tamanho/SHA-256, seleção por perfil,
backup, confirmação e tratamento de falhas. Não contorne essas validações para
aceitar um pacote com nomes ou origem inconsistentes.

Exemplo de nomes estáveis para o getter `_asset` e para os arquivos anexados
às releases da **Nova Link**:

| Plataforma | Full | QS |
|---|---|---|
| Windows x64 | `NovaLink-Windows-Full-install.exe` | `NovaLink-Windows-QS.exe` |
| Windows x86 (32 bits) | Não disponibilizado | `NovaLink-Windows-QS-x86.exe` |
| macOS ARM64 | `NovaLink-macOS-Full-arm64.dmg` | `NovaLink-macOS-QS-arm64.dmg` |
| Android ARM64 | `NovaLink-Android-Full-arm64.apk` | `NovaLink-Android-QS-arm64.apk` |

Os nomes estáveis dos assets podem diferir dos nomes locais com versão, mas
precisam coincidir **exatamente** com os esperados pelo app. Publique somente
os sistemas/perfis realmente compilados para a nova marca.

### Como publicar e testar a primeira atualização

Toda release Windows deve levar **Full x64, QS x64 e QS x86 juntos**, com a
mesma versão e seus fontes. Inclua o QS x86 no repositório principal de releases
da marca; não o deixe somente em um preview. Preserve essa exigência em
`scripts/prepare-release.py` e adapte seus nomes fixos de arquivos à nova marca.
Esse preparador exige os três binários e os dois ZIPs e gera o diretório
`dist/releases/<versão>/` com manifesto e hashes para publicação conjunta.

1. Configure o repositório próprio já no primeiro pacote da nova marca, com
   versão inicial como `1.0.0`. Recompile; editar o Git depois não redireciona
   apps que já foram distribuídos com o repositório antigo.
2. Para testar, gere uma segunda versão, por exemplo `1.0.1`, incrementando
   `config/client.json` e recompilando os perfis necessários.
3. No repositório **próprio**, prepare uma GitHub Release com tag `v1.0.1`.
   Anexe os executáveis/instaladores com os nomes estáveis combinados, os fontes
   correspondentes, `SHA256SUMS.txt` e `release-manifest.json`. É possível usar
   a interface do GitHub ou ferramentas autenticadas; não dependa dos scripts
   privados de publicação em `.tools/`, que não fazem parte da cópia limpa.
   Gere os ZIPs somente com `scripts/package-source.py` e cumpra a revisão
   obrigatória da seção 13; não envie a pasta de trabalho compactada manualmente.
4. Confira todos os uploads antes de tornar a release pública e marcá-la como
   a mais recente. O verificador ignora drafts e pré-lançamentos, e espera
   versões numéricas no formato `X.Y.Z`, com `v` opcional na tag.
5. Se mantiver pacotes de versões diferentes na mesma release, use labels
   terminados em `vX.Y.Z` com a versão **real de cada pacote**. Não rotule um
   pacote antigo como novo só porque a tag da release aumentou.
6. Verifique downloads anônimos e os dados de tamanho/digest SHA-256 dos assets
   na API pública do GitHub: o atualizador Windows depende desses dados para
   habilitar a instalação interna. Um arquivo de hashes separado não substitui
   o digest esperado pelo código atual.
7. Abra a versão `1.0.0` da nova marca, confira que a consulta usa o repositório
   próprio e oferece `1.0.1`; teste deixar para depois e, em seguida, aceitar.
   Valide atualização/reabertura no Full instalado e no QS portátil, incluindo
   eventual UAC, versão final, ID, histórico, favoritos e serviço.
8. Confirme que releases da CF não são oferecidas e que a versão atual não
   oferece a si mesma como atualização. Registre somente os testes executados.

Os links estáveis do site também devem usar o repositório próprio, por exemplo:

```text
https://github.com/novaempresa/novalink-releases/releases/latest/download/NovaLink-Windows-Full-install.exe
https://github.com/novaempresa/novalink-releases/releases/latest/download/NovaLink-Windows-QS.exe
```

Disponibilize os fontes correspondentes e preserve a licença/atribuições da
base. Não distribua os binários originais da CF apenas renomeados.

## 13. Impedir dados operacionais no repositório público

**Regra obrigatória para o editor e para qualquer agente de IA: nunca publicar
a senha padrão, os endereços/IPs reais dos servidores ID/relay ou o conteúdo
da chave pública da operação em arquivos de texto, commits ou ZIPs de fontes
do repositório público.** Essa regra vale para a CF e para a nova empresa,
inclusive quando compartilham o mesmo servidor.

Os instaladores autorizados continuam incorporando esses valores para conectar
ao servidor. A limpeza dos fontes não remove os dados dos executáveis, do
histórico Git já publicado nem de cópias antigas que terceiros tenham baixado.

### Separar a compilação da publicação

Mantenha os valores reais apenas na configuração privada necessária à
compilação. Não esvazie essa configuração antes de compilar os instaladores.
O exportador trabalha na cópia do ZIP e preserva os arquivos locais:

| Local no fonte público | Resultado obrigatório |
|---|---|
| `config/client.json` | `default_receive_password`, `id_server` e `relay_server` vazios |
| `upstream/src/cf_link_config.rs` | `DEFAULT_RECEIVE_PASSWORD`, `ID_SERVER`, `RELAY_SERVER` e `PUBLIC_KEY` vazios |
| `assets/id_ed25519.pub` | Arquivo vazio, para preenchimento por quem compilar |
| README, guias, exemplos e demais arquivos | Sem senha, IP/endereço ou chave reais; usar domínios fictícios `.invalid` |
| `LEIA-ANTES-DE-COMPILAR.md` | Explicar os campos omitidos e como informar a configuração própria |

Gere os fontes com:

```text
python scripts/package-source.py
python scripts/package-source.py --variant qs-x86
```

Use a segunda opção somente ao distribuir o QS x86. Preserve
`scripts/source_privacy.py`, sua integração no empacotador e os testes em
`scripts/tests/test_source_privacy.py`. O exportador remove os valores
conhecidos e verifica o ZIP antes de substituir o pacote de saída. Se falhar,
corrija a origem apontada e gere novamente; não contorne a verificação nem
publique um arquivo temporário ou um ZIP de uma tentativa anterior.

**O exportador protege os ZIPs; ele não sanitiza commits Git automaticamente.**
Não faça push da árvore privada de compilação para um repositório público.
Em uma cópia pública separada, mantenha os campos e constantes vazios, a chave
sem conteúdo e a documentação sem os valores reais. Revise localmente os
arquivos preparados para commit e os arquivos já rastreados: adicionar um
caminho ao `.gitignore` não remove seu conteúdo de commits anteriores.

### Revisão obrigatória antes de publicar

1. Confirme o repositório público próprio e a autorização de publicação.
2. Confira o ZIP completo, não apenas o JSON: documentação, exemplos, fontes
   gerados e arquivo de chave também devem estar sanitizados. Execute os
   testes do exportador após alterações na personalização.
3. Revise README, NOTICE, notas de release, manifesto, comentários, logs,
   capturas de tela e arquivos preparados para commit. Não copie os dados
   recebidos do usuário para esses textos ou para resumos públicos do agente.
4. Publique somente os instaladores solicitados, os fontes sanitizados e os
   metadados revisados. Não envie `.tools/`, backups, configuração privada,
   credenciais de assinatura ou um arquivo ZIP manual da pasta do projeto.
5. Calcule tamanho e SHA-256 a partir dos arquivos finais. Confira manifesto,
   `SHA256SUMS.txt` e downloads sem autenticação depois da publicação.
6. Se corrigir fontes antigos, substitua todas as cópias afetadas nas releases,
   inclusive o mesmo ZIP anexado em várias versões, e atualize seus hashes.
   Preserve os instaladores existentes e registre o que foi realmente validado.

Se encontrar dados já publicados no histórico ou em outros anexos, informe ao
responsável o local e o alcance. Não declare que foram apagados de todas as
cópias. Combine a correção necessária antes de reescrever histórico ou alterar
credenciais de clientes em uso.

## Prompt pronto para um agente de IA

No QS Windows x64/x86, preserve as opções **Iniciar com o Windows** e **Iniciar
minimizado**, ambas marcadas na primeira abertura, respeitando os valores
salvos depois. O módulo `scripts/cf_qs_startup.rs` registra apenas a conta atual
em HKCU/Run, com o nome interno QS e o caminho do portátil original; não deve
registrar o Full, o executável temporário extraído ou um serviço. Não copie
um caminho fixo da CF para a nova marca. Se o portátil mudar de pasta, abrir
novamente atualiza o caminho quando a opção está ativa.

Preserve também `scripts/cf_qs_startup.dart`, os hooks em `main.dart`/FFI e
`scripts/prepare.py`, os métodos Sciter em `scripts/prepare-windows-x86.py` e
os controles de `scripts/windows-x86/index.html`. Esses caminhos devem usar o
mesmo módulo e as mesmas preferências. Não renomeie as chaves internas de
preferência apenas para trocar a marca. Ao pedir os pacotes, informe ao
responsável que o QS abre visível quando executado manualmente. Desde
1.0.18, minimizar se aplica apenas à inicialização junto ao Windows e oculta
a janela na bandeja, com Abrir e Sair. Preserve `cf_qs_tray.rs`, o marcador
`--cf-qs-startup` no Run e sua conversão em `CFLINK_WINDOWS_STARTUP` pelo
wrapper; não repasse o marcador como argumento do processo GUI. Reinícios
do atualizador devem abrir a janela. Se a bandeja falhar, mantenha a janela
visível. Essas preferências são do QS portátil. No QS instalado, preserve o
serviço/atalho de bandeja nativos e a remoção do antigo Run do portátil, sem
reativar um caminho de Downloads. Preserve a instalação opcional e o reparo
explícito documentados em QS-INSTALADO-WINDOWS.md. Não afirme que macOS/Android
possuem essas opções Windows.

Preencha os dados entre colchetes e entregue o texto abaixo com a cópia do projeto:

```text
Personalize este fork de RustDesk para outra empresa seguindo
docs/PERSONALIZAR-OUTRA-EMPRESA.md. Trabalhe somente na cópia independente.

Empresa: [NOME DA EMPRESA]
Nome visível Full: [NOME DO APP]
Nome visível QS: [NOME DO APP QS]
Nome interno Full, sem espaços/acentos: [NomeApp]
Nome interno QS, sem espaços/acentos: [NomeAppQS]
IDs Android: [com.empresa.app.full] e [com.empresa.app.qs]
Versão inicial: [1.0.0]
Símbolo PNG transparente: [CAMINHO]
Wordmark PNG transparente: [CAMINHO]
Paleta: [CORES OU MANTER A PALETA ATUAL]
Plataformas a compilar agora: [WINDOWS / ANDROID / MACOS]

Antes de alterar senha/repositório, confirme que os valores recebidos são próprios
da nova empresa e foram fornecidos pelo responsável.
Se a senha ou a URL acima estiver ausente, for um placeholder ou ainda pertencer
à CF Tecnologia, pergunte claramente ao usuário:
1. Qual senha própria da nova empresa devo incorporar? Explique que ela deve ter
   pelo menos 12 caracteres, será válida no Full/QS e recuperável dos binários,
   mas deverá ser omitida dos fontes e textos públicos.
2. Qual repositório público GitHub próprio devo usar para as releases? Explique
   que ele alimenta os avisos/downloads e não pode ser o repositório da CF.
Não invente esses dados, não reutilize os valores atuais e não compile/distribua
a nova marca nem declare o trabalho concluído enquanto faltarem essas respostas.
Pode adiantar tarefas independentes. Não peça tokens de login pelo chat.

Use na compilação privada somente os servidores ID/relay e a chave pública
autorizados pelo responsável. Se faltarem na cópia recebida, solicite os
endereços com portas e a chave pública, explicando que o ZIP público os omite.
Se for o mesmo servidor da CF, obtenha esses dados separadamente do responsável.
Nunca solicite a chave privada nem use domínios de exemplo como configuração real.
Não altere config/source-lock.json, as restrições de conexão ou o dark fixo.
Atualize update_repository para o slug do repositório público próprio informado.
Não use cdlawliet/cflink-releases nem cdlawliet/CFLink como canal/destino da nova marca.
QS: somente receber, aplicativo aberto no modo portátil, senha temporária de oito caracteres
OU aprovação local, também aceitando a senha padrão própria sem exibi-la.
Full: receber pelo principal e realizar conexões aos destinos autorizados.
Pergunte se haverá migração com dois servidores. Se sim, solicite dados
autorizados de ambos e preserve Novo/Antigo, ID@novo, chaves/relays por sessão,
recentes/favoritos e senhas separados. Se for uma marca nova com um servidor,
omita legacy_server e não reutilize o legado CF. Nunca publique arquivos .env.
Troque default_receive_password pela senha própria
fornecida. Não envie automaticamente a senha padrão nas conexões de saída.
Preserve Lembrar senha opcional por computador, recentes e favoritos, escala
adaptada inicial, versão na tela e verificação/reparo do serviço do Full instalado.
No QS Windows x64/x86, preserve Iniciar com o Windows e Iniciar minimizado,
marcados por padrão e respeitando as escolhas salvas. Registre só o portátil
original da conta atual; não crie serviço automaticamente, não registre o Full e não copie
um caminho fixo da CF. Use o módulo compartilhado cf_qs_startup.rs e preserve
a interface Flutter/Sciter e os testes de caixa de seleção nativa.
Preserve o botão Instalar QS neste computador com confirmação/UAC, serviço
próprio, atalhos e bandeja. No instalado, fechar mantém o serviço; atualize o
bundle pelo instalador nativo e remova o Run do portátil. Não adote registros
do Full ou RustDesk original. Siga QS-INSTALADO-WINDOWS.md e valide em máquina real.
Preserve a consulta automática de atualizações com decisão do usuário e o fluxo
Windows de download interno, verificação, confirmação, aplicação e reabertura.
Alinhe nomes dos assets no Dart e nomes dos executáveis/processos no helper
PowerShell à nova marca; não basta trocar o repositório no JSON.

Leia os scripts e atualize tanto o JSON quanto os textos/cores fixos do overlay,
os nomes dos pacotes, a verificação e a documentação. Preserve os identificadores
técnicos cf-full, cf-qs, cf-profile, cf-dark-only, módulos Rust e namespace JNI.
Não faça substituição global de CF: ela pode quebrar features e integração.
Use uma origem upstream limpa na versão fixada, preservando a pasta original.
Não copie caches, binários antigos ou credenciais privadas da CF Tecnologia.

Execute as verificações aplicáveis e compile apenas nas plataformas disponíveis.
Não afirme que compilou macOS no Windows nem que uma sessão real foi testada
sem executá-la. Atualize os textos fixos do manifesto com os resultados reais.
Entregue os pacotes solicitados, o código-fonte correspondente, os hashes e
um resumo dos arquivos alterados. Não publique no Git sem instrução explícita.
Antes de qualquer publicação, cumpra a seção 13: omita senha padrão, IPs/
endereços ID/relay e chave pública de commits, documentação e fontes públicos.
Gere os ZIPs com scripts/package-source.py, preservando source_privacy.py e
suas verificações; não faça ZIP manual nem push da árvore privada de compilação.
Revise também NOTICE, notas, manifesto, logs e capturas. Mantenha os instaladores
funcionais com a configuração autorizada; não prometa que esses dados foram
removidos dos binários ou de cópias antigas. Se faltar dado ou uma verificação
falhar, explique o motivo e não publique uma cópia com a configuração real.
```

## Campos adicionais desde 1.0.3

`default_receive_password` em `config/client.json` é a senha padrão de recebimento
incorporada nos dois perfis; substitua-a para a nova empresa. Ela é recuperável
do código e dos binários públicos. A senha temporária continua visível e válida.
Não forneça essa senha em `default-connect-password`: o Full deve exigir digitação.

`update_repository` é o slug GitHub do repositório público de releases. Atualize
também os nomes de assets e o User-Agent em `scripts/cf_update.dart` e as URLs
da documentação. Preserve a seleção por sistema/perfil, a validação de origem
dos downloads e a decisão do usuário. Use labels de assets terminados em `vX.Y.Z`
para indicar versões reais quando uma release contiver pacotes de versões diferentes.

Na migração 1.0.20, a sanitização também deve esvaziar ID/relay/chave pública
de `legacy_server` e constantes `LEGACY_*`. Preserve o bloqueio de `.env` no
Git/ZIP e os testes de `source_privacy.py`; não basta remover os dados do
servidor principal. O agente deve pedir os dados autorizados de cada servidor,
além da senha e do repositório próprios da nova empresa.
