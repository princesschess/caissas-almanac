import hashlib, os, struct

def jpeg_dims(data):
    i = 2
    while i < len(data):
        while i < len(data) and data[i] == 0xFF:
            i += 1
        marker = data[i]; i += 1
        if marker in (0xC0, 0xC1, 0xC2):
            h, w = struct.unpack(">HH", data[i+3:i+7])
            return w, h
        length = struct.unpack(">H", data[i:i+2])[0]
        i += length
    return None, None

print("=== DOWNLOADED IMAGES ===")
img_dir = "/workspace/chessopedia-stage1-drafts/images"
for fn in sorted(os.listdir(img_dir)):
    p = os.path.join(img_dir, fn)
    b = open(p, "rb").read()
    is_jpg = b[:3] == b"\xff\xd8\xff"
    w, h = jpeg_dims(b) if is_jpg else (None, None)
    sha256 = hashlib.sha256(b).hexdigest()
    sha1 = hashlib.sha1(b).hexdigest()
    print(f"{fn} | bytes={len(b)} | jpeg={is_jpg} | {w}x{h} | sha256={sha256} | sha1={sha1}")

print("\n=== STAGE 1 PGNs ===")
pgn_dir = "/workspace/chessopedia-pgns/stage1-pgns"
for fn in sorted(os.listdir(pgn_dir)):
    p = os.path.join(pgn_dir, fn)
    b = open(p, "rb").read()
    print(f"{fn} | bytes={len(b)} | sha256={hashlib.sha256(b).hexdigest()}")

try:
    import chess.pgn
    print("\n=== python-chess LEGALITY CHECK ===")
    for fn in sorted(os.listdir(pgn_dir)):
        p = os.path.join(pgn_dir, fn)
        with open(p, "r", encoding="utf-8") as f:
            game = chess.pgn.read_game(f)
        board = game.board()
        plies = 0
        for mv in game.mainline_moves():
            assert mv in board.legal_moves, f"Illegal move {mv} in {fn}"
            board.push(mv)
            plies += 1
        print(f"{fn} | OK | plies={plies} | fullmoves={(plies+1)//2} | errors={len(game.errors)} | result={game.headers.get('Result')}")
except ImportError:
    print("\npython-chess not installed")
