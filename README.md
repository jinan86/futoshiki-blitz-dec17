# Futoshiki Blitz — Bitmask Propagation Solver

[![make.fun · u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)
[![rank](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/jinan86/futoshiki-blitz-dec17/rank.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)
[![reward](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/jinan86/futoshiki-blitz-dec17/reward.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)

Entry for [Futoshiki Blitz: Fastest Inequality Grid Solver](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989) on make.fun.

`main.py` (Python standard library only) reads a batch of Futoshiki
puzzles from the only `.in` file in `$MAKEFUN_INPUT_DIR` (fallback
`/input`) and writes the solved grids to the matching `.out` file in
`$MAKEFUN_OUTPUT_DIR` (fallback `/output`). Run by hand with no input
file present, it reads the batch from stdin and prints the grids.

## How it solves

Each cell keeps a bitmask of the values it can still take. A work queue
propagates every shrinkage: a cell reduced to one value removes that
value from its row and column; an inequality `a < b` trims `b` to values
above `a`'s smallest possible value and `a` to values below `b`'s
largest, so bounds travel through chains of still-empty cells; and a
row or column where some value fits in exactly one cell forces that
cell (hidden single), rescanning only rows/columns that changed.
Static longest-chain bounds seed the domains before search. Search
branches on the undecided cell with the fewest remaining values (ties
toward the cell in the most inequalities), copying the small domain
list per guess.

## License

MIT
