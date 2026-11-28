"use client";

import Link from "next/link";
import * as React from "react";

type NextLinkProps = React.ComponentProps<typeof Link>;

export interface MagneticLinkProps extends Omit<NextLinkProps, "children"> {
  children: React.ReactNode;
  strength?: number;
}

const SPRING = "transform 300ms cubic-bezier(0.34, 1.56, 0.64, 1)";

function motionAllowed() {
  if (typeof window === "undefined") return false;
  return (
    window.matchMedia("(hover: hover) and (pointer: fine)").matches &&
    !window.matchMedia("(prefers-reduced-motion: reduce)").matches
  );
}

export function MagneticLink({
  children,
  strength = 0.28,
  className,
  style,
  onPointerMove,
  onPointerLeave,
  onBlur,
  ...rest
}: MagneticLinkProps) {
  const ref = React.useRef<HTMLAnchorElement | null>(null);

  function handlePointerMove(e: React.PointerEvent<HTMLAnchorElement>) {
    onPointerMove?.(e);
    if (!motionAllowed()) return;
    const node = ref.current;
    if (!node) return;
    const r = node.getBoundingClientRect();
    const dx = e.clientX - (r.left + r.width / 2);
    const dy = e.clientY - (r.top + r.height / 2);
    node.style.transform = `translate(${(dx * strength).toFixed(2)}px, ${(dy * strength).toFixed(2)}px)`;
  }

  function reset() {
    const node = ref.current;
    if (!node) return;
    node.style.transform = "translate(0px, 0px)";
  }

  return (
    <Link
      ref={ref}
      className={className}
      style={{ transition: SPRING, ...style }}
      onPointerMove={handlePointerMove}
      onPointerLeave={(e) => {
        onPointerLeave?.(e);
        reset();
      }}
      onBlur={(e) => {
        onBlur?.(e);
        reset();
      }}
      {...rest}
    >
      {children}
    </Link>
  );
}
