// Try-it page: shows a short dialog word by word, plays the app voice and highlights the spoken word.
// Ausprobier-Seite: zeigt einen kurzen Dialog Wort für Wort, spielt die App-Stimme und markiert das gesprochene Wort.
(function () {
  // Each line: foreign words, word-by-word meaning, natural translation, start time (seconds) of each word.
  // Je Zeile: Wörter der Fremdsprache, Bedeutung Wort für Wort, sinngemäße Übersetzung, Startzeit (Sekunden) je Wort.
  var SAMPLES = {
    en: { name: 'Englisch',
      ask: 'Und was heißt dann „I am looking forward to Friday“?',
      answers: ['Ich schaue am Freitag vorbei.', 'Ich freue mich auf Freitag.', 'Ich fahre am Freitag weiter.'], right: 1,
      lines: [
        ['Are you coming on Friday?', 'Bist du kommend am Freitag?', 'Kommst du am Freitag?', [0, .22, .35, .64, .78]],
        ['Yes, I am looking forward to it.', 'Ja, ich bin schauend vorwärts zu es.', 'Ja, ich freue mich darauf.', [2.08, 2.5, 2.64, 2.8, 3.08, 3.34, 3.48]],
        ['Me too. See you then!', 'Mich auch. Sehe dich dann!', 'Ich mich auch. Bis dann!', [4.39, 4.67, 5.27, 5.52, 5.66]]
      ] },
    es: { name: 'Spanisch',
      ask: 'Und was heißt dann „Me gusta el vino“?',
      answers: ['Ich mag Wein.', 'Ich kaufe Wein.', 'Der Wein ist teuer.'], right: 0,
      lines: [
        ['¿Quieres un café?', 'Willst-du einen Kaffee?', 'Möchtest du einen Kaffee?', [0, .41, .5]],
        ['Sí, me gusta el café.', 'Ja, mir gefällt der Kaffee.', 'Ja, ich mag Kaffee.', [1.66, 2.02, 2.17, 2.45, 2.57]],
        ['¿Con leche o solo?', 'Mit Milch oder allein?', 'Mit Milch oder schwarz?', [3.88, 4.15, 4.48, 4.56]]
      ] },
    it: { name: 'Italienisch',
      ask: 'Und was heißt dann „Mi manchi tanto“?',
      answers: ['Ich danke dir sehr.', 'Ich warte schon lange.', 'Ich vermisse dich sehr.'], right: 2,
      lines: [
        ['Mi manchi.', 'Mir fehlst-du.', 'Ich vermisse dich.', [0, .22]],
        ['Anche tu mi manchi.', 'Auch du mir fehlst.', 'Ich vermisse dich auch.', [1.61, 1.96, 2.14, 2.26]],
        ['Ci vediamo domani?', 'Uns sehen-wir morgen?', 'Sehen wir uns morgen?', [3.55, 3.74, 4.03]]
      ] }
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

  var dialogEl = document.getElementById('dialog');
  var spans = [];   // word elements / Wort-Elemente
  var starts = [];  // their start times / ihre Startzeiten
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
    audio.src = 'audio/' + lang + '.mp3?2'; // raise the number when the audio changes / Zahl erhöhen, wenn sich der Ton ändert
    var s = SAMPLES[lang];
    dialogEl.textContent = '';
    spans = [];
    starts = [];
    s.lines.forEach(function (line) {
      var row = document.createElement('div');
      row.className = 'words';
      var meaning = line[1].split(' ');
      line[0].split(' ').forEach(function (word, k) {
        var w = document.createElement('span');
        w.className = 'w';
        var b = document.createElement('b'); b.textContent = word; b.lang = lang;
        var i = document.createElement('i'); i.textContent = meaning[k];
        w.appendChild(b); w.appendChild(i);
        row.appendChild(w);
        spans.push(w);
        starts.push(line[3][k]);
      });
      var sense = document.createElement('p');
      sense.className = 'sense';
      sense.textContent = line[2];
      dialogEl.appendChild(row);
      dialogEl.appendChild(sense);
    });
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
          : 'Noch nicht. Schau dir oben den Dialog noch einmal an.';
      });
      answersEl.appendChild(btn);
    });
  }

  // Highlight the word whose time span contains the current playback position.
  // Das Wort markieren, in dessen Zeitspanne die aktuelle Abspielposition liegt.
  function tick() {
    var t = audio.currentTime;
    for (var k = 0; k < spans.length; k++) {
      var on = t >= starts[k] - 0.03 && (k + 1 === starts.length || t < starts[k + 1] - 0.03);
      spans[k].classList.toggle('on', on && !audio.paused && !audio.ended);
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
