"""Home interaction and site configuration regression checks."""
import json
import unittest
from pathlib import Path
import urllib.request
import xml.etree.ElementTree as ET
from playwright.sync_api import sync_playwright, expect


URL = 'http://127.0.0.1:4173/'


class BrowserTestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.playwright = sync_playwright().start()
        cls.browser = cls.playwright.chromium.launch(
            executable_path='/usr/bin/chromium', args=['--no-sandbox'])

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.playwright.stop()

    def page(self, **options):
        context = self.browser.new_context(**options)
        self.addCleanup(context.close)
        return context.new_page()


class SiteTests(BrowserTestCase):
    def test_visible_business_content_and_metadata_without_javascript(self):
        page = self.page(java_script_enabled=False)
        self.assertEqual(page.goto(URL).status, 200)
        self.assertEqual(page.locator('html').get_attribute('lang'), 'he')
        self.assertEqual(page.locator('html').get_attribute('dir'), 'rtl')
        self.assertEqual(page.locator('h1').count(), 1)
        self.assertEqual(page.locator('main > section').count(), 4)
        self.assertEqual(page.locator('h1').text_content(), 'יוצרי תוכן למותגים')
        self.assertIn('Partnership Ads', page.locator('.hero-description').inner_text())
        self.assertIn('יותר מ 100 יוצרי תוכן', page.locator('.hero-description').inner_text())
        self.assertIn('NOIZER', page.title())
        data = json.loads(page.locator('script[type="application/ld+json"]').inner_text())
        self.assertEqual(data['@graph'][0]['email'], 'daniel@noizer.co.il')
        self.assertTrue(page.locator('.spray-third').is_visible())
        self.assertFalse(page.locator('#skip-animation').is_visible())
        self.assertFalse(page.locator('#contact-form').is_visible())
        for link in page.locator('a[href^="#"]').all():
            target = link.get_attribute('href')
            if target != '#':
                self.assertEqual(page.locator(target).count(), 1)

    def test_client_section_matches_search_metadata_in_both_languages(self):
        page = self.page(java_script_enabled=False, reduced_motion='reduce')
        for prefix, language in (('', 'he'), ('en/', 'en')):
            with self.subTest(language=language):
                self.assertTrue(page.goto(URL + prefix).ok)
                section = page.locator('#clients')
                expect(section).to_be_visible()
                data = json.loads(page.locator('script[type="application/ld+json"]').text_content())
                graph = {entry['@id']: entry for entry in data['@graph']}
                canonical = page.locator('link[rel="canonical"]').get_attribute('href')
                page_info = graph[canonical + '#page']
                self.assertEqual(page_info['hasPart']['@id'], canonical + '#clients')
                client_info = graph[page_info['hasPart']['@id']]
                self.assertEqual(client_info['inLanguage'], language)
                self.assertEqual(client_info['name'], section.locator('h2').text_content())
                brands = [graph[item['@id']] for item in client_info['mentions']]
                self.assertEqual([brand['name'] for brand in brands],
                                 ['Charlie Banana', 'SIMTLV', 'EcoSupp', 'LAYA'])
                self.assertEqual(section.locator('img').count(), len(brands))
                for brand in brands:
                    self.assertIn(brand['name'], client_info['description'])
                    logo = section.get_by_alt_text(brand['name'], exact=True)
                    expect(logo).to_be_visible()
                    logo.evaluate('image => image.decode()')
                    self.assertGreater(logo.evaluate('image => image.naturalWidth'), 0)
                    self.assertEqual(brand['logo'], 'https://noizer.co.il' + logo.get_attribute('src'))

    def test_search_metadata_sitemap_and_crawl_access(self):
        page = self.page(java_script_enabled=False)
        page.goto(URL)
        canonical = 'https://noizer.co.il/'
        self.assertEqual(page.locator('link[rel="canonical"]').get_attribute('href'), canonical)
        self.assertEqual(page.locator('meta[property="og:url"]').get_attribute('content'), canonical)
        self.assertIn('index', page.locator('meta[name="robots"]').get_attribute('content'))
        data = json.loads(page.locator('script[type="application/ld+json"]').inner_text())
        org = next(entity for entity in data['@graph'] if entity['@type'] == 'Organization')
        services = [entity for entity in data['@graph'] if entity['@type'] == 'Service']
        self.assertEqual([service['url'] for service in services],
                         [canonical + 'partnership-ads/', canonical + 'ugc/'])
        self.assertTrue(all(service['provider']['@id'] == org['@id'] for service in services))
        with urllib.request.urlopen(URL + 'sitemap.xml') as response:
            sitemap = ET.fromstring(response.read())
        ns = {'s': 'http://www.sitemaps.org/schemas/sitemap/0.9'}
        paths = ['', 'en/', 'partnership-ads/', 'en/partnership-ads/', 'ugc/', 'en/ugc/',
                 'site-information/', 'en/site-information/',
                 'guides/choose-content-creators/', 'en/guides/choose-content-creators/',
                 'partnership-ads/how-to-run/', 'en/partnership-ads/how-to-run/',
                 'portfolio/charlie-banana/', 'en/portfolio/charlie-banana/',
                 'portfolio/simtlv/', 'en/portfolio/simtlv/', 'portfolio/ecosupp/', 'en/portfolio/ecosupp/']
        self.assertEqual([el.text for el in sitemap.findall('s:url/s:loc', ns)], [canonical + path for path in paths])
        with urllib.request.urlopen(URL + 'robots.txt') as response:
            robots = response.read().decode()
        self.assertIn('Allow: /', robots)
        self.assertIn('Sitemap: ' + canonical + 'sitemap.xml', robots)

    def test_intro_can_be_skipped_and_does_not_replay_on_refresh(self):
        page = self.page(viewport={'width': 390, 'height': 844})
        page.goto(URL)
        self.assertTrue(page.locator('#skip-animation').is_visible())
        self.assertIn('spraying', page.locator('#spray-art').get_attribute('class'))
        page.locator('#skip-animation').click()
        self.assertNotIn('spraying', page.locator('#spray-art').get_attribute('class'))
        self.assertFalse(page.locator('#skip-animation').is_visible())
        self.assertEqual(page.evaluate('document.activeElement.textContent.trim()'), 'בואו נבנה קמפיין')
        page.reload()
        self.assertFalse(page.locator('#skip-animation').is_visible())

    def test_intro_finishes_automatically_without_blocking_content(self):
        page = self.page()
        page.goto(URL)
        self.assertTrue(page.locator('.hero-actions').is_visible())
        page.wait_for_function("!document.querySelector('#spray-art').classList.contains('spraying')")
        self.assertFalse(page.locator('#skip-animation').is_visible())

    def test_reduced_motion_and_runtime_change(self):
        page = self.page(reduced_motion='reduce')
        page.goto(URL)
        self.assertNotIn('spraying', page.locator('#spray-art').get_attribute('class'))
        self.assertEqual(page.locator('.spray-first').evaluate('(el) => getComputedStyle(el).animationName'), 'none')
        another = self.page()
        another.goto(URL)
        another.locator('#skip-animation').focus()
        another.emulate_media(reduced_motion='reduce')
        another.wait_for_function("!document.querySelector('#spray-art').classList.contains('spraying')")
        self.assertTrue(another.locator('.hero-actions a').first.evaluate('(link) => link === document.activeElement'))

    def test_spray_character_tracks_text_and_stops_on_skip_and_reduced_motion(self):
        page = self.page()
        page.goto(URL)
        page.wait_for_timeout(100)
        def sample(time):
            return page.evaluate("""(time) => {
                cancelAnimationFrame(characterFrame);
                moveSprayCharacter(startedAt + time);
                cancelAnimationFrame(characterFrame);
                return {
                    lines: [...document.querySelectorAll('.spray-line')].map(el => el.style.clipPath),
                    position: document.querySelector('#spray-character').style.transform,
                    spray: document.querySelector('#paint-trail').style.opacity
                };
            }""", time)
        writing = sample(850)
        self.assertIn('50%', writing['lines'][0])
        self.assertIn('100%', writing['lines'][1])
        end_of_line = sample(1700)
        returning = sample(1900)
        self.assertEqual(end_of_line['lines'], returning['lines'])
        self.assertNotEqual(end_of_line['position'], returning['position'])
        self.assertEqual(returning['spray'], '0')
        next_line = sample(3000)
        self.assertIn('50%', next_line['lines'][1])
        self.assertIn('100%', next_line['lines'][2])
        self.assertNotEqual(next_line['spray'], '0')
        page.locator('#skip-animation').click()
        self.assertEqual(page.locator('#spray-character').get_attribute('style'), '')
        self.assertEqual(page.locator('#paint-trail').evaluate('(el) => getComputedStyle(el).opacity'), '0')
        page = self.page()
        page.goto(URL)
        self.assertTrue(page.locator('#skip-animation').is_visible())
        page.emulate_media(reduced_motion='reduce')
        page.wait_for_function("!document.querySelector('#spray-art').classList.contains('spraying')")
        self.assertEqual(page.locator('#replay-animation').count(), 0)
        self.assertEqual(page.locator('#spray-character').get_attribute('style'), '')

    def test_intro_is_silent_without_replay_control(self):
        page = self.page()
        page.add_init_script("""
            window.audioContextCreations = 0;
            for (const name of ['AudioContext', 'webkitAudioContext']) {
                const Original = window[name];
                if (Original) window[name] = new Proxy(Original, {
                    construct(target, args) {
                        window.audioContextCreations++;
                        return Reflect.construct(target, args);
                    }
                });
            }
        """)
        errors = []
        page.on('pageerror', lambda error: errors.append(str(error)))
        page.goto(URL)
        page.wait_for_function("document.querySelector('#spray-art').classList.contains('spraying')")
        page.wait_for_function("!document.querySelector('#spray-art').classList.contains('spraying')")
        self.assertTrue(page.locator('.spray-third').is_visible())
        self.assertEqual(page.evaluate('audioContextCreations'), 0)
        self.assertEqual(page.locator('audio, #sound-toggle, #replay-animation').count(), 0)
        self.assertEqual(errors, [])

    def test_clipboard_success_and_failure_messages(self):
        page = self.page(permissions=['clipboard-read', 'clipboard-write'])
        page.goto(URL)
        page.locator('#copy-email').click()
        page.wait_for_function("document.querySelector('#copy-status').textContent.includes('הועתקה')")
        self.assertEqual(page.evaluate('navigator.clipboard.readText()'), 'daniel@noizer.co.il')
        page.evaluate("() => { navigator.clipboard.writeText = () => Promise.reject(new Error('denied')); }")
        page.locator('#copy-email').click()
        page.wait_for_function("document.querySelector('#copy-status').textContent.includes('ידנית')")

    def test_keyboard_navigation_and_skip_link(self):
        page = self.page(reduced_motion='reduce')
        page.goto(URL)
        page.keyboard.press('Tab')
        self.assertEqual(page.evaluate('document.activeElement.className'), 'skip-link')
        page.keyboard.press('Enter')
        self.assertEqual(page.evaluate('location.hash'), '#main')

    def test_portable_preview_without_resource_access(self):
        html = (Path(__file__).resolve().parents[1] / 'preview.html').read_text()
        for width in [390, 1440]:
            with self.subTest(width=width):
                page = self.page(viewport={'width': width, 'height': 900}, reduced_motion='reduce')
                requests, errors = [], []
                page.on('request', lambda request: requests.append(request.url))
                page.on('pageerror', lambda error: errors.append(str(error)))
                page.route('**/*', lambda route: route.abort())
                page.set_content(html, wait_until='load')
                page.evaluate('document.fonts.ready')
                self.assertEqual(page.locator('body').evaluate('(el) => getComputedStyle(el).backgroundColor'), 'rgb(255, 255, 255)')
                self.assertEqual(page.locator('.blue').first.evaluate('(el) => getComputedStyle(el).color'), 'rgb(21, 72, 255)')
                self.assertTrue(page.evaluate('document.fonts.check("650 32px Rubik")'))
                self.assertFalse(page.evaluate('document.documentElement.scrollWidth > innerWidth'))
                self.assertTrue(page.locator('#contact-form').is_visible())
                self.assertEqual(requests, [])
                self.assertEqual(errors, [])
                page.close()


if __name__ == '__main__':
    unittest.main(verbosity=2)
