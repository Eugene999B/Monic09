# Unified MO9 experience

Design direction: retain the official MONIC 09 logo, adopt one navy/cobalt theme with restrained visual hierarchy, clear actions, accessible contrast and mobile-first task layouts. Public commerce uses product imagery and findability; staff surfaces prioritize accuracy, fast task completion and readable records.

Research applied:
- Baymard homepage and category navigation: https://baymard.com/research-articles/ecommerce-navigation-best-practice — search plus retail/wholesale routes; no rotating hero.
- Baymard product lists and filters: https://baymard.com/research/ecommerce-product-lists and https://baymard.com/research-articles/how-to-design-applied-filters — persistent actual filters and visible active selections, collapsible mobile filter disclosure.
- Shopify merchant visual design: https://shopify.dev/docs/apps/design/visual-design — consistent hierarchy and shared tokens for workspaces.
- GOV.UK password input: https://design-system.service.gov.uk/components/password-input/ — retain visible labels, autocomplete, recovery and password visibility controls.
- WCAG 2.2: https://www.w3.org/TR/WCAG22/ — contrast, keyboard focus, mobile touch targets, reduced motion.

Implementation: new shared CSS and small progressive-enhancement script; revised homepage, marketplace filters, staff sign-in and dashboard; shared shells apply the new styling to customer, staff, reports, sales, inventory, accounting, recovery and settings screens. Existing CSRF, routes, permissions, language switching, payment mode, prices and operational JavaScript are preserved. Staff activation retains the isolated original styles plus limited brand updates. No invented inventory, prices or claims.

Release order: this branch is based on the pending launch-readiness branch. Review the design delta independently; do not merge it into the pending release while its tests are running. Once the launch release is approved, retarget/rebase and rerun CI. Browser and human review required at mobile and desktop sizes, including light/dark, keyboard navigation, staff/market flows and Twi/French. Verify the existing bundled hero image visually. Do not claim full WCAG compliance from smoke tests alone. Older stylesheet layers remain in place pending dependency review to avoid regressions.

Operational refinements: POS search/payment surfaces, retail-specific purchase placeholders, stock history shortcut, settings section navigation, two-step export builder and product/cart/checkout surfaces. Browser smoke coverage also checks homepage search and opening mobile filters; no existing checks removed.
