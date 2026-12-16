# CF Link 1.0.23 — seleção automática do servidor

Preparada para testes locais. Não publicada no canal público.

O Full inicia no modo **Automático**. Para IDs novos, consulta os dois
servidores em paralelo e conecta ao disponível. Se o mesmo ID estiver online
nos dois, pede escolha. É possível cancelar a busca ou escolher manualmente.
Recentes, favoritos, senhas lembradas e o último ID restaurado preservam o
servidor conhecido. Editar o ID libera a fixação. Erro de senha ou recusa de
aprovação não provoca tentativa no outro servidor.

A alteração envolve a página de conexão (inclusive solicitação de aprovação)
e a consulta nativa de presença. A ponte existente é reutilizada; não há novas
dependências. Consultas paralelas têm limite por servidor e a interface tem
prazo total. O QS continua recebendo apenas pelo principal. Os verificadores
de integridade de instalação da 1.0.22 permanecem ativos.

O conjunto Windows inclui Full x64, QS x64 e QS x86 da versão 1.0.23.
DMGs preservados continuam na versão real 1.0.2, sem esta mudança até recompilar
e validar no Mac. Windows 7 SP1 segue dependendo de teste real.

## Validação local

Em 16/12/2026, passaram 11 testes Dart de roteamento/interface/busca automática,
11 testes Rust dos perfis Full/QS (política de conexão e cópia instalada) e
11 testes Python de migração, privacidade e preparação de release.
A DLL final do Full respondeu à consulta de presença dos dois destinos pela
ponte existente; os perfis Full/QS expuseram a configuração esperada.

Os três pacotes informaram 1.0.23, executaram a base 1.5.5 e passaram pela
auditoria SHA-256 dos arquivos montados. A arquitetura x86 e a inicialização
dos dois QS foram verificadas. O pacote Full abriu a janela de instalação,
que foi fechada sem aceitar a instalação ou alterar serviços.

Esses resultados não validam uma instalação elevada real, atendimento remoto
direto/relay ou Windows 7. Os testes de sessão abaixo continuam necessários.

No piloto, confirme um ID online somente no antigo, outro somente no novo,
um indisponível e um presente nos dois. Confira cancelamento, escolha manual,
recentes, favoritos, senha lembrada e recusa de acesso. A presença não substitui
uma sessão real por conexão direta e relay.

Consulte [Migração de servidores](MIGRACAO-SERVIDORES.md) e
[Validar atualização Windows](VALIDAR-ATUALIZACAO-WINDOWS.md).
