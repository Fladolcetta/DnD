import js from "@eslint/js";
import globals from "globals";

export default [
  js.configs.recommended,
  {
    files: ["dnd/static/**/*.js", "static/**/*.js"],
    languageOptions: {
      sourceType: "script",
      globals: { ...globals.browser, ...globals.jquery },
    },
    rules: {
      // Templates call top-level functions from inline handlers
      "no-unused-vars": ["error", { vars: "local" }],
    },
  },
];
