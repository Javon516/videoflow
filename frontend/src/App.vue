<template>
  <div class="app-shell">
    <header class="app-header">
      <router-link to="/" class="logo">
        <span class="logo-mark">&#9670;</span>
        Video<span class="logo-accent">Flow</span>
      </router-link>
      <nav class="header-nav">
        <router-link to="/" class="nav-link">视频库</router-link>
      </nav>
    </header>
    <main class="app-main">
      <router-view v-slot="{ Component }">
        <transition name="page-fade" mode="out-in">
          <component :is="Component" />
        </transition>
      </router-view>
    </main>
  </div>
</template>

<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&family=Noto+Sans+SC:wght@300;400;500;600;700&family=Noto+Serif+SC:wght@400;600;700&family=JetBrains+Mono:wght@400;500;600&display=swap');

:root {
  /* bg — 暖金流体 */
  --bg-deep: #0f0f0f;
  --bg-elevated: rgba(24, 22, 18, 0.38);
  --bg-card: rgba(26, 23, 19, 0.32);
  --bg-card-hover: rgba(32, 28, 22, 0.4);
  /* text — 暖白系 */
  --text-primary: #f0e8d8;
  --text-secondary: #a09888;
  --text-muted: #706858;
  /* accent — 暖金/琥珀/玫瑰金 */
  --accent-gold: #d4a853;
  --accent-amber: #e8b84b;
  --accent-rosegold: #c9a07c;
  --accent: var(--accent-gold);
  --accent-glow: rgba(212, 168, 83, 0.1);
  --accent-glow-strong: rgba(212, 168, 83, 0.18);
  --success: #8cb880;
  --danger: #c88070;
  /* border */
  --border: rgba(255, 255, 255, 0.06);
  --border-active: rgba(212, 168, 83, 0.25);
  /* radius */
  --radius: 6px;
  --radius-lg: 10px;
  /* fonts */
  --font-display: 'Inter', 'Noto Sans SC', system-ui, -apple-system, sans-serif;
  --font-body: 'Noto Sans SC', system-ui, -apple-system, sans-serif;
  --font-mono: 'JetBrains Mono', 'Courier New', monospace;
  /* shadows */
  --shadow-card: 0 1px 0 rgba(255, 255, 255, 0.02), 0 4px 20px rgba(0, 0, 0, 0.5);
  --shadow-elevated: 0 1px 0 rgba(212, 168, 83, 0.04), 0 8px 32px rgba(0, 0, 0, 0.6);
  --shadow-gold: 0 0 14px rgba(212, 168, 83, 0.12);
  --transition-smooth: 0.28s cubic-bezier(0.22, 0.61, 0.36, 1);
}

* { margin: 0; padding: 0; box-sizing: border-box; }

body {
  background: var(--bg-deep);
  color: var(--text-primary);
  font-family: var(--font-body);
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
  overflow-x: hidden;
  cursor: crosshair;
}

.app-shell {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
  position: relative;
  isolation: isolate;
}

/* ---- header ---- */
.app-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 16px 48px;
  background: rgba(15, 15, 15, 0.5);
  backdrop-filter: blur(8px);
  -webkit-backdrop-filter: blur(8px);
  border-bottom: 1px solid rgba(212, 168, 83, 0.08);
  position: sticky;
  top: 0;
  z-index: 100;
}

.logo {
  font-family: var(--font-display);
  font-size: 1.25rem;
  font-weight: 700;
  color: var(--text-primary);
  text-decoration: none;
  letter-spacing: -0.03em;
  display: flex;
  align-items: center;
  gap: 8px;
  transition: opacity var(--transition-smooth);
}

.logo:hover { opacity: 0.85; }

.logo-mark {
  font-size: 0.55rem;
  color: var(--accent-gold);
  filter: drop-shadow(0 0 6px rgba(212, 168, 83, 0.5));
  animation: logo-pulse 3s ease-in-out infinite;
}

@keyframes logo-pulse {
  0%, 100% { opacity: 0.5; filter: drop-shadow(0 0 4px rgba(212, 168, 83, 0.3)); }
  50% { opacity: 1; filter: drop-shadow(0 0 10px rgba(212, 168, 83, 0.6)); }
}

.logo-accent {
  background: linear-gradient(135deg, var(--accent-gold), var(--accent-amber));
  -webkit-background-clip: text;
  background-clip: text;
  -webkit-text-fill-color: transparent;
}

.header-nav { display: flex; gap: 8px; }

.nav-link {
  font-size: 0.82rem;
  color: var(--text-muted);
  text-decoration: none;
  padding: 6px 14px;
  border-radius: var(--radius);
  border: 1px solid transparent;
  transition: color var(--transition-smooth), background var(--transition-smooth), border-color var(--transition-smooth);
}

.nav-link:hover {
  color: var(--accent-gold);
  background: rgba(212, 168, 83, 0.05);
  border-color: rgba(212, 168, 83, 0.12);
}

/* ---- main ---- */
.app-main {
  flex: 1;
  padding: 48px;
  position: relative;
  z-index: 2;
}

/* ---- page transitions ---- */
.page-fade-enter-active,
.page-fade-leave-active {
  transition: opacity 0.25s ease, transform 0.25s ease;
}

.page-fade-enter-from {
  opacity: 0;
  transform: translateY(12px);
}

.page-fade-leave-to {
  opacity: 0;
  transform: translateY(-12px);
}
</style>
