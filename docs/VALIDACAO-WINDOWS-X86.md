# Testar o CF Link QS no Windows 7 SP1 de 32 bits

Este é um **pacote de teste x86**, adicional ao Full e QS x64. A intenção é
suportar Windows 7 SP1; a compatibilidade nesse sistema ainda precisa ser
confirmada com o executável gerado. Os downloads estáveis x64 continuam disponíveis.

1. Copie/baixe **CFLink-Windows-QS-x86.exe** (ou o nome local
   `CFLinkQS-1.0.13-x86.exe`) e abra-o no Windows 7 SP1 de 32 bits.
   Não use somente o executável extraído sem `sciter.dll`.
2. Confira se abre sem erro de DLL ou ponto de entrada, se os acentos aparecem
   corretamente e se mostra **Versão 1.0.13 · 32 bits**, ID, senha temporária
   de oito caracteres e estado **Pronto para receber suporte**.
3. No Full x64 de outro computador, conecte ao ID usando a senha temporária.
   Verifique imagem, mouse, teclado e copiar/colar texto.
4. Encerre essa sessão e repita usando a senha padrão já definida pelo responsável.
   Ela não deve aparecer na tela principal do QS.
5. Teste uma solicitação sem senha: recuse uma vez e confirme que não entrou;
   depois aprove outra solicitação. Gere uma nova senha temporária e teste-a.
6. Feche o QS durante uma sessão. A conexão deve terminar e o ID não deve
   continuar disponível para novas sessões por esse aplicativo fechado.
7. Confira que não existe campo para iniciar acesso a outro ID, editor de
   servidor ou instalação de serviço permanente.
8. Use **Verificar** para testar a consulta HTTPS. O preview não substitui a
   release estável; uma atualização interna completa precisará de uma próxima
   versão x86 publicada com versão numérica maior e asset compatível.

Se falhar, informe o passo, a mensagem exata (ou captura), a edição/arquitetura
do Windows e se o SP1 está instalado. Não envie a senha padrão, chaves privadas
ou credenciais. O log normal fica em `%APPDATA%\CFLinkQS\log`.

Antes da publicação do piloto, o helper foi exercitado com executáveis inofensivos
isolados: espera pelo encerramento, troca com backup, reabertura, rejeição de
hash incorreto e de pacote com arquitetura x64. Esses testes não substituem
uma sessão remota real nem a execução no Windows 7.
