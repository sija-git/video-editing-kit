import React from 'react';
import {AbsoluteFill, useCurrentFrame, useVideoConfig, spring} from 'remotion';
import {FONT, WHITE, YELLOW, Word, SAFE_BOTTOM} from '../theme';

export type CaptionStyle = {
  y?: number;            // centre line of the caption, px from top (default 62% of height)
  size?: number;         // px at 1080 wide
  maxWords?: number;     // words per caption page
  maxChars?: number;
  box?: boolean;         // black 65% block behind the text (else stroke)
  stroke?: number;
  activeWord?: boolean;  // karaoke colouring of the spoken word (off in STYLE.md)
  pop?: boolean;         // each page pops in
  uppercase?: boolean;
  inset?: [number, number]; // left/right margins in px (default 60/130 keeps clear of the IG buttons)
  shadow?: string;          // text-shadow for all words (use with stroke: 0 for a stroke-free look)
  keyGlow?: boolean;        // keywords glow yellow
};
export type CaptionsProps = {
  words: Word[];         // tools/remotion_render.py turns a words_cut.tsv path into this
  keywords?: string[];   // shown in yellow (case-insensitive, punctuation ignored)
  style?: CaptionStyle;
  duration?: number;
};

type Page = {start: number; end: number; words: Word[]};

const clean = (w: string) => w.toLowerCase().replace(/[^\w$%']/g, '');

/** Group words into 2-4 word pages; break on sentence punctuation and on pauses > 0.35 s. */
export const paginate = (words: Word[], maxWords = 4, maxChars = 24): Page[] => {
  const pages: Page[] = [];
  let cur: Word[] = [];
  words.forEach((w, i) => {
    cur.push(w);
    const next = words[i + 1];
    const chars = cur.map((x) => x.word).join(' ').length;
    if (!next || cur.length >= maxWords || /[.?!,]$/.test(w.word) || next.start - w.end > 0.35 || chars >= maxChars - 4) {
      pages.push({start: cur[0].start, end: w.end, words: cur});
      cur = [];
    }
  });
  // hold each page until the next one starts (if the gap is short), so captions don't flicker
  pages.forEach((p, i) => {
    const n = pages[i + 1];
    p.end = n && n.start - p.end < 0.35 ? n.start : p.end + 0.15;
  });
  return pages;
};

export const Captions: React.FC<CaptionsProps> = ({words, keywords = [], style = {}}) => {
  const frame = useCurrentFrame();
  const {fps, height} = useVideoConfig();
  const t = frame / fps;
  const pages = React.useMemo(() => paginate(words, style.maxWords ?? 4, style.maxChars ?? 24), [words, style.maxWords, style.maxChars]);
  const page = pages.find((p) => t >= p.start && t < p.end);
  if (!page) return null;
  const keys = new Set(keywords.map(clean));
  const size = style.size ?? 68;
  const y = Math.min(style.y ?? height * 0.62, SAFE_BOTTOM - size * 1.6);
  const s = style.pop === false ? 1 : spring({frame: frame - Math.round(page.start * fps), fps, config: {damping: 14, stiffness: 220, mass: 0.5}});
  return (
    <AbsoluteFill>
      <div style={{position: 'absolute', top: y, left: style.inset?.[0] ?? 60, right: style.inset?.[1] ?? 130, display: 'flex', justifyContent: 'center',
        transform: `translateY(-50%) scale(${0.85 + 0.15 * s})`}}>
        <div style={{
          fontFamily: FONT, fontWeight: 700, fontSize: size, lineHeight: 1.15, color: WHITE, textAlign: 'center',
          textTransform: style.uppercase ? 'uppercase' : 'none',
          background: style.box ? 'rgba(0,0,0,0.65)' : undefined, borderRadius: 14, padding: style.box ? '8px 22px' : 0,
          WebkitTextStroke: style.box || style.stroke === 0 ? undefined : `${style.stroke ?? 6}px #000`, paintOrder: 'stroke fill',
          textShadow: style.shadow,
        }}>
          {page.words.map((w, i) => {
            const spoken = t >= w.start;
            const key = keys.has(clean(w.word));
            const color = key ? YELLOW : style.activeWord && spoken && t < w.end ? YELLOW : WHITE;
            const glow = key && style.keyGlow ? {textShadow: `0 0 18px rgba(255,212,0,0.85), 0 0 4px rgba(255,212,0,0.9), ${style.shadow ?? ''}`.replace(/, $/, '')} : {};
            return <span key={i} style={{color, ...glow}}>{w.word.replace(/,$/, '')}{i < page.words.length - 1 ? ' ' : ''}</span>;
          })}
        </div>
      </div>
    </AbsoluteFill>
  );
};
