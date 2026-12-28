function clean(data, width, height, limit, mask) {
  const out = data.slice();
  let changed = 0;
  for (let p = 0; p < width * height; p++) {
    if (mask[p]) continue;
    const j = p * 4,
      r = data[j],
      g = data[j + 1],
      b = data[j + 2];
    if (
      Math.min(r, g, b) >= limit &&
      Math.max(r, g, b) - Math.min(r, g, b) < 18
    ) {
      if (r + g + b < 765) changed++;
      out[j] = out[j + 1] = out[j + 2] = 255;
    }
  }
  return { out, changed };
}
