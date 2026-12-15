# Validar uma atualização Windows

Desde 1.0.22, a cópia verifica os arquivos antes de publicar a versão nova.
O problema encontrado em 1.0.21 foi uma instalação parcial: interface e registro
novos, com EXE/DLL antigos. O número mostrado na tela, sozinho, não comprova
que o núcleo foi substituído.

## Proteções automáticas

- O build confirma a base realmente executada e grava
  `cf_bundle_manifest.json`, com versão, perfil, arquitetura e SHA-256 por arquivo.
- O portátil confere a extração e recusa abrir se um arquivo antigo bloqueado
  continuar diferente do conteúdo do pacote.
- A instalação valida os arquivos de origem, interrompe a cópia em caso de
  erro e compara os arquivos de destino. Os metadados de conclusão são copiados
  por último, inclusive para atender atualizadores das versões anteriores.
- O atualizador instalado confere os hashes antes de registrar sucesso e
  reabrir. Uma interface nova junto de uma DLL antiga é rejeitada.
- A preparação da release exige os três pacotes Windows e seus manifestos
  consistentes, além dos fontes sanitizados e das verificações de arquitetura.

## Conferir um cliente

Depois de atualizar e reabrir, entre em **Sobre**. Confira a versão do CF Link
e a **Base em execução**, obtida do núcleo carregado. Para 1.0.22, a base
esperada é RustDesk 1.5.5. Um aviso de instalação incompleta pede reinstalação.

Para uma auditoria somente leitura, use o helper desta versão:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\cf_update_windows.ps1 -VerifyInstallation 'C:\Program Files\CFLink' -ExpectedVersion 1.0.22
```

Também é possível usar a cópia que acompanha o Full instalado:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File 'C:\Program Files\CFLink\data\flutter_assets\assets\cf_update_windows.ps1' -VerifyInstallation 'C:\Program Files\CFLink' -ExpectedVersion 1.0.22
```

No QS instalado, ajuste a pasta para `CFLinkQS`. Para o QS x86, use o helper
do projeto com a pasta real da instalação; o x86 não inclui assets Flutter.
O modo de auditoria requer PowerShell com `Get-FileHash`; não é uma dependência
do funcionamento do QS x86. A saída deve confirmar perfil, versão, base real
e todos os hashes. Erro ou manifesto ausente significa que a validação falhou.

O manifesto comprova coerência dos arquivos com o pacote. A procedência do
download continua sendo verificada pelo canal próprio e pelo hash publicado.

## Piloto antes de distribuir

1. Atualize primeiro um Full de teste com serviço ativo e uma versão anterior.
   A aplicação da atualização encerra as sessões; preserve o instalador anterior.
2. Execute a auditoria, confira o serviço e confirme ID, recentes, favoritos e
   senha lembrada. O Full deve mostrar Novo/Antigo e conectar aos dois destinos.
3. Teste QS x64 e x86, portátil e instalado. Confira aprovação/senha, controle,
   elevação, reinício do Windows e nova conexão após atualizar.
4. Faça um atendimento real direto e outro via relay. Guarde a saída da
   auditoria e o log do atualizador, sem publicar dados operacionais.
5. Distribua aos demais clientes depois desse piloto. Testes locais de cópia
   não comprovam rede, UAC, antivírus ou comportamento de todas as máquinas.

Os testes de regressão simulam DLL bloqueada, troca parcial, arquivo extraído
antigo, hash incorreto e arquitetura incorreta. Windows 7 SP1 continua exigindo
o teste real combinado com o responsável. Estas proteções são Windows; a
atualização interna macOS continua seguindo seu roteiro próprio.
