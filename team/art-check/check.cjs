// Local, self-contained GLB exports only. Never resolve external resources.
const fs = require("node:fs");
const path = require("node:path");
const validator = require("gltf-validator");

async function inspect(file) {
  if (path.extname(file).toLowerCase() !== ".glb") throw Error("Expected a .glb export");
  const bytes = fs.readFileSync(file);
  if (bytes.toString("ascii", 0, 4) !== "glTF") throw Error("Missing GLB header");
  const report = await validator.validateBytes(bytes, {
    format: "glb",
    externalResourceFunction: async () => { throw Error("Embed all resources in the GLB"); }
  });
  const {numErrors, numWarnings, messages} = report.issues;
  const info = report.info || {};
  console.log(file, "-", numErrors, "errors,", numWarnings, "warnings,",
    info.totalTriangleCount ?? "unknown", "triangles,", info.materialCount ?? "unknown", "materials");
  for (const item of messages.filter(m => m.severity <= 1).slice(0, 10)) {
    console.log(item.code, item.pointer || "", item.message);
  }
  if (numErrors || !info.totalTriangleCount) {
    if (!numErrors) console.error("No triangles in this model");
    process.exitCode = 1;
  }
}

(async () => {
  if (process.argv.length < 3) {
    console.error("Give one or more .glb model paths");
    process.exitCode = 2;
  }
  for (const file of process.argv.slice(2)) {
    try {
      await inspect(file);
    } catch (error) {
      console.error(file, error.message);
      process.exitCode = 1;
    }
  }
})();
