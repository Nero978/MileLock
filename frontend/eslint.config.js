import js from '@eslint/js'
import prettier from 'eslint-config-prettier/flat'
import vue from 'eslint-plugin-vue'
import globals from 'globals'

export default [
  { ignores: ['dist/**', '.wrangler/**'] },
  js.configs.recommended,
  ...vue.configs['flat/recommended'],
  {
    files: ['src/**/*.{js,vue}'],
    languageOptions: { globals: globals.browser },
  },
  {
    files: ['src/**/*.vue'],
    // Provided by the TDesign resolver in unplugin-auto-import.
    languageOptions: { globals: { MessagePlugin: 'readonly' } },
  },
  { files: ['test/**/*.js'], languageOptions: { globals: { ...globals.node, ...globals.worker } } },
  { files: ['worker/**/*.js'], languageOptions: { globals: globals.worker } },
  prettier,
]
