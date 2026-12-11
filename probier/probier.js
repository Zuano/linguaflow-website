// Try-it page: shows a sample sentence word by word, plays the app voice and highlights the spoken word.
// Ausprobier-Seite: zeigt einen Beispielsatz Wort für Wort, spielt die App-Stimme und markiert das gesprochene Wort.
(function () {
  // Word pairs and word timings (seconds) from the ElevenLabs alignment of each audio file.
  // Wortpaare und Wortzeiten (Sekunden) aus der ElevenLabs-Zeitmarkierung der jeweiligen Tondatei.
  var SAMPLES = {
    en: { name: 'Englisch', sense: 'Ich freue mich darauf.',
      ask: 'Und was heißt dann „I am looking forward to Friday“?',
      answers: ['Ich schaue am Freitag vorbei.', 'Ich freue mich auf Freitag.', 'Ich fahre am Freitag weiter.'], right: 1,
      words: [['I', 'Ich'], ['am', 'bin'], ['looking', 'schauend'], ['forward', 'vorwärts'], ['to', 'zu'], ['it.', 'es.']],
      times: [[0, .08], [.16, .27], [.33, .58], [.65, .93], [.96, 1.03], [1.13, 1.62]] },
    es: { name: 'Spanisch', sense: 'Ich mag Kaffee.',
      ask: 'Und was heißt dann „Me gusta el vino“?',
      answers: ['Ich mag Wein.', 'Ich kaufe Wein.', 'Der Wein ist teuer.'], right: 0,
      words: [['Me', 'Mir'], ['gusta', 'gefällt'], ['el', 'der'], ['café.', 'Kaffee.']],
      times: [[0, .16], [.2, .46], [.5, .56], [.64, 1.35]] },
    it: { name: 'Italienisch', sense: 'Ich vermisse dich.',
      ask: 'Und was heißt dann „Mi manchi tanto“?',
      answers: ['Ich danke dir sehr.', 'Ich warte schon lange.', 'Ich vermisse dich sehr.'], right: 2,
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
  var quiz = document.getElementById('quiz');
  var answersEl = document.getElementById('answers');
  var feedback = document.getElementById('feedback');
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
    document.getElementById('langname').textContent = s.name;
    buildQuiz(s);
    document.querySelectorAll('.pills button').forEach(function (btn) {
      btn.setAttribute('aria-pressed', String(btn.dataset.lang === lang));
    });
    playBtn.textContent = '▶ Anhören';
  }

  // One small transfer question; it appears after the first listening.
  // Eine kleine Übertragungsfrage; sie erscheint nach dem ersten Anhören.
  function buildQuiz(s) {
    quiz.hidden = true;
    document.getElementById('question').textContent = s.ask;
    feedback.textContent = '';
    answersEl.textContent = '';
    s.answers.forEach(function (text, k) {
      var btn = document.createElement('button');
      btn.type = 'button';
      btn.textContent = text;
      btn.addEventListener('click', function () {
        var ok = k === s.right;
        btn.className = ok ? 'right' : 'wrong';
        feedback.textContent = ok
          ? 'Richtig! Du hast gerade einen neuen Satz verstanden, ganz ohne Vokabelliste.'
          : 'Noch nicht. Schau dir oben die Wörter noch einmal an.';
      });
      answersEl.appendChild(btn);
    });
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
  audio.addEventListener('ended', function () { tick(); quiz.hidden = false; });

  playBtn.addEventListener('click', function () {
    if (audio.paused) { audio.currentTime = 0; audio.play(); } else { audio.pause(); }
  });
  document.querySelectorAll('.pills button').forEach(function (btn) {
    btn.addEventListener('click', function () { show(btn.dataset.lang); });
  });

  // Store buttons: tagged links; on a phone only the matching store.
  // Store-Knöpfe: gekennzeichnete Links; am Handy nur der passende Store.
  document.querySelectorAll('.badge.ios').forEach(function (btn) { btn.href = ios; btn.hidden = isAndroid; });
  document.querySelectorAll('.badge.android').forEach(function (btn) { btn.href = android; btn.hidden = isIOS; });

  // Review carousel: swipe or use the arrows; nothing moves by itself.
  // Rezensions-Karussell: wischen oder Pfeile; nichts bewegt sich von selbst.
  var track = document.getElementById('track');
  var cards = track.children;
  function index() { return Math.round(track.scrollLeft / (cards[0].offsetWidth + 12)); }
  function go(step) {
    var k = (index() + step + cards.length) % cards.length;
    track.scrollTo({ left: cards[k].offsetLeft, behavior: 'smooth' });
  }
  document.getElementById('prev').addEventListener('click', function () { go(-1); });
  document.getElementById('next').addEventListener('click', function () { go(1); });
  track.addEventListener('scroll', function () {
    document.getElementById('count').textContent = (index() + 1) + ' / ' + cards.length;
  });

  // Phones get the portrait video (set in the HTML), wider screens the landscape one.
  // Handys bekommen das Hochformat-Video (steht im HTML), breitere Bildschirme das Querformat.
  if (window.matchMedia('(min-width: 600px)').matches) {
    var video = document.querySelector('.video');
    video.width = 1920; video.height = 1080;
    video.poster = 'promo-poster-quer.png';
    video.src = 'promo-quer.mp4';
  }

  show('en');
})();
