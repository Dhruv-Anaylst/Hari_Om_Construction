// Apply the saved preference before the first paint.
(() => {
  const key = 'hari-om-theme';
  const root = document.documentElement;
  const themeColor = document.querySelector('meta[name="theme-color"]');
  function apply(theme) {
    const light = theme === 'light';
    root.dataset.theme = light ? 'light' : 'dark';
    themeColor.content = light ? '#f9fbfc' : '#0b151f';
    const button = document.querySelector('.theme-toggle');
    if (button) {
      button.title = light ? 'Switch to dark mode' : 'Switch to light mode';
      button.setAttribute('aria-label', button.title);
    }
  }
  try { apply(localStorage.getItem(key)); } catch { apply('dark'); }
  document.addEventListener('DOMContentLoaded', () => {
    apply(root.dataset.theme);
    document.querySelector('.theme-toggle').addEventListener('click', () => {
      apply(root.dataset.theme === 'dark' ? 'light' : 'dark');
      try { localStorage.setItem(key, root.dataset.theme); } catch { /* Private browsing */ }
    });
  });
})();
