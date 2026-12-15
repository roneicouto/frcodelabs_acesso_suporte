# CF Link 1.0.22 — atualização Windows verificada

Preparada para piloto, sem publicação automática no canal público.

Corrige a aceitação de uma atualização parcial, em que a interface mostrava
uma versão nova enquanto EXE/DLL continuavam antigos. A instalação verifica
origem e destino e publica os metadados de versão por último. O atualizador
confere o manifesto SHA-256 dos arquivos antes de anunciar sucesso.

O portátil também confere a extração antes de abrir. **Sobre** informa a
base realmente executada e sinaliza divergência. O helper oferece auditoria
somente leitura por versão esperada, inclusive para validação em clientes.

Full x64, QS x64 e QS x86 devem acompanhar a mesma release. A base permanece
RustDesk 1.5.5; principal pelo domínio privado e legado no Full são preservados.
DMGs existentes continuam 1.0.2, pendentes de recompilação e teste no Mac.

Roteiro e comandos: [Validar atualização Windows](VALIDAR-ATUALIZACAO-WINDOWS.md).
