/**
 * app.js — Alpine.js entry-point for Play.Infra.
 *
 * Composes authMixin + featuresMixin into a single x-data store.
 * All lib/ and mixin/ scripts must be loaded before this file.
 */

/* eslint-disable no-undef */

window.appStore = function () {
  return {
    // Spread mixins
    ...authMixin(),
    ...featuresMixin(),
    ...skillsMixin(),
    currentTheme: localStorage.getItem('play_infra_theme') || 'light',
    
    themes: [
      { id: 'dark', name: 'Dark Mode' },
      { id: 'light', name: 'Solarized Light' },
      { id: 'mint', name: 'Cool Mint Green' },
      { id: 'olive', name: 'Warm Olive' },
      { id: 'matcha', name: 'True Matcha' }
    ],

    setTheme(themeId) {
      this.currentTheme = themeId;
      localStorage.setItem('play_infra_theme', themeId);
      
      document.documentElement.classList.remove('light-theme', 'theme-mint', 'theme-olive', 'theme-matcha');
      
      if (themeId === 'light') document.documentElement.classList.add('light-theme');
      else if (themeId === 'mint') document.documentElement.classList.add('theme-mint');
      else if (themeId === 'olive') document.documentElement.classList.add('theme-olive');
      else if (themeId === 'matcha') document.documentElement.classList.add('theme-matcha');
    },

    init() {
      console.log('[Play.Infra] Initialising…');
      // Migration from old light-theme toggle
      if (localStorage.getItem('play_infra_light_theme') === 'false') {
        this.setTheme('dark');
        localStorage.removeItem('play_infra_light_theme');
      } else {
        this.setTheme(this.currentTheme);
      }
      initMermaid();
      configureMarked();
      this.initAuth();
    },
  };
};
