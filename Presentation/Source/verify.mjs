import fs from 'node:fs/promises';
import path from 'node:path';
import {pathToFileURL} from 'node:url';
const rt=String.raw`C:\Users\jamsh\.cache\codex-runtimes\codex-primary-runtime\dependencies\node\node_modules`;
const {PresentationFile,FileBlob}=await import(pathToFileURL(path.join(rt,'@oai/artifact-tool/dist/artifact_tool.mjs')));
const {FontLibrary}=await import(pathToFileURL(path.join(rt,'@oai/artifact-tool/node_modules/skia-canvas/lib/index.js')));
const fp='.presentation-build/fonts';FontLibrary.use((await fs.readdir(fp)).filter(f=>f.endsWith('.ttf')).map(f=>path.resolve(fp,f)));
const file=(await fs.readdir('Presentation')).find(f=>f.endsWith('.pptx'));
const p=await PresentationFile.importPptx(await FileBlob.load(path.resolve('Presentation',file)));
for(let i=0;i<p.slides.items.length;i++){
 const b=await p.slides.items[i].export({format:'png',scale:2});
 await fs.writeFile(path.join('Presentation/Previews',`Slide-${String(i+1).padStart(2,'0')}.png`),new Uint8Array(await b.arrayBuffer()));
}
await fs.writeFile('.presentation-build/final-content.jsonl',(await p.inspect({select:'$.slides[*]',include:['index','elements.text','notes.text']})).ndjson);
console.log('Reopened saved final deck and rendered every slide at 2560 x 1440');
