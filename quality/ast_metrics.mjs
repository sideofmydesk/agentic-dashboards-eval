// Structure counts the linters don't give: classes and methods per class, functions per
// module, React components, custom hooks, exports and imports. Uses the TypeScript parser only
// (no type checking, nothing executed). Usage: node ast_metrics.mjs <file>... > ast.json
import fs from "node:fs";
import { createRequire } from "node:module";
const require = createRequire(import.meta.url);
const ts = require("typescript");
const kindOf = (f) => f.endsWith(".tsx") ? ts.ScriptKind.TSX : f.endsWith(".ts") ? ts.ScriptKind.TS
  : f.endsWith(".jsx") ? ts.ScriptKind.JSX : ts.ScriptKind.JS;
const files = [];
for (const file of process.argv.slice(2)) {
  const sf = ts.createSourceFile(file, fs.readFileSync(file, "utf8"), ts.ScriptTarget.Latest, true, kindOf(file));
  const m = { file, functions: 0, components: [], hooks: [], classes: [], exports: 0, imports: 0 };
  const hasJsx = (n) => { let f = false; const v = (c) => { if (f) return;
    if (ts.isJsxElement(c) || ts.isJsxSelfClosingElement(c) || ts.isJsxFragment(c)) { f = true; return; }
    ts.forEachChild(c, v); }; ts.forEachChild(n, v); return f; };
  const nameOf = (n) => {
    if (n.name && ts.isIdentifier(n.name)) return n.name.text;
    const p = n.parent;
    if (p && ts.isVariableDeclaration(p) && ts.isIdentifier(p.name)) return p.name.text;
    // forwardRef(() => ...), memo(function X() ...)
    if (p && ts.isCallExpression(p) && p.parent && ts.isVariableDeclaration(p.parent) && ts.isIdentifier(p.parent.name)) return p.parent.name.text;
    return "";
  };
  const visit = (n) => {
    if (ts.isImportDeclaration(n)) m.imports++;
    if (ts.isExportAssignment(n) || ts.isExportDeclaration(n)) m.exports++;
    if (ts.canHaveModifiers(n) && (ts.getModifiers(n) || []).some((x) => x.kind === ts.SyntaxKind.ExportKeyword)) m.exports++;
    if (ts.isFunctionDeclaration(n) || ts.isFunctionExpression(n) || ts.isArrowFunction(n)) {
      m.functions++;
      const name = nameOf(n);
      if (/^use[A-Z0-9]/.test(name)) m.hooks.push(name);
      else if (/^[A-Z]/.test(name) && hasJsx(n)) m.components.push(name);
    }
    if (ts.isClassDeclaration(n) || ts.isClassExpression(n)) {
      const methods = n.members.filter((x) => ts.isMethodDeclaration(x) || ts.isGetAccessor(x) || ts.isSetAccessor(x)
        || (ts.isPropertyDeclaration(x) && x.initializer && (ts.isArrowFunction(x.initializer) || ts.isFunctionExpression(x.initializer)))).length;
      const fields = n.members.filter((x) => ts.isPropertyDeclaration(x)).length;
      m.classes.push({ name: n.name ? n.name.text : "(anonymous)", methods, fields });
    }
    ts.forEachChild(n, visit);
  };
  visit(sf);
  files.push(m);
}
process.stdout.write(JSON.stringify({ files }, null, 1));
