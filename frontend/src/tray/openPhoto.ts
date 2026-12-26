import type { Photo } from './trayState'

const LARGEST_FILE = 15 * 1024 * 1024

/** Checks that the browser can show the file and learns its size. */
export async function openPhoto(blob: Blob): Promise<Photo> {
  if (blob.size > LARGEST_FILE) throw new Error('That photo is larger than 15 MB.')
  const url = URL.createObjectURL(blob)
  const image = new Image()
  image.src = url
  try {
    await image.decode()
  } catch (cause) {
    URL.revokeObjectURL(url)
    throw new Error('That file is not a photo this browser can open. Try a JPG or a PNG.', { cause })
  }
  return { blob, url, width: image.naturalWidth, height: image.naturalHeight }
}
