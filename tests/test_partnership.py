"""Service handoff, permissions copy and first-party contact behavior."""
from urllib.parse import parse_qs, urlsplit

from playwright.sync_api import expect
import test_site


class PartnershipTests(test_site.BrowserTestCase):
    def test_partnership_faq_and_source_without_javascript(self):
        page = self.page(java_script_enabled=False, reduced_motion='reduce')
        for prefix, disclosure in (('', 'ממומן'), ('en/', 'paid partnerships')):
            self.assertTrue(page.goto(test_site.URL + prefix + 'partnership-ads/').ok)
            self.assertEqual(page.locator('.campaign-map li').count(), 6)
            self.assertIn(disclosure, page.locator('.campaign-permission').inner_text().lower())
            note = page.locator('.research-note')
            self.assertIn('19%', note.inner_text())
            self.assertIn('Advantage+', note.inner_text())
            source = note.locator('a')
            self.assertEqual(source.get_attribute('href').split('#')[0],
                             'https://eventsmanager.facebook.com/business/ads/meta-advantage-plus/catalog-ads')
            expect(source).to_have_attribute('hreflang', 'en')
            expect(source).to_have_attribute('target', '_blank')
            self.assertIn('noopener', source.get_attribute('rel').split())
            summary = page.locator('.service-faq summary').first
            summary.focus()
            page.keyboard.press('Enter')
            expect(page.locator('.service-faq details').first.locator('p')).to_be_visible()
            self.assertEqual(page.locator('.service-faq details a').get_attribute('href'), '/' + prefix + 'ugc/')
            guide_path = '/' + prefix + 'partnership-ads/how-to-run/'
            guide = page.locator(f'.service-faq a[href="{guide_path}"]')
            expect(guide).to_be_visible()
            with page.expect_navigation() as navigation:
                guide.click()
            self.assertTrue(navigation.value.ok)
            self.assertEqual(urlsplit(page.url).path, guide_path)

    def test_cta_presets_contact_form_in_both_languages(self):
        page = self.page(reduced_motion='reduce')
        for prefix in ('', 'en/'):
            for service in ('partnership-ads', 'ugc'):
                self.assertTrue(page.goto(test_site.URL + prefix + service + '/').ok)
                page.locator('.hero-actions .button').click()
                expect(page.locator('#contact-form')).to_be_visible()
                expect(page.locator('#contact-service')).to_have_value(service)
                self.assertTrue(page.url.endswith('?service=' + service + '#contact'))

    def test_contact_form_constructs_email_draft_without_sending(self):
        page = self.page(reduced_motion='reduce')
        client = page.context.new_cdp_session(page)
        client.send('Page.enable')
        navigations = []
        client.on('Page.frameRequestedNavigation', lambda event: navigations.append(event['url']))
        self.assertTrue(page.goto(test_site.URL + 'en/?service=ugc#contact').ok)
        page.evaluate('document.fonts.ready')
        requests = []
        page.on('request', lambda request: requests.append(request.url))
        page.locator('#contact-name').fill('Maya')
        page.locator('#contact-brief').fill('A launch & a short demo')
        page.locator('#contact-form button').click()
        draft = next(url for url in navigations if url.startswith('mailto:'))
        parts = urlsplit(draft)
        fields = parse_qs(parts.query)
        self.assertEqual(parts.path, 'daniel@noizer.co.il')
        self.assertEqual(fields['subject'], ['NOIZER campaign inquiry | UGC'])
        self.assertEqual(fields['body'], ['Name: Maya\n\nBrief:\nA launch & a short demo'])
        self.assertEqual(requests, [])
