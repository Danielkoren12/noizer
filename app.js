'use strict';

// Each language is a real HTML page; only interactive messages are localized here.
const language = document.documentElement.lang === 'en' ? 'en' : 'he';
const interfaceCopy = {
  "he": {
    "hideBanner": "הסתירו את הבאנר",
    "showBanner": "הציגו את הבאנר",
    "bannerVisible": "הבאנר מוצג בסרטונים",
    "bannerHidden": "התוכן מוצג ללא הבאנר",
    "playVideo": "הפעילו סרטון",
    "pauseVideo": "עצרו סרטון",
    "unmuteVideo": "הפעילו קול בסרטון",
    "muteVideo": "כבו קול בסרטון",
    "videoError": "לא ניתן לנגן כרגע. נסו שוב.",
    "emailCopied": "כתובת הדוא״ל הועתקה",
    "emailCopyError": "לא ניתן להעתיק אוטומטית. אפשר לסמן ולהעתיק את הכתובת."
  },
  "en": {
    "hideBanner": "Hide the banner",
    "showBanner": "Show the banner",
    "bannerVisible": "The banners are visible in the videos",
    "bannerHidden": "The videos are shown without banners",
    "playVideo": "Play video",
    "pauseVideo": "Pause video",
    "unmuteVideo": "Unmute video",
    "muteVideo": "Mute video",
    "videoError": "The video could not be played. Please try again.",
    "emailCopied": "Email address copied",
    "emailCopyError": "Unable to copy automatically. Select and copy the email address."
  }
};
const copy = interfaceCopy[language];

// No analytics, cookies, form submission or external requests.
const motionPreference = window.matchMedia('(prefers-reduced-motion: reduce)');
const sprayArt = document.querySelector('#spray-art');
const skipAnimation = document.querySelector('#skip-animation');
const sprayCharacter = document.querySelector('#spray-character');
const paintTrail = document.querySelector('#paint-trail');
const sprayLines = [...document.querySelectorAll('.spray-line')];
const WRITE_MS = 1700;
const RETURN_MS = 450;
const TOTAL_MS = WRITE_MS * 3 + RETURN_MS * 2 + 250;
let characterFrame;
let characterGeometry;
let introRun = 0;
let startedAt;
function measureCharacterPath() {
  const wall = document.querySelector('.spray-wall');
  const style = getComputedStyle(wall);
  const matrix = new DOMMatrix(style.transform);
  const [originX, originY] = style.transformOrigin.split(' ').map(parseFloat);
  characterGeometry = {
    width: sprayCharacter.clientWidth,
    height: sprayCharacter.clientHeight,
    maxX: sprayArt.clientWidth - sprayCharacter.clientWidth,
    maxY: sprayArt.clientHeight - sprayCharacter.clientHeight,
    restX: sprayArt.clientWidth - sprayCharacter.clientWidth - parseFloat(getComputedStyle(sprayCharacter).getPropertyValue("--kid-rest-right")),
    restY: sprayArt.clientHeight - sprayCharacter.clientHeight - parseFloat(getComputedStyle(sprayCharacter).getPropertyValue("--kid-rest-bottom")),
    lines: sprayLines.map((line) => {
      const point = (x) => {
        const result = new DOMPoint(line.offsetLeft + x - originX,
          line.offsetTop + line.clientHeight * 0.74 - originY).matrixTransform(matrix);
        return { x: wall.offsetLeft + originX + result.x, y: wall.offsetTop + originY + result.y };
      };
      return { start: point(0), end: point(line.clientWidth) };
    })
  };
}

const mixPoint = (from, to, amount) => ({
  x: from.x + (to.x - from.x) * amount,
  y: from.y + (to.y - from.y) * amount
});

// One clock draws the letters, moves the boy and places the spray endpoint.
// The return journey is real movement; the next line stays unpainted until arrival.
function moveSprayCharacter(now) {
  if (!sprayArt.classList.contains('spraying')) return;
  startedAt ??= now;
  const elapsed = now - startedAt;
  const row = Math.min(2, Math.floor(elapsed / (WRITE_MS + RETURN_MS)));
  const localTime = elapsed - row * (WRITE_MS + RETURN_MS);
  const progress = Math.min(1, localTime / WRITE_MS);
  const returning = localTime >= WRITE_MS;
  sprayLines.forEach((line, index) => {
    const amount = index < row ? 1 : index === row ? progress : 0;
    line.style.clipPath = `inset(-5% ${(1 - amount) * 100}% -5% -5%)`;
  });
  const line = characterGeometry.lines[row];
  let target = mixPoint(line.start, line.end, progress);
  if (returning) {
    const fraction = Math.min(1, (localTime - WRITE_MS) / (row < 2 ? RETURN_MS : 250));
    const smooth = fraction * fraction * (3 - 2 * fraction);
    const destination = row < 2 ? characterGeometry.lines[row + 1].start : {
      x: characterGeometry.restX + characterGeometry.width * 0.75,
      y: characterGeometry.restY + characterGeometry.height * (25 / 280) - 18
    };
    target = mixPoint(line.end, destination, smooth);
  }
  const nozzleOffsetX = characterGeometry.width * 0.75;
  const nozzleOffsetY = characterGeometry.height * (25 / 280);
  const x = Math.min(characterGeometry.maxX, Math.max(0, target.x - nozzleOffsetX));
  const y = Math.min(characterGeometry.maxY, Math.max(0, target.y + 18 - nozzleOffsetY));
  sprayCharacter.style.transform = `translate(${x}px, ${y}px)`;
  sprayCharacter.classList.toggle('is-walking', localTime < WRITE_MS || returning);
  paintTrail.setAttribute('d', `M${x + nozzleOffsetX} ${y + nozzleOffsetY} L${target.x} ${target.y}`);
  paintTrail.style.opacity = !returning && localTime < WRITE_MS ? '0.7' : '0';
  if (elapsed >= TOTAL_MS) {
    finishSpray();
    return;
  }
  characterFrame = requestAnimationFrame(moveSprayCharacter);
}

async function startSpray() {
  if (!sprayArt || motionPreference.matches) return;
  const run = ++introRun;
  skipAnimation.hidden = false;
  // Measure the actual loaded letterforms so no font swap shifts the paint path.
  await document.fonts.ready;
  if (run !== introRun || motionPreference.matches) return;
  sprayArt.classList.add('spraying');
  startedAt = undefined;
  measureCharacterPath();
  characterFrame = requestAnimationFrame(moveSprayCharacter);
}

function finishSpray() {
  if (!sprayArt) return;
  if (document.activeElement === skipAnimation) {
    document.querySelector('.hero-actions a').focus({ preventScroll: true });
  }
  introRun++;
  cancelAnimationFrame(characterFrame);
  sprayArt.classList.remove('spraying');
  sprayCharacter.classList.remove('is-walking');
  sprayCharacter.style.transform = '';
  sprayLines.forEach((line) => { line.style.clipPath = ''; });
  paintTrail.style.opacity = '0';
  skipAnimation.hidden = true;
}

// Session storage means a refresh or return to the page does not replay the intro.
// When storage is unavailable the site still works; only persistence is unavailable.
let hasSeenIntro = false;
if (sprayArt) {
  try {
    hasSeenIntro = sessionStorage.getItem('noizer:intro-seen') === '1';
    sessionStorage.setItem('noizer:intro-seen', '1');
  } catch { /* Private/restricted storage must never block access to content. */ }
}

if (!hasSeenIntro && !motionPreference.matches) {
  startSpray();
}
window.addEventListener('resize', () => {
  if (sprayArt?.classList.contains('spraying')) measureCharacterPath();
});
document.fonts.ready.then(() => {
  if (sprayArt?.classList.contains('spraying')) measureCharacterPath();
});
skipAnimation?.addEventListener('click', () => {
  document.querySelector('.hero-actions a').focus({ preventScroll: true });
  finishSpray();
});
motionPreference.addEventListener('change', (event) => {
  if (event.matches) finishSpray();
});

// Banner visibility is independent of video playback.
const bannerToggle = document.querySelector('#banner-toggle');
const examples = document.querySelector('#examples');
if (bannerToggle) bannerToggle.hidden = false;
bannerToggle?.addEventListener('click', () => {
  const visible = bannerToggle.getAttribute('aria-pressed') !== 'true';
  bannerToggle.setAttribute('aria-pressed', String(visible));
  examples.classList.toggle('no-banners', !visible);
  document.querySelector('#toggle-label').textContent = visible ? copy.hideBanner : copy.showBanner;
  document.querySelector('#toggle-status').textContent = visible ? copy.bannerVisible : copy.bannerHidden;
  examples.querySelectorAll('.mock-banner').forEach((banner) => {
    banner.setAttribute('aria-hidden', String(!visible));
  });
});

// Native controls remain available without JavaScript. Custom controls avoid
// covering the banner and never start playback or sound without a visitor action.
const creatorVideos = [...document.querySelectorAll('.creator-video')];
creatorVideos.forEach((video, index) => {
  const frame = video.closest('.demo-frame');
  const play = frame.querySelector('.video-play');
  const sound = frame.querySelector('.video-sound');
  const status = frame.querySelector('.video-status');
  video.controls = false;
  frame.querySelector('.video-controls').hidden = false;
  const syncPlay = () => {
    play.dataset.playing = String(!video.paused);
    play.setAttribute('aria-label', `${video.paused ? copy.playVideo : copy.pauseVideo} ${index + 1}`);
  };
  play.addEventListener('click', async () => {
    status.textContent = '';
    if (!video.paused) { video.pause(); return; }
    try {
      await video.play();
    } catch {
      status.textContent = copy.videoError;
    }
  });
  sound.addEventListener('click', () => {
    video.muted = !video.muted;
  });
  video.addEventListener('volumechange', () => {
    sound.setAttribute('aria-pressed', String(!video.muted));
    sound.setAttribute('aria-label', `${video.muted ? copy.unmuteVideo : copy.muteVideo} ${index + 1}`);
  });
  video.addEventListener('play', () => {
    creatorVideos.forEach(other => { if (other !== video) other.pause(); });
    syncPlay();
  });
  video.addEventListener('pause', syncPlay);
  video.addEventListener('ended', syncPlay);
});
document.addEventListener('visibilitychange', () => {
  if (document.hidden) creatorVideos.forEach(video => video.pause());
});

const email = 'daniel@noizer.co.il';
const contactRoutes = language === 'en' ? {
  partnership: { subject: 'NOIZER — Partnership Ads inquiry', body: 'Hi NOIZER,\nWe’d like to hear about a Partnership Ads campaign with multiple creators.\n\nBrand / agency name:\nContact name:\nTell us about your brief and campaign goal:\n' },
  brands: { subject: 'NOIZER — Brand or agency inquiry', body: 'Hi NOIZER,\nWe’d like to hear about a banner campaign.\n\nBrand / agency name:\nContact name:\nTell us about your campaign:\n' },
  creators: { subject: 'NOIZER — Creator inquiry', body: 'Hi NOIZER,\nWe’d like to join the creator house.\n\nName:\nInstagram / YouTube profile link:\nTell us about your content:\n' }
} : {
  partnership: { subject: 'NOIZER — פנייה בנושא Partnership Ads', body: 'היי NOIZER,\nנרצה לשמוע על קמפיין Partnership Ads עם כמה יוצרים.\n\nשם המותג / המשרד:\nשם איש / אשת הקשר:\nקצת על הבריף ומטרת הקמפיין:\n' },
  brands: { subject: 'NOIZER — פנייה ממותג או משרד פרסום', body: 'היי NOIZER,\nנרצה לשמוע על קמפיין באנרים.\n\nשם המותג / המשרד:\nשם איש / אשת הקשר:\nקצת על הקמפיין:\n' },
  creators: { subject: 'NOIZER — הצטרפות יוצר/ת תוכן', body: 'היי NOIZER,\nנרצה להצטרף לבית היוצרים.\n\nשם:\nקישור לפרופיל Instagram / YouTube:\nקצת על התוכן שלנו:\n' }
};
document.querySelectorAll('[data-contact]').forEach((link) => {
  const route = contactRoutes[link.dataset.contact];
  link.href = `mailto:${email}?subject=${encodeURIComponent(route.subject)}&body=${encodeURIComponent(route.body)}`;
});

const copyButton = document.querySelector('#copy-email');
if (copyButton && navigator.clipboard?.writeText) {
  copyButton.hidden = false;
  copyButton.addEventListener('click', async () => {
    const status = document.querySelector('#copy-status');
    try {
      await navigator.clipboard.writeText(email);
      status.textContent = copy.emailCopied;
    } catch {
      status.textContent = copy.emailCopyError;
    }
  });
}

// Content is always visible. Observers only add a small one-time settling motion.
if ('IntersectionObserver' in window && !motionPreference.matches) {
  const observer = new IntersectionObserver((entries) => {
    entries.forEach((entry) => {
      if (entry.isIntersecting) {
        entry.target.classList.add('arriving');
        observer.unobserve(entry.target);
      }
    });
  }, { threshold: 0.18 });
  document.querySelectorAll('.how-heading, .contact-heading').forEach((heading) => observer.observe(heading));
}
document.querySelector('#year').textContent = String(new Date().getFullYear());
