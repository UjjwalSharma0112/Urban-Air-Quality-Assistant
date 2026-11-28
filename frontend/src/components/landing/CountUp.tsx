"use client";

import * as React from "react";

export interface CountUpProps {
  value: number;
  duration?: number;
  className?: string;
  suffix?: string;
  format?: (n: number) => string;
}

const useClientLayoutEffect =
  typeof window === "undefined" ? React.useEffect : React.useLayoutEffect;

export function CountUp({
  value,
  duration = 1600,
  className,
  suffix = "",
  format,
}: CountUpProps) {
  const ref = React.useRef<HTMLSpanElement | null>(null);
  const [display, setDisplay] = React.useState<number | null>(null);

  useClientLayoutEffect(() => {
    if (value === 0) return;

    const reduced =
      typeof window.matchMedia === "function" &&
      window.matchMedia("(prefers-reduced-motion: reduce)").matches;

    if (reduced || typeof IntersectionObserver === "undefined") return;

    setDisplay(0);

    const node = ref.current;
    if (!node) return;

    let frame = 0;
    const observer = new IntersectionObserver(
      (entries) => {
        if (!entries.some((entry) => entry.isIntersecting)) return;
        observer.disconnect();

        const start = performance.now();
        const tick = (now: number) => {
          const t = Math.min((now - start) / duration, 1);
          const eased = 1 - Math.pow(1 - t, 3);
          setDisplay(Math.round(value * eased));
          if (t < 1) frame = requestAnimationFrame(tick);
        };
        frame = requestAnimationFrame(tick);
      },
      { threshold: 0.4 },
    );

    observer.observe(node);
    return () => {
      observer.disconnect();
      cancelAnimationFrame(frame);
    };
  }, [value, duration]);

  const shown = display ?? value;
  const classes = ["tabular-nums", className].filter(Boolean).join(" ");

  return (
    <span ref={ref} className={classes}>
      {format ? format(shown) : shown}
      {suffix}
    </span>
  );
}
