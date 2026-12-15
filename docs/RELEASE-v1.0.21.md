# CF Link 1.0.21 — atualização da base RustDesk

Versão preparada para validação, sem publicação no canal público.

- Base atualizada de RustDesk 1.5.0 para
  [RustDesk 1.5.5](https://github.com/rustdesk/rustdesk/releases/tag/1.5.5),
  preservando as correções upstream, incluindo a autenticação do IPC do
  serviço portátil no Windows.
- Preservados marca/tema, senha padrão e temporária, aprovação, atualização
  pelo canal próprio, recentes/favoritos, instalação opcional do QS e a
  migração de servidores: Full acessa os dois; QS usa somente o principal novo.
- Windows: Full x64, QS x64 e QS x86 devem acompanhar a mesma versão.
  As dependências de compilação x64 e x86 passam a usar diretórios separados.
  As propriedades de versão dos pacotes Windows refletem a versão CF Link,
  enquanto a versão da base permanece disponível separadamente.
- O servidor principal passa a usar o domínio configurado no arquivo privado,
  preservando a chave e o servidor antigo no Full. Os três pacotes precisam
  ser recompilados para incorporar esse endereço.
- Adaptado o hook do helper de atualização QS x86 à função de entrada da
  base 1.5.5, com falha explícita se o trecho esperado mudar novamente.
- macOS: scripts ajustados para a base 1.5.5 e Flutter 3.44.9 no Apple Silicon,
  com os patches oficiais de fontes e lockfile. Reexecute o setup no MacBook
  antes de compilar. Os DMGs preservados continuam na versão real 1.0.2.

Antes de distribuir, valide atendimento real, UAC, instalação/atualização e os
dois servidores conforme [Validação Windows](VALIDACAO-WINDOWS.md). Windows 7
SP1 x86 continua dependente do teste real no equipamento do responsável.
Veja também [Atualizar RustDesk](ATUALIZAR-RUSTDESK.md).

Os fontes públicos correspondentes devem continuar sanitizados, sem senha
padrão, endereços ID/relay ou chaves operacionais. A configuração autorizada
permanece nos executáveis.
