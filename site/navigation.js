function readLanguage() {
  try {
    return localStorage.getItem('oas-lang') === 'en' ? 'en' : 'zh';
  } catch {
    return null;
  }
}

function rememberLanguage(language) {
  try {
    localStorage.setItem('oas-lang', language);
  } catch {
    // Language URLs and document mirrors still work when storage is unavailable.
  }
}

const mirrorLink = document.getElementById('document-language');
if (mirrorLink) {
  const mirror = new URL(mirrorLink.href);
  const updateMirror = () => {
    mirror.hash = /^#(?:DEF|PAT|CHK)-\d{2}-\d{2}$/.test(location.hash) ? location.hash : '';
    mirrorLink.href = mirror;
  };
  updateMirror();
  window.addEventListener('hashchange', updateMirror);
  mirrorLink.addEventListener('click', () => {
    rememberLanguage(mirrorLink.hreflang === 'en' ? 'en' : 'zh');
  });
}
