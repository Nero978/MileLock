<template>
  <header class="site-header">
    <nav aria-label="Main navigation" class="shell navigation">
      <RouterLink class="brand" to="/">MileLock</RouterLink>
      <RouterLink to="/status">System status</RouterLink>
    </nav>
  </header>
  <main class="shell">
    <RouterView />
  </main>
</template>
