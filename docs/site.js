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
