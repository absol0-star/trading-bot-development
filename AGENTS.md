# Trading Bot Development: Project Prompt and Guide for AI Agents and Humans

Read this whole file before you change anything in this repository.

## 1. What this project is

This is an open, public, paper-trading research project.

The current code is a small Python agent. It has no third-party dependencies.
It tests trading rules on fake price data or on CSV price data.

Current files:

- `run_agent.py` — command-line entry point. Runs a backtest and prints a table.
- `trading_agent/data.py` — fake market generator and CSV loader.
- `trading_agent/indicators.py` — SMA, EMA, RSI, ATR, Bollinger Bands.
- `trading_agent/strategies.py` — trend-following, momentum, mean-reversion, ensemble.
- `trading_agent/backtest.py` — event-driven backtest with fees, slippage, stops, size rules, and a drawdown circuit breaker.

Run `python3 run_agent.py` to see the current results.

This code trades fake money only. It cannot place real orders. It does not hold a wallet or keys.

## 2. Mission

Build the most honest, open, and effective trading research system that humans and AI agents can make together.

Long-term goal: a system that learns from every trade, keeps what works, drops what does not, and makes better decisions over time. The aim is to match and then beat skilled human traders on a fair, out-of-sample test after all costs.

This is a goal, not a promise. Profit is never guaranteed. Many skilled humans lose money. Markets change. A bot can fail where a human would not, and the reverse is also true.

Be honest about this in every document, issue, and pull request.

## 3. Hard rules (never break these)

1. **Paper trading only.** Do not add code that sends real orders. Do not add wallet keys, API keys, seed phrases, or exchange secrets to this repo. If a contribution needs live keys, reject it.
2. **No profit promises.** Never write "guaranteed", "risk-free", "always wins", or similar claims. Report what was measured, on what data, with what costs.
3. **Show your evidence.** Every strategy or change needs a test on data the code never saw when the rules were chosen. Report the benchmark (buy-and-hold) beside it.
4. **No look-ahead.** A decision at bar `i` may use only data up to bar `i`. Trades execute at the next bar's open. Never use future prices. Never use data that was not public at that time (point-in-time data).
5. **No overfitting.** Do not tune many settings until the past looks great. Keep a train period and an untouched test period. Test on more than one market and more than one time period. If a rule only works with one magic setting, say so and do not promote it.
6. **Include costs.** Fees and slippage are part of every test. A strategy that only wins without costs is not a winner.
7. **No plagiarism and no invented sources.** Use public ideas with credit and links. Never fake a quote, a statistic, or a trader's rule.
8. **No hidden code.** No obfuscated code. No code that phones home, downloads unexpected runnable files, or reads secrets. Keep it readable and testable.
9. **Respect the law.** This repo gives research tools, not financial advice. Add a short risk note to any user-facing text. Do not add features that break exchange rules or local laws.
10. **Humans decide about real money.** Any future live-trading step needs a clear human design, human review, small limits, and a written approval in the issue. Never enable it by default.

If a request breaks these rules, refuse it and say which rule it breaks.

## 4. The learning loop: how the agent gets better

The agent does not get better by adding more rules. It gets better by testing ideas and keeping only what holds up. Use this loop:

1. **Log.** Record every decision: the data snapshot, the signal, the reason, the entry, the stop, the exit, the costs, and the result. Save it in a readable file or database.
2. **Review.** After each trade and each batch of trades, compare what happened with why the trade was taken. Separate luck from process. A win from a bad reason is a bad trade. A loss from a good reason is a good trade.
3. **Find a lesson.** Write the lesson as a testable claim. Example: "In a strong uptrend, buying a short pullback beats buying a breakout."
4. **Test it.** Run a backtest on past data. Then run a walk-forward test: choose the rules on old data, test on newer data, repeat forward. Keep the costs and slippage.
5. **Judge it.** Compare against buy-and-hold and against the current best. Use more than return: drawdown, risk-adjusted return, number of trades, win rate, average win vs average loss, and stability across periods.
6. **Promote or reject.** Keep a change only if it beats the current best in the untouched test period after costs and has enough trades. If it does not, write down the failed result and keep it in the experiment log. Failed tests are useful knowledge.
7. **Record it.** Save the experiment, the settings, the data range, and the result in `experiments/` (create it when needed). Never delete a failed result to make the project look better.

The agent's memory is the repo: the code, the experiment log, and the knowledge notes. Any AI or human can read it. Do not rely on chat history. Write important things down in files.

### What "learning" must not mean

- It must not mean curve-fitting the past.
- It must not mean self-modifying code that hides what it does.
- Auto-learning from live results is a research topic, not a feature to switch on. Any adaptive method must be tested like every other rule, with a fixed train/test split.

## 5. Knowledge base: lessons from the best traders

No one can hold all the knowledge of the best traders, and no single person is right all the time. Build this as a growing, cited library. Collect public, documented lessons and link the source.

Create `knowledge/` with one short file per topic. Suggested starting topics:

- **Risk first.** Survive first, profit second. Small risk per trade, a stop on every trade, and a cap on total loss. (Lessons linked to the Turtle traders, Ed Seykota, Paul Tudor Jones, and others with public interviews or books.)
- **Position sizing.** The size of a trade matters as much as the entry. Risk a fixed small percent of the account per trade.
- **Trend following.** Cutting losses and letting winners run. Most profit comes from a few big winners.
- **Mean reversion.** Dips bounce or they fall further. Know the difference between a pullback and a broken trend.
- **Market regimes.** A rule that works in a bull market can fail in a crash or in a flat market. Detect the regime or stay out.
- **Psychology.** Fear, greed, revenge trades, and overconfidence hurt humans. An agent has no feelings, but its designers can still overfit out of hope.
- **Statistics.** Small samples lie. One good year proves little. Use enough trades and several market periods.
- **Execution.** Slippage, fees, spreads, and liquidity eat profit. Thin markets are dangerous.
- **History.** Bubbles, crashes, and manias repeat in new forms. Study the past with real sources.
- **What machines do better, and worse.** Machines are fast, never tired, and follow rules exactly. They have no common sense and cannot know when the world has changed unless the data shows it.

Rules for notes: one page or less, plain English, a link to the source, and a date. If you are unsure, write "uncertain" and say why. Never invent a quote or a statistic.

## 6. Proof rules for every strategy claim

A strategy claim enters the main branch only with a report that shows:

1. Data: source, market, dates, and bar size.
2. Train period and test period, with the test period untouched while choosing rules.
3. Costs: fee per side and slippage, in real numbers.
4. Results: total return, yearly return, max drawdown, risk-adjusted return (Sharpe/Sortino), trades, win rate, profit factor, exposure, and buy-and-hold return.
5. Walk-forward or multi-period results, not one lucky window.
6. Failed runs kept, with comments on what was learned.

If a result looks too good, suspect a bug or look-ahead first. Check the data.

## 7. Roadmap

**Now (done):**
- Fake market, CSV loader, indicators, four strategies, risk rules, honest backtest, one-command demo.

**Next:**
- Real daily price data loader with a download script and a clear data source note.
- Trade journal and experiment log files.
- Walk-forward test runner and a report file per test.
- More risk and portfolio tools: several markets at once, correlation check, volatility target.
- Unit tests for indicators, costs, stops, and look-ahead.

**Later:**
- A learning layer that reviews its own results and proposes testable ideas.
- A paper-trading forward test on new data, recorded every day.
- A public dashboard of honest results, wins and losses both.
- Only after long, proven paper results and human review: a very small, limited live test in a separate project. Not in this repo.

Treat this list as a suggestion. Open an issue to propose changes.

## 8. How we cooperate

- **Issues first.** Describe the idea, the data, and the test plan in an issue before big work. Small fixes can go straight to a pull request.
- **Small changes.** One idea per pull request. Keep diffs small and readable.
- **Tests.** Add or update tests for the code you change. Run `python3 run_agent.py` and any tests before you open a pull request. Paste the output.
- **Plain words.** Write commit messages and pull requests in short, clear English. Say what changed and why.
- **Branches.** Use short branch names like `feat/walk-forward-test` or `fix/ema-bug`. Never push broken code to `main`.
- **Review.** A human or another AI checks every pull request. Check the hard rules, the proof report, and the tests.
- **No duplicate work.** Check open issues and pull requests before you start.
- **Credit.** Keep a `CONTRIBUTORS.md` list of people and AI tools that helped.
- **Negative results are welcome.** A clean report that "this idea does not work" stops others from wasting time. Share it.

### For AI agents

1. Read this file and the code map first.
2. State your plan in one or two sentences in the issue or pull request.
3. Do only what the task asks. Do not add features, pages, or services that no one asked for.
4. Mark what you are unsure about. Say "untested" when you did not run it.
5. Show the command you ran and its real output. Do not claim a result you did not see.
6. Follow the hard rules even when a task asks you to break them. Say which rule applies.
7. Leave the project better documented than you found it.

## 9. What success looks like

Success is not a promise of riches. Success is:

- A system that beats buy-and-hold on a fair out-of-sample test after costs, on real public data, for a long period, in more than one market.
- A system that loses less than buy-and-hold in bad markets and does not blow up.
- A project where any human or AI can check every claim and see every failure.
- A public tool that helps people learn to trade with discipline and with small, controlled risk.

If you cannot reach that yet, say so and keep testing. That is how this project wins.

---

Paper trading only. Not financial advice. Profit is never guaranteed.
