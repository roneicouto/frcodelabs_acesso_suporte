# Migração de servidor — CF Link

O servidor novo é o principal para registro e recebimento em todos os pacotes
recompilados. O QS registra somente nele e continua somente recebendo conexões.
O Full pode manter sessões de saída nos dois servidores ao mesmo tempo.

## Usar um domínio no servidor principal

Desde a preparação 1.0.21, o principal pode usar o domínio definido no arquivo
privado `.env.servidor_novo`, em `servidor_id` e `servidor_relay`. Informe só
o host (ou host:porta), sem `https://`; as portas padrão continuam 21116 e
21117. Para substituir somente os endereços de uma migração já configurada:

```powershell
python scripts/configure-server-migration.py --update-primary
```

Esse modo preserva `legacy_server`, a senha e a chave do principal. Recusa uma
chave pública diferente, para impedir que uma troca de endereço altere também
a identidade do servidor. Depois execute a preparação e recompile os três
pacotes Windows. Os aplicativos antigos ainda usam o endereço incorporado
quando foram compilados; mudar o `.env` não os atualiza.

Após distribuir os pacotes com domínio, uma futura troca de VPS pode usar o
mesmo domínio, portas e par de chaves do servidor. Preserve também os dados do
servidor, atualize o DNS e aguarde a propagação; novas conexões ou o reinício
do cliente/serviço passam a usar o destino resolvido. Alterar a chave exige
atualizar a configuração dos clientes. DNS não transfere chaves ou dados.
Se houver um proxy HTTP/CDN, ele não substitui o acesso TCP/UDP do RustDesk:
o registro deve permitir acesso direto às portas necessárias.

Não coloque o domínio operacional ou suas chaves nos textos públicos. Os
fontes publicados continuam sanitizados por `scripts/source_privacy.py`.

## Usar o Full durante a transição

Desde 1.0.23, **Servidor do cliente: Automático** é a opção inicial do Full.
Para um ID numérico novo, o aplicativo consulta a presença nos dois servidores
em paralelo, antes de iniciar a sessão. Encontrado em apenas um, conecta nesse
destino. Disponível nos dois, solicita uma escolha; não presume que sejam o
mesmo computador. Indisponível em ambos, informa o resultado sem iniciar sessão.

As escolhas manuais **Novo/Antigo** continuam disponíveis. A seleção vale para
a nova sessão; não altera sessões já abertas, o servidor de recebimento do Full
ou as configurações do serviço. A busca pode ser cancelada. Falta de resposta
da interface de consulta informa falha e permite tentar novamente ou escolher
manualmente; não fica consultando indefinidamente.

Recentes, favoritos, seleção do autocomplete e o último ID restaurado mantêm
seu destino conhecido, sem redirecionar credenciais. Editar o ID libera essa
fixação; selecionar Automático explicitamente permite pesquisar novamente.
Senha incorreta, aprovação recusada ou falha de uma sessão não fazem o programa
tentar outro servidor. A senha padrão continua exigindo digitação.

A consulta usa TCP na porta ID menos um (21115 na configuração padrão) de cada
servidor. Libere essa porta, além das portas de registro/relay. Cada consulta
nativa tem limite de oito segundos; servidor inacessível conta como indisponível.
O limite total de espera da interface é 30 segundos, com novas solicitações
enquanto a fila nativa estiver ocupada. A consulta informa presença; não valida
a senha nem comprova que uma sessão remota poderá ser estabelecida.

- Acessos antigos sem sufixo continuam no servidor antigo. Isso preserva o
  destino de recentes, favoritos e senhas já salvas.
- Acessos novos usam internamente `ID@novo`, com registro e senha salvos
  separados. Um ID numérico igual nos dois servidores representa dois destinos.
- Recentes/favoritos mostram **Novo** ou **Antigo**, inclusive quando o item
  tem um apelido. Selecionar um item do autocomplete restaura seu servidor.
- Trocar o seletor não encerra uma sessão no outro servidor. Cada sessão fixa
  servidor, chave e relay; não alterna as configurações globais.
- A consulta de presença agrupa os IDs pelo servidor correto e devolve os
  estados com seus identificadores locais. Não envia `@novo` como ID numérico
  ao servidor nem consulta antigos no novo por engano.

Servidor, relay e chave continuam bloqueados para edição. O núcleo permite
somente os dois destinos autorizados e fixa suas chaves, mesmo que alguém
tente informar outra chave no campo de ID. IP direto, servidor público e
endereços de terceiros continuam bloqueados. A autenticação por senha ou
aprovação segue a política existente; a senha padrão não é enviada automaticamente.

O indicador de conexão local/ID do Full refere-se ao servidor novo, onde ele
recebe conexões. Não significa que os dois servidores estejam disponíveis.
Os IDs no servidor novo precisam ser conferidos no piloto; não presuma que
todos permanecerão iguais após o novo registro.

## Ordem de implantação

1. Instale manualmente o Full atual nos computadores dos técnicos antes de
   distribuir o QS novo. Teste um cliente que ainda esteja no servidor antigo.
2. Em um computador de testes, abra/atualize o QS atual e confirme o ID e o
   atendimento pelo servidor novo, por senha temporária, padrão e aprovação.
   Se já existe QS instalado, atualize a instalação pelo atualizador interno
   ou pelo botão **Instalar QS neste computador** do pacote novo. Apenas abrir
   outro portátil não atualiza um serviço antigo que ainda esteja em execução.
3. Abra uma sessão antiga e uma nova simultaneamente pelo mesmo Full. Force
   relay nas duas para conferir que cada uma usa o relay e a chave corretos.
4. Teste reconexão, favorito e senha lembrada em cada destino. Se houver IDs
   iguais, confirme que os registros e as credenciais permanecem separados.
5. Teste atualização de Full e QS instalados com serviço, reinicialização e
   janela fechada no QS instalado. Atualizar interrompe o atendimento corrente.
6. Após validar o Full dos técnicos, distribua os QS e publique o conjunto
   completo da release conforme AGENTS.md. Fulls antigos não acessam o novo.

Mantenha o servidor antigo durante a migração. Não exclua `legacy_server`
sem planejar a migração dos registros antigos: IDs sem sufixo e suas senhas
salvas pertencem ao servidor antigo nesta versão. Retirar esse destino exige
uma decisão e tratamento explícitos, evitando redirecionar um histórico ao
computador errado no servidor novo.

## Configuração privada e fontes públicos

`config/client.json` contém o novo `id_server`/`relay_server`; a chave nova
fica no arquivo apontado por `public_key_file`. O bloco `legacy_server`
preserva `id_server`, `relay_server` e `public_key` do antigo, para o Full.
São dados de compilação, não preferências editáveis no aplicativo.

O importador é `python scripts/configure-server-migration.py --env-file .env.servidor_novo`.
O arquivo local precisa conter `servidor_id`, `servidor_relay` e `chave_publica`.
O importador valida os campos, preserva a configuração anterior como legado
e não altera a senha padrão. Repetir a mesma importação é seguro; trocar uma
migração já existente exige revisão explícita.

Arquivos `.env` não entram no Git nem nos ZIPs. `source_privacy.py` remove
dos fontes públicos os endereços e as chaves dos **dois** servidores, além da
senha operacional. Um ZIP com `.env` operacional é rejeitado. As constantes
Rust, o JSON e a chave pública são verificados no empacotamento. Executáveis
autorizados mantêm a configuração de conexão incorporada.

Ao personalizar para outra empresa, o agente deve perguntar claramente se ela
precisa de um ou dois servidores e pedir os endereços ID/relay e a chave pública
de cada servidor autorizado. Nunca solicite chave privada. Não reutilize os
dados CF por suposição. Continuam obrigatórios senha própria e repositório
público próprio de releases, conforme PERSONALIZAR-OUTRA-EMPRESA.md.

Uma marca nova que só utilize um servidor pode omitir `legacy_server`; o Full
não mostra o seletor e usa o principal para seus IDs. Isso não é um procedimento
automático para aposentar o legado de clientes CF já existentes.

## Plataformas e validação

O piloto atual é Windows Full x64, QS x64 e QS x86 1.0.23. Os fontes desktop macOS
ficam preparados, mas os DMGs existentes 1.0.2 não recebem esta mudança sem
recompilação no Mac. Os APKs antigos também não mudam. Windows 7 SP1 depende
de teste real e não está declarado validado.

Testes de roteamento, chaves fixadas, concorrência, interface e sanitização
não substituem sessões reais. Conectividade TCP apenas confirma que a porta
responde; não comprova a chave do servidor, captura, controle remoto ou relay.
