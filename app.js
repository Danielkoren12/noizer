'use strict';

// Each language is a real HTML page; only interactive messages are localized here.
const language = document.documentElement.lang === 'en' ? 'en' : 'he';
// Contact data stays in the browser until the visitor sends the email draft.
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

const email = 'daniel@noizer.co.il';
const copy = language === 'en'
  ? {
      emailCopied: 'Email address copied',
      emailCopyError: 'Copy is unavailable. Select and copy the email address.',
      briefCopied: 'Brief template copied',
      briefCopyError: 'Select the template text and copy it manually.',
      name: 'Name',
      brief: 'Brief',
      subject: 'NOIZER campaign inquiry'
    }
  : {
      emailCopied: 'כתובת המייל הועתקה',
      emailCopyError: 'אפשר לסמן את כתובת המייל ולהעתיק אותה ידנית.',
      briefCopied: 'תבנית הבריף הועתקה',
      briefCopyError: 'אפשר לסמן את הטקסט ולהעתיק אותו ידנית.',
      name: 'שם',
      brief: 'בריף',
      subject: 'NOIZER | פנייה לקמפיין'
    };

const form = document.querySelector('#contact-form');
if (form) {
  const service = form.elements.namedItem('service');
  const requested = new URLSearchParams(window.location.search).get('service');
  if ([...service.options].some(option => option.value === requested)) {
    service.value = requested;
  }

  form.addEventListener('submit', event => {
    event.preventDefault();
    const fields = new FormData(form);
    const serviceLabel = service.selectedOptions[0].textContent;
    const subject = `${copy.subject} | ${serviceLabel}`;
    const body = `${copy.name}: ${fields.get('name')}\n\n${copy.brief}:\n${fields.get('brief')}`;
    window.location.href = `mailto:${email}?subject=${encodeURIComponent(subject)}&body=${encodeURIComponent(body)}`;
  });
  form.hidden = false;
}

function bindCopy(button, status, text, messages) {
  if (!button || !navigator.clipboard?.writeText) return;
  button.hidden = false;
  button.addEventListener('click', async () => {
    try {
      await navigator.clipboard.writeText(text);
      status.textContent = messages.success;
    } catch {
      status.textContent = messages.error;
    }
  });
}

bindCopy(document.querySelector('#copy-email'), document.querySelector('#copy-status'), email, {
  success: copy.emailCopied,
  error: copy.emailCopyError
});

const briefTemplate = document.querySelector('#guide-brief');
if (briefTemplate) {
  bindCopy(document.querySelector('#copy-brief'), document.querySelector('#brief-copy-status'), briefTemplate.textContent, {
    success: copy.briefCopied,
    error: copy.briefCopyError
  });
}

document.querySelector('#year').textContent = String(new Date().getFullYear());
