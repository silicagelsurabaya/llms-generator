import fs from "fs";

export function writeFile(path, content) {
  fs.writeFileSync(path, content);
  console.log(`✔ File updated: ${path}`);
}

export function readJSON(path) {
  return JSON.parse(fs.readFileSync(path, "utf8"));
}
