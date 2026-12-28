---
slug: alphazero-and-modern-chess-engines-2017
entity_type: topic
completeness: draft_pending_verification
display_name: "AlphaZero and Modern Chess Engines (2017)"
aliases:
  - "AlphaZero"
  - "NNUE"
  - "Stockfish"
  - "Neural Chess Engines"
linked_images: []
linked_games: []
linked_books: []
linked_meanwhile: []
citations:
  - "CIT-V2-09-01"
  - "CIT-V2-09-02"
  - "CIT-V2-09-03"
  - "CIT-V2-09-08"
  - "CIT-V2-09-09"
---

Twenty years after Deep Blue's brute-force search defeated Garry Kasparov (`1997`), DeepMind startled both the chess and artificial-intelligence communities in December 2017 by publishing a preprint (`arXiv:1712.01815`) reporting that its general self-play reinforcement-learning system **AlphaZero** had defeated Stockfish 8 in a 100-game match (`+28 −0 =72`, `64–36`). Though computer-chess specialists immediately highlighted important hardware and time-control caveats, AlphaZero permanently reshaped chess-engine design—ushering in today's hybrid neural-network era. [CIT-V2-09-01]

## How AlphaZero Differed from Earlier Engines

Classical engines—including **[[deep-blue-vs-kasparov-1997]]** (`1997`) and traditional **Stockfish 8**—combined high-speed alpha-beta search with carefully handcrafted evaluation heuristics refined over decades by human programmers and grandmasters [CIT-V2-09-01] [CIT-V2-09-02]. **AlphaZero** (*David Silver et al.*, DeepMind, `December 2017`) replaced handcrafted evaluation with **deep neural networks** trained purely through **self-play reinforcement learning** starting from the basic rules of chess alone, guided by **Monte Carlo Tree Search (MCTS)** rather than conventional alpha-beta pruning [CIT-V2-09-01].

## Reported 100-Game Score

| System | Wins | Draws | Losses | Points (/100) |
| --- | ---: | ---: | ---: | ---: |
| **AlphaZero** | **28** | **72** | **0** | **64** |
| **Stockfish 8** | **0** | **72** | **28** | **36** |

*(Arithmetic checked: `28+72+0=100`, `28+36=64`, `0+36=36`, `64+36=100`!)* [CIT-V2-09-01]
## Essential Scholarly Caveats

Computer-chess researchers and engine developers promptly noted several critical test conditions from the initial **December 2017** preprint [CIT-V2-09-02] [CIT-V2-09-03]:
1. **Asymmetric hardware:** AlphaZero executed on Google's custom **Tensor Processing Units (TPUs)**, whereas Stockfish 8 ran on standard CPU hardware (`64` threads).
2. **Rigid time control (`1 minute per move`):** Fixing a flat move timer bypassed Stockfish's sophisticated dynamic clock-management algorithms.
3. **No opening books or endgame tablebases:** Stockfish played without its customary auxiliary opening books and tablebases (matching AlphaZero's *tabula rasa* setup, but altering Stockfish's normal tournament configuration).

*(Even accounting for those caveats—and later open-source follow-ups such as **Lc0 / Leela Chess Zero** and hybrid **NNUE** evaluation adopted by modern Stockfish—AlphaZero proved a watershed moment that transformed how both engines and elite human players evaluate positional initiative and piece activity.)*

## Sources & Credits

This essay synthesizes staged Caïssa’s Almanac Vol. 02 research notes; all citations below remain pending direct archival inspection [CIT-V2-09-01].

- [CIT-V2-09-01] Pending direct archival verification (`accessed_date: null`, `HOLD`).
- [CIT-V2-09-02] Pending direct archival verification (`accessed_date: null`, `HOLD`).
- [CIT-V2-09-03] Pending direct archival verification (`accessed_date: null`, `HOLD`).
- [CIT-V2-09-08] Pending direct archival verification (`accessed_date: null`, `HOLD`).
- [CIT-V2-09-09] Pending direct archival verification (`accessed_date: null`, `HOLD`).
