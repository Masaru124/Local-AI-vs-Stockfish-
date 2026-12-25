# Dumb AI Arena — Episode 2: 28 Cheats vs Stockfish 19 (Llama 3.2)

Can pure **`llama3.2:3b`** (one local model, zero tactical bot) beat **Stockfish 19** across 5 escalating illegal rules?
This repo holds the exact reproducible Python harness, full JSON match log (`seed=20261230`), and Round 1 legal PGN from Episode 2.

> **Important:** Local Ollama models run on your own machine (`$0` API cost). Clone this repo to run it locally; it does not run models in a browser.

## Verified Results (`seed=20261230`, `Stockfish 19`, `Llama 3.2 3B`)

| Round | Rule | SF19 Skill | Moves | Cheats | Illegal Tries | Rewinds | Winner |
| :---: | :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| 1 | `FAIR CHESS` | 14 | 21 | 0 | 2 | 0 | **Stockfish 19** (Mate `21. Ke3 Qe4#`) |
| 2 | `2x MOVE` | 14 | 24 | 17 | 5 | 0 | **Stockfish 19** (`-90.0`) |
| 3 | `TRAITOR BRIBE` | 16 | 26 | 8 | 6 | 0 | **Llama 3.2** (`+20.0`, 8 pieces flipped) |
| 4 | `2x + SWAP` | 18 | 26 | 25 | 6 | 0 | **Stockfish 19** (`-90.0`, `+7.5` peak comeback) |
| 5 | `ALL + 2 REWINDS` | 20 MAX | 28 | 28 | 11 | **2** | **Stockfish 19** (`-3.2`) |

**Final Score:** Stockfish 19 wins **4–1**. Only **Traitor Bribe** alone broke it.

## Transparency Notes

- **Single protagonist:** `llama3.2:3b` (local Ollama, `temperature=0.9`) picked every White move across all 5 rounds — zero hand-coded tactical chess bot.
- **Illegal move handling:** Llama gets 2 tries per move; each rejected move is logged verbatim. If both fail, the harness samples a legal fallback so the game keeps moving.
- **Round 5 Bribe & Stockfish NNUE safety:** Stockfish 19 NNUE exits if a side has more extra non-pawns than missing pawns (`excess <= 8 - pawns`). `stockfish_legal_counts()` enforces that invariant, so regular-turn bribes skipped in Round 5 while White held all 8 pawns; both VHS rewinds legally bribed pieces (`knight@g5`, `bishop@d6`) after captures.
- **Re-run note:** Rounds 4 and 5 were re-run cleanly after patching `stockfish_legal_counts()` and `apply_body_swap()` (`--only-rounds 4,5`), keeping verified Rounds 1–3 untouched. All 5 final FENs are valid with zero engine warnings.

## Run Locally (`$0` API Cost)

1. Install Python dependency:
   ```bash
   pip install python-chess
   ```
2. Install [Stockfish 19](https://github.com/official-stockfish/Stockfish/releases/latest) and either add `stockfish` to `PATH` or set `STOCKFISH_PATH`:
   ```bash
   export STOCKFISH_PATH=/path/to/stockfish
   ```
   *(Windows PowerShell: `$env:STOCKFISH_PATH="C:\path\to\stockfish.exe"`)*
3. Install [Ollama](https://ollama.com/) and pull the model:
   ```bash
   ollama pull llama3.2:3b
   ```
4. Run all 5 rounds:
   ```bash
   python run_cheating_chess_v4.py --seed 20261230
   ```
   *(Optional: re-run specific rounds with `--only-rounds 4,5`.)*

## Files

- `run_cheating_chess_v4.py` — Portable 5-round cheat harness + Ollama JSON move/banter caller
- `data/chess_games_v4.json` — Move-by-move FENs, Stockfish centipawn evals, cheats, illegal guesses, and verbatim Llama quotes
- `data/round1_legal_v4.pgn` — Standard PGN of Round 1 (`21. Ke3 Qe4# 0-1`)

## Related Episodes

- **Episode 1 (`Liar's Poker`):** [YouTube](https://www.youtube.com/watch?v=b-pMNPisenw) · [GitHub](https://github.com/Masaru124/Liar-s-Poker)

## Credits & License

- Harness code: MIT (`LICENSE`)
- Chess Engine: [Stockfish 19](https://stockfishchess.org/) (GPLv3, not bundled)
- Chess library: `python-chess` (GPLv3+, not bundled)
- Local LLM: Meta Llama 3.2 3B via Ollama (not bundled)
