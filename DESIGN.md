# DESIGN.md — SAARTHI

Structure: Part 1 is the user's original design.md (verbatim). Part 2 is the SAARTHI Addendum (Build Book Section 10, verbatim). The original stays authoritative for palette, Lexend, card structure, spacing and button style; the Addendum adapts it to emergency operations and resolves conflicts.

---

## Part 1 — Original design.md

Source: user upload "design (1).md". Copied verbatim between the BEGIN/END markers below.

<!-- BEGIN ORIGINAL design.md -->
# Design System — Healthcare & Telemedicine Mobile App

## 1. Product direction

A calm, friendly healthcare companion for tracking personal wellness, managing doctor appointments, and getting started with telemedicine services.

The visual direction is **soft, minimal, reassuring, and approachable**. Use generous whitespace, rounded surfaces, pastel color blocks, restrained black typography, and clear information hierarchy. The interface should feel medically trustworthy without looking clinical or intimidating.

### Core experience areas
1. **Health dashboard** — a personalized overview of health indicators and activity.
2. **Appointments** — upcoming bookings, payment status, and recent visit history.
3. **Welcome / onboarding** — a human, doctor-led introduction to the service and a clear start action.

The reference screens show these three areas. Additional product flows should follow the same visual language rather than introducing a new style.

---

## 2. Design principles

- **Calm over clinical:** use warm pastels and soft contrast rather than saturated medical blues.
- **Clarity first:** health values, appointment dates, times, and actions must be easy to scan.
- **Friendly but credible:** combine approachable shapes and color with precise labels and restrained typography.
- **Cards as structure:** group related information into distinct rounded cards.
- **Action hierarchy:** use a strong dark primary action and quieter secondary controls.
- **Mobile-first:** optimize for one-handed use and narrow phone screens.

---

## 3. Color system

The reference branding panel provides four pastel swatches. Treat these as the core palette.

| Token | Hex | Intended use |
|---|---|---|
| `color-peach` | `#F1D9BB` | Calories and secondary wellness metrics; warm highlight |
| `color-mint` | `#BCECD2` | Health overview, weight, activity, positive states |
| `color-lavender` | `#E7CCF3` | Heart rate, appointment emphasis, brand backdrop |
| `color-sky` | `#CAE7F2` | Water, informational cards, supporting callouts |
| `color-ink` | `#080808` | Primary text, icons, filled primary buttons |
| `color-white` | `#FFFFFF` | Main card and screen surfaces |
| `color-muted` | `#777777` | Secondary labels and supporting text |
| `color-line` | `#EAEAEA` | Subtle dividers and borders |
| `color-brand-backdrop` | `#F7E9FC` | Pale lavender promotional / presentation background |

### Color usage rules
- Use pastel colors as **large, low-intensity card surfaces**, not as small high-saturation accents.
- Keep text on pastel surfaces dark for legibility.
- Use black or near-black for the primary CTA, matching the reference.
- Do not use the pastel palette as a reason to make every component colorful. Preserve white space.
- Avoid gradients, neon colors, and heavy shadows unless a future screen has a clear functional need.

---

## 4. Typography

### Typeface
- **Primary typeface: Lexend**
- Use Lexend consistently across headings, body copy, labels, and buttons.
- Use a clean system sans-serif fallback if Lexend is unavailable.

### Type hierarchy

| Style | Suggested size | Weight | Usage |
|---|---:|---|---|
| Display / hero | 30–34 px | Bold | Onboarding headline |
| Screen title | 22–26 px | Semi-bold / Bold | Main page headings |
| Section heading | 16–18 px | Semi-bold | “Health metrics”, “Upcoming”, “Recent” |
| Metric value | 22–28 px | Medium / Semi-bold | Weight, heart rate, calories |
| Body | 14–16 px | Regular | Descriptions and supporting information |
| Label | 12–14 px | Medium | Metric names, doctor specialty, status |
| Caption | 10–12 px | Regular | Small metadata and helper labels |

These sizes are implementation guidance; preserve the visual hierarchy if the platform uses a different scale.

### Typography rules
- Prefer short, sentence-case labels.
- Use bold sparingly for values and key headings.
- Avoid long all-caps text.
- Keep supporting copy readable and comfortably spaced.

---

## 5. Shape, spacing, and elevation

### Shape language
- Use rounded cards and pill-shaped action buttons.
- Cards should have visibly soft corners; use a consistent radius system.
- Use circular icon containers for compact metric and utility icons.
- Use rounded profile images and doctor portraits.

### Suggested radius tokens
- `radius-small`: 12 px — compact chips and small controls.
- `radius-card`: 18–22 px — metric and appointment cards.
- `radius-large`: 26–30 px — large feature panels and onboarding surfaces.
- `radius-pill`: 999 px — primary buttons and status pills.

### Spacing
Use a consistent 4 px base spacing scale:
- 4 px: icon-to-label micro spacing.
- 8 px: compact internal spacing.
- 12–16 px: related content groups.
- 20–24 px: card padding and section spacing.
- 28–32 px: major section separation.

### Elevation
- Prefer subtle separation through background color and whitespace.
- Use only a very soft shadow where a card needs to lift from the page.
- Avoid dark, wide, or high-opacity shadows.

---

## 6. Screen specifications

### A. Health dashboard

**Purpose:** Give the user an at-a-glance view of their wellness indicators and recent activity.

#### Structure
1. Top status area and compact profile row.
2. Greeting / user identity with a small profile image and age metadata.
3. “Health metrics” section heading with a secondary “View all” action.
4. Main weight card.
5. Compact metric-card grid.
6. Activity summary and weekly progress indicators.
7. Bottom navigation.

#### Main weight card
- Use a wide mint-green card.
- Show the metric label and a small camera or measurement icon.
- Place the current value prominently toward the right.
- Add a simple line chart to show a trend.
- Keep chart lines thin and unobtrusive; the trend should support the value, not dominate it.

#### Supporting metric cards
Use a compact two-column grid where screen width allows:
- Heart rate — lavender surface, heart icon, bpm value, and a simple pulse-style visual.
- Water — sky-blue surface, droplet icon, cups / intake value.
- Calories — peach surface, simple energy icon, kcal value.
- Activity — mint surface, activity label, streak or weekly progress indicators.

Each card should contain:
- A small icon inside a subtle circular or rounded container.
- A short metric label.
- One prominent value with its unit.
- Optional small trend / progress graphic.

#### Navigation
The reference shows a five-item bottom navigation with icons. Use icon-led destinations with a clear selected state. Keep labels optional if space is constrained, but provide accessible names.

---

### B. Appointments screen

**Purpose:** Make upcoming and past appointments easy to review, with payment status and next actions visible.

#### Structure
1. Screen header: “Appointments”.
2. Header utility control (such as overflow / more options).
3. “Upcoming” section with a “View all” action.
4. Featured upcoming appointment card.
5. “Recent” section with a compact list of past appointments.
6. Optional promotional / check-up callout below the recent list.

#### Upcoming appointment card
- Use a lavender background to distinguish the next appointment.
- Include doctor avatar, doctor name, and specialty.
- Display appointment date and time clearly.
- Show payment status as a small text label or chip.
- Include a full-width dark primary action for payment when payment is pending.
- Keep the card information order consistent: doctor → specialty → date/time → status → action.

#### Recent appointment list
- Use white or very pale neutral row surfaces.
- Each row contains a doctor thumbnail, doctor name, specialty, date, and time.
- Use compact separators or subtle spacing rather than heavy borders.
- Maintain consistent alignment across all rows.

#### Check-up callout
The reference includes a light-blue promotional card inviting the user to get a check-up. Keep this optional and secondary:
- Short heading.
- One-line supporting message.
- Small arrow / forward action.
- Avoid making the promotion visually stronger than the appointment information.

---

### C. Welcome / onboarding screen

**Purpose:** Introduce the app and help a new user begin.

#### Structure
1. Large doctor photograph near the top.
2. Bold, short headline: “Your Health, Under Control”.
3. Supporting copy describing the core value: booking appointments, tracking health, and receiving recommendations in one place.
4. Full-width dark “Get started” CTA.

#### Visual treatment
- Use a pale mint or warm neutral background.
- Keep the doctor image prominent and human-centered.
- Use a large, high-contrast headline.
- Keep the supporting copy concise and readable.
- The CTA should be a black pill-shaped button with white text.

#### Image direction
Use a professional, friendly healthcare practitioner portrait. The reference shows a smiling male doctor wearing a white coat and stethoscope against a clean, bright clinical background. Keep photography natural and reassuring; avoid overly staged or dramatic medical imagery.

---

## 7. Reusable components

### Metric card
- Pastel background variant.
- Icon + metric label.
- Large value and unit.
- Optional sparkline, pulse graphic, or progress indicator.
- Consistent padding and rounded corners.

### Appointment feature card
- Lavender background.
- Doctor avatar and details.
- Date and time.
- Payment / booking status.
- Contextual primary action.

### Appointment list row
- Doctor thumbnail.
- Name and specialty.
- Date and time aligned consistently.
- Minimal divider or row spacing.

### Primary button
- Near-black fill.
- White, medium-weight label.
- Pill radius.
- Comfortable touch height (target at least 48 px).
- Clear pressed, disabled, and loading states.

### Icon button
- Circular or rounded-square hit area.
- Simple monochrome icon.
- Accessible label.
- Adequate touch target even when the visible icon is small.

### Section header
- Left-aligned title.
- Optional right-aligned “View all” link.
- Consistent vertical spacing before the content below.

### Status label
- Compact, readable text or a soft chip.
- Do not rely on color alone to communicate payment or booking status.

---

## 8. Iconography and imagery

- Use simple, lightweight line icons.
- Keep icon stroke weight consistent.
- Use familiar symbols for heart rate, water, calories, activity, search, notifications, profile, and navigation.
- Use real profile / doctor imagery in circular crops.
- Keep image treatment clean, bright, and natural.
- Avoid decorative illustrations that compete with health data.

---

## 9. Layout and responsive behavior

### Mobile
- Design primarily for a single-column phone viewport.
- Use horizontal page padding of approximately 16–20 px.
- Keep metric cards in a two-column grid when each card remains readable; otherwise stack them.
- Use full-width primary actions.
- Keep bottom navigation fixed to the safe area where appropriate.
- Ensure scroll content is not obscured by bottom navigation.

### Tablet / larger screens
- Preserve the same hierarchy and card styling.
- Increase outer margins rather than stretching cards excessively.
- Use a centered content column with a sensible maximum width.
- Allow metric cards to form a wider grid while keeping appointment content readable.

### General
- Respect device safe areas.
- Avoid horizontal scrolling.
- Keep important values and actions visible without requiring excessive scrolling.

---

## 10. Accessibility and interaction states

- Maintain strong text contrast against all pastel surfaces.
- Do not communicate status using color alone; include text such as “Paid” or “Not paid”.
- Provide accessible names for icon-only controls.
- Use touch targets of at least 44–48 px.
- Support dynamic text sizing without clipping key values.
- Provide visible focus states for keyboard navigation.
- Include loading, empty, error, disabled, and success states for data-driven components.
- For charts, provide a text equivalent or accessible summary of the trend.

---

## 11. Content and data presentation

- Use clear units beside all health values (kg, bpm, cups, kcal).
- Format dates and times consistently within the same locale.
- Distinguish upcoming appointments from recent history through section labels and card treatment.
- Make pending payment status explicit.
- Avoid presenting health data as a diagnosis. The dashboard should communicate tracked indicators, not imply clinical interpretation.

---

## 12. Do / Don’t

### Do
- Use Lexend and a clear typographic hierarchy.
- Use the four pastel brand colors as soft card surfaces.
- Keep cards rounded, spacious, and easy to scan.
- Make key health values and appointment actions prominent.
- Use concise, reassuring copy.
- Keep primary actions dark and high contrast.

### Don’t
- Introduce neon or highly saturated colors.
- Use dense tables or crowded dashboard layouts.
- Add heavy shadows, gradients, or excessive borders.
- Make every card the same color.
- Hide appointment status or key health units.
- Use tiny touch targets or icon-only actions without accessible labels.
- Add unsupported medical claims or diagnostic interpretations.

---

## 13. Reference interpretation and implementation notes

This specification is based on the supplied Dribbble screenshots showing:
- A personalized health dashboard with weight, heart rate, water, calories, and activity cards.
- An appointments page with an upcoming appointment, payment action, and recent appointment list.
- A doctor-led welcome screen with a “Get started” CTA.
- A Lexend type specimen and four pastel color swatches.

The exact spacing, component dimensions, and several small UI details are not fully measurable from the screenshots. Values described as “suggested” are implementation guidance, not claims about the original design file. Preserve the visual direction and information hierarchy when adapting the design to the actual product requirements.
<!-- END ORIGINAL design.md -->

---

## Part 2 — SAARTHI Addendum (Build Book Section 10)

### 10. Visual specification: DESIGN.md addendum
This section is the SAARTHI Addendum. In Prompt 01 you attach your original design.md and paste this section below it. Emergent saves both into one DESIGN.md. Your original file stays authoritative for palette, Lexend, card structure, spacing and button style. This addendum only adapts it to an emergency-operations tool and resolves conflicts with the master safety brief.

### 10.1 Tokens taken directly from your design.md

| Token | Value | SAARTHI use |
|---|---|---|
| --color-ink | #080808 | Text, primary button fill, ESCALATE and ABSTAIN emphasis |
| --color-white | #FFFFFF | Main surfaces |
| --color-muted | #777777 | Secondary text 18px and larger only |
| --color-line | #EAEAEA | Dividers |
| --color-peach | #F1D9BB | Expired, warnings, delayed |
| --color-mint | #BCECD2 | Neutral informational surfaces only: route/ETA card, simulation metrics. Never on hospital evidence |
| --color-lavender | #E7CCF3 | Current authorised destination card, featured incident |
| --color-sky | #CAE7F2 | Reported, supporting callouts |
| --color-brand-backdrop | #F7E9FC | Login and empty-state backdrop |
| Font | Lexend | All text; system sans fallback |
| Radii | 12 / 20 / 28 / 999 | small / card / large / pill |
| Spacing | 4px base | As specified |

One derived token: --color-muted-strong: #5F5F5F for small secondary text, because #777777 on white is borderline for 4.5:1. Verify all text and pastel pairs with a contrast checker.

### 10.2 Conflicts and resolutions

| # | Design.md says | Master brief says | Resolution (overrule if you wish) |
|---|---|---|---|
| C1 | Pill buttons and status pills | Avoid unnecessary pills | Pill radius for primary buttons only. Evidence and status labels use the 12px small radius |
| C2 | Mint = positive states | No green implying hospital readiness | Mint never marks a hospital. Used for route/ETA and simulation panels only |
| C3 | No dense tables, calm look | Compact operational layouts | Cards are the structure. Compact rows inside cards are allowed. Tables only on Evaluation Dashboard and Audit, with proper headers |
| C4 | Display headline 30–34px | No oversized headings | Screen title max 26px. No display style |
| C5 | Mobile-first, bottom nav | Dispatcher console is desktop work | Ambulance Status and Hospital Portal are mobile-first with bottom nav. Dispatcher screens use a left side rail and a centered content area up to a wide max width |
| C6 | Doctor photography | Synthetic identities only | Initials avatars. No photographs |
| C7 | No saturated colours, no alert colour | Clear critical states | Critical states use ink-filled labels with white text, not red |
| C8 | Wellness metric cards (weight, water, calories) | Operational content | Only the visual language is reused. Metric card anatomy hosts ETA, evidence age, verification count |
| C9 | Pastel on every card | Avoid decoration | Colour carries meaning only. Default card is white. Not every card gets a colour |

### 10.3 Evidence label mapping
Every label has text, a glyph and a fill. Colour is never the only signal.

| State | Label text | Glyph | Fill and border |
|---|---|---|---|
| UNKNOWN | Unknown | ? | White, dashed 1px ink border |
| REPORTED | Reported (unverified) | i | Sky |
| ACKNOWLEDGED | Acknowledged · limits shown | check in outline | Lavender, 1px ink border |
| EXPIRED | Expired | clock | Peach |
| CONFLICTING | Conflicting | two arrows | Peach, 2px ink border |
| REVOKED | Revoked | slash | Ink fill, white text |
| CACHED | Cached · age shown | box | White, dotted border |

Escalate and Abstain outputs also use ink fill with white text and a text prefix.

### 10.4 Components
Reuse: Metric card (icon container, label, value+unit, optional sparkline), Feature card (lavender, for current destination), List row, Primary button (ink, pill, 48px target, pressed/disabled/loading), Section header with "View all", Status label, Icon button with accessible name. Every data component needs loading, empty, error, disabled and success states. Visible focus ring in ink. Charts need a text summary. Soft shadow only where a card must lift. No gradients, glass, blobs or decorative illustration.

### 10.5 Demo banner
Full-width ink bar at the top of every screen: "DEMONSTRATION MODE — synthetic data. Not clinically validated. Not for operational emergency use." It cannot be dismissed.

---

## Part 3 — Implementation record (Step 02)
Not part of either source document; records what was built and measured.
- All hex values in `frontend/src/styles/tokens.css` match Part 1 §3 and Part 2 §10.1 exactly.
- Contrast results (full table in TEST_REPORT.md): every text/fill pair in use passes 4.5:1. `--color-muted` #777777 on white measures 4.48:1, so it fails for normal text; it is used only at 18px and larger, and small secondary text uses `--color-muted-strong` #5F5F5F (6.39:1). No pastel was darkened.
- Greyscale note for review: EXPIRED (peach) and REPORTED (sky) look like similar light-grey fills without borders in greyscale. They stay distinguishable by label text and glyph, as 10.3 requires, but not by fill alone.
- Step 03 change (user-approved): REPORTED now has a thin 1px `--color-muted-strong` border, so it no longer matches EXPIRED (no border) in greyscale. This overrides the fill-only "Sky" entry in 10.3.
