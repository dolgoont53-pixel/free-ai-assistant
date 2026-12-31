const steps = document.querySelectorAll('[data-step]');
for (const button of steps) {
  button.addEventListener('click', () => {
    for (const step of steps) {
      const selected = step === button;
      step.setAttribute('aria-pressed', String(selected));
      document.getElementById(step.dataset.step).hidden = !selected;
    }
  });
}
const video = document.querySelector('video');
document.querySelector('.watch').addEventListener('click', event => {
  event.preventDefault();
  video.scrollIntoView({block: 'center'});
  video.play().catch(() => video.focus());
});

const share = document.getElementById('share');
const result = document.getElementById('share-result');
const demoURL = document.querySelector('link[rel="canonical"]').href + '#demo';
if (!navigator.share) share.textContent = 'Copy demo link';
share.hidden = false;
share.addEventListener('click', async () => {
  result.textContent = '';
  if (navigator.share) {
    try {
      await navigator.share({title: 'Mosspeak · A two-file Python demo', url: demoURL});
      return;
    } catch (error) {
      if (error.name === 'AbortError') return;
    }
  }
  try {
    await navigator.clipboard.writeText(demoURL);
    result.textContent = 'Link copied';
  } catch {
    result.textContent = demoURL;
  }
});
