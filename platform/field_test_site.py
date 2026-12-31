"""Package the demo build as the field app's test site (Alan, 12-17).

The test site is the single-file demo build with invented data: no sign-in service, no sync, no keys. This script adds
what a phone needs to install it from the browser (Add to Home Screen): a manifest that opens on the field app, the
icons, and a small service worker so the app still opens with a weak signal or none once it has been opened once.

  python3 platform/field_test_site.py OUT_DIR            write the site's files to OUT_DIR
  python3 platform/field_test_site.py OUT_DIR SITE_ID    write them, then upload to that Netlify site

It never touches the live site: the site id is given on the command line, and the live site's id is refused.
"""
import hashlib, json, os, shutil, subprocess, sys, zipfile

H = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(H)
LIVE = '1bdb5200-477c-492a-8294-fb475014deaa'  # smartdesigns-erp: deployed only by the deploy script, after its checks
OPEN = '<!doctype html>\n<html lang="en"><head><meta charset="utf-8">\n'

MANIFEST = {
    'name': 'SmartDesign Field (Test)',
    'short_name': 'SD Field',
    'description': 'The field app, on invented demo data, for testing.',
    'start_url': './',
    'scope': './',
    'display': 'standalone',
    'orientation': 'portrait',
    'background_color': '#FFFFFF',
    'theme_color': '#151B28',
    'icons': [
        {'src': 'icons/icon-192.png', 'sizes': '192x192', 'type': 'image/png'},
        {'src': 'icons/icon-512.png', 'sizes': '512x512', 'type': 'image/png'},
        {'src': 'icons/icon-512-maskable.png', 'sizes': '512x512', 'type': 'image/png', 'purpose': 'maskable'},
    ],
}

# The page from the network when it answers in time, else the copy kept from the last good open. Only a full 200 page
# is kept, so the password page is never stored in its place.
SW = """const CACHE = 'sd-field-test-%s';
self.addEventListener('install', () => self.skipWaiting());
self.addEventListener('activate', (e) => e.waitUntil((async () => {
  for (const k of await caches.keys()) if (k !== CACHE) await caches.delete(k);
  await self.clients.claim();
})()));
self.addEventListener('fetch', (e) => {
  const r = e.request;
  if (r.method !== 'GET' || new URL(r.url).origin !== location.origin) return;
  const key = r.mode === 'navigate' ? './' : r;
  e.respondWith((async () => {
    const cache = await caches.open(CACHE), kept = await cache.match(key);
    const net = fetch(r).then((res) => {
      if (res.status === 200 && res.type === 'basic') cache.put(key, res.clone());
      return res;
    });
    if (!kept) return net;
    net.catch(() => {});
    const slow = new Promise((ok) => setTimeout(() => ok(null), 4000));
    return (await Promise.race([net.catch(() => null), slow])) || kept;
  })());
});
"""

# SD_FIELD_ONLY: this build is the field app on its own (Alan, 12-30). src/fieldapp.js reads it: always on, no switch,
# no way into the platform, and the name list shows only the firm's own people.
TAGS = '''<script>window.SD_FIELD_ONLY = true;</script>
<link rel="manifest" href="manifest.webmanifest">
<link rel="apple-touch-icon" href="icons/apple-touch-icon.png">
<script>if ('serviceWorker' in navigator && location.protocol === 'https:') addEventListener('load', () => navigator.serviceWorker.register('sw.js').catch(() => {}));</script>
'''


def package(out):
    # SD_DIST names another build (as tests/harness.py reads it), so a build under test in dist/ is not the one packaged
    html = open(os.environ.get('SD_DIST') or os.path.join(ROOT, 'dist', 'smartdesigns_projects.html'), encoding='utf-8').read()
    assert html.startswith(OPEN), 'the app shell no longer starts with the head ../build.py writes'
    os.makedirs(os.path.join(out, 'icons'), exist_ok=True)
    ver = hashlib.md5(html.encode()).hexdigest()[:8]
    open(os.path.join(out, 'index.html'), 'w', encoding='utf-8').write(OPEN + TAGS + html[len(OPEN):])
    open(os.path.join(out, 'manifest.webmanifest'), 'w').write(json.dumps(MANIFEST, indent=2))
    open(os.path.join(out, 'sw.js'), 'w').write(SW % ver)
    for f in os.listdir(os.path.join(H, 'public', 'icons')):
        shutil.copy(os.path.join(H, 'public', 'icons', f), os.path.join(out, 'icons', f))
    open(os.path.join(out, '_headers'), 'w').write('/*\n  X-Robots-Tag: noindex, nofollow\n  Cache-Control: no-cache\n')
    open(os.path.join(out, 'robots.txt'), 'w').write('User-agent: *\nDisallow: /\n')
    return ver


def deploy(out, site):
    assert site != LIVE, 'this script never deploys to the live site'
    z = os.path.join(os.path.dirname(os.path.abspath(out)), 'site.zip')
    with zipfile.ZipFile(z, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as Z:
        for d, _, F in os.walk(out):
            for f in F:
                p = os.path.join(d, f)
                Z.write(p, os.path.relpath(p, out))
    r = subprocess.run(['curl', '-sS', '-X', 'POST', '-H', 'Content-Type: application/zip', '--data-binary', '@' + z,
                        f'https://api.netlify.com/api/v1/sites/{site}/deploys'], capture_output=True, text=True)
    d = json.loads(r.stdout)
    print('deploy', d.get('id'), d.get('state'), d.get('error_message') or '')


if __name__ == '__main__':
    out = sys.argv[1]
    print('packaged', package(out), 'in', out)
    if len(sys.argv) > 2:
        deploy(out, sys.argv[2])
