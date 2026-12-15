# DESIGN.md — SAARTHI

Structure: Part 1 is the user's original design.md (verbatim). Part 2 is the SAARTHI Addendum (Build Book Section 10, verbatim). The original stays authoritative for palette, Lexend, card structure, spacing and button style; the Addendum adapts it to emergency operations and resolves conflicts.

---

## Part 1 — Original design.md

**Status: NOT RECEIVED.** Only "SAARTHI — Build Book for Emergent.pdf" was attached to this job; no separate design.md file was provided. This part will be filled with the file's exact contents when it is supplied. Until then, the Build Book records the following facts about it (Assumption A1 and Addendum 10.1):

- It is a healthcare/telemedicine mobile design system: pastel cards, Lexend, black pill CTA.
- Tokens it defines (as quoted in Addendum 10.1): ink #080808, white #FFFFFF, muted #777777, line #EAEAEA, peach #F1D9BB, mint #BCECD2, lavender #E7CCF3, sky #CAE7F2, brand backdrop #F7E9FC; font Lexend; radii 12 / 20 / 28 / 999; 4px spacing base.
- Positions it takes that the Addendum resolves: pill buttons and status pills; mint = positive states; no dense tables; display headline 30–34px; mobile-first bottom nav; doctor photography; no saturated/alert colour; wellness metric cards; pastel on every card.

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
