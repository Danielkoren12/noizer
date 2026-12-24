// Each video stays unloaded until the visitor explicitly requests it.
(() => {
  const videos = [...document.querySelectorAll('.portfolio-screen video')];
  for (const v of videos) {
    const play = v.parentElement.querySelector('.portfolio-play');
    const fallback = v.closest('.portfolio-work').querySelector('.portfolio-fallback');
    play.hidden = false;
    play.addEventListener('click', () => {
      for (const other of videos) if (other !== v) other.pause();
      if (!v.getAttribute('src')) v.src = v.dataset.src;
      v.controls = true;
      play.hidden = true;
      v.focus();
      v.play().catch((error) => { if (error.name !== 'AbortError') fallback.hidden = false; });
    });
    v.addEventListener('play', () => {
      fallback.hidden = true;
      for (const other of videos) if (other !== v) other.pause();
    });
    v.addEventListener('error', () => { fallback.hidden = false; });
  }
})();
