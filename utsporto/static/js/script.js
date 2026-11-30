document.querySelectorAll('a[href]').forEach(a => {
  if (a.origin === location.origin && a.pathname === location.pathname) a.classList.add('current');
});
