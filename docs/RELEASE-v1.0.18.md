## CF Link 1.0.18 — QS na bandeja ao entrar no Windows

No QS Windows x64 e x86, **Iniciar minimizado** agora se aplica somente
à inicialização automática junto ao Windows. O aplicativo fica na bandeja
de notificações, junto ao relógio, com **Abrir** e **Sair** no menu do ícone.
Executar o QS manualmente mostra a janela normalmente, mesmo com a opção
marcada. Reiniciar pelo atualizador também mostra a janela.

As duas preferências continuam marcadas por padrão e preservam a escolha
salva. O início automático pertence à conta atual e usa o portátil original;
mantenha-o na mesma pasta. Abrir após movê-lo atualiza o caminho. O QS
continua sem serviço e só fica disponível depois do login. Fechar ou sair
encerra o suporte. Se não for possível criar o ícone, a janela permanece
acessível e informa o erro.

Esta versão não altera as permissões de elevação. O Windows não memoriza
uma confirmação do UAC como autorização permanente de um QS portátil.
Uma nova execução elevada pode pedir outra confirmação. O Full instalado
usa seu serviço; esse comportamento não concede aprovação automática a
outros programas. [Como funciona o UAC — Microsoft](https://learn.microsoft.com/en-us/windows/security/application-security/application-control/user-account-control/how-it-works).

| Plataforma | Full | QS |
|---|---|---|
| Windows x64 | 1.0.18, instalador | 1.0.18, portátil |
| Windows x86 | Não disponibilizado | 1.0.18, portátil |
| macOS Apple Silicon ARM64 | 1.0.2, DMG preservado | 1.0.2, DMG preservado |

Os dois QS recebem código nativo recompilado para a bandeja. O Full mantém
sua biblioteca nativa verificada, com interface e wrapper recompilados para
1.0.18. macOS não foi recompilado.

Validação: três testes nativos de preferências/caminho/registro isolado;
testes reais do ícone do Windows em x64 e x86 (ocultar, restaurar, remover
ícone e sair); template Sciter real nos modos manual e automático, incluindo
preferências, dimensionamento e confirmação de atualização; análise Dart.
Login real do Windows, instalação/UAC, sessão remota e Windows 7 SP1 permanecem
para o piloto. Não declaramos compatibilidade validada com Windows 7.

Fontes correspondentes sanitizados: `CFLink-1.0.18-source.zip`,
`CFLink-1.0.18-qs-x86-source.zip` e `CFLink-1.0.2-source.zip` para os DMGs.
Senha operacional, endereços ID/relay e chave pública são omitidos dos fontes
públicos. Confira os hashes e o manifesto dos arquivos finais.

Base RustDesk 1.5.0, GNU AGPLv3; créditos preservados em **Sobre**.
