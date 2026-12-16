"""Run with python -m unittest. No network access required."""
import json
import tempfile
import unittest
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET

from app import app, ORIGIN, CAREERS
from export_static import build


class Page(HTMLParser):
    def __init__(self, data):
        super().__init__()
        self.tags = {}
        self.title = ''
        self.ld = ''
        self.capture = None
        self.feed(data.decode())

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        self.tags.setdefault(tag, []).append(values)
        if tag == 'title':
            self.capture = 'title'
        if tag == 'script' and values.get('type') == 'application/ld+json':
            self.capture = 'ld'

    def handle_endtag(self, tag):
        if tag in ['title', 'script']:
            self.capture = None

    def handle_data(self, data):
        if self.capture:
            setattr(self, self.capture, getattr(self, self.capture) + data)


class SEO(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()
        self.paths = {'/', '/assessment'} | {'/careers/' + c['slug'] for c in CAREERS}

    def test_discovery(self):
        robots = self.client.get('/robots.txt')
        self.assertEqual(robots.mimetype, 'text/plain')
        self.assertIn('Sitemap: ' + ORIGIN + '/sitemap.xml', robots.text)
        self.assertNotIn('Disallow: /', robots.text)
        doc = self.client.get('/sitemap.xml')
        self.assertEqual(doc.mimetype, 'application/xml')
        urls = [n.text for n in ET.fromstring(doc.data).findall('{*}url/{*}loc')]
        self.assertCountEqual(urls, [ORIGIN + p for p in self.paths])

    def test_public_pages(self):
        titles, descriptions = set(), set()
        for path in self.paths:
            with self.subTest(page=path):
                res = self.client.get(path + '?utm_source=demo', base_url='https://careerkojo.onrender.com')
                self.assertEqual(res.status_code, 200)
                self.assertNotIn('noindex', res.text)
                page = Page(res.data)
                self.assertEqual(len(page.tags['h1']), 1)
                self.assertEqual(len(page.tags['title']), 1)
                self.assertIn('CareerKhojo', page.title)
                titles.add(page.title)
                desc, = [v['content'] for v in page.tags['meta'] if v.get('name') == 'description']
                self.assertTrue(desc)
                descriptions.add(desc)
                self.assertEqual([v['href'] for v in page.tags['link'] if v.get('rel') == 'canonical'], [ORIGIN + path])
                schema = json.loads(page.ld)
                self.assertEqual(schema['@type'], 'WebSite' if path == '/' else 'BreadcrumbList')
                links = {urlsplit(v['href']).path for v in page.tags['a']}
                self.assertTrue(links <= self.paths)
                if path == '/':
                    self.assertEqual(links, self.paths)
                for item in page.tags['link'] + page.tags['script']:
                    asset = item.get('src') or item.get('href', '')
                    if asset.startswith('/static/'):
                        with self.client.get(asset) as loaded:
                            self.assertEqual(loaded.status_code, 200)
        self.assertEqual(len(titles), len(self.paths))
        self.assertEqual(len(descriptions), len(self.paths))

    def test_non_public(self):
        self.assertEqual(self.client.get('/careers/unknown').status_code, 404)
        self.assertEqual(self.client.get('/health').headers['X-Robots-Tag'], 'noindex')
        self.assertEqual(self.client.post('/recommend').status_code, 400)
        result = self.client.post('/recommend', data=dict(name='Demo', degree='BTech', branch='CS',
                                                       interests='Data Analysis', hours=6))
        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.headers['X-Robots-Tag'], 'noindex')
        self.assertIn('no-store', result.headers['Cache-Control'])
        self.assertNotIn('rel="canonical"', result.text)
        self.assertEqual(len(Page(result.data).tags['details']), len(CAREERS))

    def test_export(self):
        with tempfile.TemporaryDirectory() as folder:
            build(folder)
            base = Path(folder)
            for path in self.paths:
                html = (base / path.lstrip('/') / 'index.html').read_text(encoding='utf-8')
                self.assertIn(ORIGIN + path, html)
                self.assertNotIn('action="/recommend"', html)
            for asset in ['robots.txt', 'sitemap.xml', 'static/local-results.js']:
                self.assertTrue((base / asset).is_file())
        self.assertIn('action="/recommend"', self.client.get('/assessment').text)


if __name__ == '__main__':
    unittest.main()
