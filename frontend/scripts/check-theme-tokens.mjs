// Verifica que toda classe customizada de tema usada nos .tsx existe como
// token --color-* no globals.css. Ignora utilities padrão do Tailwind.
// Tailwind v4 ignora silenciosamente classes desconhecidas, então este check
// fecha a lacuna que build/lint não cobrem.

import { readFileSync, readdirSync, statSync } from "node:fs";
import { join, resolve } from "node:path";

const root = resolve(import.meta.dirname, "..");
const globals = readFileSync(join(root, "app", "globals.css"), "utf8");

const themeBlock = globals.match(/@theme \{([\s\S]*?)\}/);
if (!themeBlock) {
  console.error("FAIL: bloco @theme não encontrado em globals.css");
  process.exit(1);
}
const tokens = new Set(
  [...themeBlock[1].matchAll(/--color-([a-z0-9-]+):/g)].map((m) => m[1]),
);

// utilities padrão do Tailwind que não são tokens custom
const TAILWIND_COLORS = new Set([
  "red", "orange", "amber", "yellow", "lime", "green", "emerald", "teal",
  "cyan", "sky", "blue", "indigo", "violet", "purple", "fuchsia", "pink",
  "rose", "slate", "gray", "zinc", "neutral", "stone", "white", "black",
  "transparent", "current", "inherit",
]);
const TEXT_SIZES = new Set(["xs", "sm", "base", "lg", "xl", "2xl", "3xl", "4xl", "5xl", "6xl"]);
const TEXT_ALIGN = new Set(["left", "center", "right", "justify", "start", "end"]);

// sufixos que indicam utilitário que NÃO é token de cor do tema
function isTailwindColorUtility(prefix, name) {
  if (prefix === "text") {
    return TEXT_SIZES.has(name) || TEXT_ALIGN.has(name) || TAILWIND_COLORS.has(name);
  }
  if (prefix === "divide") {
    return name === "x" || name === "y" || TAILWIND_COLORS.has(name);
  }
  if (prefix === "border") {
    return ["t", "r", "b", "l", "x", "y", "0", "2", "4"].includes(name) || TAILWIND_COLORS.has(name);
  }
  return TAILWIND_COLORS.has(name);
}

function* walk(dir) {
  for (const entry of readdirSync(dir)) {
    const p = join(dir, entry);
    if (statSync(p).isDirectory()) {
      yield* walk(p);
    } else if (p.endsWith(".tsx") || p.endsWith(".ts")) {
      yield p;
    }
  }
}

const used = new Set();
for (const base of ["app", "components"]) {
  for (const file of walk(join(root, base))) {
    const src = readFileSync(file, "utf8");
    for (const m of src.matchAll(/className="([^"]*)"/g)) {
      for (const cls of m[1].split(/\s+/)) {
        for (const prefix of ["bg-", "text-", "border-", "divide-"]) {
          if (cls.startsWith(prefix) && !cls.includes("/") && !cls.includes("[")) {
            const name = cls.slice(prefix.length);
            const bare = prefix.slice(0, -1);
            if (!isTailwindColorUtility(bare, name) && !cls.includes("linear-to-br")) {
              used.add(name);
            }
          }
        }
      }
    }
  }
}

const missing = [...used].filter((t) => !tokens.has(t));
if (missing.length > 0) {
  console.error("FAIL: classes sem token correspondente:", missing.sort().join(", "));
  process.exit(1);
}
console.log(`OK: ${used.size} tokens de tema validados contra @theme`);
