# Cost and speed report: Impostor Survival

- Date: 2026-12-04 01:15
- Model: `gpt-6-luna` (openai)
- Games: 20
- Script per game: 2 wrong letters, 1 Hint, 1 correct word guess (4 moves, 1 paid model call)
- Prices (USD per million tokens): input 0.1, output 0.5

## Latency

| Measure | Average | Median | 95th percentile | Max |
|---|---|---|---|---|
| Game (4 moves, total model wait) | 2.623s | 2.484s | 3.467s | 4.052s |
| Model move (Hint, what the player waits for) | 2.623s | 2.484s | 3.467s | 4.052s |
| Model call (one request) | 2.623s | 2.484s | 3.467s | 4.052s |

Letter, word, scan and abandon moves never call the model; they are answered by Python in milliseconds.

## Tokens and calls

| Measure | Per game (average) |
|---|---|
| Model calls | 1.00 |
| Input tokens | 70.0 |
| Output tokens | 162.6 |
| Retries (classic parameters after a 400) | 0 in total |
| Failed calls (fell back to the fixed hint) | 0 in total |
| AI hints accepted by the safety check | 20 of 20 |

## Cost: one game

| Average | Median | 95th percentile | Most expensive |
|---|---|---|---|
| $0.000088 | $0.000085 | $0.000118 | $0.000182 |

- 100 games: $0.008830
- 1,000 games: $0.088300
