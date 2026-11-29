import type MapView from "@arcgis/core/views/MapView.js";

/** Capture the current map as a PNG with attribution and an optional demo warning. */
export async function captureMapSnapshot(view: MapView, includesDemo: boolean): Promise<Blob> {
  const { data } = await view.takeScreenshot({ format: "png" });
  const canvas = document.createElement("canvas");
  canvas.width = data.width;
  const context = canvas.getContext("2d");
  if (!context) throw new Error("Canvas is unavailable");

  const credits = [...new Set(view.attributionItems.map((item) => item.text).filter(Boolean))];
  const caption = ["Powered by Esri", ...credits].join(" · ");
  const font = "14px sans-serif";
  context.font = font;
  const lines: string[] = [];
  let line = "";
  for (const word of caption.split(/\s+/)) {
    const next = line ? `${line} ${word}` : word;
    if (line && context.measureText(next).width > data.width - 24) {
      lines.push(line);
      line = word;
    } else {
      line = next;
    }
  }
  if (line) lines.push(line);
  if (includesDemo) lines.unshift("DEMO DATA · Illustrative feeder routes and connectivity");

  canvas.height = data.height + lines.length * 22 + 16;
  context.putImageData(data, 0, 0);
  context.fillStyle = "#0f172a";
  context.fillRect(0, data.height, canvas.width, canvas.height - data.height);
  context.fillStyle = "#fff";
  context.font = font;
  lines.forEach((text, index) => {
    context.fillText(text, 12, data.height + 22 * (index + 1), Math.max(1, data.width - 24));
  });
  return new Promise((resolve, reject) => {
    canvas.toBlob((blob) => {
      if (blob) resolve(blob);
      else reject(new Error("PNG encoding failed"));
    }, "image/png");
  });
}
