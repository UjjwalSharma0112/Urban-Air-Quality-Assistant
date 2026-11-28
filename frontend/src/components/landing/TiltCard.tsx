"use client";

import * as React from "react";

export interface TiltCardProps {
  children: React.ReactNode;
  className?: string;
  maxTilt?: number;
  scale?: number;
  perspective?: number;
  ease?: number;
}

function motionAllowed() {
  if (typeof window === "undefined") return false;
  return (
    window.matchMedia("(hover: hover) and (pointer: fine)").matches &&
    !window.matchMedia("(prefers-reduced-motion: reduce)").matches
  );
}

export function TiltCard({
  children,
  className,
  maxTilt = 8,
  scale = 1.015,
  perspective = 1200,
  ease = 0.12,
}: TiltCardProps) {
  const sceneRef = React.useRef<HTMLDivElement | null>(null);
  const cardRef = React.useRef<HTMLDivElement | null>(null);
  const runningRef = React.useRef(false);
  const frameRef = React.useRef(0);
  const targetRef = React.useRef({ rx: 0, ry: 0, s: 1 });
  const currentRef = React.useRef({ rx: 0, ry: 0, s: 1 });

  React.useEffect(() => () => cancelAnimationFrame(frameRef.current), []);

  function paint() {
    const card = cardRef.current;
    if (!card) return;
    const c = currentRef.current;
    card.style.transform = `rotateX(${c.rx.toFixed(3)}deg) rotateY(${c.ry.toFixed(3)}deg) scale(${c.s.toFixed(4)})`;
  }

  function loop() {
    const c = currentRef.current;
    const t = targetRef.current;
    const k = ease;

    c.rx += (t.rx - c.rx) * k;
    c.ry += (t.ry - c.ry) * k;
    c.s += (t.s - c.s) * k;

    const settled =
      Math.abs(t.rx - c.rx) < 0.01 &&
      Math.abs(t.ry - c.ry) < 0.01 &&
      Math.abs(t.s - c.s) < 0.001;

    if (settled) {
      Object.assign(c, t);
      paint();
      runningRef.current = false;
      return;
    }

    paint();
    frameRef.current = requestAnimationFrame(loop);
  }

  function start() {
    if (runningRef.current) return;
    runningRef.current = true;
    frameRef.current = requestAnimationFrame(loop);
  }

  function onPointerMove(e: React.PointerEvent<HTMLDivElement>) {
    if (!motionAllowed()) return;
    const node = sceneRef.current;
    if (!node) return;
    const r = node.getBoundingClientRect();
    const nx = (e.clientX - r.left) / r.width - 0.5;
    const ny = (e.clientY - r.top) / r.height - 0.5;
    const t = targetRef.current;
    t.ry = nx * maxTilt * 2;
    t.rx = -ny * maxTilt * 2;
    t.s = scale;
    start();
  }

  function onPointerLeave() {
    const t = targetRef.current;
    t.rx = 0;
    t.ry = 0;
    t.s = 1;
    if (!motionAllowed()) {
      cancelAnimationFrame(frameRef.current);
      runningRef.current = false;
      Object.assign(currentRef.current, t);
      paint();
      return;
    }
    start();
  }

  return (
    <div ref={sceneRef} style={{ perspective: `${perspective}px` }}>
      <div
        ref={cardRef}
        className={className}
        style={{ willChange: "transform" }}
        onPointerMove={onPointerMove}
        onPointerLeave={onPointerLeave}
      >
        {children}
      </div>
    </div>
  );
}
