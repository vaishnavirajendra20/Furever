import { useEffect, type RefObject } from "react";

// Only selected substantial sections settle into view. Elements are always visible:
// the observer enhances them on entry and is never responsible for revealing content.
const REVEAL_TARGETS = [
  ".registry-heading",
  ".registry-tool-hero",
  ".registry-tool-card",
  ".registry-profile-hero",
  ".registry-section",
  ".capture-card",
  ".auth-card",
].join(", ");

export function useSectionReveals(rootRef: RefObject<HTMLElement | null>, route: string) {
  useEffect(() => {
    const root = rootRef.current;
    const preference = window.matchMedia("(prefers-reduced-motion: reduce)");
    if (!root || preference.matches || !("IntersectionObserver" in window)) return;

    const observed = new WeakSet<Element>();
    const observer = new IntersectionObserver((entries) => {
      for (const entry of entries) {
        if (!entry.isIntersecting) continue;
        observer.unobserve(entry.target);
        // Never move a control the user is already focusing.
        if (!entry.target.contains(document.activeElement)) {
          entry.target.classList.add("motion-revealed");
        }
      }
    }, { threshold: 0.05 });

    const observeNew = () => {
      root.querySelectorAll(REVEAL_TARGETS).forEach((element) => {
        if (observed.has(element)) return;
        observed.add(element);
        observer.observe(element);
      });
    };
    observeNew();
    const changes = new MutationObserver(observeNew);
    changes.observe(root, { childList: true, subtree: true });
    return () => {
      changes.disconnect();
      observer.disconnect();
    };
  }, [rootRef, route]);
}
