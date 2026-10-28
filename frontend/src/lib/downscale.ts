/**
 * Client-side downscaling before upload.
 *
 * Modern phone photos run to 10-15 MB, and the backend downscales to a 1024 px long edge
 * for analysis anyway. Shrinking first makes the upload dramatically faster on a phone
 * connection and keeps well clear of the size limit.
 *
 * 2048 px rather than 1024: the backend keeps a full-resolution working copy for the crops
 * that Parts 3 and 4 need, so throwing away all the extra detail here would be premature.
 */

const MAX_LONG_EDGE = 2048;
const JPEG_QUALITY = 0.92;

/** Files below this are sent as-is; re-encoding would only lose quality. */
const SKIP_BELOW_BYTES = 1_000_000;

export interface PreparedUpload {
  blob: Blob;
  filename: string;
  wasResized: boolean;
}

/**
 * Downscale if worthwhile, otherwise return the original untouched.
 *
 * Never throws. Any failure - an unsupported format, a blocked canvas, an out-of-memory
 * decode - falls back to the original file. HEIC is the common case: Safari decodes it,
 * most other browsers do not, and the backend handles it either way. A failed optimisation
 * must not become a failed upload.
 */
export async function prepareForUpload(file: File): Promise<PreparedUpload> {
  const original: PreparedUpload = { blob: file, filename: file.name, wasResized: false };

  if (file.size < SKIP_BELOW_BYTES) return original;

  try {
    const bitmap = await createImageBitmap(file);
    const longEdge = Math.max(bitmap.width, bitmap.height);

    if (longEdge <= MAX_LONG_EDGE) {
      bitmap.close();
      return original;
    }

    const scale = MAX_LONG_EDGE / longEdge;
    const width = Math.round(bitmap.width * scale);
    const height = Math.round(bitmap.height * scale);

    const canvas = document.createElement("canvas");
    canvas.width = width;
    canvas.height = height;

    const context = canvas.getContext("2d");
    if (!context) {
      bitmap.close();
      return original;
    }

    context.drawImage(bitmap, 0, 0, width, height);
    bitmap.close();

    const blob = await new Promise<Blob | null>((resolve) =>
      canvas.toBlob(resolve, "image/jpeg", JPEG_QUALITY),
    );

    if (!blob) return original;

    return {
      blob,
      filename: file.name.replace(/\.[^.]+$/, "") + ".jpg",
      wasResized: true,
    };
  } catch {
    return original;
  }
}
