// Try-it page: shows a sample sentence word by word, plays the app voice and highlights the spoken word.
// Ausprobier-Seite: zeigt einen Beispielsatz Wort für Wort, spielt die App-Stimme und markiert das gesprochene Wort.
(function () {
  // Word pairs and word timings (seconds) from the ElevenLabs alignment of each audio file.
  // Wortpaare und Wortzeiten (Sekunden) aus der ElevenLabs-Zeitmarkierung der jeweiligen Tondatei.
  var SAMPLES = {
    en: { sense: 'Ich freue mich darauf.',
      words: [['I', 'Ich'], ['am', 'bin'], ['looking', 'schauend'], ['forward', 'vorwärts'], ['to', 'zu'], ['it.', 'es.']],
      times: [[0, .08], [.16, .27], [.33, .58], [.65, .93], [.96, 1.03], [1.13, 1.62]] },
    es: { sense: 'Ich mag Kaffee.',
      words: [['Me', 'Mir'], ['gusta', 'gefällt'], ['el', 'der'], ['café.', 'Kaffee.']],
      times: [[0, .16], [.2, .46], [.5, .56], [.64, 1.35]] },
    it: { sense: 'Ich vermisse dich.',
      words: [['Mi', 'Mir'], ['manchi.', 'fehlst-du.']],
      times: [[0, .16], [.22, 1.11]] }
  };

  // Source tag from ?v= (like /m/): only short, safe tags, otherwise "web".
  // Quellen-Kennung aus ?v= (wie bei /m/): nur kurze, sichere Kennungen, sonst "web".
  var raw = new URLSearchParams(location.search).get('v') || '';
  var tag = /^[a-z0-9-]{1,30}$/.test(raw) ? raw : 'web';
  var ios = 'https://apps.apple.com/app/apple-store/id6744939323?pt=127767390&ct=probier-' + tag + '&mt=8';
  var android = 'https://play.google.com/store/apps/details?id=com.linguaflow&referrer=' +
    encodeURIComponent('utm_source=probier&utm_campaign=probier-' + tag);

  var ua = navigator.userAgent || '';
  var isIOS = /iPhone|iPad|iPod/.test(ua) || (/Macintosh/.test(ua) && navigator.maxTouchPoints > 1);
  var isAndroid = /Android/.test(ua);

  var wordsEl = document.getElementById('words');
  var senseEl = document.getElementById('sense');
  var playBtn = document.getElementById('play');
  var audio = new Audio();
  audio.preload = 'none';
  var current = 'en';
  var frame = 0;

  function show(lang) {
    current = lang;
    audio.pause();
    audio.src = 'audio/' + lang + '.mp3';
    var s = SAMPLES[lang];
    wordsEl.textContent = '';
    s.words.forEach(function (p) {
      var w = document.createElement('span');
      w.className = 'w';
      var b = document.createElement('b'); b.textContent = p[0];
      var i = document.createElement('i'); i.textContent = p[1];
      w.appendChild(b); w.appendChild(i);
      wordsEl.appendChild(w);
    });
    senseEl.textContent = s.sense;
    document.querySelectorAll('.pills button').forEach(function (btn) {
      btn.setAttribute('aria-pressed', String(btn.dataset.lang === lang));
    });
    playBtn.textContent = '▶ Anhören';
  }

  // Highlight the word whose time span contains the current playback position.
  // Das Wort markieren, in dessen Zeitspanne die aktuelle Abspielposition liegt.
  function tick() {
    var t = audio.currentTime, times = SAMPLES[current].times, spans = wordsEl.children;
    for (var k = 0; k < spans.length; k++) {
      var on = t >= times[k][0] - 0.03 && (k + 1 < times.length ? t < times[k + 1][0] : !audio.ended);
      spans[k].classList.toggle('on', on && !audio.paused);
    }
    if (!audio.paused) frame = requestAnimationFrame(tick);
  }

  audio.addEventListener('play', function () { playBtn.textContent = '■ Stopp'; tick(); });
  audio.addEventListener('pause', function () { cancelAnimationFrame(frame); playBtn.textContent = '↻ Nochmal anhören'; tick(); });
  audio.addEventListener('ended', function () { tick(); });

  playBtn.addEventListener('click', function () {
    if (audio.paused) { audio.currentTime = 0; audio.play(); } else { audio.pause(); }
  });
  document.querySelectorAll('.pills button').forEach(function (btn) {
    btn.addEventListener('click', function () { show(btn.dataset.lang); });
  });

  // Store buttons: tagged links; on a phone only the matching store.
  // Store-Knöpfe: gekennzeichnete Links; am Handy nur der passende Store.
  var iosBtn = document.getElementById('ios'), andBtn = document.getElementById('android');
  iosBtn.href = ios; andBtn.href = android;
  if (isIOS) andBtn.hidden = true;
  if (isAndroid) iosBtn.hidden = true;

  show('en');
})();
