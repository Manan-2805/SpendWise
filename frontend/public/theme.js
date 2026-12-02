(() => {
  let theme = 'system'
  try { theme = localStorage.getItem('theme') || theme } catch { /* Storage may be unavailable. */ }
  const dark = theme === 'dark' || (theme !== 'light' && matchMedia('(prefers-color-scheme: dark)').matches)
  document.documentElement.classList.add(dark ? 'dark' : 'light')
})()
