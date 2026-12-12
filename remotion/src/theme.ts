import {staticFile} from 'remotion';
import {loadFont} from '@remotion/fonts';
// Bundled from @fontsource/manrope, so rendering works offline (no Google Fonts fetch).
import manrope700 from '@fontsource/manrope/files/manrope-latin-700-normal.woff2';
import manrope800 from '@fontsource/manrope/files/manrope-latin-800-normal.woff2';

// STYLE.md tokens. Starter defaults (Manrope, white + yellow, black panels): change them to your own brand.
loadFont({family: 'Manrope', url: manrope700, weight: '700'});
loadFont({family: 'Manrope', url: manrope800, weight: '800'});
export const FONT = 'Manrope, Inter, "Helvetica Neue", Arial, sans-serif';
export const WHITE = '#FFFFFF';
export const YELLOW = '#FFD400';
export const PANEL = 'rgba(0,0,0,0.62)';
export const W = 1080;
export const H = 1920;
// IG UI: nothing in the bottom 18% or the right 12% (lower half)
export const SAFE_BOTTOM = H * 0.82;

/** Props hold either a URL or a path inside remotion/public (tools/remotion_render.py copies files there). */
export const src = (s: string) => (/^(https?:|data:|blob:)/.test(s) ? s : staticFile(s.replace(/^\/+/, '')));

export type Word = {start: number; end: number; word: string};
