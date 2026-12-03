# Cost and latency estimate

**Run:** model `gpt-6-luna` (OpenAI), run on **2026-12-04**, **20 games**, prices **$0.10** per million input tokens
and **$0.50** per million output tokens (OpenAI's published standard API rates for `gpt-6-luna`).
Full numbers: [`cost_report.md`](cost_report.md) and [`cost_report.csv`](cost_report.csv).

**Where the AI is used.** Impostor Survival decides every rule in Python. The model is called only when the player
presses **Hint** (at most once per mission, after two wrong guesses). Letter, word, Scan and abandon moves never wait
for the model. The report script plays each game as 2 wrong letters → Hint → correct word, so every game makes exactly
one paid call. All 20 hints in the run were written by the model and passed the game's safety check (none contained
the secret word), so no game fell back to the fixed hint.

**Latency.** The average AI response time for a Hint was **about 2.6 s** (95th percentile **about 3.5 s**, slowest
4.05 s). To a player this feels like a short pause while the holographic hint panel opens: noticeable, but it happens
at most once per mission, and every other move answers instantly. If the model is slow or fails, the game shows the
word's fixed hint instead, so a mission is never blocked.

**Cost.** The average cost per game was **about $0.000088**, so **100 games ≈ $0.0088** and **1,000 games ≈ $0.088**
(average × 100 and × 1,000): under nine US cents for a thousand missions. This is the figure quoted in the player
README.

**One idea to lower cost or latency.** Cache one AI hint per word: there are only 45 words, so after 45 paid calls
every later Hint could be served from the cache instantly (latency close to 0 s instead of about 2.6 s) and the cost
per game would fall to almost zero. The trade-off is less variety in the hint wording; keeping 3 cached hints per word
would keep some variety for about 135 one-time calls (roughly $0.012 in total at the measured price).