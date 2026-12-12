// Paste into the Claude in Chrome JavaScript tool on the source page.
// Set PHRASE (exact text as it appears on the page). It:
//  1. hides cookie banners / sticky headers / chat widgets that would cover the text,
//  2. wraps the phrase in a yellow <mark>,
//  3. scrolls it to ~40% of the viewport,
//  4. returns the box in screenshot pixels (CSS px * devicePixelRatio) for proof_card.py --box.
(() => {
  const PHRASE = "REPLACE WITH THE EXACT LINE";
  const STYLE = "background:#FFD400;color:#000;padding:0 .12em;border-radius:.15em;box-decoration-break:clone;";
  // 1. clutter
  document.querySelectorAll('[id*="cookie" i],[class*="cookie" i],[id*="consent" i],[class*="consent" i],' +
    '[class*="newsletter" i],[class*="paywall" i],[id*="intercom" i],[class*="chat-widget" i]')
    .forEach(e => e.style.setProperty("display", "none", "important"));
  document.querySelectorAll("*").forEach(e => {
    const p = getComputedStyle(e).position;
    if ((p === "fixed" || p === "sticky") && e.getBoundingClientRect().height < innerHeight * 0.5)
      e.style.setProperty("visibility", "hidden", "important");
  });
  // 2. find the phrase (case/whitespace-insensitive) across text nodes of one element
  const norm = s => s.replace(/\s+/g, " ").toLowerCase();
  const target = norm(PHRASE);
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  let node;
  while ((node = walker.nextNode())) {
    const el = node.parentElement;
    if (!el || !norm(el.textContent).includes(target)) continue;
    const idx = norm(node.textContent).indexOf(target);
    if (idx < 0) continue; // phrase spans several nodes: try a shorter PHRASE
    const raw = node.textContent;
    // map normalised index back to the raw string
    let i = 0, n = 0;
    while (n < idx && i < raw.length) { if (!(/\s/.test(raw[i]) && /\s/.test(raw[i + 1] || ""))) n++; i++; }
    const range = document.createRange();
    range.setStart(node, i);
    range.setEnd(node, Math.min(raw.length, i + PHRASE.length));
    const mark = document.createElement("mark");
    mark.setAttribute("style", STYLE);
    range.surroundContents(mark);
    mark.scrollIntoView({ block: "center" });
    scrollBy(0, -innerHeight * 0.1);
    const r = mark.getBoundingClientRect(), d = devicePixelRatio;
    return { box: [r.x, r.y, r.width, r.height].map(v => Math.round(v * d)).join(","),
             note: "box is for a full-viewport screenshot; if the screenshot is scaled, scale it too" };
  }
  return { error: "phrase not found as one text node; use a shorter exact fragment" };
})();
