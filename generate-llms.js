import fs from "fs";

const content = {
  generatedAt: new Date().toISOString(),
  message: "LLMS file updated"
};

fs.writeFileSync("llms-full.json", JSON.stringify(content, null, 2));
console.log("LLMS file updated.");
