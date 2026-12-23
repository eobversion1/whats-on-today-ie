"""Offline release rehearsal. Run with python tests/operational_week.py.

Two warm-up days then all scheduled Irish slots on 14–20 December. Exercise the
production job planner, cache, source parsing, quality gate and public policy.
No real provider requests or production state are used.
"""
import json
import sys
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from guide import bbc_rms, public_epg as epg, quality, refresh, sky_epg
from guide.config import DUBLIN
from scripts.publication_policy import check_public
from test_bbc_rms import event as radio_event
from test_sky_epg import directory, event, schedule
from test_film_calendar import calendar, event as film_event


class FixtureFeed(epg.EPGFetcher):
    def __init__(self, now):
        super().__init__(budget=100)
        self.now = now

    def __call__(self, url):
        self.requests += 1
        assert self.requests <= self.budget
        if url == epg.FILM_URL:
            return calendar(film_event(day=self.now.strftime('%Y%m%d')))
        if url.startswith(bbc_rms.ROOT + '/'):
            service, day = url.split('/')[-2:]
            end = (date.fromisoformat(day) + timedelta(days=1)).isoformat()
            return json.dumps({'data': [radio_event(day+'T00:00:00Z', end+'T00:00:00Z',
                                                      service=service, identity=service+day)]})
        if '/services/' in url:
            region = next(k for k, v in sky_epg.DIRECTORIES.items() if url.endswith(v))
            # A missing identity must never be guessed, even on a later day.
            return json.dumps({'services': [directory(region, sid)['services'][0]
                                            for sid in sky_epg.SEEDS[region] if sid != '4018']})
        assert url.startswith(sky_epg.ROOT + '/schedule/')
        day, sid = url.split('/')[-2:]
        if sid == '2816' and day == '20261216' and self.now.day == 16 and self.now.hour < 15:
            raise OSError('synthetic outage')
        start = date.fromisoformat(day).isoformat() + 'T00:00:00Z'
        channel = next(seeds[sid][0] for seeds in sky_epg.SEEDS.values() if sid in seeds)
        film = channel.startswith('sky-cinema-') or channel in ('film4', 'talking-pictures')
        title = 'Emmerdale' if channel == 'vm-three' else 'Synthetic ' + sid
        item = event(start, 86400, day+sid, title, eg=6 if film else 1)
        return json.dumps(schedule(item, sid=sid, day=day))


def rehearse(interval=3):
    previous, reference = {}, None
    cache = Mock()
    cache.request.side_effect = AssertionError('unexpected network fallback')
    completed = 0
    for offset in range(9):
        today = date(2026, 12, 12) + timedelta(days=offset)
        for hour in range(0, 24, interval):
            now = datetime.combine(today, datetime.min.time(), DUBLIN).replace(
                hour=hour, minute=17).astimezone(UTC)
            feed = FixtureFeed(now)
            units = epg.units(cache, previous, now, today, 14, fetch=feed)
            doc = refresh.published_snapshot(units, now, today-timedelta(days=1), today+timedelta(days=13))
            doc.update(distribution='public', channelChecks=epg.channel_checks(units))
            doc['quality'] = quality.assess(doc, now, reference)
            assert not doc['quality']['errors'], (now, doc['quality']['degradedGroups'])
            quality.validate(doc, now)
            check_public(doc)
            checks = doc['channelChecks'][today.isoformat()]
            assert not units['film-calendar:IE'].get('error')
            assert all(row['source'] != epg.FILM for row in doc['listings'])
            assert checks['sky-cinema-family']['status'] == 'failed'
            assert checks['bbc-radio-3-unwind']['status'] == 'complete'
            assert max(doc['channelChecks']) == (today+timedelta(days=6)).isoformat()
            assert min(doc['channelChecks']) >= (today-timedelta(days=1)).isoformat()
            if today.day == 16:
                row, = [r for r in doc['listings'] if r['date'] == today.isoformat()
                        and r.get('channel') == 'rte-one']
                assert row['stale'] == (hour < 15)
                if hour < 15:
                    old = previous['sky:IE:2816:2026-12-16']
                    assert row['verifiedAt'] == old['succeededAt']
                elif 15 <= hour < 15 + interval:
                    assert row['verifiedAt'] == doc['attemptedAt']
            if hour == 6 and offset >= 2:
                # The earlier successful check expires even when the device
                # is offline. A successful recheck supplies its own timestamp.
                row = next(r for r in doc['listings'] if r['date'] == today.isoformat()
                           and r.get('channel') == 'bbc-radio-3-unwind')
                assert quality.fresh(row, now)
                assert not quality.fresh(row, now + timedelta(hours=13))
            if offset >= 2:
                completed += 1
            previous, reference = units, quality.reference(doc, now)
    assert completed == 7 * (24 // interval)
    print(f'{completed} scheduled refresh simulations passed including failure, recovery and date rollover.')


if __name__ == '__main__':
    rehearse(3)
    rehearse(2)
    rehearse(1)
