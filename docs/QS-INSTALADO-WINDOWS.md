# QS portátil e QS instalado no Windows

A partir da personalização 1.0.19, o mesmo pacote QS Windows x64 ou x86 pode
continuar portátil ou instalar o suporte neste computador. O QS continua
somente recebendo conexões. A senha padrão, a temporária e a aprovação local
continuam seguindo a política da marca; instalar não autentica ninguém.

## Instalar pelo próprio QS

1. Execute o pacote portátil completo e clique em **Instalar QS neste computador**.
2. Confirme a explicação e autorize o pedido de administrador do Windows.
3. O instalador nativo copia o bundle para a pasta permanente do QS, registra
   o serviço automático, cria atalhos na área de trabalho/menu Iniciar e o
   atalho de bandeja para o login. A interface instalada é reaberta.
4. A cópia instalada usa o nome interno QS (`CFLinkQS`), separado de `CFLink`.
   A instalação importa a configuração existente; confirme o ID no piloto.
5. Após conferir a instalação, o portátil baixado pode ser removido. Não apague
   a pasta instalada. Para remover o serviço, desinstale **CFLinkQS** nos
   Aplicativos do Windows ou pelo atalho de desinstalação.

Cancelar a confirmação não inicia instalação. Recusar o UAC mantém o portátil
aberto e apresenta o erro. O botão fica indisponível enquanto houver uma
instalação em andamento, para não disparar solicitações simultâneas.

## Como funciona depois de instalado

O serviço usa inicialização automática do Windows e não depende da janela do
usuário. O ícone da bandeja é um processo separado, iniciado após o login.
O atalho da área de trabalho e a ação Abrir da bandeja mostram ID e senha.
Fechar a interface mantém o serviço. No x64 ela é ocultada; no Sciter x86 a
janela pode encerrar e ser recriada pela bandeja/atalho, mantendo o serviço.
Parar o serviço pela bandeja ou desinstalar interrompe o atendimento.

As caixas de inicialização continuam no modo portátil. A cópia instalada
remove o antigo HKCU/Run do portátil na primeira abertura e usa o mecanismo
nativo de serviço/bandeja, evitando iniciar um arquivo em Downloads. Em vez
das caixas, a interface mostra o estado do serviço e oferece **Iniciar /
reparar serviço** quando parado. O reparo é explícito e pode pedir UAC.

O serviço não dispensa autenticação. Na tela de login ou sem uma pessoa para
aprovar, o atendimento depende de um método de senha permitido pela política.
O serviço também não aprova automaticamente o UAC de outros aplicativos.

A atualização interna reconhece a cópia instalada: x64 usa o instalador
nativo pelo atualizador existente; x86 valida o pacote e chama o fluxo nativo
`--update` com UAC, preservando bundle, serviço e atalhos. O portátil continua
atualizando seu launcher com backup. Não copie só o EXE interno sobre uma
instalação e não execute QS x64/x86 simultaneamente na mesma conta.

## Validação do piloto

- Instalar em máquina de testes x64 e x86: UAC, pasta permanente, serviço
  automático, atalhos corretos e importação do ID/configuração.
- Cancelar a confirmação e recusar o UAC: portátil permanece utilizável.
- Reiniciar o Windows: serviço ativo, apenas ícone na bandeja após o login.
- Abrir pelo atalho e pela bandeja: janela visível com ID/senha; fechar mantém
  o serviço e permite outro atendimento por senha.
- Testar senha padrão, temporária e aprovação, e confirmar bloqueio de saída.
- Comparar captura e controle de janelas elevadas com o Full no computador
  afetado. A instalação com serviço não é prova de que o bloqueio foi resolvido.
- Atualizar entre duas versões instaladas, reparar serviço parado e desinstalar.
- Se Full e QS coexistirem, confirmar que instalar/remover QS não altera o Full.

Os testes automatizados de interface/política não substituem essas validações
reais de instalação, UAC e acesso remoto. Windows 7 SP1 continua dependendo
de teste real; esta mudança é exclusiva do Windows, sem novo serviço macOS/Android.

## Manutenção e personalização

Preserve `cf_qs_startup.rs` (instalação explícita/estado/preferências),
`cf_qs_startup.dart`, os métodos Sciter e o instalador nativo do Windows.
O overlay não deve restaurar os antigos bloqueios de `install_me` e
`install_service` no QS Windows. `cf_link.rs` permite instalação Windows e
libera conexão sem janela somente no executável instalado; o portátil mantém
a exigência anterior. Os bloqueios de instalação QS em outros sistemas e de
conexões de saída permanecem. Mantenha o ícone de `res/tray-icon.ico` da marca.
Preserve a exclusão dos fallbacks `IS1` no registro do QS: instalar/remover QS
não deve adotar nem desinstalar uma instalação do RustDesk original.

Releases e fontes públicos continuam seguindo `AGENTS.md`,
`ATUALIZAR-RUSTDESK.md` e `PERSONALIZAR-OUTRA-EMPRESA.md`: três pacotes Windows
atuais, fontes sanitizados, manifesto e hashes. Outra empresa precisa de
repositório público próprio e senha própria; não publique a configuração operacional.
