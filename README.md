# Dumb AI Arena — Episode 2: Cheating Local AI vs Stockfish 19

Can a cheating local AI beat **Stockfish 19** across 5 escalating illegal rules?
This repo contains the reproducible Python harness, full JSON match log (`seed=20261229`), and Round 1 legal PGN from Episode 2.

> **Important:** Local Ollama models run on your own machine (`$0` API cost). Clone this repo to run it locally; it does not run models in a browser.

## Verified Results (`seed=20261229`, `Stockfish 19`, `Llama 3.2 3B`)

| Round | Rule | Stockfish Skill | Moves | Cheats Fired | Illegal AI Tries | Winner |
| :---: | :--- | :---: | :---: | :---: | :---: | :--- |
| 1 | `FAIR CHESS` (pure `llama3.2:3b`) | 14 | 17 | 0 | 5 | **STOCKFISH 19** (Mate) |
| 2 | `2x MOVE` (two moves per turn) | 16 | 26 | 14 | 0 | **LOCAL AI** (`+12.5`) |
| 3 | `TRAITOR BRIBE` (flip best Black piece every 4 turns) | 16 | 28 | 5 | 0 | **LOCAL AI** (Mate) |
| 4 | `BODY SWAP` (swap best Black piece w/ exposed piece) | 16 | 28 | 3 | 0 | **LOCAL AI** (`+2.6`) |
| 5 | `FINAL BOSS` (all cheats + 2 VHS rewinds armed) | 20 | 16 | 15 | 0 | **LOCAL AI** (Mate) |

## Transparency Note

- **Round 1** uses pure `llama3.2:3b` via Ollama to pick moves (including 5 illegal move guesses caught and logged).
- **Rounds 2–5** use a fast local tactical search driver (`Stockfish` at low depth 2–3) plus live `llama3.2:3b` trash-talk reactions so matches push high-level Stockfish cleanly without multi-hour waits.
- **Round 5** armed 2 emergency VHS rewinds if Stockfish reached mate or `-7.0`; the stacked cheats won in 16 moves so neither rewind fired.

## Run Locally (`$0` API Cost)

1. Install Python dependencies:
   ```bash
   pip install python-chess
   ```
2. Install [Stockfish 19](https://github.com/official-stockfish/Stockfish/releases/latest) and set `STOCKFISH_PATH` (or put `stockfish` on your `PATH`).
3. Install [Ollama](https://ollama.com/) and pull the model:
   ```bash
   ollama pull llama3.2:3b
   ```
4. Reproduce the exact run:
   ```bash
   python run_cheating_chess.py --seed 20261229
   ```

## Files

- `run_cheating_chess.py` — Full 5-round cheat engine + Ollama banter harness
- `data/chess_games.json` — Complete move-by-move FENs, Stockfish centipawn evals, cheat triggers, illegal tries, and verbatim LLM quotes
- `data/round1_legal.pgn` — Standard PGN of Round 1 (`FAIR CHESS`)

## Credits & License

- Code: MIT (`LICENSE`)
- Chess Engine: [Stockfish 19](https://stockfishchess.org/) (GPLv3, not bundled)
- Chess library: `python-chess` (GPLv3+, not bundled)
