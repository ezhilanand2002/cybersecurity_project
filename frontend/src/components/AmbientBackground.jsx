import React, { useEffect, useRef } from 'react';

const GRID_STEP = 32;

function parseRgbVar(styles, name, fallback) {
  const raw = styles.getPropertyValue(name).trim();
  return raw || fallback;
}

function parseFloatVar(styles, name, fallback) {
  const n = parseFloat(styles.getPropertyValue(name));
  return Number.isFinite(n) ? n : fallback;
}

/**
 * Hardware-accelerated background layer (Stripe/Linear/Vercel aesthetic):
 * - Fine 32px architectural micro-grid illuminated gently by an interpolated cursor spotlight
 * - Smoothly damped scroll parallax phase
 * - Subtle expanding click ripples (<= 14% opacity)
 * - Soft viewport radial edge mask and static fallback under prefers-reduced-motion
 */
export default function AmbientBackground({ isLight = false }) {
  const wrapperRef = useRef(null);
  const canvasRef = useRef(null);

  useEffect(() => {
    const wrapper = wrapperRef.current;
    const canvas = canvasRef.current;
    if (!wrapper || !canvas) return undefined;

    const ctx = canvas.getContext('2d', { alpha: true });
    if (!ctx) return undefined;

    const readTokens = () => {
      const styles = getComputedStyle(wrapper);
      return {
        gridRgb: parseRgbVar(styles, '--bg-grid-rgb', isLight ? '100, 116, 139' : '30, 41, 59'),
        primaryRgb: parseRgbVar(styles, '--bg-spotlight-primary-rgb', isLight ? '59, 130, 246' : '0, 229, 255'),
        secondaryRgb: parseRgbVar(styles, '--bg-spotlight-secondary-rgb', isLight ? '2, 132, 199' : '59, 130, 246'),
        gridAlpha: parseFloatVar(styles, '--bg-grid-alpha', isLight ? 0.085 : 0.115),
        spotlightAlpha: parseFloatVar(styles, '--bg-spotlight-alpha', isLight ? 0.09 : 0.12),
        rippleAlpha: parseFloatVar(styles, '--bg-ripple-alpha', isLight ? 0.10 : 0.13),
      };
    };

    let tokens = readTokens();
    let width = window.innerWidth;
    let height = window.innerHeight;
    let dpr = Math.min(window.devicePixelRatio || 1, 2);

    const resize = () => {
      width = window.innerWidth;
      height = window.innerHeight;
      dpr = Math.min(window.devicePixelRatio || 1, 2);
      canvas.width = Math.max(1, Math.floor(width * dpr));
      canvas.height = Math.max(1, Math.floor(height * dpr));
      canvas.style.width = `${width}px`;
      canvas.style.height = `${height}px`;
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      tokens = readTokens();
    };

    resize();

    const motionQuery = window.matchMedia('(prefers-reduced-motion: reduce)');
    let reducedMotion = motionQuery.matches;

    // Physics state (smoothed via exponential lerp — never instant 1:1)
    const state = {
      targetX: width * 0.5,
      targetY: height * 0.28,
      curX: width * 0.5,
      curY: height * 0.28,
      velX: 0,
      velY: 0,
      targetScroll: window.scrollY || 0,
      curScroll: window.scrollY || 0,
      scrollBoost: 0,
      pointerActive: false,
      ripples: [],
      lastTime: performance.now(),
      rafId: 0,
    };

    const drawScene = (now, isStatic = false) => {
      ctx.clearRect(0, 0, width, height);

      const spotX = isStatic ? width * 0.5 : state.curX;
      const spotY = isStatic ? height * 0.28 : state.curY;
      const spotRadius = Math.max(320, Math.min(520, Math.max(width, height) * 0.36));
      const yOffset = isStatic ? 0 : -((state.curScroll * 0.22) % GRID_STEP);
      const xOffset = isStatic ? 0 : -((spotX - width * 0.5) * 0.012);

      // 1. Ambient primary radial spotlight
      const spotGrad = ctx.createRadialGradient(spotX, spotY, 0, spotX, spotY, spotRadius);
      spotGrad.addColorStop(0, `rgba(${tokens.primaryRgb}, ${tokens.spotlightAlpha.toFixed(3)})`);
      spotGrad.addColorStop(0.45, `rgba(${tokens.secondaryRgb}, ${(tokens.spotlightAlpha * 0.5).toFixed(3)})`);
      spotGrad.addColorStop(1, `rgba(${tokens.secondaryRgb}, 0)`);
      ctx.fillStyle = spotGrad;
      ctx.fillRect(0, 0, width, height);

      // 2. Subtle architectural micro-grid (32px) with damped scroll phase
      const startX = ((xOffset % GRID_STEP) + GRID_STEP) % GRID_STEP;
      const startY = ((yOffset % GRID_STEP) + GRID_STEP) % GRID_STEP;
      const scrollEnergy = isStatic ? 0 : Math.min(0.035, state.scrollBoost * 0.004);
      const baseLineAlpha = Math.min(0.14, tokens.gridAlpha + scrollEnergy);

      ctx.lineWidth = 1;
      ctx.strokeStyle = `rgba(${tokens.gridRgb}, ${baseLineAlpha.toFixed(3)})`;
      ctx.beginPath();
      for (let x = startX; x <= width; x += GRID_STEP) {
        const px = Math.round(x) + 0.5;
        ctx.moveTo(px, 0);
        ctx.lineTo(px, height);
      }
      for (let y = startY; y <= height; y += GRID_STEP) {
        const py = Math.round(y) + 0.5;
        ctx.moveTo(0, py);
        ctx.lineTo(width, py);
      }
      ctx.stroke();

      // 3. Spotlight-illuminated grid overlay (brightens grid intersections near pointer cleanly)
      ctx.save();
      ctx.beginPath();
      ctx.arc(spotX, spotY, spotRadius * 0.82, 0, Math.PI * 2);
      ctx.clip();

      const hlGrad = ctx.createRadialGradient(spotX, spotY, 0, spotX, spotY, spotRadius * 0.82);
      hlGrad.addColorStop(0, `rgba(${tokens.primaryRgb}, 0.145)`);
      hlGrad.addColorStop(0.55, `rgba(${tokens.secondaryRgb}, 0.065)`);
      hlGrad.addColorStop(1, `rgba(${tokens.secondaryRgb}, 0)`);
      ctx.strokeStyle = hlGrad;
      ctx.beginPath();
      for (let x = startX; x <= width; x += GRID_STEP) {
        const px = Math.round(x) + 0.5;
        ctx.moveTo(px, 0);
        ctx.lineTo(px, height);
      }
      for (let y = startY; y <= height; y += GRID_STEP) {
        const py = Math.round(y) + 0.5;
        ctx.moveTo(0, py);
        ctx.lineTo(width, py);
      }
      ctx.stroke();

      // Subtle architectural cross-ticks at 2x grid intersections inside spotlight
      ctx.strokeStyle = `rgba(${tokens.primaryRgb}, 0.14)`;
      ctx.beginPath();
      for (let x = startX; x <= width; x += GRID_STEP * 2) {
        if (Math.abs(x - spotX) > spotRadius * 0.78) continue;
        for (let y = startY; y <= height; y += GRID_STEP * 2) {
          if (Math.abs(y - spotY) > spotRadius * 0.78) continue;
          const px = Math.round(x) + 0.5;
          const py = Math.round(y) + 0.5;
          ctx.moveTo(px - 2.5, py);
          ctx.lineTo(px + 2.5, py);
          ctx.moveTo(px, py - 2.5);
          ctx.lineTo(px, py + 2.5);
        }
      }
      ctx.stroke();
      ctx.restore();

      // 4. Damped concentric click ripples (<= 13% opacity)
      if (!isStatic && state.ripples.length > 0) {
        const nextRipples = [];
        for (let i = 0; i < state.ripples.length; i += 1) {
          const r = state.ripples[i];
          const elapsed = Math.max(0, now - r.bornAt);
          const progress = Math.min(1, elapsed / r.duration);
          if (progress >= 1) continue;
          const easeOut = 1 - Math.pow(1 - progress, 3);
          const radius = Math.max(1, 14 + easeOut * r.maxRadius);
          const alpha = tokens.rippleAlpha * Math.pow(1 - progress, 2);

          ctx.beginPath();
          ctx.arc(r.x, r.y, radius, 0, Math.PI * 2);
          ctx.strokeStyle = `rgba(${tokens.primaryRgb}, ${alpha.toFixed(3)})`;
          ctx.lineWidth = 1.25;
          ctx.stroke();
          nextRipples.push(r);
        }
        state.ripples = nextRipples;
      }
    };

    const tick = (now) => {
      if (reducedMotion) return;

      const dt = Math.min(0.05, Math.max(0.001, (now - state.lastTime) / 1000));
      state.lastTime = now;

      // Gentle ambient idle drift when pointer has left or not moved
      if (!state.pointerActive) {
        state.targetX = width * 0.5 + Math.sin(now * 0.00035) * Math.min(140, width * 0.12);
        state.targetY = height * 0.30 + Math.cos(now * 0.00028) * Math.min(80, height * 0.08);
      }

      // Exponential spring/lerp interpolation for weighted fluid feel
      const pointerLerp = 1 - Math.exp(-5.2 * dt);
      const scrollLerp = 1 - Math.exp(-7.5 * dt);

      const prevX = state.curX;
      const prevY = state.curY;
      state.curX += (state.targetX - state.curX) * pointerLerp;
      state.curY += (state.targetY - state.curY) * pointerLerp;
      state.velX = state.curX - prevX;
      state.velY = state.curY - prevY;

      const prevScroll = state.curScroll;
      state.curScroll += (state.targetScroll - state.curScroll) * scrollLerp;
      const scrollDelta = Math.abs(state.curScroll - prevScroll);
      state.scrollBoost += (scrollDelta - state.scrollBoost) * (1 - Math.exp(-6.0 * dt));

      drawScene(now, false);
      state.rafId = window.requestAnimationFrame(tick);
    };

    const onPointerMove = (e) => {
      state.pointerActive = true;
      state.targetX = e.clientX;
      state.targetY = e.clientY;
    };

    const onPointerLeave = () => {
      state.pointerActive = false;
    };

    const onScroll = () => {
      state.targetScroll = window.scrollY || 0;
    };

    const onPointerDown = (e) => {
      if (reducedMotion) return;
      state.ripples.push({
        x: e.clientX,
        y: e.clientY,
        bornAt: performance.now(),
        duration: 950,
        maxRadius: 210,
      });
      if (state.ripples.length > 4) {
        state.ripples.shift();
      }
    };

    const startOrStatic = () => {
      if (state.rafId) {
        window.cancelAnimationFrame(state.rafId);
        state.rafId = 0;
      }
      tokens = readTokens();
      if (reducedMotion) {
        drawScene(performance.now(), true);
      } else {
        state.lastTime = performance.now();
        state.rafId = window.requestAnimationFrame(tick);
      }
    };

    const onMotionChange = (e) => {
      reducedMotion = e.matches;
      startOrStatic();
    };

    const onResize = () => {
      resize();
      if (reducedMotion) {
        drawScene(performance.now(), true);
      }
    };

    window.addEventListener('resize', onResize, { passive: true });
    window.addEventListener('pointermove', onPointerMove, { passive: true });
    window.addEventListener('pointerdown', onPointerDown, { passive: true });
    document.addEventListener('mouseleave', onPointerLeave, { passive: true });
    window.addEventListener('scroll', onScroll, { passive: true });
    if (motionQuery.addEventListener) {
      motionQuery.addEventListener('change', onMotionChange);
    } else if (motionQuery.addListener) {
      motionQuery.addListener(onMotionChange);
    }

    startOrStatic();

    return () => {
      if (state.rafId) {
        window.cancelAnimationFrame(state.rafId);
      }
      window.removeEventListener('resize', onResize);
      window.removeEventListener('pointermove', onPointerMove);
      window.removeEventListener('pointerdown', onPointerDown);
      document.removeEventListener('mouseleave', onPointerLeave);
      window.removeEventListener('scroll', onScroll);
      if (motionQuery.removeEventListener) {
        motionQuery.removeEventListener('change', onMotionChange);
      } else if (motionQuery.removeListener) {
        motionQuery.removeListener(onMotionChange);
      }
    };
  }, [isLight]);

  return (
    <div
      ref={wrapperRef}
      aria-hidden="true"
      className="fixed inset-0 z-0 pointer-events-none select-none overflow-hidden ambient-edge-mask"
    >
      <canvas ref={canvasRef} className="block w-full h-full" />
    </div>
  );
}
