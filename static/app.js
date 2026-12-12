document.addEventListener('submit', function (event) {
  if (event.target.classList.contains('confirm-delete') && !window.confirm('Permanently delete this file?')) event.preventDefault();
});

document.addEventListener('error', function (event) {
  const element = event.target;
  if (!(element instanceof HTMLVideoElement || element instanceof HTMLSourceElement)) return;
  const preview = element.closest('.video-preview');
  const message = preview && preview.querySelector('.video-help');
  if (message) message.textContent = 'This video could not be played in this browser. Download it or use MP4 (H.264/AAC) or WebM (VP8/VP9).';
}, true);
