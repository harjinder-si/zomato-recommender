---
name: Atmospheric Obsidian & Neon Gastronomy
colors:
  surface: '#111318'
  surface-dim: '#111318'
  surface-bright: '#37393f'
  surface-container-lowest: '#0c0e13'
  surface-container-low: '#1a1b21'
  surface-container: '#1e1f25'
  surface-container-high: '#282a2f'
  surface-container-highest: '#33353a'
  on-surface: '#e2e2e9'
  on-surface-variant: '#e4bebc'
  inverse-surface: '#e2e2e9'
  inverse-on-surface: '#2e3036'
  outline: '#ab8987'
  outline-variant: '#5b403f'
  surface-tint: '#ffb3b1'
  primary: '#ffb3b1'
  on-primary: '#680011'
  primary-container: '#ff535a'
  on-primary-container: '#5b000e'
  inverse-primary: '#bb162c'
  secondary: '#44e2cd'
  on-secondary: '#003731'
  secondary-container: '#03c6b2'
  on-secondary-container: '#004d44'
  tertiary: '#ffb783'
  on-tertiary: '#4f2500'
  tertiary-container: '#d97722'
  on-tertiary-container: '#451f00'
  error: '#ffb4ab'
  on-error: '#690005'
  error-container: '#93000a'
  on-error-container: '#ffdad6'
  primary-fixed: '#ffdad8'
  primary-fixed-dim: '#ffb3b1'
  on-primary-fixed: '#410007'
  on-primary-fixed-variant: '#92001c'
  secondary-fixed: '#62fae3'
  secondary-fixed-dim: '#3cddc7'
  on-secondary-fixed: '#00201c'
  on-secondary-fixed-variant: '#005047'
  tertiary-fixed: '#ffdcc5'
  tertiary-fixed-dim: '#ffb783'
  on-tertiary-fixed: '#301400'
  on-tertiary-fixed-variant: '#713700'
  background: '#111318'
  on-background: '#e2e2e9'
  surface-variant: '#33353a'
typography:
  display-lg:
    fontFamily: Sora
    fontSize: 3rem
    fontWeight: '700'
    lineHeight: 3.5rem
    letterSpacing: -0.03em
  display-lg-mobile:
    fontFamily: Sora
    fontSize: 2rem
    fontWeight: '700'
    lineHeight: 2.5rem
    letterSpacing: -0.02em
  headline-lg:
    fontFamily: Sora
    fontSize: 2rem
    fontWeight: '600'
    lineHeight: 2.5rem
    letterSpacing: -0.02em
  headline-lg-mobile:
    fontFamily: Sora
    fontSize: 1.5rem
    fontWeight: '600'
    lineHeight: 2rem
    letterSpacing: -0.01em
  headline-md:
    fontFamily: Sora
    fontSize: 1.25rem
    fontWeight: '600'
    lineHeight: 1.75rem
    letterSpacing: -0.01em
  title-sm:
    fontFamily: Sora
    fontSize: 1rem
    fontWeight: '600'
    lineHeight: 1.5rem
    letterSpacing: '0'
  body-lg:
    fontFamily: Inter
    fontSize: 1.125rem
    fontWeight: '400'
    lineHeight: 1.75rem
    letterSpacing: '0'
  body-md:
    fontFamily: Inter
    fontSize: 0.9375rem
    fontWeight: '400'
    lineHeight: 1.5rem
    letterSpacing: '0'
  body-sm:
    fontFamily: Inter
    fontSize: 0.8125rem
    fontWeight: '400'
    lineHeight: 1.25rem
    letterSpacing: 0.01em
  label-md:
    fontFamily: Inter
    fontSize: 0.875rem
    fontWeight: '500'
    lineHeight: 1.25rem
    letterSpacing: 0.02em
  label-sm:
    fontFamily: Inter
    fontSize: 0.75rem
    fontWeight: '600'
    lineHeight: 1rem
    letterSpacing: 0.04em
  code-sm:
    fontFamily: Inter
    fontSize: 0.75rem
    fontWeight: '500'
    lineHeight: 1rem
    letterSpacing: 0.05em
rounded:
  sm: 0.25rem
  DEFAULT: 0.5rem
  md: 0.75rem
  lg: 1rem
  xl: 1.5rem
  full: 9999px
spacing:
  gutter: 1.5rem
  gutter-mobile: 1rem
  margin: 2rem
  margin-mobile: 1rem
  space-xs: 0.25rem
  space-sm: 0.5rem
  space-md: 1rem
  space-lg: 1.5rem
  space-xl: 2rem
  space-2xl: 3rem
---

## Brand & Style

The design system is crafted for high-velocity, high-conviction decision-making in the culinary space. It merges the culinary urgency of food discovery with the computational precision of an intelligent curation engine. 

The aesthetic is built on **Dark Tactical Minimalism** fused with **Atmospheric Luminescence**. The interface relies on a deep space-black canvas punctuated by targeted chromatic emissions: Zomato’s signature hyper-saturated culinary red and a vivid intelligence-driven teal. The experience should evoke the sensation of an editorial radar system—decisive, uncluttered, effortlessly intelligent, and frictionless.

To maintain clarity amidst high information density, structural hierarchy is achieved through precise tonal planes, micro-borders, and disciplined typography rather than heavy decorative elements. Micro-interactions should feel instantaneous, magnetic, and authoritative.

## Colors

The palette establishes strict functional separation:
- **Base Canvas (`#0B0D12`):** Ground foundation for zero-distraction viewing.
- **Surface Elevation Steps:** Structured via `#151922` (cards, containers, modals), `#1C2230` (input fields, nested modules, inactive segments), and `#232A3B` (hover states, active pressed states).
- **Separators & Delimiters:** `#2A3140` handles standard structural divides; `#384257` is strictly reserved for selective top-edge inner borders and active hover outlines.
- **Action & Brand (`#E23744` / `#FF4D5A`):** Direct transactional intent, critical CTAs, active selections, and brand resonance.
- **AI Intelligence Channel (`#2DD4BF`):** Reserved exclusively for machine-learning states, dynamic match percentages, algorithmic explanations, and predictive modes. Backed by `#0F2D2A` and `#133E38` for soft contextual highlights.
- **Warning & Fallback Channel (`#FB923C`):** Denotes cached queries, standard fallback sorting (non-AI), or incomplete preference alerts. Paired with `#3B2314`.
- **Typographic Tiers:** `#F3F5F8` (Primary/Headlines), `#9AA3B2` (Secondary details, metadata), and `#64748B` (Inactive states, placeholders, subtle timestamps).
- **Background Ambiance:** Two fixed radial gradient nodes anchor the page: a warm 12% opacity red halo (`#E23744`) pinned top-left, and a crisp 8% opacity teal node (`#2DD4BF`) pinned bottom-right, both with 640px diffusion radii.

## Typography

Typographic structure balances geometric authority with systematic legibility. **Sora** brings a contemporary, technical edge to branding, card titles, and key metrics. **Inter** drives all data intake, rationales, culinary descriptions, and interactive labels.

- Treat `label-sm` with uppercase transforms when applied to mode badges, system states, or category markers.
- Never use font weights below `400` in dark environments to preserve contrast and prevent raster thinning.
- Maintain a minimum contrast ratio of 4.5:1 for all regular body text, reserving `#64748B` strictly for non-critical metadata and disabled form indicators.

## Layout & Spacing

The layout model runs on a 12-column fluid grid on desktop (`>= 1024px`), an 8-column grid on tablet (`768px - 1023px`), and a 4-column layout on mobile (`< 768px`). The global wrapper maxes out at `1280px` to guarantee concise scanning times across wide viewports.

- **Component Gutters:** Utilize `gutter` (24px desktop, 16px mobile) to maintain adequate optical breathing room between recommendation cards and analytical panes.
- **Vertical Rhythm:** Strict increments of 8px (0.5rem) govern element placement. Input controls and recommendation cards use `space-md` internally, scaling to `space-lg` for outer container pads.
- **Reflow Rules:** Filters and search preference forms pin as a sticky left sidebar (span 4) on desktop, collapsing to an overlay sheet or horizontal scroll rail on mobile devices.

## Elevation & Depth

Depth is defined primarily through **tonal planes** and **micro-borders** rather than heavy drop shadows:

- **Level 0 (Canvas):** `#0B0D12` background.
- **Level 1 (Card/Container Base):** `#151922` surface framed with a 1px solid border of `#2A3140`. 
- **Level 2 (Active/Floating Panels):** `#1C2230` background, a 1px border of `#384257`, accompanied by an ambient dark drop shadow: `0 12px 32px -8px rgba(0, 0, 0, 0.6)`.
- **Level 3 (AI Accent Glow):** Reserved for active recommendation cards or AI-driven highlights. Cards gain an inner border glow via `inset 0 0 0 1px rgba(45, 212, 191, 0.25)` and a subtle outer atmospheric diffusion: `0 8px 24px -4px rgba(45, 212, 191, 0.12)`.
- **Focus Rings:** Distinct, non-blurring 2px solid rings with 2px offset: `#2DD4BF` for algorithmic filters, `#E23744` for primary actions.

## Shapes

The design system enforces architectural discipline through moderate, consistent corner treatments:
- **Cards, Modals, and Main Field Wrappers:** Fixed at `rounded-lg` (12px to 14px max) to yield a clean, grounded silhouette.
- **Controls & Buttons:** Match the 12px card curve on larger inputs (`rounded-lg`), transitioning to 8px (`rounded-md`) for compact secondary buttons.
- **Tags, Pills, and Meta Indicators:** Locked to 8px (`rounded-md`) or full circular rounds for circular icon buttons. Full pills (`rounded-full`) are applied exclusively to status indicator badges and match percentages.

## Components

### AppShell Header
- **Container:** Fixed top layout, `#0B0D12` background at 85% opacity with `backdrop-filter: blur(12px)`. Bottom border: 1px solid `#2A3140`.
- **Branding:** Zomato wordmark in high-contrast `#F3F5F8` paired with an adjoining uppercase `code-sm` badge: `AI RECOMMENDER` set in `#2DD4BF` over `#0F2D2A`.
- **Status Chip:** Right-aligned node featuring an active pulsing green dot (`#2DD4BF`), declaring system model readiness (`Models Synced`).

### Form Fields & Inputs
- **Base Style:** Fill of `#1C2230`, 1px solid `#2A3140`, height `48px`, `rounded-lg`. Typography is `body-md` in `#F3F5F8`.
- **Interaction:** Hover transitions border to `#384257`. Focused state introduces a 2px outline in `#2DD4BF` with no canvas shift.
- **Labels & Hints:** Labels sit directly above fields in `label-sm` (`#9AA3B2`). Validation or supplementary tips render beneath in `body-sm` (`#64748B`).

### Status Badges & Mode Switchers
- **AI Mode Badge:** Background `#0F2D2A`, border 1px solid `rgba(45, 212, 191, 0.4)`, text `#2DD4BF`. Displays a small sparkle glyph followed by "Ranked by AI".
- **Fallback / Standard Badge:** Background `#3B2314`, border 1px solid `rgba(251, 146, 60, 0.3)`, text `#FB923C`. Label: "Sorted by Rating".

### Restaurant Recommendation Card
- **Structure:** Surface `#151922`, border 1px solid `#2A3140`, `rounded-lg`, internal padding of `space-lg`.
- **Header Row:** Displays Rank Badge (solid `#1C2230` pill with bold white rank index) adjacent to restaurant title (`headline-md`). Right side anchors the Rating Pill (Emerald `#10B981` background for 4.0+ scores).
- **Meta Row:** Inline horizontal flex of cost tier (`$$$`), proximity distance, and cuisine tags (styled as `#1C2230` fills with `#9AA3B2` text).
- **AI Rationale Container:** A dedicated nested callout directly embedded within the card. Background `#0F2D2A`, left border 2px solid `#2DD4BF`, padding `space-sm` `space-md`. Typography is `body-sm` with text `#F3F5F8`. Emphasizes *why* this spot was chosen based on prompt criteria.

### Buttons & CTAs
- **Primary:** Background `#E23744`, hover `#FF4D5A`, text `#FFFFFF`, font `label-md`, `rounded-lg`, height `44px`. Fast ease-in transition (`150ms`).
- **Secondary (AI Trigger):** Background `#2DD4BF`, hover `#5EEAD4`, text `#0B0D12` (high-contrast black text on bright cyan-teal).
- **Ghost / Neutral:** Surface transparent, border 1px solid `#2A3140`, text `#F3F5F8`, hover background `#1C2230`.

### System States
- **Loading Skeleton:** Shimmering placeholders using a CSS linear gradient traversing `#151922` through `#232A3B` and back. Rationale blocks and card banners pulse in synchronized cadence.
- **Empty State:** Centered layout on `#0B0D12`. Subtle dashed `#2A3140` enclosure containing an icon avatar, title in `headline-md`, and a row of suggested prompt chips (e.g., "Late night spicy ramen", "Quiet cafes with Wi-Fi") using `#1C2230` fills with hover borders in `#384257`.
- **Error Alert:** Box container styled with `#3B2314` base, 1px border `#FB923C`, and inline retry action link.