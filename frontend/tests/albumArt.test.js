import assert from 'node:assert/strict'
import { resolveObjectURL } from 'node:buffer'
import { describe, it } from 'node:test'
import {
  createCoverObjectUrl,
  replaceAlbumArtUrl,
  revokeIfBlobUrl,
} from '../src/utils/albumArt.js'

describe('albumArt 工具函数', () => {
  it('大图封面字节数组转换不会栈溢出，且生成的 Blob 内容与类型正确', async () => {
    // 512 KB 数据足以触发 String.fromCharCode.apply 调用栈溢出
    const size = 512 * 1024
    const data = Array.from({ length: size }, (_, i) => i % 256)
    const url = createCoverObjectUrl({ data, format: 'image/jpeg' })

    assert.ok(url && url.startsWith('blob:'))
    const blob = resolveObjectURL(url)
    assert.ok(blob)
    assert.equal(blob.size, size)
    assert.equal(blob.type, 'image/jpeg')

    const buf = new Uint8Array(await blob.arrayBuffer())
    assert.equal(buf[0], 0)
    assert.equal(buf[255], 255)
    assert.equal(buf[size - 1], (size - 1) % 256)

    revokeIfBlobUrl(url)
    assert.equal(resolveObjectURL(url), undefined)
  })

  it('空封面或缺失数据时返回 null', () => {
    assert.equal(createCoverObjectUrl(null), null)
    assert.equal(createCoverObjectUrl(undefined), null)
    assert.equal(createCoverObjectUrl({ data: [] }), null)
  })

  it('切换封面时回收旧的 blob URL，但不误回收静态占位图路径', () => {
    const revoked = []
    const fakeUrlApi = {
      revokeObjectURL: (u) => revoked.push(u),
    }
    const placeholder = '/Tuneprint/assets/vinyl-placeholder.jpg'

    // 从占位图切换到第一首封面：不调用 revokeObjectURL
    const firstCover = 'blob:http://localhost/cover-1'
    const state1 = replaceAlbumArtUrl(placeholder, firstCover, placeholder, fakeUrlApi)
    assert.equal(state1, firstCover)
    assert.deepEqual(revoked, [])

    // 从第一首封面切换到第二首封面：回收第一首 blob URL
    const secondCover = 'blob:http://localhost/cover-2'
    const state2 = replaceAlbumArtUrl(state1, secondCover, placeholder, fakeUrlApi)
    assert.equal(state2, secondCover)
    assert.deepEqual(revoked, [firstCover])

    // 切换到无封面的音频：回收第二首 blob URL 并回退到占位图
    const state3 = replaceAlbumArtUrl(state2, null, placeholder, fakeUrlApi)
    assert.equal(state3, placeholder)
    assert.deepEqual(revoked, [firstCover, secondCover])
  })

  it('组件卸载回收时只对 blob URL 调用 revokeObjectURL', () => {
    const revoked = []
    const fakeUrlApi = {
      revokeObjectURL: (u) => revoked.push(u),
    }

    revokeIfBlobUrl(null, fakeUrlApi)
    revokeIfBlobUrl('data:image/png;base64,AAAA', fakeUrlApi)
    revokeIfBlobUrl('/assets/placeholder.jpg', fakeUrlApi)
    revokeIfBlobUrl('blob:http://localhost/audio-1', fakeUrlApi)

    assert.deepEqual(revoked, ['blob:http://localhost/audio-1'])
  })
})
