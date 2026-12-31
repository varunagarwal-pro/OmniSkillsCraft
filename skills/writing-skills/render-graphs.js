#!/usr/bin/env node

/**
 * Render graphviz diagrams from a skill's SKILL.md to SVG files.
 *
 * Usage:
 *   ./render-graphs.js <skill-directory>           # Render each diagram separately
 *   ./render-graphs.js <skill-directory> --combine # Combine all into one diagram
 *
 * Extracts all ```dot blocks from SKILL.md and renders to SVG.
 * Useful for helping your human partner visualize the process flows.
 *
 * Requires: graphviz (dot) installed on system
 */

import * as fs from 'fs';
import * as path from 'path';
import { execFileSync } from 'child_process';

function extractDotBlocks(markdown) {
  const blocks = [];
  const regex = /```dot\r?\n([\s\S]*?)```/g;
  let match;

  while ((match = regex.exec(markdown)) !== null) {
    const content = match[1].trim();

    const nameMatch = content.replace(LEADING_DOT_TRIVIA, '').match(/^(?:strict\s+)?digraph\s+(\w+)/i);
    const name = nameMatch ? nameMatch[1] : `graph_${blocks.length + 1}`;

    blocks.push({ name, content });
  }

  return blocks;
}

const DOT_TRIVIA = String.raw`(?:\s|\/\/[^\r\n]*|\/\*[\s\S]*?\*\/|#[^\r\n]*)*`;
const LEADING_DOT_TRIVIA = new RegExp(`^${DOT_TRIVIA}`);
const TRAILING_DOT_TRIVIA = new RegExp(`^${DOT_TRIVIA}$`);
const DIRECTED_HEADER = /^(?:strict\s+)?digraph\b\s*(?:(?:"(?:\\[\s\S]|[^"\\])*"|[\w\u0080-\uFFFF]+|-?(?:\d+(?:\.\d*)?|\.\d+))\s*)?\{/i;

function htmlLabelEnd(dot, start) {
  // An HTML ID has balanced angle brackets, with quoted attributes and XML comments.
  const tokens = /<!--[\s\S]*?-->|[\w.:-]+\s*=\s*(?:"[^"]*"|'[^']*')|[<>]/g;
  tokens.lastIndex = start + 1;
  let depth = 1;
  for (let token; (token = tokens.exec(dot));) {
    if (token[0] === '<') depth++;
    if (token[0] === '>' && --depth === 0) return tokens.lastIndex;
  }
  return -1;
}

function extractGraphBody(dotContent) {
  const dot = dotContent.replace(LEADING_DOT_TRIVIA, '');
  const header = DIRECTED_HEADER.exec(dot);
  if (header) {
    // Ignore braces in strings, comments and HTML IDs without changing the body.
    const tokens = /"(?:\\[\s\S]|[^"\\])*"|\/\/[^\r\n]*|\/\*[\s\S]*?\*\/|^[ \t]*#[^\r\n]*|\/\*|[{}<"]/gm;
    const start = header[0].length;
    tokens.lastIndex = start;
    let depth = 1;
    for (let token; (token = tokens.exec(dot));) {
      if (token[0] === '"' || token[0] === '/*') break;
      if (token[0] === '<') {
        const end = htmlLabelEnd(dot, token.index);
        if (end < 0) break;
        tokens.lastIndex = end;
      }
      if (token[0] === '{') depth++;
      if (token[0] === '}' && --depth === 0) {
        if (TRAILING_DOT_TRIVIA.test(dot.slice(tokens.lastIndex))) return dot.slice(start, token.index).trim();
        break;
      }
    }
  }
  throw new Error('Unsupported DOT graph in combined mode. Render it separately or provide a complete directed graph.');


}

function combineGraphs(blocks, skillName) {
  const bodies = blocks.map((block, i) => {
    const body = extractGraphBody(block.content);
    // Wrap each subgraph in a cluster for visual grouping
    return `  subgraph cluster_${i} {
    label="${block.name}";
    ${body.split('\n').map(line => '  ' + line).join('\n')}
  }`;
  });

  return `digraph ${skillName}_combined {
  rankdir=TB;
  compound=true;
  newrank=true;

${bodies.join('\n\n')}
}`;
}

function renderToSvg(dotContent) {
  try {
    return execFileSync('dot', ['-Tsvg'], {
      input: dotContent,
      encoding: 'utf-8',
      maxBuffer: 10 * 1024 * 1024
    });
  } catch (err) {
    console.error('Error running dot:', err.message);
    if (err.stderr) console.error(err.stderr.toString());
    return null;
  }
}

function main() {
  const args = process.argv.slice(2);
  const combine = args.includes('--combine');
  const skillDirArg = args.find(a => !a.startsWith('--'));

  if (!skillDirArg) {
    console.error('Usage: render-graphs.js <skill-directory> [--combine]');
    console.error('');
    console.error('Options:');
    console.error('  --combine    Combine all diagrams into one SVG');
    console.error('');
    console.error('Example:');
    console.error('  ./render-graphs.js ../subagent-driven-development');
    console.error('  ./render-graphs.js ../subagent-driven-development --combine');
    process.exit(1);
  }

  const skillDir = path.resolve(skillDirArg);
  const skillFile = path.join(skillDir, 'SKILL.md');
  const skillName = path.basename(skillDir).replace(/-/g, '_');

  if (!fs.existsSync(skillFile)) {
    console.error(`Error: ${skillFile} not found`);
    process.exit(1);
  }

  // Check if dot is available. Run the binary directly rather than probing
  // with `which`, which is not a command on Windows.
  try {
    execFileSync('dot', ['-V'], { stdio: 'ignore' });
  } catch {
    console.error('Error: graphviz (dot) not found. Install with:');
    console.error('  brew install graphviz    # macOS');
    console.error('  apt install graphviz     # Linux');
    process.exit(1);
  }

  const markdown = fs.readFileSync(skillFile, 'utf-8');
  const blocks = extractDotBlocks(markdown);

  if (blocks.length === 0) {
    console.log('No ```dot blocks found in', skillFile);
    process.exit(0);
  }

  console.log(`Found ${blocks.length} diagram(s) in ${path.basename(skillDir)}/SKILL.md`);

  const outputDir = path.join(skillDir, 'diagrams');
  if (!fs.existsSync(outputDir)) {
    fs.mkdirSync(outputDir);
  }

  let hadFailure = false;

  if (combine) {
    // Combine all graphs into one
    const combined = combineGraphs(blocks, skillName);
    const svg = renderToSvg(combined);
    if (svg) {
      const outputPath = path.join(outputDir, `${skillName}_combined.svg`);
      fs.writeFileSync(outputPath, svg);
      console.log(`  Rendered: ${skillName}_combined.svg`);

      // Also write the dot source for debugging
      const dotPath = path.join(outputDir, `${skillName}_combined.dot`);
      fs.writeFileSync(dotPath, combined);
      console.log(`  Source: ${skillName}_combined.dot`);
    } else {
      console.error('  Failed to render combined diagram');
      hadFailure = true;
    }
  } else {
    // Reserve original names so a generated suffix cannot take another graph's name.
    const originalNames = new Set(blocks.map(block => block.name.toLowerCase()));
    const usedNames = new Set();
    for (const block of blocks) {
      let name = block.name;
      if (usedNames.has(name.toLowerCase())) {
        let suffix = 2;
        do {
          name = `${block.name}_${suffix++}`;
        } while (originalNames.has(name.toLowerCase()) || usedNames.has(name.toLowerCase()));
      }
      usedNames.add(name.toLowerCase());
      const svg = renderToSvg(block.content);
      if (svg) {
        const outputPath = path.join(outputDir, `${name}.svg`);
        fs.writeFileSync(outputPath, svg);
        console.log(`  Rendered: ${name}.svg`);
      } else {
        console.error(`  Failed: ${block.name}`);
        hadFailure = true;
      }
    }
  }

  console.log(`\nOutput: ${outputDir}/`);

  if (hadFailure) {
    process.exit(1);
  }
}

main();
