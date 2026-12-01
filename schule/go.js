// School flyer redirect: /schule/?v=<flyer-id, e.g. f01> → App Store (ct=schule-<flyer>) or Google Play (utm_campaign=<flyer>).
// Schul-Flyer-Weiterleitung: /schule/?v=<flyer> → App Store (ct=schule-<flyer>) oder Google Play (utm_campaign=<flyer>).
// Typed address without ?v= counts as "allg". Desktop or unknown devices see both store buttons instead.
// Eingetippte Adresse ohne ?v= zählt als "allg". Computer oder unbekannte Geräte sehen stattdessen beide Store-Knöpfe.
(function () {
  // Only short, safe tags (letters, digits, dash) – anything else becomes "allg".
  // Nur kurze, sichere Kennungen (Buchstaben, Ziffern, Bindestrich) – alles andere wird zu "allg".
  var raw = new URLSearchParams(location.search).get('v') || '';
  var tag = /^[a-z0-9-]{1,30}$/.test(raw) ? raw : 'allg';

  var ios = 'https://apps.apple.com/app/apple-store/id6744939323?pt=127767390&ct=schule-' + tag + '&mt=8';
  var android = 'https://play.google.com/store/apps/details?id=com.linguaflow&referrer=' +
    encodeURIComponent('utm_source=schule&utm_medium=flyer&utm_campaign=' + tag);

  var ua = navigator.userAgent || '';
  // iPadOS reports itself as a Mac – touch points tell them apart.
  // iPadOS meldet sich als Mac – die Touch-Punkte unterscheiden sie.
  var isIOS = /iPhone|iPad|iPod/.test(ua) || (/Macintosh/.test(ua) && navigator.maxTouchPoints > 1);
  var isAndroid = /Android/.test(ua);

  if (isIOS) { location.replace(ios); return; }
  if (isAndroid) { location.replace(android); return; }

  // Desktop: put the tagged links on the buttons.
  // Computer: Knöpfe mit den gekennzeichneten Links versehen.
  document.addEventListener('DOMContentLoaded', function () {
    document.getElementById('ios').href = ios;
    document.getElementById('android').href = android;
  });
})();
