"""Prepare only public website files for static hosting; no dependencies."""
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / 'public'
PUBLIC_FILES = [
    'index.html', 'en/index.html',
    'partnership-ads/index.html', 'en/partnership-ads/index.html',
    'partnership-ads/how-to-run/index.html', 'en/partnership-ads/how-to-run/index.html',
    'ugc/index.html', 'en/ugc/index.html',
    'portfolio/simtlv/index.html', 'en/portfolio/simtlv/index.html',
    'portfolio/ecosupp/index.html', 'en/portfolio/ecosupp/index.html',
    'portfolio/charlie-banana/index.html', 'en/portfolio/charlie-banana/index.html',
    'assets/portfolio/portfolio.css', 'assets/portfolio/portfolio.js',
    'guides/choose-content-creators/index.html', 'en/guides/choose-content-creators/index.html',
    'site-information/index.html', 'en/site-information/index.html',
    'styles.css', 'assets/partnership-resources.css', 'app.js', 'robots.txt', 'sitemap.xml', '_redirects',
]
ASSET_TYPES = {'.ttf', '.woff', '.woff2', '.svg', '.png', '.jpg', '.jpeg', '.webp', '.avif', '.mp4', '.webm', '.txt'}


def build():
    files = [ROOT / name for name in PUBLIC_FILES]
    files += [path for path in (ROOT / 'assets').rglob('*')
              if path.is_file() and path.suffix.lower() in ASSET_TYPES]
    expected = {path.relative_to(ROOT) for path in files}
    if OUTPUT.exists():
        unexpected = [path.relative_to(OUTPUT) for path in OUTPUT.rglob('*')
                      if path.is_file() and path.relative_to(OUTPUT) not in expected]
        if unexpected:
            raise RuntimeError(f'Preserving unexpected files in public: {unexpected}')
    for source in files:
        if source.is_symlink():
            raise RuntimeError(f'Asset symlinks must be reviewed before publishing: {source}')
        destination = OUTPUT / source.relative_to(ROOT)
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, destination)
    print(f'Prepared {len(files)} website files in public/; font licenses included.')


if __name__ == '__main__':
    build()
