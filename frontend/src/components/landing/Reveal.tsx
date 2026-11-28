"use client";

import * as React from "react";

export type RevealDirection = "up" | "down" | "left" | "right" | "none";

export interface RevealProps
  extends Omit<React.HTMLAttributes<HTMLDivElement>, "children"> {
  children: React.ReactNode;
  delay?: number;
  duration?: number;
  direction?: RevealDirection;
  amount?: number;
}

const OFFSET: Record<RevealDirection, { x: string; y: string }> = {
  up: { x: "0px", y: "28px" },
  down: { x: "0px", y: "-28px" },
  left: { x: "32px", y: "0px" },
  right: { x: "-32px", y: "0px" },
  none: { x: "0px", y: "0px" },
};

const useClientLayoutEffect =
  typeof window === "undefined" ? React.useEffect : React.useLayoutEffect;

export function Reveal({
  children,
  delay = 0,
  duration = 720,
  direction = "up",
  amount = 0.15,
  className,
  style,
  ...rest
}: RevealProps) {
  const ref = React.useRef<HTMLDivElement | null>(null);
  const [revealed, setRevealed] = React.useState(true);

  useClientLayoutEffect(() => {
    const node = ref.current;
    if (!node) return;

    if (
      typeof IntersectionObserver === "undefined" ||
      window.matchMedia("(prefers-reduced-motion: reduce)").matches
    ) {
      return;
    }

    setRevealed(false);

    const observer = new IntersectionObserver(
      (entries) => {
        if (entries.some((entry) => entry.isIntersecting)) {
          setRevealed(true);
          observer.disconnect();
        }
      },
      { threshold: amount, rootMargin: "0px 0px -6% 0px" },
    );

    observer.observe(node);
    return () => observer.disconnect();
  }, [amount]);

  const offset = OFFSET[direction];
  const classes = ["reveal", revealed && "is-revealed", className]
    .filter(Boolean)
    .join(" ");

  return (
    <div
      ref={ref}
      className={classes}
      style={
        {
          ...style,
          "--reveal-x": offset.x,
          "--reveal-y": offset.y,
          "--reveal-delay": `${delay}ms`,
          "--reveal-duration": `${duration}ms`,
        } as React.CSSProperties
      }
      {...rest}
    >
      {children}
    </div>
  );
}
