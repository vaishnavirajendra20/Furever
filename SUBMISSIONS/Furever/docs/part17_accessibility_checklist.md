# Part 17 accessibility checklist

## Implemented and verified in source

- [x] Skip-to-main link exists in the authenticated shell.
- [x] Main content has a stable target and can receive focus after navigation.
- [x] Registry journey steps use semantic navigation, ordered lists, and current-step state.
- [x] Upload controls have labels and descriptive help text.
- [x] Loading states expose `aria-busy`; results and errors use live regions.
- [x] Focus moves to a newly rendered identification result.
- [x] Keyboard focus uses a visible, high-contrast outline.
- [x] Buttons are disabled while saving/searching and when required registry code is absent.
- [x] Mobile layouts stack upload cards and keep actions reachable without horizontal scroll.
- [x] Images have meaningful alternative text or are explicitly decorative.

## Manual release checks

- [ ] Complete the capture, identify, and passport flow using keyboard only.
- [ ] Test at 200% zoom and with a screen reader on the target browser.
- [ ] Test a narrow phone viewport in portrait and landscape.
- [ ] Confirm focus remains visible in light and dark themes.
- [ ] Check contrast with the competition browser's accessibility audit.
