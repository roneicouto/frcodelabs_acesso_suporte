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

No piloto, confirme um ID online somente no antigo, outro somente no novo,
um indisponível e um presente nos dois. Confira cancelamento, escolha manual,
recentes, favoritos, senha lembrada e recusa de acesso. A presença não substitui
uma sessão real por conexão direta e relay.

Consulte [Migração de servidores](MIGRACAO-SERVIDORES.md) e
[Validar atualização Windows](VALIDAR-ATUALIZACAO-WINDOWS.md).
