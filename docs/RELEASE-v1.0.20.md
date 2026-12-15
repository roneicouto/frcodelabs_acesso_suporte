## CF Link 1.0.20 — transição entre dois servidores

O Full permite selecionar **Novo** ou **Antigo** ao acessar um cliente e
manter sessões nos dois servidores simultaneamente. Cada sessão fixa sua
chave e seu relay; a seleção não troca configurações globais nem interfere
nas sessões abertas. Servidores não autorizados e IP direto continuam bloqueados.

Históricos antigos sem sufixo continuam apontando para o antigo. Acessos
novos usam `ID@novo`, com favoritos e senhas salvas separados, inclusive
quando o mesmo número existe nos dois. Recentes/favoritos identificam o
servidor, e a consulta de disponibilidade é feita no destino correspondente.

O **QS passa a registrar somente no servidor novo**. O recebimento no Full
também usa o novo. Senha padrão, temporária, aprovação, serviço instalado,
atalhos e bandeja mantêm suas políticas existentes. A senha padrão não é
enviada automaticamente nas conexões de saída.

Instale/teste o Full 1.0.20 dos técnicos antes de distribuir os QS novos:
o Full anterior não acessa clientes que já migraram. Confira IDs, conexões
antigas e novas simultâneas, relay forçado, favoritos e atualização instalada.
O roteiro `docs/MIGRACAO-SERVIDORES.md` acompanha os fontes.

Pacotes Windows preparados: Full x64, QS x64 e QS x86 1.0.20. Os DMGs macOS
preservados permanecem 1.0.2; fontes desktop ficam preparados para recompilar
no Mac. Não declaramos Windows 7 SP1 validado sem teste real.

Validação: testes nativos de política/roteamento por sessão e chaves fixadas;
testes de interface e preservação dos identificadores; importação idempotente
e sanitização dos dois servidores; portas TCP de ID e relay acessíveis nos dois.
Esses testes não comprovam sessões reais, correspondência da chave no servidor,
captura, controle remoto, relay ou instalação/UAC: permanecem para o piloto.

Os fontes públicos omitem a senha e os dados operacionais dos dois servidores,
inclusive `legacy_server` e constantes `LEGACY_*`. `.env` operacional não é
publicado. Executáveis mantêm sua configuração autorizada. Publicar com os
três pacotes Windows, fontes correspondentes sanitizados, manifesto e hashes.
GNU AGPLv3; créditos preservados em **Sobre**.
