import type { ButtonHTMLAttributes, CSSProperties, ReactNode } from "react";

/**
 * StarBorder - a primary action button with a single point of light that orbits its
 * border, trailing a soft arc. Used on pre-authentication screens (Sign in, Create
 * account). It is still a real, accessible `<button>`; only the decorative ring is added.
 *
 * Configurable to match the supplied reference (`color`/`duration`/`trailLength`/
 * `thickness`/`radius`/`glow`), with restrained defaults.
 */
export interface StarBorderProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  children: ReactNode;
  /** Colour of the orbiting star and trail. */
  color?: string;
  /** Seconds for one full orbit. */
  duration?: number;
  /** Clockwise or counter-clockwise orbit. */
  direction?: "clockwise" | "counterclockwise";
  /** Fraction (0..1) of the ring the trailing arc covers. */
  trailLength?: number;
  /** Border thickness in px. */
  thickness?: number;
  /** Corner radius in px. */
  radius?: number;
  /** Glow strength (0..1). */
  glow?: number;
}

export function StarBorder({
  children,
  color = "#ffffff",
  duration = 4,
  direction = "clockwise",
  trailLength = 0.3,
  thickness = 1,
  radius = 12,
  glow = 0.6,
  type = "button",
  className = "",
  style,
  ...rest
}: StarBorderProps) {
  const trailDeg = Math.max(15, Math.min(300, trailLength * 360));

  const vars = {
    "--sb-color": color,
    "--sb-duration": `${duration}s`,
    "--sb-direction": direction === "clockwise" ? "normal" : "reverse",
    "--sb-thickness": `${thickness}px`,
    "--sb-radius": `${radius}px`,
    "--sb-trail-deg": `${trailDeg}deg`,
    "--sb-glow": String(glow),
  } as CSSProperties;

  return (
    <button
      type={type}
      className={`star-border${className ? ` ${className}` : ""}`}
      style={{ ...vars, ...style }}
      {...rest}
    >
      <span className="star-border-ring" aria-hidden="true" />
      <span className="star-border-label">{children}</span>
    </button>
  );
}
