import fs from "fs";

const content = `Generated LLMS file at ${new Date().toISOString()}`;

fs.writeFileSync("llms-full.txt", content);

console.log("LLMS TXT file updated.");
