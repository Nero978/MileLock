# Frontend organization

- `src/layouts`: public website (`WebLayout`) and authenticated workspace (`AppLayout`).
- `src/router`: lazy-loaded routes, session guard. Project details use
  `/projects/:id`; existing `/projects?project=:id` links redirect to the new URL.
- `src/views`: page entry points. `components/home` contains the landing page sections;
  `components/common` contains shared navigation.
- `src/workspace`: project contracts, wallet/session state and project interactions.
- `test`: all frontend unit tests, including router, input validation, i18n and worker tests.
- `src/i18n`: internationalization setup and all locale messages.
- `src/composables/useTheme.js`: light/dark/system appearance, persisted under
  `milelock-theme`, with system and cross-tab updates. `index.html` applies the preference
  before the app loads to avoid a light flash.
- `src/styles`: TDesign theme integration, base styles, shared layouts and public pages.
- `src/assets`: reused background images and their source attribution.

Routes: `/`, `/login`, `/status`, `/projects`, `/projects/new`, `/projects/:id`, `/wallet`.
The project and wallet routes require a verified session. Unknown URLs show a public 404.
Page titles follow the selected language. No wallet signature or transaction is initiated
by navigation alone.

工作台侧栏参考 pixelbox-front 的组件拆分与布局：`WorkspaceSidebar` 管理菜单，
`SidebarToggle` 提供折叠按钮，`stores/sidebar.js` 保存桌面折叠偏好。手机导航
使用 TDesign Drawer，默认关闭，导航、Escape 或遮罩点击后关闭；桌面偏好与
手机抽屉状态独立。工作台内容独立滚动，切换页面时回到顶部。
