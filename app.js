const $ = (id) => document.getElementById(id);

const side = 480,
  src = document.createElement("canvas");
src.width = src.height = side;
const c = src.getContext("2d"),
  pair = $("pair").getContext("2d");
let mask;
function draw() {
  const data = c.getImageData(0, 0, side, side),
    limit = +$("threshold").value;
  const { out, changed } = clean(data.data, side, side, limit, mask);
  pair.drawImage(src, 0, 0);
  pair.putImageData(new ImageData(out, side, side), side, 0);
  const dest = document.createElement("canvas");
  dest.width = dest.height = side;
  dest.getContext("2d").drawImage($("pair"), -side, 0);
  $("save").href = dest.toDataURL();
  $("report").textContent =
    "原图 → 输出 · 阈值 " +
    limit +
    " · 改动 " +
    changed +
    " 像素" +
    (mask.some(Boolean)
      ? " · 合成戒圈已保护"
      : " · 自选图无保护掩码，请核对高光");
}
$("sample").onclick = () => {
  mask = new Uint8Array(side * side);
  const image = c.createImageData(side, side);
  for (let i = 0; i < mask.length; i++) {
    const x = (i % side) - 240,
      y = Math.floor(i / side) - 240,
      d = Math.hypot(x, y),
      a = Math.atan2(y, x);
    const metal = d > 120 && d < 166;
    mask[i] = +metal;
    const v = 175 + 47 * Math.cos(a * 4) + 28 * Math.sin(d * 0.3);
    const bg = 217 + (14 * i) / mask.length;
    image.data.set(
      metal ? [v + 16, v, v - 24, 255] : [bg, bg, bg + 4, 255],
      4 * i,
    );
  }
  c.putImageData(image, 0, 0);
  draw();
};
$("file").onchange = async (e) => {
  const file = e.target.files[0];
  if (!file) return;
  const img = await createImageBitmap(file),
    scale = side / Math.max(img.width, img.height);
  c.fillStyle = "white";
  c.fillRect(0, 0, side, side);
  c.drawImage(
    img,
    (side - img.width * scale) / 2,
    (side - img.height * scale) / 2,
    img.width * scale,
    img.height * scale,
  );
  mask = new Uint8Array(side * side);
  img.close();
  draw();
};
$("threshold").oninput = draw;
$("sample").click();
