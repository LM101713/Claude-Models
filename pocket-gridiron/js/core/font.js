// Bitmap text renderer for the game canvas (crisp at any integer scale).
(function () {
  const PG = (window.PG = window.PG || {});
  const G = PG.FONT_GLYPHS;
  const H = 7;
  const cache = new Map(); // color -> Map(char -> canvas)

  function norm(ch) {
    if (G[ch]) return ch;
    const u = ch.toUpperCase();
    return G[u] ? u : '?';
  }

  function glyph(ch, color) {
    let m = cache.get(color);
    if (!m) { m = new Map(); cache.set(color, m); }
    let c = m.get(ch);
    if (c) return c;
    const rows = G[ch];
    const w = rows[0].length;
    c = document.createElement('canvas');
    c.width = w; c.height = H;
    const g = c.getContext('2d');
    g.fillStyle = color;
    for (let y = 0; y < H; y++) for (let x = 0; x < w; x++) if (rows[y][x] === '#') g.fillRect(x, y, 1, 1);
    m.set(ch, c);
    return c;
  }

  const Font = (PG.Font = {
    H,
    width(text, scale = 1) {
      text = String(text);
      let w = 0;
      for (const ch of text) w += G[norm(ch)][0].length + 1;
      return Math.max(0, w - 1) * scale;
    },
    // align: 'left' | 'center' | 'right'. y is the top of the glyphs.
    draw(ctx, text, x, y, color = '#fff', scale = 1, align = 'left', shadow = null) {
      text = String(text);
      if (shadow) Font.draw(ctx, text, x + scale, y + scale, shadow, scale, align, null);
      const w = Font.width(text, scale);
      let cx = Math.round(align === 'center' ? x - w / 2 : align === 'right' ? x - w : x);
      y = Math.round(y);
      for (const raw of text) {
        const ch = norm(raw);
        const gw = G[ch][0].length;
        if (ch !== ' ') ctx.drawImage(glyph(ch, color), 0, 0, gw, H, cx, y, gw * scale, H * scale);
        cx += (gw + 1) * scale;
      }
      return w;
    },
    // Draws text with a 1px (scaled) outline all round: readable over the field.
    outline(ctx, text, x, y, color, outlineColor, scale = 1, align = 'left') {
      for (const [dx, dy] of [[-1, 0], [1, 0], [0, -1], [0, 1], [-1, -1], [1, 1], [1, -1], [-1, 1]]) {
        Font.draw(ctx, text, x + dx * scale, y + dy * scale, outlineColor, scale, align);
      }
      return Font.draw(ctx, text, x, y, color, scale, align);
    },
  });
})();
