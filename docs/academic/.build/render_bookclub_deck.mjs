import fs from "node:fs/promises";
import { FileBlob, PresentationFile } from "file:///C:/Users/pedro/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/@oai/artifact-tool/dist/artifact_tool.mjs";

const pptx = "C:/codigos/Processamento de Voz/Trab_ProcVoz_2026/docs/academic/output/bookclub_apresentacao_2026_clara.pptx";
const previewDir = "C:/codigos/Processamento de Voz/Trab_ProcVoz_2026/docs/academic/.build/previews";
await fs.mkdir(previewDir, { recursive: true });
const deck = await PresentationFile.importPptx(await FileBlob.load(pptx));
console.log(`slides=${deck.slides.items.length}`);
for (const [index, slide] of deck.slides.items.entries()) {
  const png = await deck.export({ slide, format: "png", scale: 1 });
  await fs.writeFile(`${previewDir}/slide-${String(index + 1).padStart(2, "0")}.png`, new Uint8Array(await png.arrayBuffer()));
}
const montage = await deck.export({ format: "webp", montage: true });
await fs.writeFile(`${previewDir}/montage.webp`, new Uint8Array(await montage.arrayBuffer()));
