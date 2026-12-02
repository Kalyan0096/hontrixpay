# Design system
Concept: forensic ledger in deep space.
- Colour: base #04070f; teal #4de2c5 = matched/primary action; indigo #8a90ff = system/approved; red #ff5566 = exceptions only. Light theme: #f6f7fb with darker teal #087565 for AA contrast. Tokens are CSS variables in `app/globals.css`.
- Type: Geist Sans display, tight tracking (-0.045em), weight 600; Geist Mono for IDs, amounts, eyebrows.
- Surfaces: 1px hairline borders (`--line`), `.panel` glass cards, 96px hairline grid, 5% noise overlay, teal glow blurs.
- Motion: 0.6 to 0.8s ease [.16,1,.3,1]. Motion marks state change only: reveal on scroll, counters on first view, row expand, hero scroll phases. Honours prefers-reduced-motion.
- Radius: 20px panels, full pills for buttons and chips.
