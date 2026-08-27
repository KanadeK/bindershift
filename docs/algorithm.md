# Minimum-relocation algorithm

## Fixed section blocks

Cards are sorted by rank and split into contiguous sections. A section receives
one block of `item count + reserve_after_section` pockets. Blocks are laid out
in section order; unused binder capacity follows the final block.

For a fresh plan, ideal item positions are rounded internal divisions of the
block. This spreads gaps instead of placing every spare pocket at the end.

## Migration objective

For each section, BinderShift assigns sorted items to strictly increasing
pockets in the new block. An assignment has the integer cost tuple:

```text
(existing owned cards relocated,
 total absolute relocation distance,
 deviation from balanced fresh positions)
```

Tuples compare lexicographically. Missing placeholders and newly owned cards do
not add relocation cost. They still participate in order and balance.

## Dynamic program

For item `i` ending at candidate pocket `j`, the best prefix is the lowest-cost
state for item `i - 1` ending before `j`, plus the current item's cost. A running
prefix minimum makes each row linear in the block size. Backpointers reconstruct
the chosen pockets.

For `m` items and `b` pockets in a section, runtime is `O(mb)` and retained
backpointers use `O(mb)` memory. The 2,000-pocket input boundary keeps exact
planning predictable. Costs and tie-breaking are integer-only, so output is
deterministic across platforms.

## Verified claim and limitations

Small-instance tests enumerate every valid pocket combination and compare the
full cost tuple with the dynamic program. The claim therefore applies exactly
to the fixed-block rules above.

BinderShift does not optimize across interleaved sections, choose a different
binder, or minimize raw hand touches. The generated procedure uses a staging
tray: remove retired cards, stage every relocating card, then place relocated
and newly owned cards into final pockets.
