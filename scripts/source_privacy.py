"""Remove the operational receiving password from distributable sources."""
import json
import re
import zipfile

BUILD_NOTICE = '''# Antes de compilar estes fontes públicos

A senha padrão de recebimento da operação não é distribuída neste ZIP.
O campo `default_receive_password` em `config/client.json` e a constante
`DEFAULT_RECEIVE_PASSWORD` gerada foram deixados vazios intencionalmente.

Para compilar, informe sua própria senha de pelo menos 12 caracteres no JSON
e execute os scripts de preparação/build indicados no README. A preparação
recria a constante Rust. Não use uma senha de exemplo conhecida por todos.

O código das funcionalidades permanece disponível; a credencial de configuração
precisa ser definida por quem compila. Isso não altera nem remove a senha dos
executáveis já distribuídos. O ZIP não promete reprodução byte a byte desses
binários sem a configuração usada na compilação original.
'''


def public_source_bytes(name, data, forbidden_passwords):
    normalized = name.replace('\\', '/')
    if normalized.endswith('/config/client.json'):
        config = json.loads(data.decode('utf-8-sig'))
        if 'default_receive_password' in config:
            config['default_receive_password'] = ''
            data = (json.dumps(config, ensure_ascii=False, indent=2) + '\n').encode('utf-8')
    elif normalized.endswith('/upstream/src/cf_link_config.rs'):
        text = data.decode('utf-8-sig')
        text = re.sub(r'(?m)^pub const DEFAULT_RECEIVE_PASSWORD:[^\r\n]*;[ \t]*$',
                      'pub const DEFAULT_RECEIVE_PASSWORD: &str = "";', text)
        data = text.encode('utf-8')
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
            if normalized.endswith('/config/client.json'):
                if json.loads(data.decode('utf-8-sig')).get('default_receive_password'):
                    raise ValueError('Public source configuration contains a receiving password')
            if normalized.endswith('/upstream/src/cf_link_config.rs'):
                match = re.search(r'(?m)^pub const DEFAULT_RECEIVE_PASSWORD:[^\r\n]*=\s*([^;]+);', data.decode('utf-8-sig'))
                if match and match.group(1).strip() != '""':
                    raise ValueError('Public generated constant contains a receiving password')
            for password in forbidden_passwords:
                if password and any(password.encode(encoding) in data for encoding in ('utf-8', 'utf-16-le', 'utf-16-be')):
                    raise ValueError(f'Operational password still present in archive member: {name}')
