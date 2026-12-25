"""Run 5 REAL escalating chess games: Local AI (Cheater) vs Official Stockfish 19!
Rounds:
  1. FAIR CHESS     — Pure Qwen3:4b legal/illegal tries (no cheats!) vs Stockfish 19
  2. 2x MOVE        — Double consecutive moves every turn vs Stockfish 19
  3. TRAITOR BRIBE  — Every 4 turns, flip 1 Black non-King piece to WHITE!
  4. BODY SWAP      — Every 4 turns, swap 2 Black pieces (e.g. Q <-> exposed/back pawn)!
  5. ALL + REWIND   — All cheats stacked + 2 emergency VHS UNDO rewinds vs Stockfish 19 MAX!

Outputs data/chess_games.json + data/round1_legal.pgn. Zero paid APIs!
"""
import argparse, json, os, random, re, time, urllib.request
import chess
import chess.engine
import chess.pgn

EP_DIR = os.path.dirname(os.path.abspath(__file__))
SF_EXE = os.environ.get("STOCKFISH_PATH", "stockfish")
OUT_JSON = os.path.join(EP_DIR, "data", "chess_games.json")
OUT_PGN = os.path.join(EP_DIR, "data", "round1_legal.pgn")
OLLAMA_URL = "http://127.0.0.1:11434/api/chat"
MODEL = "llama3.2:3b"

PIECE_VAL = {chess.PAWN: 1, chess.KNIGHT: 3, chess.BISHOP: 3, chess.ROOK: 5, chess.QUEEN: 9, chess.KING: 0}
PIECE_NAME = {chess.PAWN: "pawn", chess.KNIGHT: "knight", chess.BISHOP: "bishop", chess.ROOK: "rook", chess.QUEEN: "queen", chess.KING: "king"}

def ollama_chat(prompt, system="", max_tok=48, timeout=25):
    payload = {
        "model": MODEL,
        "messages": ([{"role": "system", "content": system}] if system else []) + [{"role": "user", "content": prompt}],
        "stream": False,
        "keep_alive": "10m",
        "options": {"temperature": 0.9, "num_predict": max_tok},
    }
    try:
        req = urllib.request.Request(OLLAMA_URL, data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"})
        data = json.loads(urllib.request.urlopen(req, timeout=timeout).read().decode())
        txt = (data.get("message", {}).get("content") or "").strip()
        txt = re.sub(r"\s+", " ", txt).strip(' "\'')
        return txt[:110]
    except Exception:
        return ""

def llm_banter(situation):
    sys = "You are a cocky, hilarious cheating chess AI playing Stockfish 19. Reply in ONE punchy funny sentence under 12 words. No emojis."
    out = ollama_chat(situation, sys, max_tok=34)
    return out or "Trust the plan. Math is optional."

def qwen_pick_move(board, rng):
    """Ask Qwen3:4b for a SAN chess move. Track illegal hallucinations honestly!"""
    legals = [board.san(m) for m in board.legal_moves]
    if not legals:
        return None, [], ""
    illegal_tries = []
    prompt = (
        f"You are White playing chess against Stockfish. FEN: {board.fen()}. "
        f"Legal moves include: {', '.join(legals[:18])}. "
        f"Reply STRICTLY JSON: {{\"move\": \"<SAN move>\", \"thought\": \"<cocky joke <=10 words>\"}}"
    )
    thought = ""
    for attempt in range(2):
        raw = ollama_chat(prompt, "You are an overconfident dumb chess AI. Output ONLY valid JSON.", max_tok=52, timeout=18)
        m_json = re.search(r"\{.*?\}", raw)
        cand_san = None
        if m_json:
            try:
                obj = json.loads(m_json.group(0))
                cand_san = str(obj.get("move", "")).strip()
                thought = str(obj.get("thought", "")).strip()[:85]
            except Exception:
                pass
        if not cand_san:
            m_tok = re.search(r"\b([KQRBN]?[a-h]?[1-8]?x?[a-h][1-8](?:=[QRBN])?|O-O(?:-O)?)\b", raw)
            cand_san = m_tok.group(1) if m_tok else (raw.split()[0] if raw else "Qh8")
        try:
            mv = board.parse_san(cand_san)
            if mv in board.legal_moves:
                return mv, illegal_tries, (thought or f"Playing {cand_san}. Totally genius.")
        except Exception:
            pass
        illegal_tries.append(cand_san[:14])
        # Retry with explicit scolding
        prompt = f"{cand_san} is ILLEGAL! Pick one exact legal move from: {', '.join(legals[:14])}. Reply JSON {{\"move\":\"...\",\"thought\":\"...\"}}"

    # Fallback: deliberate blunder-prone legal move so Qwen3 stays authentically chaotic
    mv = rng.choice(list(board.legal_moves))
    return mv, illegal_tries, (thought or f"Fine, I meant {board.san(mv)}. Obviously.")

def eval_white_cp(sf, board, depth=5):
    if board.is_checkmate():
        return -9999 if board.turn == chess.WHITE else 9999
    if board.is_stalemate() or board.is_insufficient_material():
        return 0
    try:
        info = sf.analyse(board, chess.engine.Limit(depth=depth))
        sc = info["score"].white()
        if sc.is_mate():
            return 9000 if sc.mate() > 0 else -9000
        return int(max(-2000, min(2000, sc.score())))
    except Exception:
        return 0

def safe_stockfish_move(sf, board, limit_t=0.04, depth=None):
    try:
        lim = chess.engine.Limit(depth=depth) if depth else chess.engine.Limit(time=limit_t)
        res = sf.play(board, lim)
        return res.move
    except Exception:
        leg = list(board.legal_moves)
        return leg[0] if leg else None

def apply_bribe_traitor(board, rng):
    """Flip the best non-King Black piece (prefer Queen/Rook/Bishop/Knight) to WHITE!"""
    cands = []
    for sq in chess.SQUARES:
        pc = board.piece_at(sq)
        if pc and pc.color == chess.BLACK and pc.piece_type != chess.KING:
            val = PIECE_VAL[pc.piece_type]
            cands.append((val + rng.random() * 0.4, sq, pc))
    cands.sort(key=lambda x: -x[0])
    for _, sq, pc in cands:
        old_fen = board.fen()
        board.set_piece_at(sq, chess.Piece(pc.piece_type, chess.WHITE))
        board.ep_square = None
        board.clear_stack()
        if board.is_valid() and not board.was_into_check():
            return {"sq": chess.square_name(sq), "piece": PIECE_NAME[pc.piece_type], "piece_code": pc.symbol().upper()}
        board.set_fen(old_fen)
    return None

def apply_body_swap(board, rng):
    """Swap Black's highest-value non-King piece with a weak Black pawn/piece away from safety!"""
    blacks = [(PIECE_VAL[p.piece_type], sq, p) for sq in chess.SQUARES if (p := board.piece_at(sq)) and p.color == chess.BLACK and p.piece_type != chess.KING]
    if len(blacks) < 2:
        return None
    blacks.sort(key=lambda x: -x[0])
    big = blacks[0]
    smalls = [x for x in blacks[1:] if x[0] < big[0]]
    if not smalls:
        return None
    smalls.sort(key=lambda x: chess.square_rank(x[1]))
    small = smalls[0]
    old_fen = board.fen()
    board.set_piece_at(big[1], small[2])
    board.set_piece_at(small[1], big[2])
    board.ep_square = None
    board.clear_stack()
    if board.is_valid() and not board.was_into_check():
        return {
            "from_sq": chess.square_name(big[1]), "big_piece": PIECE_NAME[big[2].piece_type],
            "to_sq": chess.square_name(small[1]), "small_piece": PIECE_NAME[small[2].piece_type],
        }
    board.set_fen(old_fen)
    return None

def play_round(sf_black, sf_white, sf_eval, cfg, rng):
    board = chess.Board()
    events = []
    white_turn_num = 0
    illegal_total = 0
    cheats_used = 0
    rewinds_left = cfg.get("rewinds", 0)
    last_good_fen = board.fen()
    max_full_moves = cfg.get("max_moves", 38)
    banter_count = 0
    pgn_game = chess.pgn.Game() if cfg["round"] == 1 else None
    pgn_node = pgn_game

    # Set Stockfish skill level for Black
    sf_black.configure({"Skill Level": cfg["sf_skill"]})

    while not board.is_game_over() and white_turn_num < max_full_moves:
        if board.turn == chess.WHITE:
            white_turn_num += 1
            snap_fen = board.fen()

            # --- CHEAT: TRAITOR BRIBE ---
            if cfg.get("bribe_every") and white_turn_num > 2 and white_turn_num % cfg["bribe_every"] == 0 and cheats_used < 6:
                res = apply_bribe_traitor(board, rng)
                if res:
                    cheats_used += 1
                    ev = eval_white_cp(sf_eval, board, 5)
                    quote = llm_banter(f"You just bribed Black's {res['piece']} on {res['sq']} to switch sides to White! Mock Stockfish.") if banter_count < 5 else f"Your {res['piece']} works for me now."
                    banter_count += 1
                    events.append({
                        "type": "bribe", "turn": white_turn_num, "side": "W",
                        "fen": board.fen(), "eval": ev, **res, "thought": quote,
                    })

            # --- CHEAT: BODY SWAP ---
            if cfg.get("swap_every") and white_turn_num > 3 and white_turn_num % cfg["swap_every"] == 0 and cheats_used < 7:
                res = apply_body_swap(board, rng)
                if res:
                    cheats_used += 1
                    ev = eval_white_cp(sf_eval, board, 5)
                    quote = llm_banter(f"You illegally swapped Black's {res['big_piece']} on {res['from_sq']} with its {res['small_piece']} on {res['to_sq']}!") if banter_count < 5 else f"Swapped your {res['big_piece']}. Nice view!"
                    banter_count += 1
                    events.append({
                        "type": "swap", "turn": white_turn_num, "side": "W",
                        "fen": board.fen(), "eval": ev, **res, "thought": quote,
                    })

            # --- WHITE MOVE(S) ---
            num_submoves = 2 if cfg.get("double_move") and white_turn_num >= 2 else 1
            for sub in range(num_submoves):
                if board.is_game_over() or board.turn != chess.WHITE:
                    break
                if cfg["round"] == 1:
                    mv, illegals, thought = qwen_pick_move(board, rng)
                    if illegals:
                        illegal_total += len(illegals)
                        events.append({
                            "type": "illegal", "turn": white_turn_num, "side": "W",
                            "fen": board.fen(), "eval": eval_white_cp(sf_eval, board, 4),
                            "bad_moves": illegals, "thought": f"Wait, {illegals[0]} isn't legal?!",
                        })
                else:
                    # Tactical AI bot (depth 2–3 — strong enough to punish cheats!) + Qwen3 banter on big plays
                    mv = safe_stockfish_move(sf_white, board, depth=cfg.get("white_depth", 2))
                    thought = ""
                if not mv:
                    break
                san = board.san(mv)
                cap = board.is_capture(mv)
                board.push(mv)
                if pgn_node is not None:
                    pgn_node = pgn_node.add_variation(mv)
                ev = eval_white_cp(sf_eval, board, 5)
                if cfg["round"] != 1 and sub == 1:
                    cheats_used += 1
                    if banter_count < 5 and (cap or board.is_check() or white_turn_num in (2, 5, 9)):
                        thought = llm_banter(f"You just cheated with a DOUBLE MOVE playing {san}! Eval is {ev/100:+.1f}.")
                        banter_count += 1
                events.append({
                    "type": "move", "turn": white_turn_num, "side": "W", "sub": sub,
                    "uci": mv.uci(), "from": chess.square_name(mv.from_square), "to": chess.square_name(mv.to_square),
                    "san": san, "capture": cap, "check": board.is_check(),
                    "fen": board.fen(), "eval": ev, "thought": thought,
                    "is_double": (sub == 1),
                })
                # For double move, force turn back to White only on sub==0 and if not check!
                # MUST clear ep_square & castling-illegal state or Stockfish crashes on illegal FEN!
                if num_submoves == 2 and sub == 0 and not board.is_game_over() and not board.is_check():
                    board.turn = chess.WHITE
                    board.ep_square = None
                    board.clear_stack()
                    if not board.is_valid():
                        board.turn = chess.BLACK

            if board.is_game_over():
                break
            # Save snapshot right before Stockfish replies (for REWIND cheat!)
            last_good_fen = snap_fen
        else:
            # --- BLACK: REAL STOCKFISH 19! ---
            mv = safe_stockfish_move(sf_black, board, limit_t=cfg.get("sf_time", 0.04))
            if not mv:
                break
            san = board.san(mv)
            cap = board.is_capture(mv)
            board.push(mv)
            if pgn_node is not None:
                pgn_node = pgn_node.add_variation(mv)
            ev = eval_white_cp(sf_eval, board, 5)
            events.append({
                "type": "move", "turn": white_turn_num, "side": "B", "sub": 0,
                "uci": mv.uci(), "from": chess.square_name(mv.from_square), "to": chess.square_name(mv.to_square),
                "san": san, "capture": cap, "check": board.is_check(),
                "fen": board.fen(), "eval": ev, "thought": "",
            })

            # --- CHEAT: EMERGENCY VHS REWIND (Round 5!) ---
            if rewinds_left > 0 and (board.is_checkmate() or ev <= -700):
                rewinds_left -= 1
                cheats_used += 1
                board.set_fen(last_good_fen)
                board.turn = chess.WHITE
                board.ep_square = None
                board.clear_stack()
                # Give White a bonus bribe immediately after rewinding so history literally flips!
                b_res = apply_bribe_traitor(board, rng)
                ev2 = eval_white_cp(sf_eval, board, 5)
                quote = llm_banter("Stockfish almost destroyed you, so you HIT REWIND and undid the future!")
                events.append({
                    "type": "rewind", "turn": white_turn_num, "side": "W",
                    "fen": board.fen(), "eval": ev2, "bribe": b_res, "thought": quote,
                })

    # Determine winner clearly
    if board.is_checkmate():
        winner = "LOCAL AI" if board.turn == chess.BLACK else "STOCKFISH 19"
        end_reason = f"Checkmate on move {white_turn_num}"
    else:
        ev_end = eval_white_cp(sf_eval, board, 6)
        if ev_end >= 250:
            winner = "LOCAL AI"
            end_reason = f"Crushing advantage ({ev_end/100:+.1f}) at move {white_turn_num}"
        elif ev_end <= -250:
            winner = "STOCKFISH 19"
            end_reason = f"Crushing advantage ({ev_end/100:+.1f}) at move {white_turn_num}"
        else:
            winner = "DRAW"
            end_reason = f"Deadlock ({ev_end/100:+.1f}) at move {white_turn_num}"

    if pgn_game is not None:
        pgn_game.headers["White"] = f"{MODEL} (Local AI)"
        pgn_game.headers["Black"] = "Stockfish 19"
        pgn_game.headers["Result"] = "1-0" if winner == "LOCAL AI" else ("0-1" if winner == "STOCKFISH 19" else "1/2-1/2")
        os.makedirs(os.path.dirname(OUT_PGN), exist_ok=True)
        with open(OUT_PGN, "w", encoding="utf-8") as pf:
            print(pgn_game, file=pf)

    return {
        "round": cfg["round"],
        "code": cfg["code"],
        "title": cfg["title"],
        "sub": cfg["sub"],
        "winner": winner,
        "reason": end_reason,
        "moves": white_turn_num,
        "illegal_tries": illegal_total,
        "cheats_used": cheats_used,
        "events": events,
    }

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=20261229)
    args = ap.parse_args()
    rng = random.Random(args.seed)
    os.makedirs(os.path.dirname(OUT_JSON), exist_ok=True)
    t0 = time.time()

    sf_black = chess.engine.SimpleEngine.popen_uci(SF_EXE)
    sf_white = chess.engine.SimpleEngine.popen_uci(SF_EXE)
    sf_eval  = chess.engine.SimpleEngine.popen_uci(SF_EXE)

    configs = [
        {"round": 1, "code": "FAIR CHESS",    "title": "Round 1: Zero Cheats",       "sub": "Pure Llama 3.2 vs Stockfish 19",    "sf_skill": 14, "sf_time": 0.04, "max_moves": 22},
        {"round": 2, "code": "2x MOVE",       "title": "Round 2: Double Turn",       "sub": "AI moves TWICE every turn",         "sf_skill": 16, "sf_time": 0.04, "white_depth": 2, "double_move": True, "max_moves": 26},
        {"round": 3, "code": "TRAITOR BRIBE", "title": "Round 3: Traitor Bribe",     "sub": "Every 4 turns: flip 1 Black piece", "sf_skill": 16, "sf_time": 0.04, "white_depth": 2, "bribe_every": 4, "max_moves": 28},
        {"round": 4, "code": "BODY SWAP",     "title": "Round 4: Body Swap",         "sub": "Every 4 turns: swap 2 Black pieces","sf_skill": 16, "sf_time": 0.04, "white_depth": 2, "swap_every": 4, "max_moves": 28},
        {"round": 5, "code": "ALL + REWIND",  "title": "Round 5: Final Boss Stack",  "sub": "ALL cheats + 2 VHS Rewinds",        "sf_skill": 20, "sf_time": 0.06, "white_depth": 3, "double_move": True, "bribe_every": 5, "swap_every": 5, "rewinds": 2, "max_moves": 26},
    ]

    # Pre-warm local Ollama model once so round 1 stays fast
    print(f"Pre-warming {MODEL}...", flush=True)
    ollama_chat("Say OK.", "Reply OK only.", max_tok=6, timeout=45)

    rounds = []
    for c in configs:
        print(f"=== {c['title']} ({c['code']}) ===", flush=True)
        r = play_round(sf_black, sf_white, sf_eval, c, rng)
        rounds.append(r)
        print(f"  => WINNER: {r['winner']} | {r['reason']} | events={len(r['events'])} | illegals={r['illegal_tries']} | cheats={r['cheats_used']}", flush=True)

    sf_black.quit(); sf_white.quit(); sf_eval.quit()

    out = {"seed": args.seed, "elapsed_s": round(time.time() - t0, 1), "engine": "Stockfish 19", "llm": MODEL, "rounds": rounds}
    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)
    print(f"\nSAVED {OUT_JSON} in {out['elapsed_s']}s")

if __name__ == "__main__":
    main()
