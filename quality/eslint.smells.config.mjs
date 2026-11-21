// Smell pass: SonarSource's own recommended rule set for JS/TS (the rules SonarQube runs),
// at its default thresholds. Counted as code smells / bugs per 1,000 lines.
import tseslint from "typescript-eslint";
import sonarjs from "eslint-plugin-sonarjs";
export default [
  { files: ["**/*.{js,jsx,ts,tsx,mjs,cjs}"],
    languageOptions: { parser: tseslint.parser, ecmaVersion: "latest", sourceType: "module",
      parserOptions: { ecmaFeatures: { jsx: true } } },
    linterOptions: { reportUnusedDisableDirectives: "off", noInlineConfig: true } },
  { ...sonarjs.configs.recommended, files: ["**/*.{js,jsx,ts,tsx,mjs,cjs}"] },
];
