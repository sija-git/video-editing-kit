import React from 'react';
import {AbsoluteFill, useCurrentFrame, useVideoConfig, spring} from 'remotion';
import {FONT, PANEL, WHITE, YELLOW} from '../theme';

// "3 tools" style list: title, then each item pops in at its spoken time.
export type ListRevealProps = {
  title?: string;
  items: {at: number; label: string; detail?: string}[];
  y?: number; background?: string; duration?: number;
};

export const ListReveal: React.FC<ListRevealProps> = ({title, items, y = 560, background}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  return (
    <AbsoluteFill style={{background: background ?? 'transparent', fontFamily: FONT}}>
      <div style={{position: 'absolute', top: y, left: 90, right: 150, display: 'flex', flexDirection: 'column', gap: 28}}>
        {title && <div style={{color: WHITE, fontWeight: 800, fontSize: 76, marginBottom: 12}}>{title}</div>}
        {items.map((it, i) => {
          const f = frame - Math.round(it.at * fps);
          if (f < 0) return null;
          const s = spring({frame: f, fps, config: {damping: 12, stiffness: 200, mass: 0.6}});
          return (
            <div key={i} style={{display: 'flex', alignItems: 'center', gap: 26, background: PANEL, borderRadius: 28,
              padding: '22px 30px', transform: `translateX(${(1 - s) * 140}px)`, opacity: Math.min(1, f / 4)}}>
              <div style={{color: '#000', background: YELLOW, fontWeight: 800, fontSize: 56, width: 84, height: 84,
                borderRadius: 42, display: 'flex', alignItems: 'center', justifyContent: 'center'}}>{i + 1}</div>
              <div>
                <div style={{color: WHITE, fontWeight: 800, fontSize: 60}}>{it.label}</div>
                {it.detail && <div style={{color: YELLOW, fontWeight: 700, fontSize: 40}}>{it.detail}</div>}
              </div>
            </div>
          );
        })}
      </div>
    </AbsoluteFill>
  );
};
