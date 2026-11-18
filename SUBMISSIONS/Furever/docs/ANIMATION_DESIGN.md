# Motion design for Furever

Research and plan for the existing React/CSS registry, identification, registration,
passport, sign-in and care-assistant flows. This builds on the clay surfaces already in
the project; motion is feedback and orientation, not decoration or medical evidence.

## Research

- [Apple Human Interface Guidelines: Motion](https://developer.apple.com/design/human-interface-guidelines/motion)
  recommends purposeful, brief feedback, avoiding excessive motion and waiting for it.
- [web.dev: High-performance CSS animations](https://web.dev/articles/animations-guide)
  recommends transform and opacity over properties that trigger layout or paint, and
  cautions against applying `will-change` without evidence of a performance problem.
- [MDN: reduced motion](https://developer.mozilla.org/en-US/docs/Web/CSS/Guides/Media_queries/Using_for_accessibility)
  explains respecting the operating-system preference and removing nonessential motion.
- [MDN: Intersection Observer](https://developer.mozilla.org/en-US/docs/Web/API/Intersection_Observer_API)
  describes observing visibility without running repeated scroll-position calculations.

## Chosen animation plan

| Element | Purpose and behavior | Timing / easing | Touch and reduced motion |
| --- | --- | --- | --- |
| Primary/secondary buttons and navigation links | Hover rises 2 px; press compresses slightly; focus outline remains separate | 180 ms hover, 120 ms press, ease-out | No hover requirement on touch; no displacement when reduced |
| Linked registry cards | One small elevation on hover/focus for affordance | 220 ms ease-out | No hover reliance; no displacement when reduced |
| Mobile menu | Reveal open contents and collapse closed contents; state and focus remain accessible | 220 ms ease-out | Same toggle and Escape behavior; immediate in reduced mode |
| Hero and selected major sections/photo groups | A one-time, very short visual settling as each enters the viewport; never hidden before observation | 400 ms ease-out, 6 px maximum | Disabled for reduced motion; no delay, no stagger, no scrolling interference |
| Form inputs | Focus border/color communicates the active field alongside the visible outline | 150 ms ease-out | Same on touch; immediate when reduced |
| Dynamic result, feedback and photo preview | A quick appearance helps connect the result to the action | 260 ms ease-out | Immediate in reduced mode; announcements remain semantic |
| Hero sculpture | Three decorative shapes drift gently within their reserved area | 7–9 s ease-in-out, at most 6 px | Same small movement on mobile; static for reduced motion |

Routes change immediately, with no full-page exit transition or blank screen. The hero
sculpture drifts gently at the user's request, and the old decorative paw effect on every
click is no longer rendered. Standard select controls retain native behavior. Continuous
loading feedback remains only while work is pending; existing accessible status text is
preserved. CSS handles interaction motion; a single cleaned-up observer handles selective
reveals, with no dependency added. Content remains visible if JavaScript or observers fail.
