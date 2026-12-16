# CareerKhojo deployment

## Existing Flask service

Keep the current Dockerfile, port and health check. The assessment still uses the original Python scoring function. The homepage, assessment, guides, sitemap and crawler rules are served by Flask. For a local check run these commands from the project root.

```sh
python -m pip install -r requirements.txt
python -m unittest -v
python app.py
```

Open http://localhost:8080/ and try the assessment. A health check at /health should return status ok.

**Hosting limitation.** Render's free web service can supply a blanket crawl block while asleep, before Flask receives the request. Editing robots.txt in Flask alone cannot fix that response. For continuous availability, use the optional static build below or an always-on service. Check plan costs before making any changes. See [Render's free service documentation](https://render.com/docs/free#automatic-robotstxt-responses).

## Optional static build

A static site serves the 17 public pages as HTML even when Flask is asleep. The assessment needs JavaScript and computes results locally on the visitor's device. Search, skill gaps, print and PDF output still work. The static version has no /health or /recommend endpoint. If the scoring formula changes, also update static/local-results.js and check both versions.

1. Run `python export_static.py` after installing the dependencies. Only the generated dist directory is for public static hosting. To preview, run `python -m http.server 8000 --directory dist` and visit http://localhost:8000/.
2. To use [Render Static Sites](https://render.com/docs/static-sites), create a separate static preview from this repository. Use the build command `python -m pip install -r requirements.txt && python export_static.py` and publish directory `dist`. Leave the current production service in place during preview. Do not use a catch-all rewrite to the homepage.
3. Check the preview homepage, /assessment/, /careers/data-analyst/, /robots.txt and /sitemap.xml. Test a submission with fictional data. A made-up path must return 404. The static build uses directory indexes with trailing slashes. Check whether the host redirects these URLs and align the canonicals and sitemap with the final URLs before switching.
4. Move the domain only after testing and confirming the change with the owner. Keep a record of the old target for rollback. Follow the host's DNS instructions and verify HTTPS, the www redirect and the old /assessment link on the custom domain. Use just one primary deployment.

## Check Google discovery after publication

- Fetch https://careerkhojo.tech/robots.txt before opening the homepage after an idle period. Check that the response allows crawling and names the sitemap.
- Confirm https://careerkhojo.tech/sitemap.xml returns XML with 17 public URLs. Inspect a guide and the assessment to confirm their URLs open directly and their canonical URLs match.
- In [Google Search Console](https://search.google.com/search-console), select the verified property for careerkhojo.tech. If needed, verify ownership through the website owner's account. Submit the sitemap in Sitemaps and check processing status. Use URL Inspection to test the homepage, assessment and a guide. Request indexing for key pages once they pass.
- Review the Pages report for crawl blocks and duplicates. In Performance, compare clicks, impressions and average position for “CareerKhojo”, “Career Khojo”, “free career assessment for students” and individual roadmap queries. Record the date of release and compare equal periods after Google recrawls. No position is guaranteed.
