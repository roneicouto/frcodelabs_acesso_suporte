"""Import a new primary server locally, preserving the old server for Full."""
import argparse
import base64
import json
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]


def endpoint(value, default_port):
    value = value.strip()
    parsed = urlsplit('//' + value)
    if (not parsed.hostname or parsed.username or parsed.password or parsed.path
            or parsed.query or parsed.fragment or any(c.isspace() for c in value)):
        raise ValueError('Endereço ID/relay inválido: use host e porta, sem URL ou credenciais')
    port = parsed.port or default_port
    if not 0 < port <= 65535:
        raise ValueError('Porta inválida')
    host = parsed.hostname
    return f'[{host}]:{port}' if ':' in host else f'{host}:{port}'


def read_settings(path):
    fields = {}
    for line in path.read_text(encoding='utf-8-sig').splitlines():
        line = line.strip()
        if not line or line.startswith('#'):
            continue
        name, sep, value = line.partition('=')
        name, value = name.strip(), value.strip()
        if name not in ('servidor_id', 'servidor_relay', 'chave_publica'):
            continue
        if not sep or name in fields:
            raise ValueError('Campo ausente ou duplicado no arquivo de configuração')
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        fields[name] = value
    if set(fields) != {'servidor_id', 'servidor_relay', 'chave_publica'}:
        raise ValueError('Informe servidor_id, servidor_relay e chave_publica')
    if len(base64.b64decode(fields['chave_publica'], validate=True)) != 32:
        raise ValueError('A chave pública precisa ser Ed25519 de 32 bytes')
    return {'id_server': endpoint(fields['servidor_id'], 21116),
            'relay_server': endpoint(fields['servidor_relay'], 21117),
            'public_key': fields['chave_publica']}


def configure(root, env_file, update_primary=False):
    new = read_settings(env_file)
    path = root / 'config/client.json'
    config = json.loads(path.read_text(encoding='utf-8'))
    key_path = root / config['public_key_file']
    previous_key = key_path.read_text(encoding='utf-8-sig').strip()
    if config.get('legacy_server'):
        if (config['id_server'] != new['id_server'] or config['relay_server'] != new['relay_server']
                or previous_key != new['public_key']):
            if not update_primary:
                raise ValueError('Já existe uma migração configurada; revise-a antes de importar outro servidor')
            if previous_key != new['public_key']:
                raise ValueError('A troca de endereço do principal deve preservar sua chave pública')
            config.update({k: new[k] for k in ('id_server', 'relay_server')})
            path.write_text(json.dumps(config, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        return
    if config['id_server'] == new['id_server']:
        raise ValueError('O servidor novo precisa ser diferente do antigo')
    config['legacy_server'] = {'id_server': config['id_server'],
                               'relay_server': config['relay_server'], 'public_key': previous_key}
    config.update({k: new[k] for k in ('id_server', 'relay_server')})
    key_path.write_text(new['public_key'] + '\n', encoding='utf-8')
    path.write_text(json.dumps(config, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--env-file', type=Path, default=ROOT / '.env.servidor_novo')
    parser.add_argument('--update-primary', action='store_true', help='Trocar somente os endereços do principal, preservando chave e servidor antigo')
    args = parser.parse_args()
    configure(ROOT, args.env_file, update_primary=args.update_primary)
    print('Servidor novo configurado como principal; antigo preservado somente para acessos do Full.')
