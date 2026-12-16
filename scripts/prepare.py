"""Apply the FR CODE LABS overlay to the pinned RustDesk source without resetting files."""
import base64
import hashlib
import json
import os
import re
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = Path(os.environ.get('CFLINK_SOURCE_ROOT', ROOT / 'upstream')).resolve()


def replace_once(path, old, new):
    text = path.read_text(encoding="utf-8")
    if new in text:
        return
    if text.count(old) != 1:
        raise RuntimeError(f"Unexpected upstream content: {path}, matches={text.count(old)}")
    path.write_text(text.replace(old, new, 1), encoding="utf-8", newline="\n")


def write_if_changed(path, text):
    if not path.exists() or path.read_text(encoding="utf-8") != text:
        path.write_text(text, encoding="utf-8", newline="\n")


def prepare_legacy_server_selector(connection_page):
    replace_once(connection_page, "  String selectedConnectionType = 'Connect';", "  String selectedConnectionType = 'Connect';\n  String _cfServer = 'novo';\n  bool get _cfDualServer => bind.mainGetBuildinOption(key: 'cf-dual-server') == 'Y';")
    replace_once(connection_page, '            _idController.id = lastRemoteId;', '''            _idController.id = lastRemoteId;
            if (_cfDualServer && lastRemoteId.isNotEmpty) _cfServer = CfServerRoute.serverForId(lastRemoteId);''')
    replace_once(connection_page, '    var id = _idController.id;\n    connect(context, id,', '''    var id = _idController.id;
    if (_cfDualServer) id = CfServerRoute.connectionId(id, _cfServer);
    connect(context, id,''')
    replace_once(connection_page, '            getConnectionPageTitle(context, false).marginOnly(bottom: 15),', '''            getConnectionPageTitle(context, false).marginOnly(bottom: 15),
            if (_cfDualServer) CfServerSelector(value: _cfServer, onChanged: (next) {
              setState(() {
                _cfServer = next;
                _idController.id = CfServerRoute.connectionId(_idController.id, next, changeServer: true);
              });
            }),''')
    replace_once(connection_page, '                      _idController.id = option.id;', '''                      _idController.id = option.id;
                      if (_cfDualServer) _cfServer = CfServerRoute.serverForId(option.id);''')
    replace_once(connection_page, '                            _idController.id = v;', '''                            _idController.id = v;
                            if (_cfDualServer && v.contains('@')) {
                              setState(() { _cfServer = CfServerRoute.serverForId(v); });
                            }''')


def main():
    config = json.loads((ROOT / "config/client.json").read_text(encoding="utf-8"))
    if (SOURCE / ".git").exists():
        tag = subprocess.check_output(["git", "describe", "--tags", "--exact-match", "HEAD"], cwd=SOURCE, text=True).strip()
    else:
        tag = json.loads((ROOT / "config/source-lock.json").read_text(encoding="utf-8"))["tag"]
    if tag != config["upstream_tag"]:
        raise RuntimeError(f"Expected RustDesk {config['upstream_tag']}, got {tag}")
    key_env = os.environ.get("FR_PUBLIC_KEY", "").strip()
    key = key_env if key_env else (ROOT / config["public_key_file"]).read_text(encoding="utf-8-sig").strip()
    if len(base64.b64decode(key, validate=True)) != 32:
        raise ValueError("Expected a 32-byte Ed25519 public key")
    id_server = os.environ.get("FR_ID_SERVER", "").strip() or config.get("id_server", "").strip()
    relay_server = os.environ.get("FR_RELAY_SERVER", "").strip() or config.get("relay_server", "").strip()
    default_password = os.environ.get("FR_DEFAULT_PASSWORD", "").strip() or config.get("default_receive_password", "").strip()
    secondary_password = os.environ.get("FR_SECONDARY_PASSWORD", "").strip() or config.get("secondary_receive_password", "").strip()
    if not id_server or not relay_server:
        raise ValueError("Missing id_server / relay_server (set FR_ID_SERVER and FR_RELAY_SERVER secrets or config/client.json)")
    if len(default_password) < 12:
        raise ValueError("Receive password must contain at least 12 characters (set FR_DEFAULT_PASSWORD secret or config/client.json)")
    if secondary_password and len(secondary_password) < 12:
        raise ValueError("Secondary receive password must contain at least 12 characters")

    legacy = config.get("legacy_server") or {}
    legacy_id = os.environ.get("FR_LEGACY_ID_SERVER", "").strip() or legacy.get("id_server", "").strip()
    legacy_relay = os.environ.get("FR_LEGACY_RELAY_SERVER", "").strip() or legacy.get("relay_server", "").strip()
    legacy_key = os.environ.get("FR_LEGACY_PUBLIC_KEY", "").strip() or legacy.get("public_key", "").strip()
    if any((legacy_id, legacy_relay, legacy_key)):
        if not all((legacy_id, legacy_relay, legacy_key)):
            raise ValueError("Configure todos os campos do servidor antigo (FR_LEGACY_* ou legacy_server) ou remova-os")
        if len(base64.b64decode(legacy_key, validate=True)) != 32:
            raise ValueError("Expected a 32-byte legacy Ed25519 public key")

    xor_key = hashlib.sha256(f"FRCodeLabs:{key}:{config['version']}".encode("utf-8")).digest()

    def xor_bytes(value: str) -> str:
        raw = value.encode("utf-8")
        enc = [b ^ xor_key[i % len(xor_key)] for i, b in enumerate(raw)]
        return "&[" + ", ".join(str(b) for b in enc) + "]"

    encoded_constants = {
        "ID_SERVER_ENC": xor_bytes(id_server),
        "RELAY_SERVER_ENC": xor_bytes(relay_server),
        "PUBLIC_KEY_ENC": xor_bytes(key),
        "DEFAULT_RECEIVE_PASSWORD_ENC": xor_bytes(default_password),
        "SECONDARY_RECEIVE_PASSWORD_ENC": xor_bytes(secondary_password),
        "LEGACY_ID_SERVER_ENC": xor_bytes(legacy_id),
        "LEGACY_RELAY_SERVER_ENC": xor_bytes(legacy_relay),
        "LEGACY_PUBLIC_KEY_ENC": xor_bytes(legacy_key),
    }
    plain_constants = {
        "CUSTOMIZATION_VERSION": config["version"],
        "FULL_APP_NAME": config["full_app_name"],
        "QS_APP_NAME": config["qs_app_name"],
    }
    xor_key_literal = "&[" + ", ".join(str(b) for b in xor_key) + "]"
    write_if_changed(SOURCE / "src/cf_link_config.rs",
        "// Generated by scripts/prepare.py; values are XOR-obfuscated in the binary.\n"
        f"pub const XOR_KEY: &[u8] = {xor_key_literal};\n" +
        "".join(f"pub const {name}: &[u8] = {val};\n" for name, val in encoded_constants.items()) +
        "".join(f"pub const {name}: &str = {json.dumps(value)};\n" for name, value in plain_constants.items()) +
        "pub fn decode(bytes: &[u8]) -> String {\n"
        "    let out: Vec<u8> = bytes.iter().enumerate().map(|(i, b)| b ^ XOR_KEY[i % XOR_KEY.len()]).collect();\n"
        "    String::from_utf8(out).expect(\"valid utf-8\")\n"
        "}\n",
    )
    write_if_changed(SOURCE / "src/cf_link.rs", (ROOT / "scripts/cf_link.rs").read_text(encoding="utf-8"))
    for name in ['cf_server_route.dart', 'cf_servers.dart', 'cf_server_lookup.dart', 'cf_auto_server.dart']:
        write_if_changed(SOURCE / 'flutter/lib' / name, (ROOT / 'scripts' / name).read_text(encoding='utf-8'))
    connection_page = SOURCE / 'flutter/lib/desktop/pages/connection_page.dart'
    auto_prepared = 'final _cfLookup = cfCreateServerLookup();' in connection_page.read_text(encoding='utf-8')
    replace_once(connection_page, "import '../../common.dart';", "import '../../common.dart';\nimport '../../cf_server_route.dart';\nimport '../../cf_servers.dart';")
    if not auto_prepared:
        prepare_legacy_server_selector(connection_page)
    replace_once(connection_page, "import '../../cf_servers.dart';", "import '../../cf_servers.dart';\nimport '../../cf_server_lookup.dart';\nimport '../../cf_auto_server.dart';")
    replace_once(connection_page, "  String _cfServer = 'novo';", "  String _cfServer = 'auto';")
    replace_once(connection_page, "  bool get _cfDualServer => bind.mainGetBuildinOption(key: 'cf-dual-server') == 'Y';", "  bool get _cfDualServer => bind.mainGetBuildinOption(key: 'cf-dual-server') == 'Y';\n  final _cfLookup = cfCreateServerLookup();\n  String? _cfPinnedId;\n  bool _cfLookingUp = false;")
    replace_once(connection_page,
        '            if (_cfDualServer && lastRemoteId.isNotEmpty) _cfServer = CfServerRoute.serverForId(lastRemoteId);',
        '            if (_cfDualServer && lastRemoteId.isNotEmpty) _cfPinnedId = lastRemoteId;')
    replace_once(connection_page,
        '                      if (_cfDualServer) _cfServer = CfServerRoute.serverForId(option.id);',
        "                      if (_cfDualServer) { _cfServer = 'auto'; _cfPinnedId = option.id; }")
    replace_once(connection_page, '                            _idController.id = v;\n                            if (_cfDualServer',
        '                            _idController.id = v;\n                            _cfPinnedId = null;\n                            if (_cfDualServer')
    replace_once(connection_page, '            if (_cfDualServer) CfServerSelector(value: _cfServer, onChanged: (next) {',
        '            if (_cfDualServer) CfServerSelector(value: _cfServer, busy: _cfLookingUp, onCancel: _cfLookup.cancel, onChanged: (next) {')
    replace_once(connection_page, '                _cfServer = next;\n                _idController.id = CfServerRoute',
        '                _cfServer = next;\n                _cfPinnedId = null;\n                _idController.id = CfServerRoute')
    replace_once(connection_page, '    _idController.dispose();', '    _cfLookup.cancel();\n    _idController.dispose();')
    previous_connect = '''  void onConnect(
      {bool isFileTransfer = false,
      bool isViewCamera = false,
      bool isTerminal = false,
      bool isTcpTunneling = false}) {
    var id = _idController.id;
    if (_cfDualServer) id = CfServerRoute.connectionId(id, _cfServer);
    connect(context, id,'''
    auto_connect = '''  Future<void> onConnect(
      {bool isFileTransfer = false,
      bool isViewCamera = false,
      bool isTerminal = false,
      bool isTcpTunneling = false,
      String loginMethod = ''}) async {
    if (_cfLookingUp) return;
    final input = _idController.id;
    final selection = _cfServer;
    var id = input;
    if (_cfDualServer) {
      if (selection != 'auto') {
        id = CfServerRoute.connectionId(input, selection);
      } else if (_cfPinnedId != null && CfServerRoute.matchesPinned(input, _cfPinnedId!)) {
        id = _cfPinnedId!;
      } else {
        final probe = CfServerRoute.probeId(input);
        if (probe == null) {
          ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Informe um ID numérico ou escolha o servidor manualmente.')));
          return;
        }
        setState(() => _cfLookingUp = true);
        try {
          final servers = await _cfLookup.find(probe);
          if (!mounted || _idController.id != input || _cfServer != selection) return;
          final server = await cfChooseLocatedServer(context, servers);
          if (!mounted || server == null || _idController.id != input || _cfServer != selection) return;
          id = CfServerRoute.connectionId(input, server);
          _cfPinnedId = id;
        } on CfLookupCancelled {
          return;
        } catch (_) {
          if (mounted) ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Não foi possível consultar os dois servidores. Tente novamente ou escolha o servidor manualmente.')));
          return;
        } finally {
          if (mounted) setState(() => _cfLookingUp = false);
        }
      }
    }
    if (!mounted) return;
    connect(context, id, loginMethod: loginMethod,'''
    replace_once(connection_page, previous_connect, auto_connect)
    replace_once(connection_page, "          proc: () => connect(context, _idController.id,\n              loginMethod: 'request-approval',",
        "          proc: () => onConnect(\n              loginMethod: 'request-approval',")
    peer_card = SOURCE / 'flutter/lib/common/widgets/peer_card.dart'
    replace_once(peer_card, "import 'package:flutter/material.dart';", "import 'package:flutter/material.dart';\nimport '../../cf_server_route.dart';")
    text = peer_card.read_text(encoding='utf-8')
    old_label = 'peer.alias.isEmpty ? formatID(peer.id) : peer.alias,'
    new_label = '''bind.mainGetBuildinOption(key: 'cf-dual-server') == 'Y'
                              ? CfServerRoute.peerLabel(peer.id, peer.alias.isEmpty ? formatID(peer.id) : peer.alias)
                              : peer.alias.isEmpty ? formatID(peer.id) : peer.alias,'''
    if new_label not in text:
        if text.count(old_label) != 2:
            raise RuntimeError('Unexpected peer card labels')
        write_if_changed(peer_card, text.replace(old_label, new_label))
    write_if_changed(SOURCE / "src/cf_qs_startup.rs", (ROOT / "scripts/cf_qs_startup.rs").read_text(encoding="utf-8"))
    write_if_changed(SOURCE / "src/cf_qs_tray.rs", (ROOT / "scripts/cf_qs_tray.rs").read_text(encoding="utf-8"))
    lib = SOURCE / "src/lib.rs"
    declarations = ['#[cfg(all(windows, feature = "cf-qs"))]\npub mod '+name+';\n'
                    for name in ['cf_qs_startup', 'cf_qs_tray']]
    text = lib.read_text(encoding="utf-8")
    for declaration in declarations:
        text = text.replace(declaration, '')
    write_if_changed(lib, text.replace('mod lang;', ''.join(declarations)+'mod lang;', 1))
    write_if_changed(SOURCE / "libs/portable/src/cf_installer.rs",
        (ROOT / "scripts/cf_portable_installer.rs").read_text(encoding="utf-8").replace(
            '"__CF_FULL_APP_NAME__"', json.dumps(config["full_app_name"])))
    replace_once(SOURCE / "libs/portable/src/main.rs", "fn main() -> Result<(), String> {",
        '#[cfg(windows)]\nmod cf_installer;\n\nfn main() -> Result<(), String> {')
    replace_once(SOURCE / "libs/portable/src/main.rs", "    let reader = BinaryReader::new()?;",
        '    let reader = BinaryReader::new()?;\n    #[cfg(windows)]\n    let click_setup = click_setup || cf_installer::is_full_installer(&reader.exe, &args);')
    replace_once(SOURCE / "src/client.rs", '        PeerConfig::load(&self.id)', '''        let config = PeerConfig::load(&self.id);
        #[cfg(any(feature = "cf-full", feature = "cf-qs"))]
        let config = crate::cf_link::peer_config(config);
        config''')
    conn_file = SOURCE / "src/server/connection.rs"
    old_single_preset = '''            #[cfg(any(feature = "cf-full", feature = "cf-qs"))]
            if let Some(preset) = crate::cf_link::receive_password() {
                let accepted = self.validate_password_plain(preset);
                if accepted {
                    self.set_conn_audit_primary_auth(ConnAuditPrimaryAuth::PermanentPassword);
                }
                return accepted;
            }'''
    new_multi_preset = '''            #[cfg(any(feature = "cf-full", feature = "cf-qs"))]
            if crate::cf_link::has_receive_passwords() {
                let accepted = crate::cf_link::receive_passwords()
                    .iter()
                    .any(|preset| self.validate_password_plain(preset));
                if accepted {
                    self.set_conn_audit_primary_auth(ConnAuditPrimaryAuth::PermanentPassword);
                }
                return accepted;
            }'''
    conn_text = conn_file.read_text(encoding="utf-8")
    if old_single_preset in conn_text:
        write_if_changed(conn_file, conn_text.replace(old_single_preset, new_multi_preset, 1))
    replace_once(conn_file, '        if password::permanent_enabled() || allow_permanent_password {',
        '        if password::permanent_enabled() || allow_permanent_password {\n' + new_multi_preset)
    # Remove the previous overlay's forced password prompt from existing checkouts.
    for path, old, new in [
        ("flutter/lib/common/widgets/dialog.dart", "    rememberPassword = !MyTheme.isDarkOnly &&\n        (await bind.sessionGetRemember(sessionId: sessionId) ?? false);", "    rememberPassword =\n        await bind.sessionGetRemember(sessionId: sessionId) ?? false;"),
        ("flutter/lib/common/widgets/dialog.dart", "          if (!MyTheme.isDarkOnly) rememberWidget(\n            translate('Remember password'),", "          rememberWidget(\n            translate('Remember password'),"),
        ("src/client.rs", '        let remember = self.remember;\n        #[cfg(any(feature = "cf-full", feature = "cf-qs"))]\n        let remember = false;', '        let remember = self.remember;'),
    ]:
        target = SOURCE / path
        text = target.read_text(encoding="utf-8")
        if old in text:
            write_if_changed(target, text.replace(old, new, 1))
    replace_once(SOURCE / "src/flutter_ffi.rs", '    // core_main\'s load_custom_client does not work for flutter since it is only applied to its load_library in main.c', '    #[cfg(any(feature = "cf-full", feature = "cf-qs"))]\n    crate::cf_link::init_peer_storage();\n    // core_main\'s load_custom_client does not work for flutter since it is only applied to its load_library in main.c')
    replace_once(SOURCE / "Cargo.toml", "[features]\n", "[features]\ncf-full = []\ncf-qs = []\n")
    replace_once(SOURCE / "build.rs", '    #[cfg(windows)]\n    build_windows();', '    #[cfg(windows)]\n    if std::env::var("CARGO_CFG_TARGET_OS").as_deref() == Ok("windows") {\n        build_windows();\n    }')
    replace_once(SOURCE / "src/lib.rs", "mod custom_server;", "mod custom_server;\n#[cfg(any(feature = \"cf-full\", feature = \"cf-qs\"))]\nmod cf_link;\n#[cfg(any(feature = \"cf-full\", feature = \"cf-qs\"))]\nmod cf_link_config;\n#[cfg(all(feature = \"cf-full\", feature = \"cf-qs\"))]\ncompile_error!(\"Build FR CODE LABS Full and QS separately\");")
    for signature in ["pub fn global_init() -> bool {", "pub fn load_custom_client() {", "pub fn read_custom_client(config: &str) {"]:
        hook = "\n    #[cfg(any(feature = \"cf-full\", feature = \"cf-qs\"))]\n    crate::cf_link::init();"
        if signature != "pub fn global_init() -> bool {":
            hook = "\n    #[cfg(any(feature = \"cf-full\", feature = \"cf-qs\"))]\n    {\n        crate::cf_link::init();\n        return;\n    }"
        replace_once(SOURCE / "src/common.rs", signature, signature + hook)
    replace_once(SOURCE / "src/platform/windows.rs", "pub fn get_license_from_exe_name() -> ResultType<CustomServer> {", "pub fn get_license_from_exe_name() -> ResultType<CustomServer> {\n    #[cfg(any(feature = \"cf-full\", feature = \"cf-qs\"))]\n    bail!(\"FR CODE LABS server configuration is embedded\");")
    windows = SOURCE / 'src/platform/windows.rs'
    text = windows.read_text(encoding='utf-8')
    text = text.replace('    #[cfg(feature = "cf-qs")]\n    bail!("FR CODE LABS QS is portable and cannot be installed");\n', '')
    text = text.replace('    #[cfg(feature = "cf-qs")]\n    return false;\n', '')
    write_if_changed(windows, text)
    # A QS installation belongs only to its own app name. Never adopt/uninstall
    # a RustDesk Inno installation discovered through the upstream IS1 fallback.
    for wow in ['false', 'true']:
        old = f'    let subkey = get_subkey(IS1, {wow});\n    if !get_reg_of(&subkey, "InstallLocation").is_empty() {{'
        new = old.replace('if !get_reg_of', 'if !cfg!(feature = "cf-qs") && !get_reg_of')
        replace_once(windows, old, new)
    replace_once(SOURCE / "src/platform/macos.rs", "pub fn is_installed_daemon(prompt: bool) -> bool {", "pub fn is_installed_daemon(prompt: bool) -> bool {\n    #[cfg(feature = \"cf-qs\")]\n    return false;")
    replace_once(SOURCE / "src/platform/macos.rs", "pub fn write_plists() -> ResultType<()> {", "pub fn write_plists() -> ResultType<()> {\n    #[cfg(feature = \"cf-qs\")]\n    bail!(\"FR CODE LABS QS does not install background services\");")
    replace_once(SOURCE / "src/platform/linux.rs", "pub fn is_installed() -> bool {", "pub fn is_installed() -> bool {\n    #[cfg(feature = \"cf-qs\")]\n    return false;")
    replace_once(SOURCE / "src/platform/linux.rs", "pub fn install_service() -> bool {", "pub fn install_service() -> bool {\n    #[cfg(feature = \"cf-qs\")]\n    return false;")
    replace_once(SOURCE / "src/platform/linux.rs", "pub fn uninstall_service(show_new_window: bool, _: bool) -> bool {", "pub fn uninstall_service(show_new_window: bool, _: bool) -> bool {\n    #[cfg(feature = \"cf-qs\")]\n    return false;")
    replace_once(SOURCE / "src/service.rs", '#[cfg(target_os = "macos")]\nfn main() {', '#[cfg(target_os = "macos")]\nfn main() {\n    #[cfg(any(feature = "cf-full", feature = "cf-qs"))]\n    crate::common::load_custom_client();')
    client = SOURCE / 'src/client.rs'
    old_hook = '        #[cfg(any(feature = "cf-full", feature = "cf-qs"))]\n        crate::cf_link::validate_peer(peer, interface.get_lch().read().unwrap().other_server.is_some())?;\n'
    route_hook = '''        #[cfg(any(feature = "cf-full", feature = "cf-qs"))]
        {
            let login = interface.get_lch();
            let mut login = login.write().unwrap();
            crate::cf_link::prepare_connection(peer, &mut login.other_server)?;
        }
'''
    write_if_changed(client, client.read_text(encoding='utf-8').replace(old_hook, route_hook))
    incoming = '        if config::is_incoming_only() && !is_switch_sides_back(conn_type, &interface).await {'
    replace_once(client, incoming, route_hook + incoming)
    replace_once(client, '                            relay_server = ph.relay_server;', '''                            relay_server = ph.relay_server;
                            #[cfg(any(feature = "cf-full", feature = "cf-qs"))]
                            { relay_server = crate::cf_link::relay_for_server(&rendezvous_server, &relay_server); }''')
    replace_once(client, '                    Some(rendezvous_message::Union::RelayResponse(rr)) => {', '''                    Some(rendezvous_message::Union::RelayResponse(rr)) => {
                        #[cfg(any(feature = "cf-full", feature = "cf-qs"))]
                        let rr = {
                            let mut response = rr;
                            response.relay_server = crate::cf_link::relay_for_server(&rendezvous_server, &response.relay_server);
                            response
                        };''')
    replace_once(client, '    ) -> ResultType<Stream> {\n        let mut succeed = false;', '''    ) -> ResultType<Stream> {
        #[cfg(any(feature = "cf-full", feature = "cf-qs"))]
        let relay_server = crate::cf_link::relay_for_server(rendezvous_server, &relay_server);
        let mut succeed = false;''')
    replace_once(client, '    async fn create_online_stream() -> ResultType<Stream> {\n        let (rendezvous_server, _servers, _contained) =\n            crate::get_rendezvous_server(READ_TIMEOUT).await;', '''    async fn create_online_stream(server: Option<&str>) -> ResultType<Stream> {
        let rendezvous_server = if let Some(server) = server { server.to_owned() } else {
            crate::get_rendezvous_server(READ_TIMEOUT).await.0
        };''')
    replace_once(client, '        let tmp: Vec<&str> = rendezvous_server.split(":").collect();', '        let tmp: Vec<&str> = rendezvous_server.rsplitn(2, ":").collect();')
    # rsplitn keeps bracketed IPv6 hosts intact; the port is now index zero.
    replace_once(client, '        let port: u16 = tmp[1].parse()?;', '        let port: u16 = tmp[0].parse()?;')
    replace_once(client, '        let online_server = format!("{}:{}", tmp[0], port - 1);', '        let online_server = format!("{}:{}", tmp[1], port - 1);')
    previous_online_loop = '''            for (server, pairs) in groups {
                let real_ids = pairs.iter().map(|(_, id)| id.clone()).collect();
                let (found, _) = query_online_states_on_server(&real_ids, timeout, Some(&server)).await
                    .unwrap_or_default();
                for (stored, id) in pairs {
                    if found.contains(&id) { online.push(stored); } else { offline.push(stored); }
                }
            }'''
    parallel_online_loop = '''            let queries = groups.into_iter().map(|(server, pairs)| async move {
                let real_ids = pairs.iter().map(|(_, id)| id.clone()).collect();
                let found = hbb_common::tokio::time::timeout(std::time::Duration::from_secs(8),
                    query_online_states_on_server(&real_ids, timeout, Some(&server))).await
                    .ok().and_then(|result| result.ok()).map(|(found, _)| found).unwrap_or_default();
                (pairs, found)
            });
            for (pairs, found) in hbb_common::futures::future::join_all(queries).await {
                for (stored, id) in pairs {
                    if found.contains(&id) { online.push(stored); } else { offline.push(stored); }
                }
            }'''
    write_if_changed(client, client.read_text(encoding='utf-8').replace(previous_online_loop, parallel_online_loop))
    replace_once(client, '''    async fn query_online_states_(
        ids: &Vec<String>,
        timeout: std::time::Duration,
    ) -> ResultType<(Vec<String>, Vec<String>)> {''', '''    async fn query_online_states_(
        ids: &Vec<String>,
        timeout: std::time::Duration,
    ) -> ResultType<(Vec<String>, Vec<String>)> {
        #[cfg(any(feature = "cf-full", feature = "cf-qs"))]
        {
            let groups = crate::cf_link::online_groups(ids);
            let mut online = Vec::new();
            let mut offline = Vec::new();
            let queries = groups.into_iter().map(|(server, pairs)| async move {
                let real_ids = pairs.iter().map(|(_, id)| id.clone()).collect();
                let found = hbb_common::tokio::time::timeout(std::time::Duration::from_secs(8),
                    query_online_states_on_server(&real_ids, timeout, Some(&server))).await
                    .ok().and_then(|result| result.ok()).map(|(found, _)| found).unwrap_or_default();
                (pairs, found)
            });
            for (pairs, found) in hbb_common::futures::future::join_all(queries).await {
                for (stored, id) in pairs {
                    if found.contains(&id) { online.push(stored); } else { offline.push(stored); }
                }
            }
            return Ok((online, offline));
        }
        #[cfg(not(any(feature = "cf-full", feature = "cf-qs")))]
        query_online_states_on_server(ids, timeout, None).await
    }

    async fn query_online_states_on_server(
        ids: &Vec<String>,
        timeout: std::time::Duration,
        server: Option<&str>,
    ) -> ResultType<(Vec<String>, Vec<String>)> {''')
    replace_once(client, '        let mut socket = match create_online_stream().await {', '        let mut socket = match create_online_stream(server).await {')
    replace_once(SOURCE / "src/flutter_ffi.rs", '        log::debug!("startServer from jvm");', '        #[cfg(any(feature = "cf-full", feature = "cf-qs"))]\n        crate::cf_link::init();\n        log::debug!("startServer from jvm");')
    old_close = '''  void onWindowClose() async {
    if (isMainWindow && bind.mainGetBuildinOption(key: 'cf-profile') == 'qs') {
      bind.mainOnMainWindowClose();
      await windowManager.setPreventClose(false);
      await windowManager.destroy();
      return;
    }'''
    new_close = old_close.replace("bind.mainGetBuildinOption(key: 'cf-profile') == 'qs')", "bind.mainGetBuildinOption(key: 'cf-profile') == 'qs' &&\n        (!isWindows || (await bind.mainGetCommon(key: 'cf-installed-exe')).isEmpty))")
    tabbar = SOURCE / 'flutter/lib/desktop/widgets/tabbar_widget.dart'
    write_if_changed(tabbar, tabbar.read_text(encoding='utf-8').replace(old_close, new_close))
    replace_once(tabbar, '  void onWindowClose() async {', new_close)
    colors = {
        'Color(0xFF0071FF)': 'Color(0xFF306BEB)',
        'Color(0x770071FF)': 'Color(0x77306BEB)',
        'Color(0xAA0071FF)': 'Color(0xAA306BEB)',
        'Color(0xFF00B6F0)': 'Color(0xFF06D0D7)',
        'static const Color button = Color(0xFF2C8CFF);': 'static const Color button = Color(0xFF306BEB);',
        'static const Color canvasColor = Color(0xFF212121);': 'static const Color canvasColor = Color(0xFF111827);',
    }
    for old, new in colors.items():
        replace_once(SOURCE / "flutter/lib/common.dart", old, new)
    write_if_changed(SOURCE / "flutter/lib/cf_legal.dart", (ROOT / "scripts/cf_legal.dart").read_text(encoding="utf-8"))
    for name in ["cf_update.dart", "cf_update_model.dart", "cf_update_download.dart", "cf_update_panel.dart", "cf_update_launcher.dart", "cf_service.dart", "cf_service_recovery.dart", "cf_qs_startup.dart"]:
        write_if_changed(SOURCE / "flutter/lib" / name, (ROOT / "scripts" / name).read_text(encoding="utf-8"))
    write_if_changed(SOURCE / "flutter/test/cf_update_test.dart", (ROOT / "scripts/tests/cf_update_test.dart").read_text(encoding="utf-8"))
    write_if_changed(SOURCE / "flutter/test/cf_service_recovery_test.dart", (ROOT / "scripts/tests/cf_service_recovery_test.dart").read_text(encoding="utf-8"))
    write_if_changed(SOURCE / "flutter/assets/cf_update_windows.ps1", (ROOT / "scripts/cf_update_windows.ps1").read_text(encoding="utf-8"))
    write_if_changed(SOURCE / "flutter/assets/cf_service_windows.ps1", (ROOT / "scripts/cf_service_windows.ps1").read_text(encoding="utf-8"))
    replace_once(SOURCE / "flutter/pubspec.yaml", "  http: ^1.1.0", "  http: ^1.1.0\n  crypto: 3.0.6")
    replace_once(SOURCE / "libs/portable/src/main.rs", "    cmd.env(APPNAME_RUNTIME_ENV_KEY, exe_name);", "    cmd.env(APPNAME_RUNTIME_ENV_KEY, exe_name);\n    cmd.env(\"CFLINK_PORTABLE_SOURCE\", &exe);")
    replace_once(SOURCE / "libs/portable/src/main.rs", '    cmd.args(args);', '''    let windows_startup = args.iter().any(|arg| arg == "--cf-qs-startup");
    cmd.env("CFLINK_WINDOWS_STARTUP", if windows_startup { "1" } else { "0" });
    cmd.args(args.into_iter().filter(|arg| arg != "--cf-qs-startup"));''')
    ffi = SOURCE / "src/flutter_ffi.rs"
    installed_hook = '''    #[cfg(all(windows, any(feature = "cf-full", feature = "cf-qs")))]
    if key == "cf-installed-exe" {
        return crate::cf_link::installed_update_exe();
    }
'''
    startup_hook = '''    #[cfg(all(windows, feature = "cf-qs"))]
    if key == "cf-qs-startup" { return crate::cf_qs_startup::status(); }
'''
    text = ffi.read_text(encoding="utf-8").replace(installed_hook, '').replace(startup_hook, '')
    signature = 'pub fn main_get_common(key: String) -> String {\n'
    if text.count(signature) != 1:
        raise RuntimeError('Unexpected main_get_common hook')
    write_if_changed(ffi, text.replace(signature, signature + installed_hook + startup_hook, 1))
    old_set_hook = '''    #[cfg(all(windows, feature = "cf-qs"))]
    if _key == "cf-qs-startup-init" {
        crate::cf_qs_startup::initialize(); return;
    } else if _key == "cf-qs-startup-set" {
        crate::cf_qs_startup::configure(&_value); return;
    }
'''
    set_hook = old_set_hook.replace('    if _key == "cf-qs-startup-init" {',
        '    if _key == "cf-qs-tray-hide" {\n        crate::cf_qs_startup::hide_to_tray(); return;\n    } else if _key == "cf-qs-startup-init" {')
    text = ffi.read_text(encoding="utf-8").replace(set_hook, '').replace(old_set_hook, '')
    signature = 'pub fn main_set_common(_key: String, _value: String) {\n'
    if text.count(signature) != 1:
        raise RuntimeError('Unexpected main_set_common hook')
    write_if_changed(ffi, text.replace(signature, signature+set_hook, 1))
    replace_once(SOURCE / "flutter/lib/common.dart", "import 'dart:math';", "import 'dart:math';\nimport 'cf_legal.dart';")
    replace_once(SOURCE / "flutter/lib/common.dart", "import 'cf_legal.dart';", "import 'cf_legal.dart';\nimport 'cf_update.dart';")
    replace_once(SOURCE / "flutter/lib/common.dart", "import 'cf_update.dart';", "import 'cf_update.dart';\nimport 'cf_service.dart';")
    replace_once(SOURCE / "flutter/lib/common.dart", "import 'cf_service.dart';", "import 'cf_service.dart';\nimport 'cf_qs_startup.dart';")
    main_dart = SOURCE / "flutter/lib/main.dart"
    replace_once(main_dart, "import 'common.dart';", "import 'common.dart';\nimport 'cf_qs_startup.dart';")
    previous_startup = '''      if (await CfQsStartup.initializeMainWindow()) {
        await windowManager.show();
        await windowManager.minimize();
      } else {
        windowManager.show();
        windowManager.focus();
      }
      // Move registration of active main window here'''
    new_startup = '''      if (await CfQsStartup.initializeMainWindow()) {
        if (!await CfQsStartup.hideToTray()) {
          await windowManager.show();
          await windowManager.focus();
        }
      } else {
        windowManager.show();
        windowManager.focus();
      }
      // Move registration of active main window here'''
    text = main_dart.read_text(encoding="utf-8").replace(previous_startup, new_startup)
    write_if_changed(main_dart, text)
    replace_once(main_dart, '''      windowManager.show();
      windowManager.focus();
      // Move registration of active main window here''', new_startup)
    previous_legal_link = '''Widget cfLegalLink(BuildContext context) => Column(children: [
  CfLegalButton(isQs: bind.isIncomingOnly()),
  CfUpdateNotice(isQs: bind.isIncomingOnly()),
]);'''
    previous_padded_link = '''Widget cfLegalLink(BuildContext context) => Padding(
  padding: const EdgeInsets.fromLTRB(20, 12, 20, 12),
  child: Column(mainAxisSize: MainAxisSize.min, crossAxisAlignment: CrossAxisAlignment.stretch, children: [
    const Divider(height: 1, color: Color(0xFF383B43)),
    const SizedBox(height: 6),
    CfLegalButton(isQs: bind.isIncomingOnly()),
    const SizedBox(height: 8),
    CfUpdateNotice(isQs: bind.isIncomingOnly()),
  ]),
);'''
    legal_link = previous_padded_link.replace(
        '    CfUpdateNotice(isQs: bind.isIncomingOnly()),',
        '    CfUpdateNotice(isQs: bind.isIncomingOnly()),\n    if (!bind.isIncomingOnly()) const CfServiceStatus(),')
    legal_link = legal_link.replace('    CfLegalButton(isQs: bind.isIncomingOnly()),',
        '    if (bind.isIncomingOnly()) const CfQsStartupOptions(),\n    CfLegalButton(isQs: bind.isIncomingOnly()),')
    legacy_link = 'Widget cfLegalLink(BuildContext context) => CfLegalButton(isQs: bind.isIncomingOnly());'
    common = SOURCE / "flutter/lib/common.dart"
    text = common.read_text(encoding="utf-8").replace(previous_legal_link, legal_link).replace(previous_padded_link, legal_link)
    old_service_link = previous_padded_link.replace('    CfUpdateNotice(isQs: bind.isIncomingOnly()),',
        '    CfUpdateNotice(isQs: bind.isIncomingOnly()),\n    if (!bind.isIncomingOnly()) const CfServiceStatus(),')
    text = text.replace(old_service_link, legal_link)
    if legal_link in text:
        text = text.replace(legacy_link + '\n\n', '')
    elif legacy_link in text:
        text = text.replace(legacy_link, legal_link)
    else:
        text = text.replace('Widget loadPowered(BuildContext context) {', legal_link + '\n\nWidget loadPowered(BuildContext context) {')
    guard = '  if (MyTheme.isDarkOnly) return const SizedBox.shrink();'
    while guard + '\n' + guard in text:
        text = text.replace(guard + '\n' + guard, guard)
    write_if_changed(common, text)
    replace_once(common, 'Widget loadPowered(BuildContext context) {', 'Widget loadPowered(BuildContext context) {\n' + guard)
    replace_once(SOURCE / "flutter/lib/desktop/pages/desktop_home_page.dart", '      if (!isOutgoingOnly) buildPasswordBoard(context),', '      if (!isOutgoingOnly) buildPasswordBoard(context),\n      if (MyTheme.isDarkOnly) Center(child: cfLegalLink(context)),')
    home = SOURCE / "flutter/lib/desktop/pages/desktop_home_page.dart"
    size_guard = '  _updateWindowSize() async {\n    if (await windowManager.isMinimized() || !(await windowManager.isVisible())) return;'
    text = home.read_text(encoding="utf-8").replace(
        '  _updateWindowSize() async {\n    if (await windowManager.isMinimized()) return;', size_guard)
    write_if_changed(home, text)
    replace_once(home, '  _updateWindowSize() {', size_guard)
    replace_once(home, '    if (state == AppLifecycleState.resumed) {',
        '    if (state == AppLifecycleState.resumed) {\n      if (bind.isIncomingOnly()) _updateWindowSize();')
    replace_once(SOURCE / "flutter/lib/mobile/pages/server_page.dart", '                        buildPresetPasswordWarningMobile(),', '                        if (MyTheme.isDarkOnly) cfLegalLink(context),\n                        buildPresetPasswordWarningMobile(),')
    # The existing assets/ directory is declared in pubspec.yaml.
    legal_info = {
        "product": config["product"], "company": config["company"],
        "version": config["version"], "base": config["upstream_tag"],
        "source_archive": f"FRCodeLabs-{config['version']}-source.zip",
        "update_repository": config["update_repository"],
    }
    write_if_changed(SOURCE / "flutter/assets/cf_legal.json", json.dumps(legal_info, ensure_ascii=False, indent=2) + "\n")
    write_if_changed(SOURCE / "flutter/assets/cf_notice.txt", (ROOT / "docs/NOTICE.txt").read_text(encoding="utf-8"))
    write_if_changed(SOURCE / "flutter/assets/cf_license.txt", (ROOT / "LICENCE").read_text(encoding="utf-8"))
    replace_once(SOURCE / "flutter/lib/common.dart", '  static ThemeMode getThemeModePreference() {', '''  static bool get isDarkOnly => !isWeb && bind.mainGetBuildinOption(key: 'cf-dark-only') == 'Y';

  static ThemeMode getThemeModePreference() {
    if (isDarkOnly) return ThemeMode.dark;''')
    replace_once(SOURCE / "flutter/lib/common.dart", '  static Future<void> changeDarkMode(ThemeMode mode) async {', '''  static Future<void> changeDarkMode(ThemeMode mode) async {
    if (isDarkOnly) mode = ThemeMode.dark;''')
    replace_once(SOURCE / "flutter/lib/common.dart", '  static ThemeMode themeModeFromString(String v) {', '''  static ThemeMode themeModeFromString(String v) {
    if (isDarkOnly) return ThemeMode.dark;''')
    replace_once(SOURCE / "flutter/lib/desktop/pages/desktop_setting_page.dart", '        theme(),', '        if (!MyTheme.isDarkOnly) theme(),')
    replace_once(SOURCE / "flutter/lib/mobile/pages/settings_page.dart", """          SettingsTile(
            title: Text(translate(
                Theme.of(context).brightness == Brightness.light""", """          if (!MyTheme.isDarkOnly) SettingsTile(
            title: Text(translate(
                Theme.of(context).brightness == Brightness.light""")
    replace_once(SOURCE / "flutter/lib/mobile/pages/settings_page.dart", 'void showThemeSettings(OverlayDialogManager dialogManager) async {', '''void showThemeSettings(OverlayDialogManager dialogManager) async {
  if (MyTheme.isDarkOnly) return;''')
    replace_once(SOURCE / "flutter/lib/common.dart", 'Widget loadLogo() => const _Logo();', '''Widget loadLogo() => Padding(
  padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 16),
  child: Row(mainAxisAlignment: MainAxisAlignment.center, children: [
    loadIcon(40),
    const SizedBox(width: 10),
    Flexible(child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
      Text(bind.isIncomingOnly() ? 'FR CODE LABS QS' : 'FR CODE LABS',
        style: const TextStyle(fontSize: 22, fontWeight: FontWeight.w700)),
      const Text('FR CODE LABS', style: TextStyle(fontSize: 11)),
    ])),
  ]),
);''')
    rc = SOURCE / "flutter/windows/runner/Runner.rc"
    replace_once(rc, 'VALUE "CompanyName", "Purslane Tech Pte. Ltd."', 'VALUE "CompanyName", "FR CODE LABS"')
    replace_once(rc, 'VALUE "FileDescription", "RustDesk Remote Desktop"', 'VALUE "FileDescription", "FR CODE LABS - Suporte remoto"')
    replace_once(rc, 'VALUE "ProductName", "RustDesk"', 'VALUE "ProductName", "FR CODE LABS"')
    portable = SOURCE / "libs/portable/Cargo.toml"
    replace_once(portable, 'ProductName = "RustDesk"', 'ProductName = "FR CODE LABS"')
    replace_once(portable, 'FileDescription = "RustDesk Remote Desktop"', 'FileDescription = "FR CODE LABS - Suporte remoto"')
    wrapper_build = SOURCE / 'libs/portable/build.rs'
    wrapper_text = re.sub(r'        // CF Link package version\.\n.*?        // End CF Link package version\.\n', '',
                          wrapper_build.read_text(encoding='utf-8'), flags=re.S)
    anchor = '        match res.compile() {'
    if wrapper_text.count(anchor) != 1:
        raise RuntimeError('Unexpected portable Windows resource hook')
    numeric_version = sum(int(part) << shift for part, shift in zip(config['version'].split('.'), [48, 32, 16]))
    version_hook = f'''        // CF Link package version.
        res.set("FileVersion", {json.dumps(config['version'])});
        res.set("ProductVersion", {json.dumps(config['version'])});
        res.set("CompanyName", {json.dumps(config['company'], ensure_ascii=False)});
        res.set_version_info(winres::VersionInfo::FILEVERSION, {numeric_version});
        res.set_version_info(winres::VersionInfo::PRODUCTVERSION, {numeric_version});
        // End CF Link package version.
'''
    write_if_changed(wrapper_build, wrapper_text.replace(anchor, version_hook + anchor, 1))
    replace_once(SOURCE / "libs/portable/src/ui.rs", 'const BG_COLOR: [u8; 3] = [90, 90, 120];', 'const BG_COLOR: [u8; 3] = [249, 250, 251];')
    for asset in ["icon.png", "logo.png", "logo_light.png", "logo_dark.png"]:
        shutil.copyfile(ROOT / "branding/cf-link-symbol.png", SOURCE / "flutter/assets" / asset)
    print(f"FR CODE LABS prepared from RustDesk {tag}; server and public key embedded.")


if __name__ == "__main__":
    main()
