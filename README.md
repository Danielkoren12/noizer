# אתר NOIZER

אתר תדמית סטטי בעברית ובאנגלית ל Partnership Ads ולהפקת UGC.

| עמוד | עברית | אנגלית |
| --- | --- | --- |
| בית | `/` | `/en/` |
| Partnership Ads | `/partnership-ads/` | `/en/partnership-ads/` |
| UGC | `/ugc/` | `/en/ugc/` |
| פרטיות ונגישות | `/site-information/` | `/en/site-information/` |

## עריכה ותצוגה

קובץ `index.html` בכל נתיב הוא מקור העמוד. יש לעדכן את גרסאות העברית והאנגלית יחד, עם תגיות השפה, כתובות canonical ומפת האתר. `styles.css` משותף לכל העמודים. `app.js` מפעיל את האנימציה בדפי הבית, העתקת כתובת המייל ופתיחת טיוטה מהטופס. כפתורי הפנייה מעמודי השירות בוחרים את השירות מראש בטופס.

שרתו את `public/` בשרת סטטי כדי לבדוק את כל הנתיבים. לתצוגה מקומית עצמאית קיימים `preview.html`, `preview-en.html`, `preview-partnership.html` ו `preview-partnership-en.html`. הקבצים כוללים CSS, JavaScript ופונטים. קישורי ניווט לנתיבים אחרים מפנים לאתר.

## פרסום ובדיקות

Netlify מפרסם את `public/` מהענף `main` ללא פקודת בנייה. אחרי עריכת המקורות, מסנכרנים את תיקיית הפרסום עם `python scripts/build_site.py` ומרעננים את קובצי התצוגה עם `python scripts/build_preview.py`. יש לשמור באותו קומיט את המקור ואת הקבצים שהופקו. תיקיית הפרסום מיועדת לקבצים שהאתר משרת ולרישיונות הפונטים.

סדרת בדיקות Playwright רצה מול `http://127.0.0.1:4173/` באמצעות `python -m unittest discover -s tests`. קישורי העוגן הקודמים בדפי הבית נשמרים לצורך תאימות אחורה. הפניות מהדומיינים הישנים נשמרות ב `_redirects`.

גרסת הבסיס המאושרת נשמרת בתג `v1.2.0-baseline`. היסטוריית האתר וחומרי הדוגמה הקודמים נשמרים. עובדות העסק והעיצוב מפורטות ב `PRODUCT.md` וב `DESIGN.md`. הנחיות העבודה בסקילי העיצוב נמצאות ב `AGENTS.md`.

## ארכיון עמוד הבאנרים

הגרסה האחרונה של עמוד הבאנרים, בעברית ובאנגלית, שמורה מחוץ לגרסה המתפרסמת בתג [archive-banner-site](https://github.com/Danielkoren12/noizer/tree/archive-banner-site). העותק כולל את קובצי המקור, הסרטונים והתמונות. אפשר [להוריד את הארכיון](https://github.com/Danielkoren12/noizer/archive/refs/tags/archive-banner-site.zip), לחלץ אותו ולפתוח את `preview.html` לעברית או את `preview-en.html` לאנגלית.
