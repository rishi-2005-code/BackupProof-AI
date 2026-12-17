// Static build output is deliberately independent of the Python runtime bundle.
const fs = require('node:fs')
const path = require('node:path')
const root = path.resolve(__dirname, '..')
const source = path.join(root, 'frontend', 'dist')
const output = path.join(root, 'dist')
const html = fs.readFileSync(path.join(source, 'index.html'), 'utf8')
const assets = [...html.matchAll(/(?:src|href)="(\/assets\/[^"]+)"/g)].map(m => m[1])
if (!assets.some(a => a.endsWith('.js')) || !assets.some(a => a.endsWith('.css'))) {
  throw new Error('React bundle or stylesheet missing from generated index.html')
}
for (const asset of assets) {
  if (!fs.statSync(path.join(source, asset)).isFile()) throw new Error('Missing built asset: ' + asset)
}
fs.rmSync(output, { recursive: true, force: true })
fs.cpSync(source, output, { recursive: true })
console.log('Hosted dashboard staged:', assets.length, 'entry assets in dist/')
