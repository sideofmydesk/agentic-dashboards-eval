// Module structure: circular imports and orphan modules. Fan-in/fan-out are computed from the
// JSON output by quality_summary.py.
module.exports = {
  forbidden: [
    { name: "no-circular", severity: "warn", from: {}, to: { circular: true } },
    { name: "no-orphans", severity: "info",
      from: { orphan: true, pathNot: ["\\.d\\.ts$", "(^|/)index\\.(js|jsx|ts|tsx)$", "\\.(css|html)$"] }, to: {} },
  ],
  options: {
    doNotFollow: { path: "node_modules" },
    exclude: { path: "node_modules" },
    tsPreCompilationDeps: true,
    enhancedResolveOptions: { extensions: [".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".json"] },
  },
};
