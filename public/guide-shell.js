const picker = document.querySelector('.visit-china-homebar select');
picker.addEventListener('change', () => location.assign('../' + picker.value + '/'));
window.addEventListener('pageshow', () => {
  picker.value = document.querySelector('meta[name="visit-china-id"]').content;
});
