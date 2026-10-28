import { useEffect, useRef } from "react";

/**
 * Strands - an animated field of gently undulating vertical strands, used to signal that
 * an AI operation is in progress (symptom assessment, document analysis). Canvas-based so
 * the strands move smoothly without re-rendering React.
 *
 * Colours are read from the theme's CSS custom properties at draw time, so the strands
 * follow the ivory/gold/bronze palette in both light and dark mode. It honours
 * `prefers-reduced-motion` by drawing a single static frame instead of animating.
 *
 * This is a decorative processing indicator, not a microphone visualisation: it does not
 * claim to reflect any real audio level.
 */
export interface StrandsProps {
  /** Number of strands across the width. */
  count?: number;
  /** Animation speed multiplier. */
  speed?: number;
  /** Wave amplitude multiplier. */
  amplitude?: number;
  /** Enable the soft glow. */
  glow?: boolean;
  className?: string;
}

function readColor(name: string, fallback: string): string {
  const value = getComputedStyle(document.documentElement).getPropertyValue(name).trim();
  return value || fallback;
}

export function Strands({
  count = 22,
  speed = 1,
  amplitude = 1,
  glow = true,
  className = "",
}: StrandsProps) {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    let frame = 0;
    let running = true;

    const palette = () => ({
      gold: readColor("--color-gold", "#ceaf67"),
      pale: readColor("--color-palegold", "#f0e4b1"),
      bronze: readColor("--color-bronze", "#987f50"),
      ivory: readColor("--color-ivory", "#f9eed9"),
    });

    const resize = () => {
      const dpr = window.devicePixelRatio || 1;
      const rect = canvas.getBoundingClientRect();
      canvas.width = Math.max(1, Math.floor(rect.width * dpr));
      canvas.height = Math.max(1, Math.floor(rect.height * dpr));
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    };
    resize();

    const draw = (t: number) => {
      const { width, height } = canvas.getBoundingClientRect();
      if (width === 0 || height === 0) return;
      const c = palette();
      ctx.clearRect(0, 0, width, height);

      const spacing = width / count;
      const cols = [c.gold, c.bronze, c.pale, c.ivory, c.gold, c.bronze];

      for (let i = 0; i < count; i += 1) {
        const x = spacing * (i + 0.5);
        const color = cols[i % cols.length];
        const phase = t * 0.0009 * speed + i * 0.55;
        // Each strand is a vertical sine wave whose horizontal offset undulates in time.
        const wobble = Math.sin(phase) * 8 * amplitude;
        const strandWidth = 1 + ((i % 3) + 1) * 0.5;

        ctx.beginPath();
        ctx.lineWidth = strandWidth;
        ctx.strokeStyle = color;
        ctx.globalAlpha = 0.35 + (i % 4) * 0.12;
        if (glow) {
          ctx.shadowColor = color;
          ctx.shadowBlur = 6;
        } else {
          ctx.shadowBlur = 0;
        }

        const segments = 24;
        const stepY = height / segments;
        for (let s = 0; s <= segments; s += 1) {
          const y = s * stepY;
          const sway = Math.sin(phase + (y / height) * Math.PI * 2.4) * wobble;
          const px = x + sway;
          if (s === 0) ctx.moveTo(px, y);
          else ctx.lineTo(px, y);
        }
        ctx.stroke();
      }
      ctx.globalAlpha = 1;
      ctx.shadowBlur = 0;
    };

    if (reduceMotion) {
      draw(0);
    } else {
      const loop = (t: number) => {
        if (!running) return;
        draw(t);
        frame = requestAnimationFrame(loop);
      };
      frame = requestAnimationFrame(loop);
    }

    const onResize = () => {
      resize();
      if (reduceMotion) draw(0);
    };
    window.addEventListener("resize", onResize);

    return () => {
      running = false;
      cancelAnimationFrame(frame);
      window.removeEventListener("resize", onResize);
    };
  }, [count, speed, amplitude, glow]);

  return (
    <canvas
      ref={canvasRef}
      className={`strands${className ? ` ${className}` : ""}`}
      role="img"
      aria-label="Processing"
    />
  );
}
