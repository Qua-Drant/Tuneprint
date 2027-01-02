import assert from 'node:assert/strict'
import { Buffer, resolveObjectURL } from 'node:buffer'
import { before, describe, it } from 'node:test'
import { fileURLToPath } from 'node:url'
import { build } from 'vite'

// 只带一张内嵌封面（APIC 帧）的最小 ID3v2.3 标签
function mp3WithCover(mime, picture) {
  const body = Buffer.concat([Buffer.from(`\0${mime}\0\x03\0`, 'latin1'), Buffer.from(picture)])
  const frame = Buffer.concat([Buffer.from('APIC'), Buffer.alloc(6), body])
  frame.writeUInt32BE(body.length, 4)
  const size = [21, 14, 7, 0].map((shift) => (frame.length >> shift) & 0x7f)
  return new File([Buffer.from('ID3\x03\0\0', 'latin1'), Buffer.from(size), frame], 'a.mp3')
}

// Node 没有 FileReader，jsmediatags 读文件时只用到这几个成员
class FileReaderStub {
  async readAsArrayBuffer(blob) {
    this.result = await blob.arrayBuffer()
    this.onloadend()
  }
}

// Node 也没有 Image：这里约定以 0 开头的数据是无法显示的坏图
class ImageStub {
  set src(url) {
    resolveObjectURL(url)
      .arrayBuffer()
      .then((data) => (new Uint8Array(data)[0] === 0 ? this.onerror() : this.onload()))
  }
}

describe('打包后读取音频封面', () => {
  let app

  before(async () => {
    // 必须测打包产物：jsmediatags 在打包后的导出方式和直接用 <script> 引入时不同
    const [{ output }] = await build({
      root: fileURLToPath(new URL('..', import.meta.url)),
      logLevel: 'silent',
      build: { write: false, lib: { entry: 'src/App.vue', formats: ['es'], fileName: 'app' } },
    })
    globalThis.window ??= globalThis
    globalThis.FileReader ??= FileReaderStub
    globalThis.Image ??= ImageStub
    const code = Buffer.from(output.find((item) => item.type === 'chunk').code)
    app = (await import(`data:text/javascript;base64,${code.toString('base64')}`)).default
  })

  // 上传一个文件，等封面换上；一直没换就返回默认封面
  async function upload(t, file) {
    t.mock.method(console, 'error', () => {}) // 测试里没有后端，分析请求必然失败
    const page = { ...app.data(), ...app.methods }
    const placeholder = page.albumArtUrl
    await page.analyzeFile(file)
    for (let i = 0; i < 50 && page.albumArtUrl === placeholder; i++) {
      await new Promise((resolve) => setTimeout(resolve, 10))
    }
    return { cover: page.albumArtUrl, placeholder }
  }

  for (const mime of ['image/jpeg', 'image/png']) {
    it(`能读出 ${mime} 封面`, async (t) => {
      const picture = [1, 2, 3, 4, 5]
      const { cover, placeholder } = await upload(t, mp3WithCover(mime, picture))

      assert.ok(cover !== placeholder, '封面没有换上，仍是默认封面')
      const blob = resolveObjectURL(cover)
      assert.equal(blob.type, mime)
      assert.deepEqual([...new Uint8Array(await blob.arrayBuffer())], picture)
    })
  }

  it('标签里的图片数据损坏时保留默认封面', async (t) => {
    const { cover, placeholder } = await upload(t, mp3WithCover('image/jpeg', [0, 0, 0]))
    assert.ok(cover === placeholder, '换上了无法显示的坏图')
  })
})
