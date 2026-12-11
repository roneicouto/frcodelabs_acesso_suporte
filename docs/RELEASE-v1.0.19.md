## CF Link 1.0.19 — instalação opcional do QS no Windows

O mesmo QS Windows x64 ou x86 permite continuar portátil ou clicar em
**Instalar QS neste computador**. Após confirmação e autorização de
administrador, o instalador nativo registra o serviço automático e cria
atalhos de área de trabalho/menu Iniciar e o ícone da bandeja após o login.

O QS continua somente recebendo conexões com senha padrão, temporária ou
aprovação local. Na cópia instalada, fechar a janela mantém o serviço ativo;
abrir pelo atalho ou bandeja mostra ID e senha. A interface mostra o estado
do serviço e oferece reparo explícito quando parado. O portátil mantém as
opções de inicialização e o comportamento anterior ao fechar.

A atualização interna distingue portátil e instalação: o instalado atualiza
o bundle e o serviço pelo instalador nativo; o portátil substitui o launcher
com backup. O QS x86 mantém a implementação nativa, sem depender do PowerShell
para atualizar. Credenciais e configurações de conexão seguem a política da marca.

Windows Full x64, QS x64 e QS x86 estão disponíveis na versão 1.0.19. Esta
mudança não recompila macOS/Android; os DMGs preservados continuam 1.0.2.

Validação automatizada: políticas nativas de conexão/autenticação; preferências
e registro em chave isolada; interface Sciter real nos modos portátil manual,
login e instalado, incluindo confirmação/cancelamento; atualizador x64 com
fixture instalada QS e UAC interceptado; análise/compilação das interfaces.
As fixtures não instalam serviço nem simulam uma sessão remota real.

Instalação/UAC reais, reboot, preservação do ID e atendimento com janelas
administrativas precisam do piloto descrito em `docs/QS-INSTALADO-WINDOWS.md`,
incluído no pacote de fontes desta release. Não afirmamos que o bloqueio relatado
ou a compatibilidade Windows 7 SP1 foram resolvidos/validados sem esse teste.

A release inclui fontes correspondentes sanitizados, manifesto e hashes,
além dos três pacotes Windows. Os fontes públicos omitem senha operacional,
endereços ID/relay e chave pública. GNU AGPLv3; créditos em **Sobre**.
