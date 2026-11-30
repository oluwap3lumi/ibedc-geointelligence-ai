type Attachment = { png_base64: string; includes_demo: boolean };
let attachment: Attachment | null = null;
const listeners = new Set<() => void>();

export function subscribeToReportMap(listener: () => void) {
  listeners.add(listener);
  return () => {
    listeners.delete(listener);
  };
}

export function getReportMapAttachment() {
  return attachment;
}

export function clearReportMapAttachment() {
  attachment = null;
  listeners.forEach((listener) => listener());
}

/** Keep one validated-size capture in tab memory until the user attaches it to a PDF. */
export async function stageReportMap(blob: Blob, includesDemo: boolean) {
  if (!blob.size || blob.size > 4 * 1024 * 1024 || blob.type !== "image/png") {
    throw new Error("The map image exceeds the PDF attachment limit.");
  }
  const encoded = await new Promise<string>((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => {
      const result = reader.result;
      if (typeof result !== "string" || !result.startsWith("data:image/png;base64,")) {
        reject(new Error("The map image could not be encoded."));
      } else {
        resolve(result.slice("data:image/png;base64,".length));
      }
    };
    reader.onerror = () => reject(new Error("The map image could not be read."));
    reader.readAsDataURL(blob);
  });
  attachment = { png_base64: encoded, includes_demo: includesDemo };
  listeners.forEach((listener) => listener());
}
