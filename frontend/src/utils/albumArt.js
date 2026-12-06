/**
 * 将 jsmediatags 提取的封面 picture 对象转换为浏览器 Object URL。
 * 使用 Uint8Array + Blob 避免大图时 String.fromCharCode.apply 调用栈溢出。
 *
 * @param {{ data?: ArrayLike<number> | Uint8Array, format?: string } | null | undefined} picture
 * @param {{ createObjectURL: (blob: Blob) => string }} [urlApi=URL]
 * @returns {string | null}
 */
export function createCoverObjectUrl(picture, urlApi = URL) {
  if (!picture || !picture.data || picture.data.length === 0) {
    return null
  }
  const bytes =
    picture.data instanceof Uint8Array ? picture.data : Uint8Array.from(picture.data)
  const blob = new Blob([bytes], { type: picture.format || 'application/octet-stream' })
  return urlApi.createObjectURL(blob)
}

/**
 * 若传入 URL 为 blob: 协议，则调用 revokeObjectURL 回收内存。
 *
 * @param {string | null | undefined} url
 * @param {{ revokeObjectURL: (url: string) => void }} [urlApi=URL]
 */
export function revokeIfBlobUrl(url, urlApi = URL) {
  if (typeof url === 'string' && url.startsWith('blob:')) {
    urlApi.revokeObjectURL(url)
  }
}

/**
 * 替换封面 URL 并在需要时回收旧的 blob: URL。
 *
 * @param {string | null | undefined} currentUrl
 * @param {string | null | undefined} nextUrl
 * @param {string} fallbackUrl
 * @param {{ revokeObjectURL: (url: string) => void }} [urlApi=URL]
 * @returns {string}
 */
export function replaceAlbumArtUrl(currentUrl, nextUrl, fallbackUrl, urlApi = URL) {
  if (currentUrl && currentUrl !== nextUrl) {
    revokeIfBlobUrl(currentUrl, urlApi)
  }
  return nextUrl || fallbackUrl
}
