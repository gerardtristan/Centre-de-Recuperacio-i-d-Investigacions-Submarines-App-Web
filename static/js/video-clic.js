/* T-M07-19 (RN-M07-09, CA-M07-25): YouTube amb clic per carregar. Fins al clic no hi ha cap iframe ni cap
   petició a Google; en prémer, un iframe de youtube-nocookie.com amb el mateix títol. Mateix origen, sense
   dependències; s'enllaça una sola vegada encara que la pàgina tingui diversos vídeos. */
(function () {
  'use strict';
  if (window.crisVideoClic) return;
  window.crisVideoClic = true;
  document.addEventListener('click', function (e) {
    const boto = e.target.closest('.bloc-video-play');
    const marc = boto && boto.closest('[data-video-clic]');
    if (!marc) return;
    const id = marc.dataset.youtubeId || '';
    if (!/^[A-Za-z0-9_-]{11}$/.test(id)) return;  // l'esquema ja ho valida al servidor
    const iframe = document.createElement('iframe');
    iframe.src = 'https://www.youtube-nocookie.com/embed/' + id + '?autoplay=1';
    iframe.title = marc.dataset.titol || '';
    iframe.allow = 'autoplay; encrypted-media; picture-in-picture; fullscreen';
    iframe.referrerPolicy = 'strict-origin-when-cross-origin';
    marc.replaceChildren(iframe);
    iframe.focus();
  });
})();
