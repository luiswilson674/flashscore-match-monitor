"""Personal Flashscore monitor. No credentials belong in this repository."""
import asyncio
import hashlib
import json
import os
import re
import time
import urllib.request
from pathlib import Path
from urllib.parse import urlparse, parse_qs, urljoin

STATE = Path('state.json')
DRY_RUN = os.environ.get('DRY_RUN', 'true').lower() == 'true'
RULE = 'zero-shots-v1'
RULE2 = 'shot-gap-v1'
ALLOWED_LEAGUES = json.loads(Path(__file__).with_name('leagues.json').read_text())['leagues']

def minute(text):
    if re.search(r'half\s*time|half\s*time', text, re.I):
        return 45
    text = re.sub(r'(?:1st|2nd)\s*Half', '', text, flags=re.I)
    m = re.search(r'(\d{1,3})(?:\s*\+\s*(\d{1,2}))?(?::\d{2})?', text)
    return int(m[1]) + int(m[2] or 0) if m else None

def valid_values(data):
    """Unknown values and inconsistent statistics never count as zero."""
    values = [data.get(k) for k in ('minute', 'home_score', 'away_score',
               'home_total', 'away_total', 'home_target', 'away_target')]
    if any(type(v) is not int or v < 0 for v in values):
        return None
    m, hs, aws, ht, at, hot, aot = values
    if m < 10 or hot > ht or aot > at:
        return None
    return values

def eligible(data):
    values = valid_values(data)
    if values is None:
        return False
    m, hs, aws, ht, at, hot, aot = values
    return hs == aws and ((ht == hot == 0 and aot >= 2) or (at == aot == 0 and hot >= 2))

def eligible2(data):
    values = valid_values(data)
    if values is None:
        return False
    m, hs, aws, ht, at, hot, aot = values
    return hs == aws and (abs(hot - aot) >= 3 or abs(ht - at) >= 6)

RULES = ((RULE, 'Условие №1', eligible), (RULE2, 'Условие №2', eligible2))

def candidate_rules(row, sent):
    if row.get('league') not in ALLOWED_LEAGUES:
        return []
    m = minute(row['clock'])
    hs, aws = strict_int(row['hs']), strict_int(row['aws'])
    if not row.get('url') or m is None or m < 10 or hs is None or aws is None:
        return []
    return [rule for rule, _, _ in RULES
            if hs == aws and state_key(row['url'], rule) not in sent]

def strict_int(text):
    return int(text.strip()) if text and re.fullmatch(r'\d+', text.strip()) else None

def state_key(url, rule=RULE):
    mid = parse_qs(urlparse(url).query).get('mid', [''])[0]
    if not mid:
        raise ValueError('missing match id')
    return hashlib.sha256((rule + ':' + mid).encode()).hexdigest()

def telegram(text):
    token = os.environ.get('TELEGRAM_BOT_TOKEN', '')
    chat = os.environ.get('TELEGRAM_CHAT_ID', '')
    if not token or not chat:
        raise RuntimeError('Missing Telegram Secrets')
    request = urllib.request.Request(
        'https://api.telegram.org/bot' + token + '/sendMessage',
        data=json.dumps({'chat_id': chat, 'text': text,
                         'link_preview_options': {'is_disabled': True}}).encode(),
        headers={'Content-Type': 'application/json'})
    # Never log exceptions containing the URL: it includes a secret.
    with urllib.request.urlopen(request, timeout=20) as response:
        result = json.load(response)
    if not result.get('ok'):
        raise RuntimeError('Telegram rejected message')

async def reject_cookies(page):
    button = page.get_by_role('button', name='Reject All', exact=True)
    try:
        await button.click(timeout=2500)
    except Exception:
        pass
    modal = page.locator('#langBoxModal')
    if await modal.is_visible():
        await page.keyboard.press('Escape')

async def stats(page, item):
    await page.goto(item['url'], wait_until='domcontentloaded', timeout=30000)
    await reject_cookies(page)
    score = page.locator('.detailScore__wrapper').first
    await score.wait_for(timeout=15000)
    # The main match tab must be active: choose overall match stats, never half stats.
    stats_tab = page.get_by_role('tab', name='Stats', exact=True)
    # Header tabs render before the score. No Stats tab means no shot coverage.
    if await stats_tab.count() != 1:
        return None
    href = await stats_tab.get_attribute('href')
    if not href:
        return None
    await page.goto(urljoin(page.url, href), wait_until='domcontentloaded', timeout=30000)
    label = page.get_by_text('Shots on target', exact=True)
    await label.wait_for(timeout=15000)
    # DOM extraction is limited to the visible match header and stats rows.
    raw = await page.evaluate('''() => {
      const txt = s => document.querySelector(s)?.textContent?.trim() || '';
      const pair = name => {
        const label = Array.from(document.querySelectorAll('[data-testid="wcl-simple-text-01"]'))
          .find(e => e.textContent.trim() === name && e.getClientRects().length);
        const row = label?.closest('[class*="labelRow_"]');
        if (!row || row.children.length !== 3) return null;
        return [row.children[0].textContent.trim(), row.children[2].textContent.trim()];
      };
      return {
        score: txt('.detailScore__wrapper'),
        status: txt('.detailScore__status'),
        home: txt('.duelParticipant__home a.participant__participantName'),
        away: txt('.duelParticipant__away a.participant__participantName'),
        live: !!document.querySelector('.detailScore__matchInfo.detailScore__live'),
        total: pair('Total shots'), target: pair('Shots on target')
      };
    }''')
    if not raw['live'] or not raw['total'] or not raw['target']:
        return None
    numbers = re.fullmatch(r'\s*(\d+)\s*[-:]\s*(\d+)\s*', raw['score'])
    if not numbers:
        return None
    result = dict(item, minute=minute(raw['status']), home_score=int(numbers[1]),
        away_score=int(numbers[2]), home_total=strict_int(raw['total'][0]),
        away_total=strict_int(raw['total'][1]), home_target=strict_int(raw['target'][0]),
        away_target=strict_int(raw['target'][1]), home=raw['home'], away=raw['away'])
    return result

async def run():
    from playwright.async_api import async_playwright
    saved = json.loads(STATE.read_text()) if STATE.exists() else {'sent': {}}
    # Keep only public hashed match IDs and timestamps, never chat IDs or tokens.
    saved['sent'] = {k: v for k, v in saved.get('sent', {}).items()
                     if v > time.time() - 14 * 86400}
    checked = matched = sent = errors = available = 0
    matched_by_rule = {rule: 0 for rule, _, _ in RULES}
    if not DRY_RUN and not all(os.environ.get(k) for k in
                              ('TELEGRAM_BOT_TOKEN', 'TELEGRAM_CHAT_ID')):
        raise RuntimeError('Configure Telegram Secrets before enabling delivery')
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(locale='en-US')
        page = await context.new_page()
        print('Loading live page', flush=True)
        await page.goto('https://www.flashscore.com/live/',
                        wait_until='domcontentloaded', timeout=30000)
        print('Live page loaded', await page.title(), flush=True)
        await reject_cookies(page)
        try:
            await page.locator('.event__match--live').first.wait_for(timeout=20000)
        except Exception:
            print('Public page excerpt:', (await page.locator('body').inner_text())[:1200], flush=True)
            raise
        print('Live rows ready', await page.locator('.event__match--live').count(), flush=True)
        for button in await page.get_by_role('button', name='Display all matches of this league!', exact=True).all():
            league = await button.evaluate("e => e.closest('.headerLeague__wrapper')?.querySelector('a.headerLeague__title')?.getAttribute('href') || ''")
            if league in ALLOWED_LEAGUES and await button.is_visible():
                try:
                    await button.click(timeout=3000)
                except Exception:
                    print('League expansion unavailable', flush=True)
        rows = await page.locator('.event__match--live').evaluate_all('''es => es.map(e => {
          let header = e.previousElementSibling;
          while (header && !header.matches('.headerLeague__wrapper')) header = header.previousElementSibling;
          return {
            url: e.querySelector('a.eventRowLink')?.href,
            league: header?.querySelector('a.headerLeague__title')?.getAttribute('href') || '',
            clock: e.querySelector('.event__stage')?.textContent || '',
            hs: e.querySelector('.event__score--home')?.textContent || '',
            aws: e.querySelector('.event__score--away')?.textContent || ''
          };
        })''')
        items = []
        for row in rows:
            pending = candidate_rules(row, saved['sent'])
            if pending:
                items.append({'url': row['url'], 'rules': pending, 'league': row['league']})
        if DRY_RUN and os.environ.get('DIAGNOSTIC_LIMIT'):
            items = items[:int(os.environ['DIAGNOSTIC_LIMIT'])]
        print('Candidate cards', len(items), flush=True)
        # Three tabs limit load and keep runs shorter than the schedule interval.
        queue = asyncio.Queue()
        for item in items:
            queue.put_nowait(item)
        async def worker():
            nonlocal checked, matched, sent, errors, available
            detail = await context.new_page()
            while not queue.empty():
                item = queue.get_nowait()
                try:
                    data = await stats(detail, item)
                    checked += 1
                    if data and all(type(data[k]) is int for k in ('minute','home_total','away_total','home_target','away_target')):
                        available += 1
                        if DRY_RUN:
                            print('Stats parsed:', {k:data[k] for k in ('minute','home_score','away_score','home_total','away_total','home_target','away_target')}, flush=True)
                    for rule, label, predicate in RULES:
                        if rule not in item['rules'] or not data or not predicate(data):
                            continue
                        matched += 1
                        matched_by_rule[rule] += 1
                        if not DRY_RUN:
                            text = ('⚽ ' + label + '\n' + data['home'] + ' — ' + data['away'] +
                              '\nТурнир: ' + ALLOWED_LEAGUES[data['league']] +
                              '\nМинута: ' + str(data['minute']) +
                              '\nСчёт: ' + str(data['home_score']) + ':' + str(data['away_score']) +
                              '\nУдары всего: ' + str(data['home_total']) + ':' + str(data['away_total']) +
                              '\nВ створ: ' + str(data['home_target']) + ':' + str(data['away_target']) +
                              '\n' + data['url'])
                            await asyncio.to_thread(telegram, text)
                            saved['sent'][state_key(item['url'], rule)] = time.time()
                            STATE.write_text(json.dumps(saved, sort_keys=True, indent=2))
                            sent += 1
                except Exception as exc:
                    errors += 1
                    print('Match check failed:', type(exc).__name__, flush=True)
                    if DRY_RUN:
                        print('Browser detail:', str(exc)[:1800], flush=True)
                        print('Card URL:', detail.url, flush=True)
                        print('Available tabs:', await detail.get_by_role('tab').all_text_contents(), flush=True)
                finally:
                    queue.task_done()
            await detail.close()
        await asyncio.gather(*(worker() for _ in range(min(3, len(items)))))
        await browser.close()
    if not DRY_RUN:
        STATE.write_text(json.dumps(saved, sort_keys=True, indent=2))
    print(json.dumps({'dry_run': DRY_RUN, 'live': len(rows), 'candidates': len(items),
        'checked': checked, 'statistics_available': available, 'matched': matched, 'matched_by_rule': matched_by_rule, 'sent': sent, 'errors': errors}), flush=True)
    if errors and checked == 0:
        raise RuntimeError('No candidate match could be checked')

if __name__ == '__main__':
    try:
        asyncio.run(run())
    except Exception as exc:
        print('Run failed:', type(exc).__name__, flush=True)
        raise SystemExit(1)
