// Measurement pass: every limit is set to 0 so ESLint reports the actual value for EVERY
// function or file (e.g. "complexity of 7"). quality_summary.py parses those numbers into
// distributions. Thresholds for the "over the limit" counts live in quality_summary.py.
import tseslint from "typescript-eslint";
import sonarjs from "eslint-plugin-sonarjs";
export default [
  { files: ["**/*.{js,jsx,ts,tsx,mjs,cjs}"],
    languageOptions: { parser: tseslint.parser, ecmaVersion: "latest", sourceType: "module",
      parserOptions: { ecmaFeatures: { jsx: true } } },
    plugins: { sonarjs },
    linterOptions: { reportUnusedDisableDirectives: "off", noInlineConfig: true },
    rules: {
      "complexity": ["warn", { max: 0 }],                       // McCabe cyclomatic, per function
      "sonarjs/cognitive-complexity": ["warn", 0],              // SonarSource cognitive, per function
      "max-lines-per-function": ["warn", { max: 0, skipBlankLines: true, skipComments: true }],
      "max-statements": ["warn", { max: 0 }],
      "max-params": ["warn", { max: 0 }],
      "max-depth": ["warn", { max: 0 }],
      "max-lines": ["warn", { max: 0, skipBlankLines: true, skipComments: true }],
    } },
];
