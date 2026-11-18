import { useEffect, useRef, type ReactNode } from "react";

/**
 * Leaves a small paw print where the user clicks. It fades away after about half a
 * second, like a print on a wet floor.
 *
 * Lighter than the cursor, and deliberately so: two paws of the same weight on screen at
 * once reads as a second cursor and the eye goes looking for which one is real. This is a
 * mark left behind, not a pointer.
 *
 * Built from DOM nodes with a CSS animation rather than a canvas. The print is a static
 * shape, so there is nothing to redraw frame by frame - handing the whole thing to the
 * compositor costs less than a requestAnimationFrame loop and survives a throttled tab.
 * Nodes are created imperatively rather than held in state, because a click should not
 * re-render the application.
 */

export interface ClickPawProps {
  children: ReactNode;
  /** Width of the print, in pixels. */
  size?: number;
  /** How long a print lives before it is gone, in milliseconds. */
  duration?: number;
}

export function ClickPaw({ children, size = 26, duration = 500 }: ClickPawProps) {
  const layerRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    const layer = layerRef.current;
    if (!layer) return;
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;

    function onPointerDown(event: PointerEvent) {
      if (!layer) return;

      const print = document.createElement("span");
      print.className = "paw-print";
      print.style.left = `${event.clientX}px`;
      print.style.top = `${event.clientY}px`;
      print.style.width = `${size}px`;
      print.style.height = `${size}px`;
      print.style.animationDuration = `${duration}ms`;
      // A print that lands at exactly the same angle every time looks stamped. A few
      // degrees either way is enough to read as an animal having stepped there.
      print.style.rotate = `${(Math.random() - 0.5) * 36}deg`;

      // Belt and braces: animationend is the normal path, but a print must never
      // outlive its animation if that event is missed (a backgrounded tab, say).
      const remove = () => print.remove();
      print.addEventListener("animationend", remove, { once: true });
      window.setTimeout(remove, duration + 200);

      layer.appendChild(print);
    }

    window.addEventListener("pointerdown", onPointerDown);
    return () => {
      window.removeEventListener("pointerdown", onPointerDown);
      layer.replaceChildren();
    };
  }, [duration, size]);

  return (
    <>
      {children}
      <div ref={layerRef} className="paw-print-layer" aria-hidden="true" />
    </>
  );
}
