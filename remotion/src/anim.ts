import {Easing, interpolate, spring} from 'remotion';

export type Anim = 'pop' | 'fade' | 'slide_up' | 'slide_left' | 'wipe' | 'count' | 'typewriter' | 'none';

/** Style for an element that enters at frame `inF` and leaves at `outF` (fade out 6 frames). */
export const enter = (anim: Anim, frame: number, fps: number, inF: number, outF: number) => {
  const t = frame - inF;
  const k = interpolate(t, [0, 0.35 * fps], [0, 1], {
    extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.out(Easing.cubic),
  });
  const out = interpolate(frame, [outF - 6, outF], [1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  let opacity = k * out;
  let transform = '';
  let clipPath: string | undefined;
  if (anim === 'pop') {
    const s = spring({frame: t, fps, config: {damping: 11, stiffness: 180, mass: 0.6}});
    transform = `scale(${0.6 + 0.4 * s})`;
    opacity = Math.min(1, t / 4) * out;
  } else if (anim === 'slide_up') {
    transform = `translateY(${(1 - k) * 80}px)`;
  } else if (anim === 'slide_left') {
    transform = `translateX(${(1 - k) * 120}px)`;
  } else if (anim === 'wipe') {
    clipPath = `inset(0 ${(1 - k) * 100}% 0 0)`;
    opacity = out;
  } else if (anim === 'none') {
    opacity = out;
  }
  return {opacity: Math.max(0, opacity), transform, clipPath, progress: k};
};
