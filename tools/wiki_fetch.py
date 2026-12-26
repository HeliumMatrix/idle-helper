#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Offline wiki snapshot fetcher (first step of the offline encyclopedia).

This script only fetches raw wikitext + revision/license metadata through the public
MediaWiki API. It does NOT render HTML, download images, bypass permissions, or write
into the app bundle. Imported text keeps its source license; see tools/wiki_sources.json
and docs/OFFLINE_KNOWLEDGE.md.

Examples:
    python tools/wiki_fetch.py info
    python tools/wiki_fetch.py search --site factorio --query "iron ore"
    python tools/wiki_fetch.py fetch --site factorio --titles "Iron ore" "Copper ore" --out knowledge
"""
import argparse, datetime, json, os, re, ssl, sys, time, urllib.parse, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SOURCES = os.path.join(HERE, 'wiki_sources.json')


def load_sources():
    with open(SOURCES, encoding='utf-8') as f:
        return json.load(f)


def api_get(cfg, params, insecure=False, retries=2):
    base = cfg['sites'] if 'sites' in cfg else cfg
    query = {'format': 'json', 'formatversion': '2', 'maxlag': '5'}
    query.update(params)
    url = cfg['api'] + '?' + urllib.parse.urlencode(query)
    ctx = ssl._create_unverified_context() if insecure else ssl.create_default_context()
    req = urllib.request.Request(url, headers={'User-Agent': base.get('user_agent', 'FactoryBalancingCalculator/0.2'), 'Accept': 'application/json'})
    last = None
    for attempt in range(retries + 1):
        try:
            with urllib.request.urlopen(req, context=ctx, timeout=30) as r:
                return json.loads(r.read().decode('utf-8'))
        except Exception as e:  # network error: retry with small backoff
            last = e
            time.sleep(1.5 * (attempt + 1))
    raise RuntimeError('API request failed: %s (%s)' % (url, last))


def slugify(title):
    s = re.sub(r'[^\w\-]+', '-', title, flags=re.UNICODE).strip('-_').lower()
    return s or 'page'


def cmd_info(args):
    cfg = load_sources()
    for key, s in cfg['sites'].items():
        print('%-13s api=%-8s license=%-22s official=%s' % (key, s.get('api_checked'), s.get('license'), s.get('official')))
        print('              %s' % s.get('note', ''))


def cmd_search(args):
    cfg = load_sources(); s = cfg['sites'][args.site]
    data = api_get({'api': s['api'], 'user_agent': cfg['user_agent']}, {'action': 'query', 'list': 'search', 'srsearch': args.query, 'srlimit': args.limit}, args.insecure)
    for row in data.get('query', {}).get('search', []):
        print('%s' % row['title'])


def cmd_fetch(args):
    cfg = load_sources(); s = cfg['sites'][args.site]
    if s.get('api_checked') != 'ok':
        print('Refusing: %s API was not verified as accessible (%s). Do not bypass official wiki restrictions.' % (args.site, s.get('api_checked')), file=sys.stderr)
        return 2
    outdir = os.path.join(args.out, 'wiki', args.site, args.lang)
    os.makedirs(outdir, exist_ok=True)
    manifest_path = os.path.join(args.out, 'wiki', args.site, 'manifest.json')
    manifest = {}
    if os.path.exists(manifest_path):
        try:
            with open(manifest_path, encoding='utf-8') as f: manifest = json.load(f)
        except Exception: manifest = {}
    pages = manifest.setdefault('pages', {})
    cfg_for_api = {'api': s['api'], 'user_agent': cfg['user_agent']}
    for title in args.titles:
        params = {'action': 'query', 'prop': 'revisions|info', 'inprop': 'url', 'rvslots': 'main', 'rvprop': 'ids|timestamp|content', 'redirects': '1', 'titles': title}
        data = api_get(cfg_for_api, params, args.insecure)
        pg = data.get('query', {}).get('pages', [{}])[0]
        if 'missing' in pg:
            print('[miss] %s' % title, file=sys.stderr); continue
        rev = (pg.get('revisions') or [{}])[0]
        content = rev.get('slots', {}).get('main', {}).get('content', '')
        rec = {
            'schema': 'fbc-wiki-page-v1', 'site': args.site, 'sitename': s['sitename'], 'lang': args.lang,
            'title': pg.get('title', title), 'requested_title': title, 'pageid': pg.get('pageid'),
            'revision': rev.get('revid'), 'revision_timestamp': rev.get('timestamp'), 'fetched_at': datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds'),
            'url': pg.get('fullurl') or (s['base'] + urllib.parse.quote(pg.get('title', title).replace(' ', '_'))),
            'license': s['license'], 'license_url': s['license_url'], 'official': s['official'],
            'attribution': 'Text from %s (%s), contributors; see source URL and revision.' % (s['sitename'], s['base']),
            'format': 'mediawiki-wikitext', 'wikitext': content,
        }
        fn = slugify(rec['title']) + '.json'
        with open(os.path.join(outdir, fn), 'w', encoding='utf-8') as f:
            json.dump(rec, f, ensure_ascii=False, indent=1)
        pages[rec['title']] = {'file': args.lang + '/' + fn, 'revision': rec['revision'], 'fetched_at': rec['fetched_at'], 'license': rec['license'], 'url': rec['url']}
        print('[ok] %s -> %s (%d chars wikitext, rev %s)' % (rec['title'], os.path.join(outdir, fn), len(content), rec['revision']))
        time.sleep(args.delay)
    manifest.update({'site': args.site, 'sitename': s['sitename'], 'license': s['license'], 'license_url': s['license_url'], 'official': s['official'], 'source_url': s['base']})
    with open(manifest_path, 'w', encoding='utf-8') as f:
        json.dump(manifest, f, ensure_ascii=False, indent=1)
    return 0


def main():
    ap = argparse.ArgumentParser(description='Fetch attributed raw-wikitext snapshots for offline use.')
    sub = ap.add_subparsers(dest='cmd', required=True)
    sub.add_parser('info').set_defaults(fn=cmd_info)
    p = sub.add_parser('search'); p.add_argument('--site', required=True); p.add_argument('--query', required=True); p.add_argument('--limit', type=int, default=10); p.add_argument('--insecure', action='store_true', help='skip TLS verification (only if local CA store is broken)'); p.set_defaults(fn=cmd_search)
    p = sub.add_parser('fetch'); p.add_argument('--site', required=True); p.add_argument('--titles', nargs='+', required=True); p.add_argument('--out', default=os.path.join(ROOT, 'knowledge')); p.add_argument('--lang', default='en'); p.add_argument('--delay', type=float, default=0.5); p.add_argument('--insecure', action='store_true'); p.set_defaults(fn=cmd_fetch)
    args = ap.parse_args()
    if hasattr(args, 'insecure') and args.insecure:
        pass
    return args.fn(args) or 0


if __name__ == '__main__':
    sys.exit(main())
