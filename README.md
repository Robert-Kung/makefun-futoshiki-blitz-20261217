# Futoshiki Blitz solver

[![make.fun · u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)
[![rank](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/Robert-Kung/makefun-futoshiki-blitz-20261217/rank.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)
[![reward](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/Robert-Kung/makefun-futoshiki-blitz-20261217/reward.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)

A Futoshiki batch solver in one Python 3.13 file, standard library only, built to use as little CPU time as possible.

## How it works

- **All puzzles at once.** Each open puzzle is a 512-bit lane of one big integer: 64 cells, one byte of candidate bits per cell. Every bitwise operation advances the whole batch.
- **Propagation.** Each sweep applies hidden singles, naked singles and the inequality bounds to every lane.
- **Search.** After three sweeps, dead and solved lanes are dropped. A lane that has stopped changing branches on its cell with the fewest candidates, with cells in more inequalities preferred on near ties, and each branch becomes a new lane.
- **Deterministic.** No randomness and no clock: the same input always writes the same bytes.

## Run

The program reads every `<id>.in` in `/input` and writes `/output/<id>.out`. `MAKEFUN_INPUT_DIR` and `MAKEFUN_OUTPUT_DIR` override the two directories. If the input directory does not exist, it reads standard input and writes standard output:

```sh
python3.13 -P -s main.py < sample.txt
```

Each puzzle's grid is written row by row, in input order, as numbers separated by spaces on one line.

## License

See [LICENSE](LICENSE).
