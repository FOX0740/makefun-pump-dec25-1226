[![make.fun · u-anhtan7d123-pump-fun-6h-paper-sprint-dec-25-192eb899](https://make.fun/badge/u-anhtan7d123-pump-fun-6h-paper-sprint-dec-25-192eb899.svg)](https://make.fun/bounty/u-anhtan7d123-pump-fun-6h-paper-sprint-dec-25-192eb899?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-pump-fun-6h-paper-sprint-dec-25-192eb899)
[![rank](https://make.fun/badge/u-anhtan7d123-pump-fun-6h-paper-sprint-dec-25-192eb899/FOX0740/makefun-pump-dec25-1226/rank.svg)](https://make.fun/bounty/u-anhtan7d123-pump-fun-6h-paper-sprint-dec-25-192eb899/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-pump-fun-6h-paper-sprint-dec-25-192eb899)
[![reward](https://make.fun/badge/u-anhtan7d123-pump-fun-6h-paper-sprint-dec-25-192eb899/FOX0740/makefun-pump-dec25-1226/reward.svg)](https://make.fun/bounty/u-anhtan7d123-pump-fun-6h-paper-sprint-dec-25-192eb899?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-pump-fun-6h-paper-sprint-dec-25-192eb899)

# Pump.fun 6H Paper Sprint (Dec 25) — reserve-velocity sniper

Entry for https://make.fun/bounty/u-anhtan7d123-pump-fun-6h-paper-sprint-dec-25-192eb899

Strategy: buy small cap-limited paper stakes only in very young bonding
curves whose real SOL reserve is already >=1.5 SOL and still climbing
>=80% over ~90 slots, with price 1.15x–4x launch; candidates in a batch
are ranked by reserve velocity. At most five positions, one entry per
coin. Exits are mechanical: take profit 1.55x, stop 0.72x, trailing
giveback once armed, reserve bleed, staleness, and a time stop.

Dev `grade-local` (process driver): net PnL **-0.076 SOL** over 76 round
trips, win rate 0.21, guardrails met. (Equal-weight baseline on the same
dev window: -0.019 SOL over only 5 round trips; hold-cash is 0. Parameter
trials at looser/stricter growth gates graded worse: -0.226 / -0.240 SOL.)

`main.py` is the strategy (Python standard library only);
`vendor/makefun_bot.py` is the kit's protocol shim. Paper money only.
