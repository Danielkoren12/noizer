"""Verify portfolio links, localized metadata and lightweight video loading without a browser."""
import json
import unittest
from html.parser import HTMLParser
from pathlib import Path
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
PUBLIC = ROOT / 'public'
DOMAIN = 'https://noizer.co.il'

class Markup(HTMLParser):
    def __init__(self, text):
        super().__init__()
        self.tags = []
        self.feed(text)
    def handle_starttag(self, tag, attributes):
        self.tags.append((tag, dict(attributes)))
    def elements(self, tag):
        return [attrs for name, attrs in self.tags if name == tag]

class PortfolioTests(unittest.TestCase):
    def test_pages_and_links(self):
        for lang, prefix in (('he', ''), ('en', 'en/')):
            route = prefix + 'portfolio/charlie-banana/'
            with self.subTest(lang=lang):
                home = Markup((PUBLIC / prefix / 'index.html').read_text())
                links = [a for a in home.elements('a') if a.get('href') == '/' + route]
                self.assertEqual(len(links), 1)
                page = (PUBLIC / route / 'index.html').read_text()
                parsed = Markup(page)
                self.assertEqual(parsed.elements('html')[0]['lang'], lang)
                self.assertEqual(parsed.elements('html')[0]['dir'], 'rtl' if lang == 'he' else 'ltr')
                canonical = [a['href'] for a in parsed.elements('link') if a.get('rel') == 'canonical']
                self.assertEqual(canonical, [DOMAIN + '/' + route])
                hreflang = {a['hreflang']: a['href'] for a in parsed.elements('link') if a.get('rel') == 'alternate'}
                self.assertEqual(hreflang, {'he': DOMAIN + '/portfolio/charlie-banana/', 'en': DOMAIN + '/en/portfolio/charlie-banana/', 'x-default': DOMAIN + '/portfolio/charlie-banana/'})
                self.assertEqual(len(parsed.elements('h1')), 1)
                videos = parsed.elements('video')
                self.assertEqual(len(videos), 4)
                self.assertEqual(len(set(a['data-src'] for a in videos)), 4)
                for v in videos:
                    self.assertEqual(v['preload'], 'none')
                    self.assertNotIn('src', v)
                    self.assertTrue((PUBLIC / v['data-src'].lstrip('/')).is_file())
                    self.assertTrue((PUBLIC / v['poster'].lstrip('/')).is_file())
                    self.assertIn('aria-label', v)
                self.assertNotIn('class="work-label"', page)
                self.assertIn('assets/portfolio/portfolio.js', page)
    def test_simtlv_pages_and_links(self):
        for lang, prefix in (('he', ''), ('en', 'en/')):
            route = prefix + 'portfolio/simtlv/'
            with self.subTest(lang=lang):
                home = Markup((PUBLIC / prefix / 'index.html').read_text())
                for client in ('simtlv', 'charlie-banana'):
                    self.assertEqual(len([a for a in home.elements('a') if a.get('href') == '/' + prefix + 'portfolio/' + client + '/']), 1)
                page = (PUBLIC / route / 'index.html').read_text()
                parsed = Markup(page)
                self.assertEqual(parsed.elements('html')[0]['lang'], lang)
                self.assertEqual(parsed.elements('html')[0]['dir'], 'rtl' if lang == 'he' else 'ltr')
                self.assertEqual([a['href'] for a in parsed.elements('link') if a.get('rel') == 'canonical'], [DOMAIN + '/' + route])
                self.assertEqual({a['hreflang']: a['href'] for a in parsed.elements('link') if a.get('rel') == 'alternate'}, {'he': DOMAIN + '/portfolio/simtlv/', 'en': DOMAIN + '/en/portfolio/simtlv/', 'x-default': DOMAIN + '/portfolio/simtlv/'})
                self.assertEqual(len(parsed.elements('h1')), 1)
                videos = parsed.elements('video')
                self.assertEqual(len(videos), 3)
                self.assertEqual(len(set(a['data-src'] for a in videos)), 3)
                for v in videos:
                    self.assertEqual(v['preload'], 'none')
                    self.assertNotIn('src', v)
                    self.assertTrue((PUBLIC / v['data-src'].lstrip('/')).is_file())
                    self.assertTrue((PUBLIC / v['poster'].lstrip('/')).is_file())
                    self.assertIn('aria-label', v)
                self.assertIn('portfolio-grid--three', page)
                self.assertIn('Partnership Ads', page)
                self.assertNotIn('class="work-label"', page)
                self.assertIn('assets/portfolio/portfolio.js', page)
                self.assertEqual((ROOT / route / 'index.html').read_bytes(), (PUBLIC / route / 'index.html').read_bytes())

    def test_ecosupp_pages_and_links(self):
        for lang, prefix in (('he', ''), ('en', 'en/')):
            route = prefix + 'portfolio/ecosupp/'
            with self.subTest(lang=lang):
                home = Markup((PUBLIC / prefix / 'index.html').read_text())
                for client in ('ecosupp', 'simtlv', 'charlie-banana'):
                    self.assertEqual(len([a for a in home.elements('a') if a.get('href') == '/' + prefix + 'portfolio/' + client + '/']), 1)
                page = (PUBLIC / route / 'index.html').read_text()
                parsed = Markup(page)
                self.assertEqual(parsed.elements('html')[0]['lang'], lang)
                self.assertEqual(parsed.elements('html')[0]['dir'], 'rtl' if lang == 'he' else 'ltr')
                self.assertEqual([a['href'] for a in parsed.elements('link') if a.get('rel') == 'canonical'], [DOMAIN + '/' + route])
                self.assertEqual({a['hreflang']: a['href'] for a in parsed.elements('link') if a.get('rel') == 'alternate'}, {'he': DOMAIN + '/portfolio/ecosupp/', 'en': DOMAIN + '/en/portfolio/ecosupp/', 'x-default': DOMAIN + '/portfolio/ecosupp/'})
                self.assertEqual(len(parsed.elements('h1')), 1)
                videos = parsed.elements('video')
                self.assertEqual(len(videos), 1)
                self.assertEqual(len(set(a['data-src'] for a in videos)), 1)
                for v in videos:
                    self.assertEqual(v['preload'], 'none')
                    self.assertNotIn('src', v)
                    self.assertTrue((PUBLIC / v['data-src'].lstrip('/')).is_file())
                    self.assertTrue((PUBLIC / v['poster'].lstrip('/')).is_file())
                    self.assertIn('aria-label', v)
                self.assertIn('portfolio-grid--single', page)
                self.assertIn('EcoSupp', page)
                self.assertNotIn('הפקנו יום צילום', page)
                self.assertNotIn('We produced a shoot', page)
                self.assertNotIn('class="work-label"', page)
                self.assertIn('assets/portfolio/portfolio.js', page)
                self.assertEqual((ROOT / route / 'index.html').read_bytes(), (PUBLIC / route / 'index.html').read_bytes())

    def test_sitemap(self):
        doc = ET.parse(PUBLIC / 'sitemap.xml')
        ns = {'s': 'http://www.sitemaps.org/schemas/sitemap/0.9'}
        urls = [e.text for e in doc.findall('s:url/s:loc',ns)]
        for p in ('/portfolio/charlie-banana/', '/en/portfolio/charlie-banana/', '/portfolio/simtlv/', '/en/portfolio/simtlv/', '/portfolio/ecosupp/', '/en/portfolio/ecosupp/'):
            self.assertEqual(urls.count(DOMAIN+p), 1)
    def test_source_deploy_sync(self):
        for relative in ('index.html','en/index.html','sitemap.xml','portfolio/charlie-banana/index.html','en/portfolio/charlie-banana/index.html'):
            self.assertEqual((ROOT / relative).read_bytes(), (PUBLIC / relative).read_bytes())
        for asset in (ROOT / 'assets/portfolio').rglob('*'):
            if asset.is_file():
                self.assertEqual(asset.read_bytes(),(PUBLIC/asset.relative_to(ROOT)).read_bytes())

if __name__ == '__main__':
    unittest.main()
