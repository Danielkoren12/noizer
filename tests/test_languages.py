"""Bilingual route, layout and link regression checks."""
import re
from pathlib import Path
from urllib.parse import urljoin, urlsplit

from playwright.sync_api import expect
import test_site

NAV_PATHS = ('', 'partnership-ads/', 'ugc/')
GUIDE = 'guides/choose-content-creators/'
PATHS = (*NAV_PATHS, 'site-information/', GUIDE)
DOMAIN = 'https://noizer.co.il/'


class LanguageTests(test_site.BrowserTestCase):
    def test_all_routes_at_mobile_and_desktop_widths(self):
        for width in (320, 390, 760, 1024, 1440):
            with self.subTest(width=width):
                page = self.page(viewport={'width': width, 'height': 900}, reduced_motion='reduce')
                errors = []
                failures = []
                page.on('pageerror', lambda error: errors.append(str(error)))
                page.on('response', lambda result: failures.append(result.url) if result.status >= 400 else None)
                for prefix, lang, direction in (('', 'he', 'rtl'), ('en/', 'en', 'ltr')):
                    for route in PATHS:
                        with self.subTest(route=prefix + route):
                            url = test_site.URL + prefix + route
                            self.assertTrue(page.goto(url, wait_until='load').ok)
                            page.evaluate('document.fonts.ready')
                            self.assertEqual(page.locator('html').get_attribute('lang'), lang)
                            self.assertEqual(page.locator('html').get_attribute('dir'), direction)
                            self.assertEqual(page.locator('h1').count(), 1)
                            self.assertTrue(page.evaluate('document.documentElement.scrollWidth <= innerWidth'))
                            if route in NAV_PATHS:
                                expect(page.locator('.hero-actions .button')).to_be_visible()
                                expect(page.locator('.hero-actions .creator-link')).to_be_visible()
                                self.assertEqual(page.locator('.main-nav [aria-current=page]').get_attribute('href'),
                                                 '/' + prefix + route)
                            copy = page.locator('body').inner_text()
                            self.assertNotRegex(copy, re.compile(r'\bbanners?\b|באנר|פלטפורמה|פיילוט|מתמחים', re.I))
                            if lang == 'he':
                                self.assertNotRegex(copy, r'[-־‐‑‒–—]')
                self.assertEqual(errors, [])
                self.assertEqual(failures, [])
                page.close()

    def test_links_and_localized_metadata_without_javascript(self):
        page = self.page(java_script_enabled=False, reduced_motion='reduce')
        checked = {}
        for prefix in ('', 'en/'):
            for route in PATHS:
                path = prefix + route
                url = test_site.URL + path
                self.assertTrue(page.goto(url).ok)
                self.assertEqual(page.locator('link[rel=canonical]').get_attribute('href'), DOMAIN + path)
                other = 'en/' if not prefix else ''
                self.assertEqual(page.locator('.language-switch').get_attribute('href'), '/' + other + route)
                for lang, localized in [('he', ''), ('en', 'en/'), ('x-default', '')]:
                    alternate = page.locator(f'link[hreflang="{lang}"]')
                    self.assertEqual(alternate.get_attribute('href'), DOMAIN + localized + route)
                self.assertEqual(page.locator('.main-nav a').evaluate_all(
                    '(links) => links.map(link => link.getAttribute("href"))'),
                    ['/' + prefix + entry for entry in NAV_PATHS])
                self.assertEqual(page.locator('.footer-contact a[href^=mailto]').get_attribute('href'),
                                 'mailto:daniel@noizer.co.il')
                self.assertEqual(page.locator('.footer-contact a[href^="https://wa.me/"]').get_attribute('href'),
                                 'https://wa.me/972556667720')
                self.assertEqual(page.locator('.footer-socials a').evaluate_all('(links) => links.map(link => link.href)'),
                                 ['https://www.instagram.com/noizer__media/',
                                  'https://www.linkedin.com/company/noizer/',
                                  'https://www.tiktok.com/@noizer_media'])
                for href in page.locator('a[href]').evaluate_all('(links) => links.map(link => link.href)'):
                    parts = urlsplit(href)
                    if parts.netloc != urlsplit(url).netloc:
                        continue
                    if parts.path not in checked:
                        response = page.request.get(urljoin(test_site.URL, parts.path))
                        self.assertTrue(response.ok, href)
                        checked[parts.path] = response.text()
                    if parts.fragment:
                        self.assertIn(f'id="{parts.fragment}"', checked[parts.path], href)

    def test_guide_link_brief_and_contact(self):
        page = self.page(permissions=['clipboard-read', 'clipboard-write'], reduced_motion='reduce')
        for prefix in ('', 'en/'):
            self.assertTrue(page.goto(test_site.URL + prefix).ok)
            page.locator('.related-guide a').click()
            self.assertEqual(page.url, test_site.URL + prefix + GUIDE)
            template = page.locator('#guide-brief').text_content()
            page.locator('#copy-brief').click()
            expect(page.locator('#brief-copy-status')).not_to_be_empty()
            self.assertEqual(page.evaluate('navigator.clipboard.readText()'), template)
            page.locator('.guide-contact').click()
            self.assertEqual(page.url, test_site.URL + prefix + '#contact')

    def test_legacy_fragments_are_preserved(self):
        page = self.page(java_script_enabled=False, reduced_motion='reduce')
        for prefix in ('', 'en/'):
            self.assertTrue(page.goto(test_site.URL + prefix).ok)
            for fragment in ('examples', 'how-it-works', 'brands', 'creators', 'contact'):
                self.assertEqual(page.locator('#' + fragment).count(), 1)
            self.assertTrue(page.goto(test_site.URL + prefix + 'partnership-ads/').ok)
            for fragment in ('campaign-example', 'partnership-contact'):
                self.assertEqual(page.locator('#' + fragment).count(), 1)

    def test_english_previews_work_without_network(self):
        for filename in ('preview-en.html', 'preview-partnership-en.html'):
            with self.subTest(filename=filename):
                page = self.page(reduced_motion='reduce')
                requests = []
                page.on('request', lambda request: requests.append(request.url))
                page.route('**/*', lambda route: route.abort())
                page.set_content((Path(__file__).resolve().parents[1] / filename).read_text())
                page.evaluate('document.fonts.ready')
                self.assertEqual(page.locator('html').get_attribute('lang'), 'en')
                self.assertTrue(page.evaluate('document.fonts.check("650 32px Rubik")'))
                self.assertEqual(requests, [])
                page.close()
