# Publicação do CF Link

- Toda release Windows deve incluir, na mesma release principal, Full x64,
  QS x64 e QS x86 com a versão atual. O QS x86 nunca deve ficar somente em
  um preview. Preserve os nomes estáveis dos assets, incluindo
  `CFLink-Windows-QS-x86.exe`.
- Use `scripts/prepare-release.py` antes de publicar. Preserve o bloqueio de
  pacotes ausentes e de arquiteturas incorretas. Não renomeie binários de uma
  versão anterior para completar uma release.
- Publique também os fontes correspondentes sanitizados, o manifesto e os
  hashes. Gere os ZIPs com `scripts/package-source.py` e `--variant qs-x86`.
- Senha padrão, endereços ID/relay e chave pública operacionais não podem ir
  em fontes, textos ou commits públicos. Preserve `scripts/source_privacy.py`.
  Os instaladores autorizados mantêm sua configuração de conexão.
- Mantenha nos labels a versão real de cada pacote macOS preservado. Não
  declare Windows 7 SP1 compatível sem teste real nesse sistema.
- Consulte `docs/ATUALIZAR-RUSTDESK.md` e
  `docs/PERSONALIZAR-OUTRA-EMPRESA.md` para publicação e troca de marca.
