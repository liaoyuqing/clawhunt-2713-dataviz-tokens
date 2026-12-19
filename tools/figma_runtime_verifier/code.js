(async () => {
  try {
    const cols = await figma.variables.getLocalVariableCollectionsAsync();
    const vars = await figma.variables.getLocalVariablesAsync('COLOR');
    const col = cols.find(c => c.name === 'Brand color') || null;
    const inCol = col ? vars.filter(v => v.variableCollectionId === col.id) : [];
    const variableReport = { collection: col ? { id: col.id, name: col.name, modes: col.modes.map(m => ({modeId:m.modeId,name:m.name})), defaultModeId: col.defaultModeId, variableCount: col.variableIds.length } : null, otherCollections: cols.filter(c => c.name !== 'Brand color').map(c => c.name), colorVariables: inCol.length, missingModeValue: [], values: {} };
    if (col) {
      for (const v of inCol) {
        for (const m of col.modes) {
          if (!v.valuesByMode[m.modeId]) variableReport.missingModeValue.push(v.name + '@' + m.name);
        }
      }
      for (const name of ['color/bg/page','color/brand/6','color/text/1','color/chart/categorical/1']) {
        const v = inCol.find(x => x.name === name);
        if (v) { const vals = {}; for (const m of col.modes) { const c = v.valuesByMode[m.modeId]; vals[m.name] = c ? [Math.round(c.r*255),Math.round(c.g*255),Math.round(c.b*255),c.a] : null; } variableReport.values[name] = vals; }
      }
    }
    const page = figma.currentPage;
    const frames = page.children.filter(n => n.type === 'FRAME');
    const frameReports = [];
    for (const fr of frames) {
      const kids = [fr].concat(fr.findAll(() => true));
      let boundPaints = 0, unboundSolid = 0, vector = 0, text = 0, ellipse = 0, rect = 0;
      const explicit = col ? (fr.explicitVariableModes && fr.explicitVariableModes[col.id]) || null : null;
      const resolved = col ? (fr.resolvedVariableModes && fr.resolvedVariableModes[col.id]) || null : null;
      const usedVars = {};
      for (const n of kids) {
        if (n.type === 'TEXT') text++; else if (n.type === 'VECTOR') vector++; else if (n.type === 'ELLIPSE') ellipse++; else if (n.type === 'RECTANGLE') rect++;
        for (const field of ['fills','strokes']) { const paints = n[field]; if (!Array.isArray(paints)) continue; for (const p of paints) { if (!p || p.visible === false) continue; if (p.type !== 'SOLID') continue; const b = p.boundVariables && p.boundVariables.color; if (b && b.id) { boundPaints++; const v = inCol.find(x => x.id === b.id); const key = v ? v.name : 'UNKNOWN'; usedVars[key] = (usedVars[key]||0)+1; } else { unboundSolid++; } } }
      }
      frameReports.push({ id: fr.id, name: fr.name, width: fr.width, height: fr.height, explicitModeId: explicit, resolvedModeId: resolved, explicitModeName: col ? (col.modes.find(m=>m.modeId===explicit)||{}).name || null : null, resolvedModeName: col ? (col.modes.find(m=>m.modeId===resolved)||{}).name || null : null, nodeCount: kids.length, text, rect, ellipse, vector, boundPaints, unboundSolidPaints: unboundSolid, distinctBoundVariables: Object.keys(usedVars).length, usedVars });
    }
    const report = { schema: 'clawforge-2713-readonly-runtime-verify/v1', generatedAt: new Date().toISOString(), page: { id: page.id, name: page.name, topLevel: page.children.map(n => ({id:n.id,name:n.name,type:n.type})) }, variableReport, frameReports };
    const html = '<html><body style="margin:0;padding:12px;font-family:monospace"><h3 id="title">2713 read-only runtime report</h3><textarea id="out" style="width:100%;height:640px">'+JSON.stringify(report,null,2).replace(/&/g,'&amp;').replace(/</g,'&lt;')+'</textarea></body></html>';
    figma.showUI(html, {width:800,height:760});
    figma.notify('2713 read-only verify complete: '+frames.length+' frames, '+inCol.length+' vars');
  } catch (e) { try { figma.showUI('<html><body><pre>ERR '+String(e)+' '+(e.stack||'')+'</pre></body></html>',{width:800,height:600}); } catch(e2) { figma.notify('2713 verify ERR '+String(e),{timeout:30000,error:true}); } }
})();