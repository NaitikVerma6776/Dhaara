/** Recolour the precomputed mask so unchanged cells are transparent.

The file from GET /api/filled-mask is a grayscale PNG: 255 was raised, 0 was not.
This only changes how those pixels are drawn.
*/

export async function colorizeFilledMask(blob: Blob): Promise<string> {
  const bitmap = await createImageBitmap(blob);
  const canvas = document.createElement("canvas");
  canvas.width = bitmap.width;
  canvas.height = bitmap.height;
  const context = canvas.getContext("2d");
  if (!context) throw new Error("canvas is not available");
  context.drawImage(bitmap, 0, 0);
  const image = context.getImageData(0, 0, canvas.width, canvas.height);
  const pixels = image.data;
  for (let index = 0; index < pixels.length; index += 4) {
    const raised = pixels[index] > 0;
    if (!raised) {
      pixels[index + 3] = 0;
      continue;
    }
    pixels[index] = 161;
    pixels[index + 1] = 92;
    pixels[index + 2] = 7;
    pixels[index + 3] = 150;
  }
  context.putImageData(image, 0, 0);
  bitmap.close();
  return canvas.toDataURL("image/png");
}
