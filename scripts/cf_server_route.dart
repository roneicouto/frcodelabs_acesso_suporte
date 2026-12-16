/// IDs without a suffix belong to the old server during migration, preserving
/// existing recent sessions, favorites and saved passwords. New IDs use @novo.
class CfServerRoute {
  static String serverForId(String id) =>
      id.split('@').skip(1).join('@').split('?').first == 'novo' ? 'novo' : 'antigo';

  static String peerLabel(String id, String label) =>
      '$label · ${serverForId(id) == 'novo' ? 'Novo' : 'Antigo'}';

  static String connectionId(String input, String selected, {bool changeServer = false}) {
    if (selected != 'auto' && selected != 'novo' && selected != 'antigo') throw ArgumentError('Servidor inválido');
    final id = input.replaceAll(' ', '').trim();
    if (id.isEmpty) return '';
    final parts = id.split('@');
    var server = selected;
    var body = id;
    if (parts.length > 1) {
      if (parts.length != 2 || (parts[1] != 'novo' && parts[1] != 'antigo')) return id;
      body = parts[0];
      if (!changeServer) server = parts[1];
    }
    return server == 'novo' ? '$body@novo' : body;
  }

  static String? probeId(String input) {
    final value = input.replaceAll(' ', '').trim();
    if (!RegExp(r'^\d+(?:/r)?$').hasMatch(value)) return null;
    return value.split('/').first;
  }

  static bool matchesPinned(String input, String pinned) =>
      input.replaceAll(' ', '').trim().split('@').first ==
      pinned.replaceAll(' ', '').trim().split('@').first;
}
