const buttons = document.querySelectorAll('.tabs button');
const shot = document.querySelector('#shot');
for (const button of buttons) {
  button.addEventListener('click', () => {
    for (const other of buttons) other.setAttribute('aria-pressed', String(other === button));
    shot.src = 'assets/screens/' + button.dataset.screen + '.webp';
    shot.alt = button.dataset.alt;
    shot.parentElement.href = shot.src;
  });
}
