"""Remove operational credentials and server settings from public sources."""
import json
import re
import zipfile
from urllib.parse import urlsplit

BUILD_NOTICE = '''# Antes de compilar estes fontes públicos

A senha padrão, os endereços dos servidores e a chave pública da operação
não são distribuídos neste ZIP. Em `config/client.json`, os campos
`default_receive_password`, `id_server` e `relay_server` ficam vazios.
Se houver `legacy_server`, seus endereços e sua chave pública também ficam vazios.
Arquivos `.env` operacionais não são distribuídos. Para manter o Full com dois
servidores, preencha os três campos desse bloco com os dados autorizados do antigo.
As constantes Rust correspondentes e `assets/id_ed25519.pub` também ficam vazios.
Exemplos na documentação usam domínios fictícios `.invalid`.

Para compilar, informe seus servidores ID e relay (com as portas), preencha
o arquivo de chave pública com a chave do seu servidor e defina uma senha
própria de pelo menos 12 caracteres no JSON. Execute a preparação/build
indicada no README para recriar as constantes. Não informe a chave privada.

O código das funcionalidades permanece disponível; a credencial de configuração
precisa ser definida por quem compila. Isso não altera nem remove a senha dos
executáveis já distribuídos. Também não remove endereços ou chaves desses
executáveis. O ZIP não promete reprodução byte a byte desses
binários sem a configuração usada na compilação original.
'''


def connection_replacements(config, root):
    """Read private settings without writing to the build configuration."""
    replacements = {}
    for settings in (config, config.get('legacy_server') or {}):
        for field, example in [('id_server', 'id.example.invalid'),
                               ('relay_server', 'relay.example.invalid')]:
            endpoint = settings.get(field, '')
            if endpoint:
                parsed = urlsplit('//' + endpoint)
                replacements[endpoint] = example + (f':{parsed.port}' if parsed.port else '')
                if parsed.hostname:
                    replacements.setdefault(parsed.hostname, 'server.example.invalid')
        if settings.get('public_key'):
            replacements[settings['public_key']] = 'PUBLIC_KEY_REQUIRED'
    key_path = config.get('public_key_file')
    if key_path:
        key = (root / key_path).read_text(encoding='utf-8-sig').strip()
        if key:
            replacements[key] = 'PUBLIC_KEY_REQUIRED'
    return replacements


def public_source_bytes(name, data, forbidden_passwords, connections=None):
    normalized = name.replace('\\', '/')
    if normalized.endswith('/config/client.json'):
        config = json.loads(data.decode('utf-8-sig'))
        for field in ('default_receive_password', 'secondary_receive_password', 'id_server', 'relay_server'):
            if field in config:
                config[field] = ''
        if isinstance(config.get('legacy_server'), dict):
            for field in ('id_server', 'relay_server', 'public_key'):
                if field in config['legacy_server']:
                    config['legacy_server'][field] = ''
        data = (json.dumps(config, ensure_ascii=False, indent=2) + '\n').encode('utf-8')
    elif normalized.endswith('/upstream/src/cf_link_config.rs'):
        text = '\n'.join(data.decode('utf-8-sig').splitlines()) + '\n'
        text = re.sub(r'(?m)^pub const (DEFAULT_RECEIVE_PASSWORD|SECONDARY_RECEIVE_PASSWORD|(?:LEGACY_)?(?:ID_SERVER|RELAY_SERVER|PUBLIC_KEY)):[^\r\n]*;[ \t]*$',
                      lambda m: f'pub const {m.group(1)}: &str = "";', text)
        text = re.sub(r'(?m)^pub const (XOR_KEY|DEFAULT_RECEIVE_PASSWORD_ENC|SECONDARY_RECEIVE_PASSWORD_ENC|(?:LEGACY_)?(?:ID_SERVER_ENC|RELAY_SERVER_ENC|PUBLIC_KEY_ENC)):[^\r\n]*;[ \t]*$',
                      lambda m: f'pub const {m.group(1)}: &[u8] = &[];', text)
        data = text.encode('utf-8')
    elif normalized.endswith('/assets/id_ed25519.pub'):
        data = b''
    for value, replacement in sorted((connections or {}).items(), key=lambda item: -len(item[0])):
        for encoding in ('utf-8', 'utf-16-le', 'utf-16-be'):
            data = data.replace(value.encode(encoding), replacement.encode(encoding))
    for password in forbidden_passwords:
        if password and any(password.encode(encoding) in data for encoding in ('utf-8', 'utf-16-le', 'utf-16-be')):
            raise ValueError(f'Operational password still present in source file: {name}')
    return data


def verify_public_zip(path, forbidden_passwords):
    with zipfile.ZipFile(path) as archive:
        if archive.testzip() is not None:
            raise ValueError('Source ZIP failed its CRC check')
        for name in archive.namelist():
            data = archive.read(name)
            normalized = name.replace('\\', '/')
            if normalized.rsplit('/', 1)[-1].startswith('.env'):
                raise ValueError('Operational env file must not be published')
            if normalized.endswith('/config/client.json'):
                config = json.loads(data.decode('utf-8-sig'))
                if any(config.get(field) for field in ('default_receive_password', 'secondary_receive_password', 'id_server', 'relay_server')):
                    raise ValueError('Public source configuration contains operational settings')
                if any((config.get('legacy_server') or {}).get(field) for field in ('id_server', 'relay_server', 'public_key')):
                    raise ValueError('Public source contains legacy operational settings')
            if normalized.endswith('/upstream/src/cf_link_config.rs'):
                content = data.decode('utf-8-sig')
                matches = re.findall(r'(?m)^pub const (?:DEFAULT_RECEIVE_PASSWORD|SECONDARY_RECEIVE_PASSWORD|(?:LEGACY_)?(?:ID_SERVER|RELAY_SERVER|PUBLIC_KEY)):[^\r\n]*=\s*([^;]+);', content)
                if any(value.strip() != '""' for value in matches):
                    raise ValueError('Public generated constant contains operational settings')
                enc_matches = re.findall(r'(?m)^pub const (?:XOR_KEY|DEFAULT_RECEIVE_PASSWORD_ENC|SECONDARY_RECEIVE_PASSWORD_ENC|(?:LEGACY_)?(?:ID_SERVER_ENC|RELAY_SERVER_ENC|PUBLIC_KEY_ENC)):[^\r\n]*=\s*([^;]+);', content)
                if any(value.strip() != '&[]' for value in enc_matches):
                    raise ValueError('Public generated constant contains operational settings')
            if normalized.endswith('/assets/id_ed25519.pub') and data.strip():
                raise ValueError('Public source contains an operational public key')
            for password in forbidden_passwords:
                if password and any(password.encode(encoding) in data for encoding in ('utf-8', 'utf-16-le', 'utf-16-be')):
                    raise ValueError(f'Operational password still present in archive member: {name}')
