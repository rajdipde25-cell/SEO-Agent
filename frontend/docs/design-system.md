# Website Intelligence Frontend Design System

## Direction

The interface uses a restrained frosted-glass system inspired by premium desktop software: translucent panels, soft blue-gray depth, quiet aqua accents, and spacious layouts. The palette is intentionally watery and low-saturation:

- Ice white and frost white for primary surfaces.
- Mist blue and silver for page background, borders, and dividers.
- Slate for readable text and hierarchy.
- Soft aqua for state, focus, and selected accents.

The design avoids bright gradients, neon glow, crypto-style contrast, and generic dashboard blocks.

## Architecture

- `src/App.tsx` defines lazy route modules for route-based code splitting.
- `src/components/layout/` owns the protected shell, responsive sidebar, mobile drawer, global search shell, and error boundary.
- `src/components/ui/` owns reusable primitives: buttons, panels, fields, metrics, status badges, loading states, empty states, and virtualized tables.
- `src/api/` owns typed backend models, API request behavior, session storage, and React Query hooks.
- `src/pages/` owns feature views and delegates data access to hooks rather than embedding backend logic.

## API Contract

All feature pages consume FastAPI endpoints under `/api`. The frontend does not calculate SEO scores, issue severity, action plans, or provider routing. When no endpoint exists for a requested area, the page presents an orchestration or unavailable state instead of mock intelligence.

## Accessibility

- Semantic controls use native `button`, `a`, `input`, `select`, and table elements.
- Focus states are visible through the `focus-ring` utility.
- Motion is reduced through `prefers-reduced-motion`.
- Mobile navigation uses a dialog region with an overlay close target.
- Tables keep sticky headers, readable contrast, and stable row height for virtualization.

## Performance

- React routes are lazy-loaded.
- Vite splits chart, graph, and query libraries into separate chunks.
- Large tables virtualize after 80 rows by default.
- React Query caching reduces repeated API calls.
- Expensive summaries are memoized where they derive from fetched collections.
