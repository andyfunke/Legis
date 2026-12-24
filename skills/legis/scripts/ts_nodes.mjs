// Parser half of spot_heal.py for TypeScript. TYPESCRIPT names the installed `typescript` package.
// usage: node ts_nodes.mjs outline FILE | single NAME FILE_WITH_PATCH | blank FILE | sites SUFFIX < FILE
import { createHash } from 'crypto';
import { createRequire } from 'module';
import fs from 'fs';
const require = createRequire(import.meta.url);
const ts = require(process.env.TYPESCRIPT || 'typescript');

const parse = (text) => ts.createSourceFile('x.ts', text, ts.ScriptTarget.Latest, true);

function named(node) {
  if ((ts.isFunctionDeclaration(node) || ts.isMethodDeclaration(node)) && node.name && node.body) {
    const owner = node.parent && ts.isClassLike(node.parent) && node.parent.name
      ? node.parent.name.text + '.' : '';
    return { name: owner + node.name.getText(), node, holder: node };
  }
  if (ts.isVariableDeclaration(node) && node.initializer && ts.isIdentifier(node.name)
      && (ts.isArrowFunction(node.initializer) || ts.isFunctionExpression(node.initializer))) {
    return { name: node.name.text, node: node.initializer, holder: node.parent.parent };
  }
  return null;
}

// Token stream with locally declared names numbered, so layout and renaming do not count.
function fingerprint(root) {
  const local = new Set();
  const collect = (n) => {
    if ((ts.isParameter(n) || ts.isVariableDeclaration(n)) && ts.isIdentifier(n.name)) local.add(n.name.text);
    ts.forEachChild(n, collect);
  };
  ts.forEachChild(root, collect);
  const seen = new Map();
  const out = [];
  const walk = (n) => {
    if (n.kind === ts.SyntaxKind.ParenthesizedExpression) return walk(n.expression);
    const children = n.getChildren().filter((c) => c.kind < ts.SyntaxKind.FirstJSDocNode || c.kind > ts.SyntaxKind.LastJSDocNode);
    if (children.length) return children.forEach(walk);
    if (n.kind === ts.SyntaxKind.SemicolonToken) return;
    let text = n.getText();
    const property = n.parent && ts.isPropertyAccessExpression(n.parent) && n.parent.name === n;
    if (ts.isIdentifier(n) && local.has(text) && !property) {
      if (!seen.has(text)) seen.set(text, 'v' + seen.size);
      text = seen.get(text);
    }
    out.push(text);
  };
  walk(root);
  return out.join(' ');
}

function outline(text) {
  const source = parse(text);
  const found = [];
  const visit = (n, outer) => {
    const hit = named(n);
    if (hit) {
      // The name canary sites use, so both graphs can be compared.
      const qualified = outer ? outer + '.' + hit.name : hit.name;
      outer = qualified;
      const calls = [];
      const inner = (c) => {
        if (ts.isCallExpression(c)) {
          const e = c.expression;
          calls.push(ts.isPropertyAccessExpression(e) ? e.name.text : e.getText());
        }
        ts.forEachChild(c, inner);
      };
      inner(hit.node);
      const start = hit.holder.getStart(), end = hit.holder.getEnd();
      found.push({
        name: hit.name, qualified, start, end, calls, fingerprint: fingerprint(hit.holder),
        line: source.getLineAndCharacterOfPosition(start).line + 1,
        endLine: source.getLineAndCharacterOfPosition(end).line + 1,
      });
    }
    ts.forEachChild(n, (c) => visit(c, outer));
  };
  visit(source);
  return { nodes: found, errors: source.parseDiagnostics.map((d) => String(ts.flattenDiagnosticMessageText(d.messageText, ' '))) };
}

// The same source with every function body returning nothing, for the blank run.
function blank(text) {
  const source = parse(text);
  const edits = [];
  const visit = (n) => {
    if (ts.isFunctionLike(n) && n.body) {
      const value = ts.isConstructorDeclaration(n) ? '{ }'
        : ts.isBlock(n.body) ? '{ return undefined as any; }' : '(undefined as any)';
      edits.push([n.body.getStart(), n.body.getEnd(), value]);
      return;
    }
    ts.forEachChild(n, visit);
  };
  visit(source);
  return edits.sort((x, y) => y[0] - x[0])
    .reduce((out, [s, e, t]) => out.slice(0, s) + t + out.slice(e), text);
}

// Where a canary may go: just inside the brace of a function, a branch arm or a loop body.
// Positions are code points, as Python counts them.
function sites(text, suffix) {
  const source = ts.createSourceFile('x' + suffix, text, ts.ScriptTarget.Latest, true);
  const found = [], gaps = [];
  const line = (n) => source.getLineAndCharacterOfPosition(n.getStart(source)).line + 1;
  const add = (fn, kind, block) => {
    if (!ts.isBlock(block)) {
      gaps.push({ function: fn, kind, line: line(block), why: 'no braces' });
      return;
    }
    found.push({
      position: [...text.slice(0, block.getStart(source) + 1)].length, line: line(block),
      function: fn, kind, block: block.statements.length ? digest(fingerprint(block.statements[0])) : '',
    });
  };
  const visit = (n, fn, outer) => {
    if (ts.isConstructorDeclaration(n) && n.body) {
      gaps.push({ function: 'constructor', kind: 'enter', line: line(n), why: 'constructor' });
      return;
    }
    const hit = named(n);
    if (hit) {
      fn = outer ? outer + '.' + hit.name : hit.name;
      add(fn, 'enter', hit.node.body);
      outer = fn;
    } else if (fn && ts.isIfStatement(n)) {
      add(fn, 'arm', n.thenStatement);
      if (n.elseStatement && !ts.isIfStatement(n.elseStatement)) add(fn, 'arm', n.elseStatement);
    } else if (fn && ts.isCatchClause(n)) {
      add(fn, 'arm', n.block);
    } else if (fn && (ts.isForStatement(n) || ts.isForOfStatement(n) || ts.isForInStatement(n)
        || ts.isWhileStatement(n) || ts.isDoStatement(n))) {
      add(fn, 'loop', n.statement);
    }
    ts.forEachChild(n, (c) => visit(c, fn, outer));
  };
  visit(source, null, null);
  return { sites: found, gaps, errors: source.parseDiagnostics.map((d) => String(ts.flattenDiagnosticMessageText(d.messageText, ' '))) };
}

const digest = (text) => createHash('sha256').update(text).digest('hex').slice(0, 16);

const [mode, a, b] = process.argv.slice(2);
if (mode === 'sites') {
  process.stdout.write(JSON.stringify(sites(fs.readFileSync(0, 'utf8'), a)));
} else if (mode === 'blank') {
  process.stdout.write(blank(fs.readFileSync(a, 'utf8')));
} else if (mode === 'outline') {
  process.stdout.write(JSON.stringify(outline(fs.readFileSync(a, 'utf8'))));
} else {
  // The patch must be exactly one function or method of the expected name.
  const text = fs.readFileSync(b, 'utf8');
  const method = a.includes('.');
  const source = parse(method ? `class ${a.split('.')[0]} {\n${text}\n}` : text);
  const members = method && source.statements.length === 1 && ts.isClassDeclaration(source.statements[0])
    ? source.statements[0].members : source.statements;
  const result = outline(method ? `class ${a.split('.')[0]} {\n${text}\n}` : text);
  const ok = !result.errors.length && members.length === 1
    && (method ? source.statements.length === 1 : true)
    && result.nodes.some((n) => n.name === a);
  const node = result.nodes.find((n) => n.name === a);
  process.stdout.write(JSON.stringify({ ok, fingerprint: node ? node.fingerprint : null }));
}
