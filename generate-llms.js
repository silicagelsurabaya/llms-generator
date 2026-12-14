import fs from "fs";

const content = `Generated LLMS file at ${new Date().toISOString()}`;

fs.writeFileSync("llms-full.json", content);

console.log("LLMS file updated.");
