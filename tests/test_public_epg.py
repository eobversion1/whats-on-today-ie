"""Authorised-public schedule facts and boundaries. All fixtures synthetic."""
import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import Mock, patch

from guide import public_epg as epg, refresh
from guide import sky_epg, bbc_rms
from guide.model import iso
from scripts.publication_policy import check_public
from test_sky_epg import directory, event, schedule
from test_bbc_rms import event as radio_event

DAY='2026-12-11'
NOW=datetime(2026,12,11,12,tzinfo=UTC)

class PublicEPGTests(TestCase):
    def sky(self):
        service=sky_epg.services(directory(),region='IE')['2816']
        return sky_epg.parse_schedule(schedule(event(duration=86400, sy='Synthetic description')),service=service,requested_day='20261211')[0]

    def test_irish_cinema_brand_requires_exact_directory_identity(self):
        raw = directory(sid='4018')
        raw['services'][0].update(t='SkyJumanjiHD', c='304', sg=6, xsg=6)
        for change in (dict(t='Unknown'), dict(c='305'), dict(sg=7), dict(xsg=1),
                       dict(sf='SD'), dict(adult=True), dict(avail=['OTT']), dict(sid='4019')):
            self.assertFalse(sky_epg.services({'services': [{**raw['services'][0], **change}]}, region='IE'))
        self.assertFalse(sky_epg.services(raw, region='NI'))
        for data, label in ((raw, 'Sky Jumanji HD · 304'), (directory(sid='4018'), 'Sky Cinema Family')):
            service = sky_epg.services(data, region='IE')['4018']
            row, = sky_epg.parse_schedule(schedule(event(eg=6), sid='4018'),
                                          service=service, requested_day='20261211')
            public = epg.schedule_row(row)
            self.assertEqual(public['outlet'], label)
            self.assertEqual(public['channel'], 'sky-cinema-family')
            check_public({'distribution':'public','listings':[public],'sources':[]})

    def test_bourne_requires_exact_irish_thriller_identity_and_complete_day(self):
        raw = directory(sid='4062')
        raw['services'][0].update(t='Sky Bourne HD', c='309', sg=6, xsg=6)
        for change in (dict(t='Bourne HD'), dict(c='307'), dict(sg=7), dict(xsg=1),
                       dict(sf='SD'), dict(adult=True), dict(avail=['OTT']), dict(sid='4019')):
            self.assertFalse(sky_epg.services({'services': [{**raw['services'][0], **change}]}, region='IE'))
        self.assertFalse(sky_epg.services(raw, region='NI'))
        for data, label in ((raw, 'Sky Bourne HD · 309'), (directory(sid='4062'), 'Sky Cinema Thriller')):
            service = sky_epg.services(data, region='IE')['4062']
            def rows(duration):
                return sky_epg.parse_schedule(schedule(event(eg=6, duration=duration), sid='4062'),
                                              service=service, requested_day='20261211')
            with self.assertRaises(epg.ScheduleGapError):
                epg.checked_sky_day(rows(86000), DAY, NOW)
            public, = epg.checked_sky_day(rows(86400), DAY, NOW)
            self.assertEqual(public['outlet'], label)
            self.assertEqual(public['channel'], 'sky-cinema-thriller')
            self.assertEqual(public['access'], 'additional subscription')
            check_public({'distribution':'public','listings':[public],'sources':[]})

    def test_seasonal_cinema_renames_preserve_only_exact_irish_services(self):
        for sid, name, number, channel, label in (
                ('4018', 'The Hobbit HD', '304', 'sky-cinema-family', 'The Hobbit HD · 304'),
                ('4033', 'Sky Box Set HD', '303', 'sky-cinema-animation', 'Sky Box Set HD · 303'),
                ('4020', 'SkyNewYearHD', '302', 'sky-cinema-christmas', 'Sky New Year HD · 302'),
                ('4018', 'SkyShaunHD', '304', 'sky-cinema-family', 'Sky Shaun HD · 304'),
                ('4062', 'Sky M:I HD', '309', 'sky-cinema-thriller', 'Sky M:I HD · 309'),
                ('4018', 'Spider-Man HD', '304', 'sky-cinema-family', 'Spider-Man HD · 304'),
                ('4016', 'SkyHallmark+HD', '310', 'sky-cinema-drama', 'Sky Hallmark+ HD · 310'),
                ('4017', 'MockingjayHD', '311', 'sky-cinema-sci-fi-horror', 'Mockingjay HD · 311')):
            with self.subTest(sid=sid):
                raw = directory(sid=sid)
                entry = raw['services'][0]
                entry.update(t=name, c=number, sg=6, xsg=6)
                for change in (dict(t=name+'1'), dict(c='308'), dict(sg=7), dict(xsg=1),
                               dict(sf='SD'), dict(adult=True), dict(avail=['OTT']), dict(sid='4019')):
                    self.assertFalse(sky_epg.services({'services': [{**entry, **change}]}, region='IE'))
                self.assertFalse(sky_epg.services(raw, region='NI'))
                service = sky_epg.services(raw, region='IE')[sid]
                rows = sky_epg.parse_schedule(schedule(event(eg=6, duration=86400), sid=sid),
                                              service=service, requested_day='20261211')
                public, = epg.checked_sky_day(rows, DAY, NOW)
                self.assertEqual((public['channel'], public['outlet']), (channel, label))
                self.assertEqual(public['access'], 'additional subscription')
                check_public({'distribution':'public','listings':[public],'sources':[]})
                self.assertNotEqual(epg.schedule_row({**rows[0], 'skyServiceId':'4019'})['outlet'], label)

    def test_split_urc_title_recovers_only_a_literal_pairing(self):
        service = sky_epg.services(directory(sid='1633'), region='IE')['1633']
        def parse(synopsis):
            fixture = event(eg=7, title='Live United Rugby...', sy=synopsis)
            raw, = sky_epg.parse_schedule(schedule(fixture, sid='1633'), service=service, requested_day='20261211')
            return epg.schedule_row(raw)
        row = parse('...Championship: Munster v Scarlets. PRIVATE_COPY')
        self.assertEqual(row['teams'], ['Munster', 'Scarlets'])
        self.assertEqual(row['sportKind'], 'live-labelled-event')
        self.assertEqual(row['competition'], 'United Rugby Championship')
        self.assertNotIn('fixtureStart', row)
        self.assertNotIn('PRIVATE_COPY', str(row))
        for text in ('...Championship: Munster v Unknown.', 'Review of Munster v Scarlets.',
                     '...Championship: Munster v Scarlets Highlights.', '...Championship: Leinster v Leinster.',
                     '...Championship: Preview. Munster v Scarlets.', '...Championship: Munster v Scarlets v Ulster.'):
            other = parse(text)
            self.assertNotIn('teams', other)
            self.assertNotEqual(other['sportKind'], 'live-labelled-event')

    def test_tg4_requires_a_live_urc_broadcast_description(self):
        def parse(text, sid='4034'):
            service = sky_epg.services(directory(sid=sid), region='IE')[sid]
            raw, = sky_epg.parse_schedule(schedule(event(eg=7, title='Rugbaí Beo', sy=text), sid=sid),
                                          service=service, requested_day='20261211')
            return epg.schedule_row(raw)
        text = 'Craoladh beo PRIVATE_COPY. (Live coverage of Munster v the Scarlets in the United Rugby Championship.)'
        row = parse(text)
        self.assertEqual(row['teams'], ['Munster', 'Scarlets'])
        self.assertEqual(row['sportKind'], 'live-labelled-event')
        self.assertEqual(row['access'], 'free-to-air')
        self.assertNotIn('PRIVATE_COPY', str(row))
        for other in (parse(text, '1633'), parse(text.replace('Live coverage', 'Highlights')),
                      parse(text.replace('Championship', 'Championship Preview')), parse(text + ' Repeat.')):
            self.assertNotIn('teams', other)
            self.assertNotEqual(other['sportKind'], 'live-labelled-event')

    def test_minimal_public_record_and_original_still_restricted(self):
        raw=self.sky()
        row=epg.schedule_row(raw)
        self.assertEqual(row['source'],epg.SKY)
        self.assertEqual(row['status'],'confirmed')
        self.assertEqual(row['market'],'IE')
        self.assertNotIn('synopsis',row)
        self.assertTrue(row['publicationEligible'])
        check_public({'distribution':'public','listings':[row],'sources':[]})
        with self.assertRaises(ValueError):
            check_public({'distribution':'public','listings':[raw],'sources':[]})
        with self.assertRaises(ValueError):
            check_public({'distribution':'public','listings':[{**row,'url':'https://example.test/'}],'sources':[]})

    def test_authorised_provider_links_require_exact_registered_schedule_paths(self):
        sky = epg.schedule_row(self.sky())
        base = sky["url"]
        def validate(item):
            check_public({"distribution":"public", "listings":[item], "sources":[]})
        validate(sky)
        # Compact corroboration intentionally need not repeat service metadata.
        validate({**sky, "corroboration":[{"source":epg.SKY, "url":base}]})
        for url in (base+"/extra", base+"?token=synthetic", base+"#fragment",
                    base.replace("20261211", "20260230"), base.replace("/2816", "/999999"),
                    base.replace("awk.epgsky.com", "awkXepgskyXcom"),
                    base.replace("/2816", "/../2816")):
            with self.subTest(url=url), self.assertRaises(ValueError):
                validate({**sky, "url":url})
        for changes in ({"skyServiceId":"1270"}, {"channel":"rte2"}, {"scheduleRegion":"NI"}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                validate({**sky, **changes})
        service = "bbc_radio_three_unwind"
        raw = bbc_rms.parse_schedule({"data":[radio_event(end="2026-12-12T00:00:00Z",service=service)]},
                                     service_id=service, requested_day=DAY)[0]
        radio = epg.schedule_row(raw)
        validate(radio)
        for changes in ({"url":radio["url"]+"?raw=1"},
                        {"url":radio["url"].replace(service,"bbc_radio_four")},
                        {"bbcServiceId":"bbc_radio_three"}, {"channel":"bbc-radio-3"}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                validate({**radio, **changes})
        with self.assertRaises(ValueError):
            validate({**sky, "corroboration":[{"source":epg.SKY, "url":base+"?raw=1"}]})

    def test_existing_virgin_fallback_adapter_url_is_publishable(self):
        from guide.model import listing
        from guide.sources import VIRGIN_GUIDE
        raw = listing("Synthetic Virgin programme", "TV", "virgin",
                      VIRGIN_GUIDE+"#programme%20one", start="2026-12-11T13:00:00Z",
                      end="2026-12-11T14:00:00Z", channel="vm-one")
        row = epg.schedule_row(raw)
        def validate(item):
            check_public({"distribution":"public", "listings":[item], "sources":[]})
        validate(row)
        validate({**row, "url":"https://www.virginmediatelevision.ie/tv-guide"})
        for url in (VIRGIN_GUIDE+"?token=synthetic", VIRGIN_GUIDE+"/private",
                    "https://www.virginmediatelevision.ie/tv-guide-extra"):
            with self.subTest(url=url), self.assertRaises(ValueError):
                validate({**row, "url":url})

    def test_only_bounded_form_crosses_the_boundary(self):
        raw = dict(self.sky(), category="TV")
        for text, form in [("This documentary examines a city", "documentary"),
                           ("A behind-the-scenes look", "behind the scenes"),
                           ("An exclusive interview with a writer", "interview"),
                           ("Recorded in concert", "concert"), ("A stand-up special", "stand-up")]:
            row = epg.schedule_row(dict(raw, synopsis=text+" PRIVATE_COPY"))
            self.assertEqual(row["programmeForm"], form)
            self.assertNotIn("PRIVATE_COPY", json.dumps(row))
        self.assertNotIn("programmeForm", epg.schedule_row(dict(raw, category="Sport", synopsis="In concert")))

    def test_bbc_no_artwork_or_playback_claim(self):
        service='bbc_radio_three_unwind'
        raw=bbc_rms.parse_schedule({'data':[radio_event(end='2026-12-12T00:00:00Z',service=service)]},service_id=service,requested_day=DAY)[0]
        row=epg.schedule_row(raw)
        self.assertEqual(row['source'],epg.BBC)
        self.assertEqual(row['access'],'Irish online access unverified')
        self.assertNotIn('providerImageTemplate',row)
        self.assertNotIn('providerSynopses',row)
        check_public({'distribution':'public','listings':[row],'sources':[]})

    def test_near_term_plan_and_full_day_check(self):
        def fetch(url):
            if url.endswith('/services/4104/50'): return json.dumps(directory())
            if url.endswith('/schedule/20261211/2816'): return json.dumps(schedule(event(duration=86400)))
            raise ValueError('synthetic unavailable')
        jobs=list(epg.planned_jobs(fetch,NOW.date(),1,('sky','bbc','film')))
        self.assertEqual(len(jobs),69)  # includes BBC One London and the Greats candidate
        self.assertIn('sky:GB-LONDON:3000:'+DAY, {j.name for j in jobs})
        selected=next(j for j in jobs if j.name=='sky:IE:2816:'+DAY)
        unit=refresh.run_job(selected,{},NOW,False)
        doc=refresh.published_snapshot({selected.name:unit},NOW,NOW.date(),NOW.date())
        doc['distribution']='public'
        self.assertEqual(len(doc['listings']),1)
        check_public(doc)
        self.assertTrue(any(s['id']==epg.SKY and s['count']==1 for s in doc['sources']))

    def test_film_only_aggregate(self):
        row={'date':DAY,'source':'film-calendar','title':'Synthetic candidate','publicationEligible':False}
        unit={'source':epg.FILM,'day':None,'rows':[row],'succeededAt':iso(NOW),'attemptedAt':iso(NOW)}
        doc=refresh.published_snapshot({'film-calendar:IE':unit},NOW,NOW.date(),NOW.date())
        doc['distribution']='public'
        self.assertFalse(doc['listings'])
        self.assertEqual(next(s for s in doc['sources'] if s['id']==epg.FILM)['candidateCount'],1)
        check_public(doc)

    def test_weekend_sports_checks_not_starved_by_tomorrow_entertainment(self):
        plan = list(epg.planned_jobs(lambda u: None, NOW.date(), 7, ('sky','bbc','film')))
        ordered = epg.priority_plan(plan, NOW.date())
        self.assertEqual(len(ordered), len(plan))
        self.assertEqual({j.name for j in ordered}, {j.name for j in plan})
        names = [j.name for j in ordered]
        for sid in ('4022','1633','1635','1120'):
            self.assertLess(names.index('sky:IE:'+sid+':2026-12-13'),
                            names.index('sky:IE:3082:2026-12-12'))
        self.assertLess(names.index('sky:IE:2816:'+DAY), names.index('sky:IE:4022:2026-12-13'))

    def test_nfl_channel_context_does_not_invent_live_status(self):
        from guide.sport import classify
        item = {'category':'Sport','title':'Rams @ 49ers','channel':'sky-sports-nfl'}
        row = classify(item)
        self.assertEqual(row['competition'],'NFL')
        self.assertEqual(row['sportKind'],'event-unverified')
        self.assertIn('San Francisco 49ers', row['teams'])
        self.assertEqual(classify({**item,'title':'Rams @ 49ers Highlights'})['sportKind'],'highlights')
        rugby = classify({'category':'Sport','title':'Live: Champions Cup Bristol Bears v Munster'})
        self.assertIn('Rugby',rugby['sportAliases'])

    def test_expanded_cinema_mappings_and_media_priority(self):
        plan = list(epg.planned_jobs(lambda u: None, NOW.date(), 7, ('sky','bbc','film')))
        names = [j.name for j in epg.priority_plan(plan, NOW.date())]
        for sid in ('4020','4033','4018','4019','4062','4016','4017'):
            self.assertIn('sky:IE:'+sid+':'+DAY,names)
            self.assertLess(names.index('sky:IE:'+sid+':2026-12-13'),
                            names.index('sky:IE:3082:2026-12-12'))
        self.assertLess(names.index('sky:IE:4022:2026-12-13'),
                        names.index('sky:IE:4062:2026-12-13'))

    def test_channel_checks_disclose_deferred_and_complete(self):
        units = {'sky:IE:2816:'+DAY: {'source':epg.SKY,'day':DAY,'succeededAt':iso(NOW),'rows':[{}]},
                 'bbc:bbc_radio_three_unwind:'+DAY: {'source':epg.BBC,'day':DAY,'error':'DeferredError'}}
        self.assertEqual(epg.channel_checks(units)[DAY], {
            'rte-one':{'status':'complete','rows':1},
            'bbc-radio-3-unwind':{'status':'deferred','rows':0}})

    def test_core_weekly_channels_precede_low_priority_near_term_channels(self):
        plan = list(epg.planned_jobs(lambda u: None, NOW.date(), 7, ('sky','bbc','film')))
        names = [j.name for j in epg.priority_plan(plan, NOW.date())]
        self.assertLess(names.index('sky:IE:2816:2026-12-17'),names.index('sky:IE:3082:2026-12-12'))
        self.assertLess(names.index('sky:IE:1264:2026-12-17'),names.index('sky:IE:3082:2026-12-12'))
        self.assertLess(names.index('sky:IE:1261:2026-12-17'),names.index('sky:IE:3082:2026-12-12'))
        self.assertLess(names.index('sky:IE:3835:2026-12-17'),names.index('sky:IE:3082:2026-12-12'))
        self.assertLess(names.index('sky:IE:4022:2026-12-13'),names.index('sky:IE:2816:2026-12-17'))


class CoverageBudgetTests(TestCase):
    def test_rollover_protects_already_observed_day_two_live_darts(self):
        plan = list(epg.planned_jobs(None, NOW.date(), 7, ('sky', 'bbc', 'film')))
        name = 'sky:IE:3835:2026-12-13'
        previous = {j.name: {'succeededAt': iso(NOW - timedelta(hours=25)), 'rows': [{}]}
                    for j in plan if j.day}
        live = dict(competition='World Darts Championship', sportKind='live-labelled-event',
                    date='2026-12-13', status='confirmed')
        def order(row):
            previous[name]['rows'] = [row]
            ordered = epg.priority_plan(plan, NOW.date(), previous)
            return epg.fair_forward_plan(ordered, previous, NOW, NOW.date())
        normal = order({**live, 'sportKind': 'replay'})
        protected = order(live)
        self.assertIn(name, [j.name for j in protected[:97]])  # reserve three directories
        self.assertNotIn(name, [j.name for j in normal[:97]])
        self.assertEqual([j for j in normal if j.name != name], [j for j in protected if j.name != name])
        self.assertTrue(all(j.day in (None, DAY) for j in protected[:69]))
        self.assertEqual(order({**live, 'date': '2026-12-12'}), normal)

    def test_rollover_rechecks_cover_tomorrow_without_displacing_today(self):
        plan = list(epg.planned_jobs(None, NOW.date(), 7, ('sky', 'bbc', 'film')))
        tomorrow = '2026-12-12'
        soap = 'sky:IE:2817:' + tomorrow
        previous = {j.name: {'succeededAt': iso(NOW), 'rows': [
            {'category': 'Soaps' if j.name == soap else 'TV'}]}
            for j in plan if j.day == tomorrow}
        ordered = epg.priority_plan(plan, NOW.date(), previous)
        self.assertCountEqual([j.name for j in ordered], [j.name for j in plan])
        front = sum(j.day in (None, DAY) for j in plan)
        self.assertTrue(all(j.day in (None, DAY) for j in ordered[:front]))
        # Reserve three requests for the regional directories.
        early = ordered[front:97]
        self.assertTrue(all(j.day == tomorrow for j in early))
        names = {j.name for j in early}
        self.assertIn(soap, names)
        self.assertIn('bbc:bbc_radio_three_unwind:' + tomorrow, names)
        self.assertIn('sky:IE:3835:' + tomorrow, names)
        self.assertIn('sky:IE:4022:' + tomorrow, names)
        self.assertIn('sky:IE:4044:' + tomorrow, names)
        self.assertIn('sky:IE:2816:' + tomorrow, names)
        self.assertGreaterEqual(sum(j.source == epg.BBC or
            sky_epg.SEEDS[j.name.split(':')[1]][j.name.split(':')[2]][2] == 'RA'
            for j in early), 6)

    def test_tomorrow_core_channels_precede_sunday_specialist_channels(self):
        plan = list(epg.planned_jobs(lambda u: None, NOW.date(), 7, ('sky','bbc','film')))
        names = [j.name for j in epg.priority_plan(plan, NOW.date())]
        for core in ('sky:IE:2816:2026-12-12','bbc:bbc_radio_three_unwind:2026-12-12','sky:IE:1264:2026-12-12'):
            self.assertLess(names.index(core), names.index('sky:IE:4062:2026-12-13'))
    def test_uncovered_channel_precedes_previously_checked_peer(self):
        plan = list(epg.planned_jobs(lambda u: None, NOW.date(), 7, ('sky','bbc','film')))
        checked='sky:IE:4021:2026-12-12'
        missing='sky:IE:4062:2026-12-12'
        names=[j.name for j in epg.priority_plan(plan,NOW.date(),{checked:{'succeededAt':iso(NOW)}})]
        self.assertLess(names.index(missing),names.index(checked))


    def test_weekly_unfilled_later_date_precedes_previously_checked_peer(self):
        plan = list(epg.planned_jobs(lambda u: None, NOW.date(), 7, ('sky','bbc','film')))
        checked='sky:IE:2816:2026-12-14'
        missing='sky:IE:2816:2026-12-17'
        names=[j.name for j in epg.priority_plan(plan,NOW.date(),{checked:{'succeededAt':iso(NOW)}})]
        self.assertLess(names.index(missing),names.index(checked))
        self.assertLess(names.index('sky:IE:2816:2026-12-12'),names.index(missing))


    def test_public_schedule_preserves_boolean_new_evidence(self):
        service=sky_epg.services(directory(),region='IE')['2816']
        raw=sky_epg.parse_schedule(schedule(event(duration=86400,title='New: Synthetic documentary',new=True)),service=service,requested_day='20261211')[0]
        self.assertTrue(epg.schedule_row(raw)['providerNewFlag'])
        self.assertTrue(epg.schedule_row(raw)['providerNewLabel'])
        self.assertFalse(epg.schedule_row({**raw,'providerNewFlag':False})['providerNewFlag'])
        self.assertNotIn('providerNewFlag',epg.schedule_row({**raw,'providerNewFlag':'true'}))

    def test_current_day_rotation_prefers_unchecked_service(self):
        plan = list(epg.planned_jobs(lambda u: None, NOW.date(), 7, ('sky','bbc','film')))
        checked='sky:IE:2816:'+DAY
        missing='sky:IE:4063:'+DAY
        names=[j.name for j in epg.priority_plan(plan,NOW.date(),{checked:{'succeededAt':iso(NOW)}})]
        self.assertLess(names.index(missing),names.index(checked))
        self.assertLess(names.index(checked),names.index('sky:IE:4022:2026-12-13'))

    def test_failed_checks_rotate_behind_unattempted_peers(self):
        plan = list(epg.planned_jobs(lambda u: None, NOW.date(), 7, ('sky','bbc','film')))
        failed='sky:IE:2816:'+DAY
        untouched='sky:IE:4063:'+DAY
        prev={failed:{'attemptedAt':iso(NOW),'error':'ScheduleGapError'}}
        ordered=[j.name for j in epg.priority_plan(plan,NOW.date(),prev)]
        self.assertLess(ordered.index(untouched),ordered.index(failed))
        self.assertLess(ordered.index(failed),ordered.index('sky:IE:4022:2026-12-13'))
    def test_forward_budget_balances_intermediate_dates_without_moving_protected_checks(self):
        plan = list(epg.planned_jobs(None, NOW.date(), 7, ('sky','bbc','film')))
        # Simulate the real failure pattern: one current check on two middle
        # days, a nearly full newly added day, and budget pressure everywhere.
        days = [(NOW.date() + timedelta(days=n)).isoformat() for n in range(7)]
        previous = {}
        for j in plan:
            if j.day == days[6] or j.day in days[3:5] and j.name.startswith("bbc:bbc_radio_three_unwind:"):
                previous[j.name] = {"succeededAt": iso(NOW), "rows": [{}]}
        ordered = epg.priority_plan(plan, NOW.date(), previous)
        balanced = epg.fair_forward_plan(ordered, previous, NOW, NOW.date())
        self.assertCountEqual([j.name for j in ordered], [j.name for j in balanced])
        for before, after in zip(ordered, balanced):
            parts = before.name.split(":")
            sky_key = tuple(parts[1:3]) if len(parts)==4 and parts[0]=="sky" else None
            if (before.day is None or before.day in days[:2] or
                sky_key in epg.PRIORITY_SOAP_JOBS or
                before.day == days[2] and sky_key in epg.PRIORITY_SKY_JOBS or
                before.name in previous):
                self.assertEqual(before.name, after.name)
        due = [j for j in balanced if j.day in days[2:] and j.name not in previous]
        first = due[:45]
        for day in days[2:6]:
            self.assertTrue(any(j.day == day for j in first), day)
        self.assertEqual(sum(j.day == days[6] for j in due), 0)

    def test_forced_recovery_checks_overdue_days_before_optional_rechecks(self):
        plan = list(epg.planned_jobs(None, NOW.date(), 7, ('sky', 'bbc', 'film')))
        previous = {j.name: {"succeededAt": iso(NOW - timedelta(hours=5)), "rows": [{}]}
                    for j in plan if j.day}
        tomorrow = [j for j in plan if j.day == "2026-12-12"]
        for job in tomorrow[:40]:
            previous[job.name]["succeededAt"] = iso(NOW - timedelta(hours=12))
        failed = "sky:IE:4022:2026-12-15"
        previous[failed]["error"] = "ScheduleGapError"
        before = json.dumps(previous, sort_keys=True)
        ordered = epg.priority_plan(plan, NOW.date(), previous)
        recovery = epg.fair_forward_plan(ordered, previous, NOW, NOW.date(), force=True)
        self.assertCountEqual([j.name for j in recovery], [j.name for j in ordered])
        self.assertIsNone(recovery[0].day)
        self.assertCountEqual([j.name for j in recovery[1:42]], [j.name for j in tomorrow[:40]]+[failed])
        self.assertEqual(recovery[42].day, DAY)
        self.assertEqual(json.dumps(previous, sort_keys=True), before)

    def test_forward_allocation_does_not_make_deferral_a_success(self):
        jobs = list(epg.planned_jobs(None, NOW.date(), 7, ('sky','bbc','film')))
        old = {j.name: {"succeededAt": iso(NOW-timedelta(hours=25)),
                        "error": "DeferredError", "rows": [{}]}
               for j in jobs if j.day == "2026-12-14"}
        ordered = epg.priority_plan(jobs, NOW.date(), old)
        before = json.dumps(old, sort_keys=True)
        epg.fair_forward_plan(ordered, old, NOW, NOW.date())
        self.assertEqual(json.dumps(old, sort_keys=True), before)

    def test_incomplete_and_overlapping_days_remain_rejected(self):
        for coverage, error in [({'gapSeconds':60,'overlapSeconds':0},epg.ScheduleGapError),
                                ({'gapSeconds':0,'overlapSeconds':60},epg.ScheduleOverlapError)]:
            with self.assertRaises(error):
                epg.coverage_error(coverage)
        epg.coverage_error({'gapSeconds':0,'overlapSeconds':0})
        unit={'source':epg.SKY,'day':DAY,'error':'ScheduleGapError','rows':[]}
        self.assertEqual(epg.channel_checks({'sky:IE:2816:'+DAY:unit})[DAY]['rte-one'],
                         {'status':'failed','rows':0,'failureKind':'incomplete day'})


class VirginFallbackCacheTests(TestCase):
    def virgin_rows(self):
        from guide.model import listing
        from guide.sources import VIRGIN_GUIDE
        return [listing("Synthetic "+channel, "TV", "virgin", VIRGIN_GUIDE,
                        start=DAY+"T13:00:00Z", end=DAY+"T14:00:00Z", channel=channel)
                for channel in sorted(epg.VIRGIN_CHANNELS)]

    def test_cache_survives_changing_sky_coverage_without_refetch(self):
        from guide import sources
        covered = {"vm-one", "vm-three", "vm-four"}
        def sky(channel):
            if channel not in covered:
                raise ValueError("Synthetic unavailable")
            return [{"channel": channel}]
        def plan(*args):
            return [refresh.Job("sky:synthetic:"+channel+":"+DAY, epg.SKY, DAY, 0,
                                lambda c=channel: sky(c), False)
                    for channel in sorted(epg.VIRGIN_CHANNELS)]
        cache = Mock()
        cache.request.return_value = "User-agent: *\\nAllow: /"
        name = "virgin-authorised:"+DAY
        with patch.object(epg, "planned_jobs", side_effect=plan), patch.object(sources, "virgin", return_value=self.virgin_rows()):
            first = epg.units(cache, {}, NOW, NOW.date(), 1, fetch=lambda u: None)
            self.assertEqual({r["channel"] for r in first[name]["rows"]}, epg.VIRGIN_CHANNELS)
            self.assertEqual(first[name]["fallbackScope"], epg.VIRGIN_CACHE_SCOPE)
            self.assertEqual({r["channel"] for r in epg.publication_units(first, NOW)[name]["rows"]}, {"vm-two"})
            covered.clear()
            covered.update({"vm-two", "vm-three", "vm-four"})
            later = NOW + timedelta(minutes=10)
            second = epg.units(cache, first, later, NOW.date(), 1, fetch=lambda u: None)
            self.assertEqual({r["channel"] for r in epg.publication_units(second, later)[name]["rows"]}, {"vm-one"})
            self.assertEqual(second[name]["succeededAt"], first[name]["succeededAt"])
            covered.add("vm-one")
            third = epg.units(cache, second, later, NOW.date(), 1, fetch=lambda u: None)
            self.assertNotIn(name, epg.publication_units(third, later))
            self.assertIn(name, third)
            covered.remove("vm-four")
            fourth = epg.units(cache, third, later, NOW.date(), 1, fetch=lambda u: None)
            self.assertEqual({r["channel"] for r in epg.publication_units(fourth, later)[name]["rows"]}, {"vm-four"})
            self.assertEqual(cache.request.call_count, 2)
            self.assertEqual({r["channel"] for r in fourth[name]["rows"]}, epg.VIRGIN_CHANNELS)

    def test_legacy_subset_migrates_or_retains_original_evidence_on_failure(self):
        from guide import sources
        name = "virgin-authorised:"+DAY
        old = {"source":epg.VIRGIN, "day":DAY, "rows":[epg.schedule_row(self.virgin_rows()[0])],
               "succeededAt":iso(NOW), "attemptedAt":iso(NOW), "maxAgeHours":12}
        cache = Mock()
        cache.request.return_value = "User-agent: *\\nAllow: /"
        later = NOW + timedelta(minutes=10)
        with patch.object(epg, "planned_jobs", return_value=[]):
            with patch.object(sources, "virgin", side_effect=ValueError("Synthetic failure")):
                failed = epg.units(cache, {name:old}, later, NOW.date(), 1, fetch=lambda u: None)[name]
            self.assertEqual(failed["succeededAt"], iso(NOW))
            self.assertEqual(failed["rows"], old["rows"])
            self.assertNotIn("fallbackScope", failed)
            self.assertEqual(failed["error"], "ValueError")
            with patch.object(sources, "virgin", return_value=self.virgin_rows()):
                migrated = epg.units(cache, {name:old}, later, NOW.date(), 1, fetch=lambda u: None)[name]
            self.assertEqual(migrated["fallbackScope"], epg.VIRGIN_CACHE_SCOPE)
            self.assertEqual(len(migrated["rows"]), 4)
            self.assertEqual(migrated["succeededAt"], iso(later))
            self.assertEqual(epg.channel_checks({name:migrated}), {})

    def test_expired_sky_evidence_does_not_suppress_fallback(self):
        name = "virgin-authorised:"+DAY
        rows = [epg.schedule_row(row) for row in self.virgin_rows()]
        units = {name:{"source":epg.VIRGIN,"day":DAY,"rows":rows},
                 "sky:synthetic":{"source":epg.SKY,"day":DAY,"rows":[{"channel":"vm-one"}],
                                  "succeededAt":iso(NOW-timedelta(hours=13)), "maxAgeHours":12}}
        self.assertEqual(epg.publication_units(units, NOW)[name]["rows"], rows)


class CachedEPGIdentityTests(TestCase):
    def sky_row(self, sid='2816', start=DAY+'T00:00:00Z', duration=86400):
        service = sky_epg.services(directory('IE', sid), region='IE')[sid]
        raw = sky_epg.parse_schedule(schedule(event(start, duration), sid=sid),
                                    service=service, requested_day='20261211')[0]
        return epg.schedule_row(raw)

    def unit(self, source, row, day=DAY):
        return {'source':source, 'day':day, 'rows':[row],
                'succeededAt':iso(NOW), 'attemptedAt':iso(NOW), 'maxAgeHours':12}

    def test_sky_cache_identity_and_overnight_boundary(self):
        name = 'sky:IE:2816:'+DAY
        row = self.sky_row(start='2026-12-10T23:30:00Z', duration=7200)
        self.assertTrue(epg.valid_cached_epg_unit(name, self.unit(epg.SKY, row)))
        for changes in ({'channel':'rte2'}, {'skyServiceId':'1270'}, {'scheduleRegion':'NI'},
                        {'url':row['url'].replace('20261211','20261210')},
                        {'date':DAY}, {'source':epg.BBC}, {'publicationEligible':False}):
            with self.subTest(changes=changes):
                self.assertFalse(epg.valid_cached_epg_unit(name, self.unit(epg.SKY, {**row, **changes})))
        self.assertFalse(epg.valid_cached_epg_unit(name, self.unit(epg.SKY, row, '2026-12-10')))

    def test_bbc_cache_identity_and_requested_day(self):
        service = 'bbc_radio_three_unwind'
        name = 'bbc:'+service+':'+DAY
        raw = bbc_rms.parse_schedule({'data':[radio_event(start='2026-12-10T23:30:00Z',
                    end='2026-12-11T01:30:00Z', service=service)]}, service_id=service, requested_day=DAY)[0]
        row = epg.schedule_row(raw)
        self.assertTrue(epg.valid_cached_epg_unit(name, self.unit(epg.BBC, row)))
        self.assertFalse(epg.valid_cached_epg_unit('bbc:bbc_radio_three:'+DAY, self.unit(epg.BBC, row)))
        self.assertFalse(epg.valid_cached_epg_unit(name, self.unit(epg.BBC, {**row, 'url':row['url'].replace(DAY,'2026-12-12')})))

    def test_wrong_service_is_rechecked_instead_of_reused(self):
        name = 'sky:IE:2816:'+DAY
        good = self.sky_row()
        wrong = self.sky_row(sid='1270')
        check = Mock(return_value=[good])
        job = refresh.Job(name, epg.SKY, DAY, 6, check, False)
        cache = Mock()
        cache.request.return_value = "User-agent: *\\nDisallow: /"
        later = NOW + timedelta(minutes=10)
        with patch.object(epg, 'planned_jobs', return_value=[job]):
            fresh = epg.units(cache, {name:self.unit(epg.SKY, wrong)}, later, NOW.date(), 1, fetch=lambda u: None)
            self.assertEqual(fresh[name]['rows'], [good])
            self.assertEqual(fresh[name]['succeededAt'], iso(later))
            check.assert_called_once_with()
            reused = epg.units(cache, fresh, later, NOW.date(), 1, fetch=lambda u: None)
            self.assertEqual(reused[name]['succeededAt'], iso(later))
            check.assert_called_once_with()

    def test_wrong_historical_service_and_empty_success_are_not_retained(self):
        name = 'sky:IE:2816:'+DAY
        row = self.sky_row()
        good = self.unit(epg.SKY, row)
        wrong = self.unit(epg.SKY, {**row,'skyServiceId':'1270'})
        later = NOW + timedelta(days=1)
        cache = Mock()
        cache.request.return_value = "User-agent: *\\nDisallow: /"
        with patch.object(epg, 'planned_jobs', return_value=[]):
            results = epg.units(cache, {name:good, 'sky:IE:1270:'+DAY:wrong}, later, later.date(), 1, fetch=lambda u: None)
        self.assertIn(name, results)
        self.assertNotIn('sky:IE:1270:'+DAY, results)
        self.assertFalse(epg.valid_cached_epg_unit(name, {**good,'rows':[]}))
        self.assertTrue(epg.valid_cached_epg_unit(name, {'source':epg.SKY,'day':DAY,'error':'DeferredError'}))


class SoapSourcePriorityTests(TestCase):
    def test_preferred_soap_outlets_cover_seven_dates_without_changing_request_budget(self):
        plan = list(epg.planned_jobs(lambda u: None, NOW.date(), 7, ('sky','bbc','film')))
        ordered = epg.priority_plan(plan, NOW.date())
        names = [j.name for j in ordered]
        self.assertCountEqual(names, [j.name for j in plan])
        for offset in range(7):
            from datetime import timedelta
            day = (NOW.date() + timedelta(days=offset)).isoformat()
            for sid in ('3000','6504'):
                self.assertIn('sky:GB-LONDON:'+sid+':'+day, names)
        self.assertLess(names.index('sky:GB-LONDON:3000:2026-12-17'), names.index('sky:IE:3082:2026-12-12'))
        self.assertLess(names.index('sky:GB-LONDON:6504:2026-12-17'), names.index('sky:IE:2816:2026-12-17'))
        self.assertLess(names.index('sky:IE:4022:2026-12-13'), names.index('sky:GB-LONDON:3000:2026-12-17'))

    def test_bbc_one_schedule_does_not_invent_new_episode_evidence(self):
        service = sky_epg.services(directory('GB-LONDON','3000'), region='GB-LONDON')['3000']
        raw = sky_epg.parse_schedule(schedule(event(title='EastEnders', new=False), sid='3000'), service=service, requested_day='20261211')[0]
        row = epg.schedule_row(raw)
        self.assertEqual(row['channel'], 'bbc-one')
        self.assertEqual(row['market'], 'GB')
        self.assertEqual(row['category'], 'Soaps')
        self.assertIs(row['providerNewFlag'], False)
        self.assertNotEqual(row.get('broadcast'), 'New')

class GreatsPartialCoverageTests(TestCase):
    def raw(self, intervals, sid="4015"):
        from test_sky_epg import service
        return sky_epg.parse_schedule(schedule(*[
            event(DAY+"T"+start+":00Z", duration, "g"+str(i),
                  title="Raiders Of The Lost Ark" if i==0 else "Synthetic film", eg=6)
            for i,(start,duration) in enumerate(intervals)], sid=sid),
            service=service("IE",sid), requested_day=DAY.replace("-",""))

    def test_only_elapsed_leading_gap_can_yield_fresh_slots(self):
        rows=self.raw([("00:20",85200)])
        selected=epg.checked_sky_day(rows,DAY,NOW)
        self.assertIsInstance(selected,epg.PartialDay)
        self.assertEqual(selected.gap_seconds,1200)
        name="sky:IE:4015:"+DAY
        job=refresh.Job(name,epg.SKY,DAY,6,lambda:selected,False)
        unit=refresh.run_job(job,{},NOW,False)
        self.assertTrue(epg.valid_cached_epg_unit(name,unit))
        self.assertEqual(unit["succeededAt"],iso(NOW))
        self.assertEqual(epg.channel_checks({name:unit})[DAY]["sky-cinema-greats"]["status"],"failed")
        doc=refresh.published_snapshot({name:unit},NOW,NOW.date(),NOW.date())
        self.assertFalse(doc["listings"][0]["stale"])
        self.assertEqual(next(s for s in doc["sources"] if s["id"]==epg.SKY)["status"],"partial")
        doc["distribution"]="public"
        doc["channelChecks"]=epg.channel_checks({name:unit})
        check_public(doc)
        self.assertFalse(epg.valid_cached_epg_unit(name,{**unit,"partialCoverageSeconds":60}))
        self.assertFalse(epg.valid_cached_epg_unit(name,{**unit,"succeededAt":DAY+"T00:10:00Z"}))
        reused=refresh.run_job(job,unit,NOW+timedelta(minutes=1),False)
        self.assertEqual(reused["succeededAt"],unit["succeededAt"])
        deferred=refresh.defer_job(job,unit,NOW+timedelta(hours=7))
        self.assertEqual(deferred["error"],"DeferredError")
        self.assertTrue(refresh.published_snapshot({name:deferred},NOW+timedelta(hours=7),NOW.date(),NOW.date())["listings"][0]["stale"])

    def test_rte_news_christmas_gap_stays_partial_and_must_already_have_ended(self):
        from test_sky_epg import service
        day = "2026-12-25"
        now = datetime(2026, 12, 25, 7, tzinfo=UTC)
        rows = sky_epg.parse_schedule(schedule(
            event(day+"T00:00:00Z", 21600, "a", title="EuroNews"),
            event(day+"T06:05:00Z", 64500, "b", title="EuroNews"),
            sid="2804", day="20261225"), service=service("IE", "2804"), requested_day="20261225")
        selected = epg.checked_sky_day(rows, day, now)
        self.assertEqual(selected.gap_seconds, 300)
        self.assertEqual(len(selected), 2)
        name = "sky:IE:2804:" + day
        unit = refresh.run_job(refresh.Job(name, epg.SKY, day, 6, lambda: selected, False), {}, now, False)
        self.assertTrue(epg.valid_cached_epg_unit(name, unit))
        self.assertFalse(epg.valid_cached_epg_unit(name, {**unit, "partialCoverageSeconds": 60}))
        self.assertEqual(epg.channel_checks({name: unit})[day]["rte-news"]["status"], "failed")
        for change in (dict(title="Other"), dict(channel="rte-one"), dict(skyServiceId="2816"),
                       dict(start=day+"T06:06:00Z"), dict(end=day+"T23:59:00Z")):
            identity = {k: v for k, v in change.items() if k in ("channel", "skyServiceId")}
            with self.assertRaises(epg.ScheduleGapError):
                epg.checked_sky_day([{**rows[0], **identity}, {**rows[1], **change}], day, now)
        with self.assertRaises(epg.ScheduleGapError):
            epg.checked_sky_day(rows, day, now.replace(hour=6, minute=4))

    def test_gap_and_overlap_guards_remain_strict(self):
        for intervals,sid,clock in [
            ([("00:20",85200)],"2816",NOW),
            ([("00:20",85200)],"4015",NOW.replace(hour=0,minute=10)),
            ([("00:40",84000)],"4015",NOW),
            ([("00:00",43200),("12:20",42000)],"4015",NOW),
            ([("00:20",84000)],"4015",NOW),
            ([("00:20",43200),("12:00",43200)],"4015",NOW),
            ([("00:20",85200)],"4015",NOW-timedelta(days=1)),
        ]:
            with self.subTest(intervals=intervals,sid=sid,clock=clock):
                with self.assertRaises((epg.ScheduleGapError,epg.ScheduleOverlapError)):
                    epg.checked_sky_day(self.raw(intervals,sid),DAY,clock)
        self.assertNotIsInstance(epg.checked_sky_day(self.raw([("00:00",86400)]),DAY,NOW),epg.PartialDay)


class ChristmasBudgetTests(TestCase):
    def test_holiday_queue_preserves_protected_dates_and_improves_film_coverage(self):
        from collections import Counter
        now = datetime(2026, 12, 20, 11, tzinfo=UTC)
        plan = list(epg.planned_jobs(None, now.date(), 7, ('sky', 'bbc', 'film')))
        original = epg.priority_plan(plan, now.date(), {})
        ranked = epg.fair_forward_plan(original, {}, now, now.date())
        self.assertCountEqual([j.name for j in original], [j.name for j in ranked])
        for before, after in zip(original, ranked):
            service = tuple(before.name.split(':')[1:3])
            if (not before.day or before.day <= '2026-12-21' or service in epg.PRIORITY_SOAP_JOBS
                    or before.day == '2026-12-22' and service in epg.PRIORITY_SKY_JOBS):
                self.assertEqual(before, after)
        forward = [j for j in ranked if j.day and j.day >= '2026-12-22'
                   and tuple(j.name.split(':')[1:3]) not in epg.PRIORITY_SOAP_JOBS
                   and not (j.day == '2026-12-22' and tuple(j.name.split(':')[1:3]) in epg.PRIORITY_SKY_JOBS)]
        self.assertEqual(set(Counter(j.day for j in forward[:110]).values()), {22})
        counts = Counter(j.day for j in forward[:180])
        self.assertGreater(counts['2026-12-25'], counts['2026-12-23'])
        self.assertLessEqual(max(counts.values()) - min(counts.values()), 6)
        for day in epg.CHRISTMAS_DAYS:
            names = [j.name for j in forward if j.day == day]
            self.assertLess(names.index('sky:IE:2816:'+day), names.index('sky:IE:4020:'+day))
            self.assertLess(names.index('sky:IE:4020:'+day), names.index('sky:IE:3082:'+day))
            self.assertLess(names.index('sky:GB-LONDON:4058:'+day), names.index('sky:IE:3082:'+day))

    def test_identity_retry_needs_current_matching_service_and_never_renews_a_slot(self):
        now = datetime(2026, 12, 20, 11, tzinfo=UTC)
        plan = list(epg.planned_jobs(None, now.date(), 7, ('sky', 'bbc', 'film')))
        target = 'sky:IE:4016:2026-12-23'
        earlier = 'sky:IE:4016:2026-12-20'
        def order(age, sid=earlier):
            old = {target: {'error':'ScheduleIdentityError', 'attemptedAt':iso(now)},
                   sid: {'succeededAt':iso(now-timedelta(hours=age)), 'rows':[{}]}}
            before = json.dumps(old)
            ordered = epg.priority_plan(plan, now.date(), old)
            result = epg.fair_forward_plan(ordered, old, now, now.date())
            self.assertEqual(before, json.dumps(old))
            return [j.name for j in result if j.day == '2026-12-23']
        self.assertLess(order(1).index(target), order(6).index(target))
        self.assertEqual(order(6), order(1, earlier.replace('4016','4018')))

    def test_december_21_deferred_core_services_before_secondary_backfill(self):
        now = datetime(2026, 12, 21, 11, tzinfo=UTC)
        plan = list(epg.planned_jobs(None, now.date(), 7, ('sky', 'bbc', 'film')))
        missing = {24: ['2816','1270','3881','4034','1098','1135'],
                   25: ['1120','3627','1633','1635','1261'],
                   26: ['1633','1635','1261']}
        core = {f'sky:IE:{sid}:2026-12-{day}' for day, ids in missing.items() for sid in ids}
        old = {j.name: {'succeededAt':iso(now), 'rows':[{}]} for j in plan if j.day}
        for name in core:
            self.assertIn(name, old)
            old[name] = {'error':'DeferredError', 'succeededAt':iso(now-timedelta(hours=25))}
        for j in [j for j in plan if j.day == '2026-12-27' and j.source == epg.SKY
                  and tuple(j.name.split(':')[1:3]) not in epg.PRIORITY_WEEKLY_JOBS][:18]:
            old[j.name] = {'error':'DeferredError'}
        before = json.dumps(old)
        ordered = epg.priority_plan(plan, now.date(), old)
        for force in (False, True):
            result = epg.fair_forward_plan(ordered, old, now, now.date(), force)
            due = [j for j in result if old.get(j.name, {}).get('error')]
            self.assertEqual({j.name for j in due[:14]}, core)
            self.assertEqual({j.day for j in due[:3]}, epg.CHRISTMAS_DAYS)
            self.assertCountEqual([j.name for j in plan], [j.name for j in result])
        self.assertEqual(before, json.dumps(old))

    def test_deferred_core_leads_its_own_day_before_the_floor(self):
        now = datetime(2026, 12, 21, 15, tzinfo=UTC)
        plan = list(epg.planned_jobs(None, now.date(), 7, ('sky', 'bbc', 'film')))
        name = 'sky:IE:2816:2026-12-24'
        old = {name: {'error':'DeferredError', 'succeededAt':iso(now-timedelta(hours=25))}}
        ordered = epg.priority_plan(plan, now.date(), old)
        result = epg.fair_forward_plan(ordered, old, now, now.date())
        free = [j for j in result if j.day and j.day >= '2026-12-23'
                and tuple(j.name.split(':')[1:3]) not in epg.PRIORITY_SOAP_JOBS
                and not (j.day == '2026-12-23' and tuple(j.name.split(':')[1:3]) in epg.PRIORITY_SKY_JOBS)]
        self.assertEqual(len({j.day for j in free[:5]}), 5)
        self.assertEqual(next(j.name for j in free if j.day == '2026-12-24'), name)

    def test_december_23_dated_originals_survive_rollover_and_forward_balancing(self):
        from guide import sources, editorial_renewal
        now = datetime(2026, 12, 23, 13, 10, tzinfo=UTC)
        catalogue = Path(epg.__file__).with_name("editorial_broadcasts.json")
        originals = {(r["channel"], r["date"]) for r in sources.verified_entries(catalogue)
                     if editorial_renewal.original(r) and editorial_renewal.within_week(r, now)}
        self.assertIn(("rte-one", "2026-12-25"), originals)
        jobs = list(epg.planned_jobs(None, now.date(), 7, ("sky", "bbc", "film")))
        previous = {j.name: {"source": j.source, "day": j.day, "succeededAt": "2026-12-22T11:27:49Z", "rows": [{}]}
                    for j in jobs if j.day}
        target = "sky:IE:2816:2026-12-25"
        darts = "sky:IE:3835:2026-12-27"
        previous[darts]["rows"] = [dict(date="2026-12-27", status="confirmed",
                                        competition="World Darts Championship", sportKind="live-labelled-event")]
        ordered = epg.priority_plan(jobs, now.date(), previous)
        baseline = epg.fair_forward_plan(ordered, previous, now, now.date())
        self.assertNotIn(target, [j.name for j in baseline[:100]])
        for force in (False, True):
            plan = epg.fair_forward_plan(ordered, previous, now, now.date(), force, originals=originals)
            self.assertCountEqual([j.name for j in jobs], [j.name for j in plan])
            # Reserve three directory requests within the 100-request ceiling.
            first = {j.name for j in plan[:97]}
            self.assertTrue(all(j.name in first for j in jobs if j.day == "2026-12-23"))
            self.assertIn(darts, first)
            self.assertIn(target, first)
            self.assertNotIn("sky:IE:2816:2026-12-29", first)
        previous[darts]["rows"][0]["sportKind"] = "replay"
        ordinary = epg.fair_forward_plan(ordered, previous, now, now.date(), originals=originals)
        self.assertNotIn(darts, {j.name for j in ordinary[:97]})
        job = next(j for j in jobs if j.name == target)
        missed = refresh.defer_job(job, previous[target], now)
        self.assertEqual(missed["error"], "DeferredError")
        self.assertEqual(missed["succeededAt"], "2026-12-22T11:27:49Z")


class ForwardGapRotationTests(TestCase):
    def test_december_28_empty_sky_days_receive_bounded_rechecks(self):
        now = datetime(2026, 12, 28, 15, tzinfo=UTC)
        jobs = list(epg.planned_jobs(None, now.date(), 7, ('sky','bbc','film')))
        day = '2027-01-03'
        old = {j.name: dict(succeededAt=iso(now), rows=[{}]) for j in jobs if j.day}
        targets = ['sky:IE:' + sid + ':' + day for sid in ('1284','3939','4007','4022')]
        targets.extend(['sky:IE:4022:2027-01-02','sky:GB-LONDON:1005:2026-12-31'])
        for i, name in enumerate(targets):
            self.assertIn(name, old)
            old[name] = dict(error="ScheduleGapError", rows=[],
                             attemptedAt=iso(now - timedelta(hours=7, minutes=6-i)))
        core = 'sky:IE:2816:' + day
        old[core] = dict(error='DeferredError')
        def forward():
            ordered = epg.priority_plan(jobs, now.date(), old)
            result = epg.fair_forward_plan(ordered, old, now, now.date())
            self.assertCountEqual([j.name for j in ordered], [j.name for j in result])
            return [j.name for j in result if j.day == day and old[j.name].get('error')]
        initial = json.dumps(old)
        self.assertEqual(forward()[:3], [core, *targets[:2]])
        self.assertEqual(initial, json.dumps(old))
        for name in targets[:2]:
            old[name]['attemptedAt'] = iso(now)
        self.assertEqual(forward()[:3], [core, *targets[2:4]])
        for name in targets[2:4]:
            old[name]['attemptedAt'] = iso(now)
        self.assertIn(forward()[1], targets[2:4])
        self.assertTrue(all(old[k]['error'] == "ScheduleGapError" for k in targets))

    def test_weekend_gaps_compete_across_established_dates_only(self):
        now = datetime(2026, 12, 28, 22, tzinfo=UTC)
        jobs = list(epg.planned_jobs(None, now.date(), 7, ('sky','bbc','film')))
        old = {j.name: dict(succeededAt=iso(now), rows=[{}]) for j in jobs if j.day}
        targets = {f'sky:IE:{sid}:2027-01-03' for sid in ('4022','4007')}
        for sid in ('1284','3939','4007','4022'):
            old[f'sky:IE:{sid}:2027-01-03'] = dict(error="ScheduleGapError", rows=[],
                                                  attemptedAt="2026-12-28T19:01:00Z")
        core = 'sky:IE:2816:2026-12-31'
        old[core] = dict(error='DeferredError')
        other = [j.name for j in jobs if j.day == '2026-12-30' and j.source == epg.SKY
                 and epg._essential_rank(j) is None and tuple(j.name.split(':')[1:3])
                 not in epg.PRIORITY_SKY_JOBS | epg.PRIORITY_SOAP_JOBS]
        for name in other[:16]:
            old[name] = dict(error='DeferredError')

        def due():
            ordered = epg.priority_plan(jobs, now.date(), old)
            result = epg.fair_forward_plan(ordered, old, now, now.date())
            self.assertCountEqual([j.name for j in jobs], [j.name for j in result])
            return [j.name for j in result if j.day and old[j.name].get('error')]

        self.assertEqual(due()[0], core)
        self.assertEqual(set(due()[1:3]), targets)
        self.assertIn(due()[3], other)
        for name in targets:
            old[name]['attemptedAt'] = iso(now)
        self.assertEqual(set(due()[1:3]), {f'sky:IE:{sid}:2027-01-03' for sid in ('1284','3939')})
        for j in jobs:
            if j.day == '2026-12-30':
                old[j.name] = dict(error='DeferredError')
        self.assertFalse(any(name.endswith('2027-01-03') for name in due()[:10]))

    def test_december_29_radio_and_monday_sport_rotate_behind_core(self):
        now = datetime(2026, 12, 29, 13, tzinfo=UTC)
        jobs = list(epg.planned_jobs(None, now.date(), 7, ('sky','bbc','film')))
        old = {j.name: dict(succeededAt=iso(now), rows=[{}]) for j in jobs if j.day}
        radio = "sky:GB-LONDON:1005:2026-12-31"
        sunday = "sky:IE:3939:2027-01-03"
        monday = ["sky:IE:" + sid + ":2027-01-04" for sid in ("4007", "4022")]
        for name in [radio, sunday, *monday]:
            old[name] = dict(error="ScheduleGapError", rows=[], attemptedAt=iso(now - timedelta(hours=3)))
        core = "sky:IE:2816:2027-01-02"
        old[core] = dict(error="DeferredError")
        for job in jobs:
            if job.day == "2027-01-02" and job.source == epg.SKY and epg._essential_rank(job) is None:
                if job.name.split(":")[2] in ["4007","4022","3939","1284","4015","4017"]:
                    old[job.name] = dict(error="DeferredError")
        def due():
            ordered = epg.priority_plan(jobs, now.date(), old)
            result = epg.fair_forward_plan(ordered, old, now, now.date())
            self.assertCountEqual([j.name for j in jobs], [j.name for j in result])
            return [j.name for j in result if j.day and old[j.name].get("error")]
        self.assertEqual(due()[:3], [core, radio, sunday])
        for name in (radio, sunday):
            old[name]["attemptedAt"] = iso(now)
        self.assertEqual(due()[0], core)
        self.assertEqual(set(due()[1:3]), set(monday))
        old[monday[0]]["error"] = "HTTP 429"
        old[monday[1]]["rows"] = [{}]
        self.assertNotIn(monday[0], due()[:3])
        self.assertNotIn(monday[1], due()[:3])
