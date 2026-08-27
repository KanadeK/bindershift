# Idea validation

Research date: 2026-08-27.

## Decision

Build **BinderShift**, a generic offline planner that minimizes how many
existing cards must change pockets when a sorted physical binder grows or
changes. The algorithm, prior-layout import, failure paths, and portable report
are the product; the HTML is an output, not an empty interface.

The public searches below found adjacent tools, but no project whose stated
job is to solve the minimum-relocation update problem. That is evidence of a
useful gap, not proof that no implementation exists anywhere.

## Evidence of recurring pain

- Recent collectors describe repeatedly pulling cards out and reorganizing a
  binder when new cards arrive: <https://www.reddit.com/r/PokemonTCG/comments/1q15402/how_do_you_organize_your_binders/>
- Collectors in another card category likewise describe shifting everything as
  annoying and using ad-hoc gaps: <https://www.reddit.com/r/baseballcards/comments/1rxa19v/binder_organization/>

## Nearest public projects

- Bindarr tracks collection and binder locations, but its published feature
  set is collection management rather than relocation optimization:
  <https://github.com/thenotoriousJeremy/bindarr>
- TCG Binder Designer provides a visual drag-and-drop page designer, but leaves
  the reorganization decision to the user:
  <https://github.com/Granothon/tcg-binder-designer>

Searches included `trading card binder layout optimizer`, `card binder
reorganization minimum moves`, `binder reorganize cards algorithm`, and
`trading card binder planner gaps`, both generally and with GitHub-focused
queries. The release README will state the narrow claim precisely: minimum
existing-card relocations subject to BinderShift's documented layout rules.

## Candidates rejected

1. **FITS calibration-frame matcher** — rejected because AstroManager already
   analyzes files and auto-matches calibration frames, while Poto-Siril groups
   light/calibration files and drives Siril.
   <https://github.com/ARP273-ROSE/astromanager>
   <https://github.com/TomyCesaille/poto-siril>
2. **GPX race pacing planner** — rejected because RacePacer and gpx-pacer are
   direct open-source neighbors.
   <https://github.com/rygao/racepacer>
   <https://github.com/Zettt/gpx-pacer>
3. **Tactile chart generator** — rejected because BlindSVG and Chart4Blind
   already occupy nearby accessible-chart territory, and professional tactile
   output cannot be acceptance-tested here.
   <https://github.com/BlindSVG/BlindSVG>
   <https://github.com/microsoft/Chart4Blind>
4. **Postage-stamp combination solver** — rejected because multiple postage
   calculators already optimize stamp combinations; a multi-envelope variant
   did not offer enough product separation.
5. **Mechanical-switch force-curve analyzer** — rejected because useful input
   depends on specialist measurement hardware, weakening a reproducible demo.
6. **BinderShift** — selected because the pain is recurring, the result is
   highly visual and shareable, and the differentiating optimization can be
   tested exactly with small exhaustive oracles.

## Popularity thesis and limits

BinderShift has discoverability ingredients: a broad collector audience,
before/after visuals, zero-account onboarding, generic CSV input, and a result
that can be shared as one HTML file. Stars and traffic are never guaranteed;
the controllable goal is a real, useful tool with clear search terms and a
fast demonstration.

## Explicit non-goals for v0.1

- card pricing, catalog APIs, image scraping, OCR, or scanner integration;
- accounts, cloud synchronization, or a hosted database;
- game-specific rarity or set semantics;
- arbitrary manual drag-and-drop editing;
- minimizing hand touches or producing a no-staging-tray move sequence.

