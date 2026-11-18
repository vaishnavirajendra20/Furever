# UI / UX SPECIFICATION

**Status:** Specification only. No interface has been built.
**Created:** 2026-08-28
**Version:** 1.0
**Companion to:** `PROJECT_PLAN.md` (which part builds what) and `PROJECT_STATE.md` (what exists now)

The older triage/private-pet references in this historical specification do not override
the current registry-only navigation. The active UI is the Find → Identify → Register →
Care passport journey described in `PROJECT_PLAN.md` Parts 6, 17, and 20–21.

> This file is the design source of truth. When any part of the roadmap builds UI, it builds it
> to this specification. If a design decision changes during development, **update this file**
> rather than letting the code silently diverge.

---

## 1. DESIGN PRINCIPLES

1. **Light mode is the primary experience.** Dark mode is fully supported but is the secondary case. The app opens in light mode by default regardless of the operating system's preference (see §3.1 — this is a deliberate decision, not an oversight).
2. **Simple and clean.** One task visible at a time. Generous whitespace. No dashboard density, no sidebars, no decorative illustration. The photo of the dog is the most visually interesting thing on the screen and everything else stays out of its way.
3. **One centred column.** A single narrow content column on every screen. This works identically on desktop and phone, which removes an entire class of responsive-layout work.
4. **Calm, not clinical, and never alarming — until it needs to be.** The default palette is quiet and neutral. Urgency colour is reserved exclusively for the triage result, so that when red appears it actually means something.
5. **Always show what the system did.** Overlays, confidence numbers, and cited evidence. The user should never be asked to trust an unexplained answer.
6. **Never overstate certainty.** No UI copy anywhere asserts a definitive breed or a diagnosis. See §7.

---

## 2. CORE USER FLOW (v1)

This is the flow to build toward. It is deliberately short.

```text
   ┌─────────────────────┐
   │  1. UPLOAD          │   Big upload button / drop zone. Nothing else on screen.
   └──────────┬──────────┘
              │  user picks a file
              ▼
   ┌─────────────────────┐
   │  2. PREVIEW+CONFIRM │   Shows the chosen image large.
   │                     │   "Is this the photo you want to analyse?"
   │                     │   [ Analyse this photo ]   [ Choose a different photo ]
   └──────────┬──────────┘
              │  user confirms
              ▼
   ┌─────────────────────┐
   │  3. ANALYSING       │   Progress through the pipeline stages.
   └──────────┬──────────┘
              │
      ┌───────┴────────┐
      ▼                ▼
┌───────────┐   ┌─────────────┐
│ 4a. RESULT│   │ 4b. REJECTED│   Image unusable / no dog / not a dog.
│           │   │             │   Says exactly why + [ Try another photo ]
└───────────┘   └─────────────┘
```

**Steps 1, 2 and 4b exist from Part 2.** Step 3's progress detail and step 4a's content grow as
Parts 3, 4 and 6 land. Steps beyond this (verification detail, the triage conversation, clinic
list) are appended to the results screen from Part 8 onward — they do not replace this flow.

### 2.1 Why the confirm step is worth keeping

It is one extra click, and it earns its place: the analysis takes several seconds of GPU time, and
users routinely pick the wrong photo from a camera roll. Confirming before spending that time is
cheaper than cancelling and restarting. It is also the natural place to later add "use a different
photo of the same dog" for multi-image analysis (§12 of the roadmap).

### 2.2 Where the quality gate fits

Part 2's quality gate runs **after** confirm, at the start of analysis — not on the preview
screen. Rationale: checking before confirm would make the preview screen slow and would reject
photos the user has not yet committed to. A rejection lands on screen **4b** with a specific,
actionable reason ("this photo is too blurry to analyse — try again with the dog holding still,
in better light"), never a generic error.

The roadmap allows a `degraded` state as well as a hard reject. Degraded photos proceed to the
results screen with a visible warning banner rather than being turned away.

---

## 3. THEMING

### 3.1 Light and dark

- **Default: light.** On first visit the app is in light mode even if the OS reports a dark preference. The user's stated preference is that light is the primary experience, and honouring `prefers-color-scheme` on first load would contradict that for a large share of visitors.
- **A visible toggle** in the header switches to dark. Icon-only (sun/moon), with an accessible label.
- **The choice persists** in `localStorage` and survives reload. Wrap the read/write in try/catch — private windows and blocked site data will throw.
- Implement as CSS custom properties on `:root`, overridden under `[data-theme="dark"]`. Every colour is defined in the light block; the dark block only re-points the tokens. No colour gets its only definition inside the dark block.

### 3.2 Palette

Starting point, not a mandate — adjust once real screens exist. The constraint that matters is
contrast, not the exact hues.

**Light (primary)**

| Token | Value | Use |
|---|---|---|
| `--bg` | `#FFFFFF` | Page background |
| `--surface` | `#F7F8F8` | Cards, drop zone, inset panels |
| `--border` | `#E4E6E8` | Hairlines, card edges |
| `--text` | `#1A1D1F` | Primary text |
| `--text-muted` | `#6B7280` | Secondary text, captions, help |
| `--accent` | `#0F766E` | Primary buttons, links, focus rings |
| `--accent-hover` | `#0B5F58` | Hover/active |
| `--accent-soft` | `#E6F2F1` | Accent-tinted backgrounds |

**Dark (secondary)**

| Token | Value |
|---|---|
| `--bg` | `#121415` |
| `--surface` | `#1A1D1F` |
| `--border` | `#2B2F31` |
| `--text` | `#ECEDEE` |
| `--text-muted` | `#9BA1A6` |
| `--accent` | `#2DD4BF` |
| `--accent-hover` | `#5EEAD4` |
| `--accent-soft` | `#12312E` |

A deep teal accent is chosen over blue or green: it reads as calm and trustworthy without being
either corporate-blue or the "everything is fine" green that would undercut the urgency colours
below.

### 3.3 Urgency colours — reserved, and never colour-alone

These appear **only** on the triage result from Part 9. Nothing else in the app may use them.

| Level | Light | Dark | Required accompanying signal |
|---|---|---|---|
| `EMERGENCY_NOW` | `#DC2626` | `#F87171` | Alert icon + the words "Emergency — go now" |
| `URGENT_24H` | `#EA580C` | `#FB923C` | Icon + "Urgent — within 24 hours" |
| `SOON_ROUTINE` | `#CA8A04` | `#FACC15` | Icon + "Book a routine appointment" |
| `MONITOR_AT_HOME` | `#059669` | `#34D399` | Icon + "Monitor at home" |

**Colour must never be the only carrier of the urgency signal.** Every level shows an icon and an
explicit text label. This is an accessibility requirement (roughly 1 in 12 men have some form of
colour vision deficiency) and, given that this signal can concern an animal's health, it is a
safety requirement too.

---

## 4. TYPE, SPACING, SHAPE

- **Type:** system font stack (`-apple-system, "Segoe UI", Roboto, sans-serif`). No webfont in v1 — it is one less thing to load and the system stack looks correct on every platform. If a font is added later, use Google Fonts with a real fallback stack.
- **Scale:** 13 / 15 / 17 / 22 / 28 px. Body is 15–17 px. Line height 1.55 for body, 1.25 for headings.
- **Weights:** 400 body, 500 UI labels, 600 headings. Nothing heavier.
- **Spacing:** a 4 px base unit; use 8 / 12 / 16 / 24 / 32 / 48. Be generous — whitespace is doing most of the "clean" work.
- **Radius:** 8 px for buttons and inputs, 12 px for cards, 16 px for the upload drop zone.
- **Shadows:** almost none. A single very soft shadow on the primary card in light mode; in dark mode use a border instead, since shadows are invisible on dark backgrounds.
- **Content width:** `max-width: 640px`, centred, with 16 px side padding on small screens.

---

## 5. SCREEN SPECIFICATIONS (v1)

### 5.1 Header (all screens)

Minimal: app name on the left, theme toggle on the right, hairline border beneath. Sticky is
unnecessary at this content length.

**Updated 2026-09-09:** a "Health conversation" link now sits beside the theme toggle,
since Part 9's triage conversation is reachable as its own standalone page (`/triage`)
rather than only appended to a finished results screen - Track B is developed ahead of
Track A's remaining parts, against a chosen mock breed result (PROJECT_STATE.md section
3.4). This is provisional: once Part 11 joins the tracks for real, the conversation moves
to being reached from the results screen per §5.5 item 5, and this header link can retire.

### 5.2 Screen 1 — Upload

- A single large drop zone: dashed border, `--surface` background, generous height (roughly 280 px on desktop).
- Inside: a small icon, the primary button **"Upload a photo"**, and beneath it in muted text "or drag and drop — JPG, PNG, HEIC, up to 15 MB".
- Clicking anywhere in the zone opens the file picker, not just the button.
- Drag-over state: accent border and `--accent-soft` background.
- Below the zone, in muted text: one short line on what the app does, and the disclaimer link.
- **Nothing else on this screen.** No feature list, no hero copy.

On mobile, the same zone triggers the camera/photo picker natively — no separate "take a photo"
button is needed.

### 5.3 Screen 2 — Preview & confirm

- The chosen image displayed large, `object-fit: contain`, on a `--surface` background, max height around 60vh so the buttons stay visible without scrolling.
- Heading: **"Is this the photo you want to analyse?"**
- Muted hint beneath: "A clear, side-on photo of the whole dog works best."
- Two actions, in this order: primary **"Analyse this photo"**, secondary **"Choose a different photo"**.
- Client-side downscale of very large images happens here, before upload, invisibly.

### 5.4 Screen 3 — Analysing

- The image stays on screen, dimmed slightly, so the user keeps context.
- **A scan sweeps down the photo**: a soft accent band with a bright leading line, inside corner brackets. It is an affordance and nothing more - it says "this is being examined", it does not encode progress. The stage list beside it is the honest account.
- The sweep loops for as long as the run lasts. It is removed under `prefers-reduced-motion`; the brackets stay, so the frame still reads as something under examination.
- **The screen is held for a minimum of 900 ms.** With both models resident a run takes about a quarter of a second, and the screen flashed past faster than it could be read - the user pressed a button and a result simply appeared. This pads only that case; it never delays a slow analysis, and it never fabricates progress.
- A stage list with per-stage states (pending / running / done), driven by the SSE progress stream from the backend:
  `Checking photo quality → Finding the dog → Separating from background → Measuring features → Identifying breed`
- Each stage shows a tick when complete. **This is not a fake progress bar** — the stages are the real pipeline, and the backend already streams them.
- No cancel button in v1; the pipeline is short enough. Add one if latency measurement in Part 11 says otherwise.

### 5.5 Screen 4a — Result

Built up progressively across parts; the layout is a vertical stack of cards.

1. **The image with overlays** (Part 3, built). One composed image rather than the toggle between original / box / mask / keypoints this spec originally called for. Two reasons, both found in the building: the mask is a pixel array the server already has, so composing it there is one request instead of a client-side reconstruction; and a toggle asks the user to go looking for the reassurance, when the point of the overlay is that they get it without asking. Keypoints in Part 4 will be drawn into the same composed image.
   - The chosen dog: its outline tinted, its box drawn in the accent colour.
   - Any other dog found: a two-tone outline (dark under light, so it reads on any background) and an invisible hit area labelled **"Analyse this one"** on hover or focus. Clicking re-runs the analysis about that dog.
   - A caption states how many dogs were found and which was analysed. **This is the only place the count appears** — it was also emitted as a warning at first, which put the same sentence on screen twice.
   - Served from `GET /analysis/{id}/overlay` with `Cache-Control: no-store`; it lives in the session directory and dies with it.
2. **The breed result** (Part 6):
   - Large: the breed name, then the confidence as a percentage.
   - Wording is **"Closest match"**, never "This is a…". See §7.
   - Beneath: ranked alternatives with their percentages, as a short list with small bars.
   - When the classifier returns `insufficient_evidence`, this card instead reads **"Unable to confidently identify the breed"** with the reason and a **"Try another photo"** action. This is a first-class result state, not an error.
   - A mixed-breed note appears when `possible_mixed_breed` is set.
3. **Verification** (Part 8): the verdict as a small badge — Verified / Provisional / Uncertain — with the plain-language explanation and expandable supporting/conflicting evidence.
4. **Extracted features** (Part 4), collapsed by default: coat, ears, tail, proportions. Unmeasured features are shown as "not measurable from this photo", never omitted silently and never shown as a number.
5. **Continue to the health conversation** (Part 9) — a clear call to action, not automatic. The user may only want the breed.

### 5.6 Screen 4b — Rejected

- The image, dimmed.
- A clear heading naming the problem: "This photo is too blurry" / "No dog found in this photo" / "This looks like a cat".
- One or two lines of specific, actionable guidance.
- Primary action: **"Try another photo"**.
- Tone is helpful, never scolding. This screen will be seen often and it is where users decide whether to persist or leave.

### 5.7 Later screens (specified when their part is reached)

- **Triage conversation** (Part 9): chat column, one question at a time, tappable answer chips plus a free-text field, sticky urgency indicator once determined, emergency banner that appears immediately on a red flag.
- **Clinic list** (Part 10): cards with name, distance, address, emergency badge, call and directions buttons, OSM attribution.

---

## 5.8 Ambient layer, click feedback and the cursor

Three decorative behaviours. None of them may carry meaning: everything the user has to
know is still said in words, because motion and cursors are exactly what assistive
technology and reduced-motion settings remove.

**Background waves** — `components/GradientWaves.tsx`, on the **upload screen only**. A
pale blue field in the bottom 58vh, masked to fade out upwards so it has no visible edge.
Deliberately below the threshold of notice: if you find yourself looking at it, it is too
strong. It does not appear on preview, progress or results, where the photo and the dog's
outline are what the eye should go to.

Written in-house on a 2D canvas rather than taken from a component library. The original
is a continuous WebGL fragment shader, and this machine's GPU is running detection and
segmentation on 6 GB — a permanent shader competing for it is a poor trade for something
the user is not meant to notice. Capped at 30fps, stops when the tab is hidden, draws a
single static frame under `prefers-reduced-motion`.

**It renders outside the content tree, and that is load-bearing.** The node lives in
`<body>` as a sibling of `#root`, owned by `AmbientProvider`; screens portal into it. A
fixed element rendered *inside* `.container` joins that container's stacking context —
`.container` carries `z-index: 1` — and then paints over every static card and paragraph
in it, however low its own z-index is. The first version did exactly that and washed the
page. The fix is not a lower z-index; it is not being in there.

**Click paw print** — `components/ClickPaw.tsx`, wrapping the app. A small paw is left
where the user clicks, holds for most of half a second, then fades. It is drawn in the
accent at ~30% alpha, **lighter than the cursor on purpose**: two paws of equal weight on
screen at once read as a second cursor and the eye goes looking for which one is real.
This is a mark left behind, not a pointer. Each print is rotated a few degrees at random,
because an identical stamp every time reads as a UI element rather than a footprint.

DOM nodes with a CSS animation, not a canvas: the print is a static shape, so there is
nothing to redraw per frame, and the compositor handles it for free. Nodes are created
imperatively — a click must not re-render the application — and removed on `animationend`
with a timeout as a backstop. Not created at all under `prefers-reduced-motion`.

**Paw cursor** — two of them, as tokens. `--cursor-paw` everywhere, `--cursor-paw-active`
on interactive elements, so the pointer affordance survives; text inputs keep the I-beam,
because a paw hides where the caret will land. Hotspot at 4 4, the tip of the upper-left
toe, since that is where the eye reads the point. Every cursor declaration ends `, auto`
or `, pointer`: Safari has never handled SVG cursors reliably and must still get a usable
pointer.

**One palette.** The waves sit at the cyan end of light blue so they read as blue while
harmonising with the teal accent rather than arguing with it, and the paw print *is* the
accent. Every value is a token, defined for both themes, and the canvas reads them back
from the document on a `data-theme` change rather than baking one in at mount.

The one colour outside the palette is `--overlay-subject`, the blue on the detection box
and mask. That is deliberate and functional rather than decorative: it has to stay legible
over an arbitrary photograph, and it must match what the backend paints into the overlay
PNG (`app/cv/crops.py`). Change the two together or not at all.

---

## 6. RESPONSIVE & ACCESSIBILITY

- **Mobile is the primary device.** Most dog photos are taken on a phone. Design at 375 px first and let the single column expand to the 640 px cap on desktop.
- Touch targets at least 44 × 44 px.
- Full keyboard operability; visible focus rings using `--accent` (never `outline: none` without a replacement).
- Semantic HTML: real `<button>`, a real `<input type="file">` behind the styled drop zone, proper heading order.
- Every image overlay has a text equivalent — a screen reader user gets the feature list, not a canvas.
- `aria-live` on the analysing stage list and on result arrival.
- Respect `prefers-reduced-motion`: no transitions beyond opacity when it is set.
- Target WCAG 2.1 AA contrast in **both** themes; verify the dark palette explicitly rather than assuming it inherits compliance.

---

## 7. COPY RULES (binding)

These are correctness requirements, not style preferences. They implement the roadmap's §5.1 and
§5.5 in the interface layer.

- **Never** "This is a Beagle." **Always** "Closest match: Beagle — 68% confidence."
- **Never** "Your dog has X." **Always** "One possible explanation is X." Every explanation is
  framed as a possibility.
- **Never** the word *diagnosis* about the app's own output.
- **Never** advise delaying care when a red flag is active.
- **Never** name a medication with a dose.
- The disclaimer — *this is an AI-assisted support tool, not a substitute for a veterinarian* —
  is visible on the upload screen and repeated in full on any triage result. It is not a footer
  link only.
- Error and rejection copy is specific and actionable. "Something went wrong" is not acceptable
  copy anywhere in this application.

---

## 8. IMPLEMENTATION NOTES

- CSS custom properties for all theming; no hard-coded colours in components.
- Tailwind is the assumed utility layer (per the roadmap), configured to read from the CSS variables so the tokens above stay the single source of truth.
- No component library in v1. The surface area — buttons, a card, a drop zone, a chat bubble — is small enough that a library costs more than it saves and would fight the "simple and clean" goal.
- Build the theme toggle in **Part 1**, with the skeleton. Retrofitting theming across finished components is significantly more work than starting with it.

---

## 9. CHANGE LOG

| Version | Date | Change |
|---|---|---|
| 1.4 | 2026-08-29 | Analysing screen gains a scan sweep with corner brackets, and a 900 ms minimum dwell so it can actually be seen on a warm run. Dimming of the held photo lifted from 0.55 to 0.72. |
| 1.3 | 2026-08-29 | Click spark replaced by a fading paw print, lighter than the cursor. Wave field moved out of the content tree into a body-level node so it sits behind the page instead of over it. Wave hues shifted toward cyan and the print drawn in the accent, so the decoration shares the site palette. |
| 1.2 | 2026-08-29 | Ambient visuals: pale blue wave field on the upload screen, click spark app-wide, paw cursor. New §5.8. All three are decorative, tokenised for both themes, and respect `prefers-reduced-motion`. |
| 1.1 | 2026-08-29 | Part 3. §5.5 item 1 rewritten to match what was built: one server-composed overlay with a subject switcher, not a client-side layer toggle. Result screen gains dog-fills / detection-confidence / outline-quality metrics, and the heading becomes "A dog was found". Rejection copy now names what was seen instead — a cat, a person, an animation. Overlay colours added to `theme.css` as tokens (`--overlay-subject`, `--overlay-alternate`, `--overlay-scrim`); the backend paints the same `--overlay-subject` blue into the PNG, so the two must be changed together. |
| 1.0 | 2026-08-28 | Initial spec: light-primary theming, upload → confirm → result flow, palette, copy rules. |
