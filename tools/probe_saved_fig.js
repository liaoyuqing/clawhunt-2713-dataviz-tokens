/* Read-only probe of the delivered, Figma-saved .fig using the OpenPencil CLI (0.18.0).
 * It only reads pages, variable collections/values, frames, paints and text layers; it
 * does not write to the document. Usage (stdout is JSON):
 *   openpencil eval design/figma/2713-dataviz-tokens.fig --stdin --json < tools/probe_openpencil_saved_fig.js
 * The checked-in result is design/figma/run/openpencil-saved-fig-probe.json.
 */
const cols = await figma.variables.getLocalVariableCollectionsAsync();
const vars = await figma.variables.getLocalVariablesAsync('COLOR');
const col = cols.length === 1 ? cols[0] : null;
const inCol = col ? vars.filter(v => v.variableCollectionId === col.id) : [];
const pages = figma.root.children.map(p => ({ id: p.id, name: p.name, children: p.children.length }));
const page = figma.currentPage;
const names = inCol.map(v => v.name).sort();
const valuesByMode = {};
if (col) {
  for (const v of inCol) {
    const vals = {};
    for (const m of col.modes) {
      const c = v.valuesByMode[m.modeId];
      vals[m.name] = c ? { r: c.r, g: c.g, b: c.b, a: typeof c.a === 'number' ? c.a : 1, rgb: [Math.round(c.r * 255), Math.round(c.g * 255), Math.round(c.b * 255)] } : null;
    }
    valuesByMode[v.name] = vals;
  }
}
const frames = page.children.map(f => {
  const kids = [f].concat(f.findAll(() => true));
  const types = {}; const used = {};
  let bound = 0, unbound = 0; const texts = [];
  for (const n of kids) {
    types[n.type] = (types[n.type] || 0) + 1;
    if (n.type === 'TEXT') texts.push(n.characters);
    for (const field of ['fills', 'strokes']) {
      const ps = n[field]; if (!Array.isArray(ps)) continue;
      for (const p of ps) {
        if (!p || p.visible === false || p.type !== 'SOLID') continue;
        const b = p.boundVariables && p.boundVariables.color;
        if (b && b.id) { bound++; const v = inCol.find(x => x.id === b.id); const k = v ? v.name : 'UNKNOWN'; used[k] = (used[k] || 0) + 1; } else unbound++;
      }
    }
  }
  return { id: f.id, name: f.name, type: f.type, x: f.x, y: f.y, width: f.width, height: f.height, nodeCount: kids.length, types, boundPaints: bound, unboundSolidPaints: unbound, distinctBoundVariables: Object.keys(used).length, usedVars: used, explicitVariableModes: f.explicitVariableModes, resolvedVariableModes: f.resolvedVariableModes, texts };
});
return { schema: 'clawforge-2713-openpencil-saved-probe/v1', tool: 'openpencil eval --json', page: { id: page.id, name: page.name, pages }, collections: cols.map(c => ({ id: c.id, name: c.name, modes: c.modes, defaultModeId: c.defaultModeId, variableCount: c.variableIds.length })), colorVariables: inCol.length, names, valuesByMode, frames };
