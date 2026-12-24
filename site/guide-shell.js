// Host navigation only: the original map DOM, scripts and input handling are unchanged.
const bar = document.createElement('nav');
bar.className = 'visit-china-homebar';
bar.setAttribute('aria-label', 'VisitChina');
const home = document.createElement('a');
home.href = '/VisitChina/';
home.textContent = 'VisitChina';
const title = document.createElement('span');
title.textContent = document.title;
const destinations = document.createElement('a');
destinations.href = '/VisitChina/#destinations';
destinations.textContent = '选择其他省份 ↗';
bar.append(home, title, destinations);
document.body.prepend(bar);
