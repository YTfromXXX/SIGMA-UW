# SIGMA-UW
Open for collaboration with developers, university research groups, and industry partners across 3DGS/CV, spatial computing, creative IP, and SIGMA-UW cryptographic verification.

---

## Work Record

This section records the work stored in the sibling repository
[ChartUI](https://github.com/YTfromXXX/ChartUI), reconstructed from its git
history (53 commits, 2026-08-17 to 2026-12-16). As of 2026-12-17 ChartUI's
`main` and the `claude/wonderful-gauss-t2a8i8` branch point at the same commit
(`6eaafe9`), with a clean working tree, so nothing was left uncommitted.
SIGMA-UW itself contains only its initial commit and this README.

### Timeline (ChartUI)

| Period | Highlights |
|---|---|
| 2026-08-17 – 08-26 | Initial commit; published ChartTestUI source; live chart gallery navigation and mana visuals; hardened cast-magic authentication and execution |
| 2026-09-02 – 09-20 | Auth session scaffolding and WebSocket stream support; arcana gallery wired to live physics charts; strategy sandbox flow; rename to ChartUI; contest board and real-knot demo |
| 2026-09-26 – 10-01 | Interactive knot trading controls, square-arc projections and target zones; timeframe gravity projection field; arcana drag-and-drop with 48-plane distortion field; Portfolio Radar console; Gallery Explorer with Poincaré-disk lens; 384 candy-knot algorithm, R3F instanced spiral, XR hand grabbing and Rapier collisions |
| 2026-10-14 – 10-26 | Square-margin knot crossings, fluid portfolio shader, stress generator and DebugHUD overlay; GPGPU fluid and crash-field knot charts; RapidAPI metal feed; Bollinger/MACD/Ichimoku/RSI/ATR indicator geometry; gravity wells, Matrix Live Feedback, observer overlay, hex particle detector |
| 2026-12-15 – 12-16 | `meshmeta`: age-encrypted script/config toolkit for QPU launch; gambling-theory game-loop design and simulator; risk-bet loop with hex territory, Kelly bankroll and verifiable bursts; Venetian-solitaire-code bench and fairy-ninja-fist combat loop |

### Full commit log (ChartUI)

Run `git log` in ChartUI for the complete list with diffs:
<https://github.com/YTfromXXX/ChartUI/commits/main>

---

## Build & environment / 環境と構築

SIGMA-UW is the entry point for building the stack: it pins [COMMUNICATE](https://github.com/SUPERGENESIS-xlv/communicate) at a fixed commit and holds the small tools and draft data around it.
SIGMA-UW は、`COMMUNICATE` を固定したコミットで取り込み、周辺の小さな道具と下書きのデータを持つ、構築の入口です。

```bash
bash scripts/bootstrap.sh                  # own tools + tests
bash scripts/bootstrap.sh --communicate    # also fetch COMMUNICATE (pinned) and run its tests
python -m sigma_uw.gifgen --image subject.png --title "Luna-6 swim" --motion float --out out   # 5 s and 20 s looping GIFs, every version kept
```

| Doc | Contents |
|---|---|
| [docs/CHOICE.md](docs/CHOICE.md) | Why COMMUNICATE (not Sig2) is the base |
| [docs/SETUP.md](docs/SETUP.md) | Setup, where each requested piece lives, GIF tool |
| [docs/SCOPE_AND_LIMITS.md](docs/SCOPE_AND_LIMITS.md) | What is deliberately not done yet, and open questions |
| [docs/UPDOLL_RULES_INTAKE.md](docs/UPDOLL_RULES_INTAKE.md) | How the UpDoll rule book will be received and used; what the received PDF did and did not contain |
| [docs/PERSONA_FAIRY_GEMYELLOW.md](docs/PERSONA_FAIRY_GEMYELLOW.md) | Draft fairy persona: ponytail wig, costume, shoes, and the GIF background set |

Everything here is a draft (仮): nothing is on sale, no real money is involved, and no key belongs in this repository.
