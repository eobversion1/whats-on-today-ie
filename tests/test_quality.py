"""Deterministic release-quality, outage and recovery tests; no network."""
from datetime import UTC, datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import MagicMock, patch
from urllib.error import URLError
import json

from guide import quality, refresh
from guide.model import iso, listing

NOW = datetime(2026, 12, 11, 12, tzinfo=UTC)
DAY = '2026-12-11'
TOMORROW = '2026-12-12'
URL = 'https://example.test/synthetic'


def row(index=0, *, source='tvmaze-ie', category='TV', day=DAY, channel='rte-one', **extra):
    start = datetime.fromisoformat(day + 'T13:00:00+00:00') + timedelta(minutes=10 * index)
    if category == 'Streaming':
        item = listing(f'Synthetic {index}', category, source, URL, day=day, platform='Example', market='IE')
    else:
        item = listing(f'Synthetic {index}', category, source, URL, start=iso(start), end=iso(start + timedelta(minutes=10)), channel=channel)
    return {**item, 'verifiedAt': iso(NOW), 'retrievedAt': iso(NOW), 'maxAgeHours': 12, 'stale': False, **extra}


def document(rows, *, status='ok', checks=None, sources=None, now=NOW, **extra):
    feeds = sources or [{'id': 'tvmaze-ie', 'status': status, 'checks': checks or {DAY: status, TOMORROW: status}}]
    return {'market':'IE','timezone':'Europe/Dublin','schemaVersion':1,'distribution':'public',
            'range':[DAY,TOMORROW], 'attemptedAt':iso(now), 'listings':rows, 'sources':feeds, **extra}


class QualityTests(TestCase):
    def baseline(self, rows):
        return quality.reference(document(rows), NOW)

    def test_empty_snapshot_rejected(self):
        self.assertEqual(quality.assess(document([]), NOW)['status'], 'rejected')

    def test_manual_announcements_alone_not_enough(self):
        self.assertEqual(quality.assess(document([row(source='verified')]), NOW)['status'], 'rejected')

    def test_unverified_cancelled_or_announced_not_enough(self):
        for status in ('cancelled', 'rescheduled', 'unverified', 'announced'):
            self.assertEqual(quality.assess(document([row(status=status)]), NOW)['status'], 'rejected')

    def test_discovery_only_not_enough(self):
        self.assertEqual(quality.assess(document([row(source='tvmaze-web-global')]), NOW)['status'], 'rejected')

    def test_future_or_expired_verification_rejected(self):
        for stamp in ('2026-12-11T12:01:00Z', '2026-12-10T12:00:00Z', None, 'nonsense'):
            self.assertFalse(quality.fresh(row(verifiedAt=stamp, retrievedAt=stamp), NOW))

    def test_expired_today_broadcast_not_enough(self):
        item = row(start='2026-12-11T08:00:00Z', end='2026-12-11T09:00:00Z')
        self.assertEqual(quality.assess(document([item]), NOW)['status'], 'rejected')

    def test_overnight_in_progress_counts(self):
        item = row(day='2026-12-10', start='2026-12-10T23:00:00Z', end='2026-12-11T13:00:00Z')
        self.assertEqual(quality.assess(document([item]), NOW)['freshNetworkRows'], 1)

    def test_initial_sparse_but_fresh_edition_accepted_with_warning(self):
        result = quality.assess(document([row()]), NOW)
        self.assertEqual(result['status'], 'accepted')
        self.assertTrue(result['warnings'])
        self.assertIsNone(result['referenceAt'])

    def test_partial_outage_keeps_small_degradation_visible(self):
        original = [row(i) for i in range(5)]
        result = quality.assess(document(original[:4], status='partial'), NOW, self.baseline(original))
        self.assertEqual(result['status'], 'partial')
        self.assertEqual(result['degradedGroups'], [])

    def test_silent_linear_collapse_blocks_despite_healthy_other_feed(self):
        original = [row(i) for i in range(8)]
        candidate = document([row(0), row(2, day=TOMORROW)])
        result = quality.assess(candidate, NOW, self.baseline(original))
        self.assertEqual(result['status'], 'rejected')
        self.assertEqual((result['degradedGroups'][0]['before'], result['degradedGroups'][0]['after']), (8, 1))

    def test_legitimate_empty_streaming_or_sport_does_not_block(self):
        for category in ('Sport', 'Streaming'):
            original = [row(i, category=category) for i in range(6)]
            result = quality.assess(document([row(1, day=TOMORROW)]), NOW, self.baseline(original))
            self.assertEqual(result['status'], 'accepted')

    def test_sport_collapse_with_failed_check_blocks(self):
        original = [row(i, category='Sport') for i in range(6)]
        result = quality.assess(document([row(1, day=TOMORROW)], status='partial'), NOW, self.baseline(original))
        self.assertEqual(result['status'], 'rejected')

    def test_compare_same_dates_and_ignore_finished_airings(self):
        original = [row(i) for i in range(6)]
        later = NOW + timedelta(hours=4)
        result = quality.assess(document([row(1, day=TOMORROW)], now=later), later, self.baseline(original))
        self.assertEqual(result['status'], 'accepted')

    def test_channel_loss_detected_even_when_row_count_recovered(self):
        original = [row(i, channel=c) for i,c in enumerate(['rte-one','rte2','tg4','rte-one'])]
        current = [row(i) for i in range(4)]
        result = quality.assess(document(current), NOW, self.baseline(original))
        self.assertEqual(result['status'], 'rejected')
        self.assertEqual(result['degradedGroups'][0]['channelsBefore'], 3)

    def test_ignore_reference_from_other_distribution(self):
        ref = self.baseline([row(i) for i in range(8)])
        ref['distribution'] = 'private'
        self.assertEqual(quality.assess(document([row()]), NOW, ref)['status'], 'accepted')

    def test_expired_reference_does_not_permanently_block(self):
        ref = self.baseline([row(i) for i in range(8)])
        ref['at'] = iso(NOW-timedelta(hours=37))
        self.assertEqual(quality.assess(document([row()]), NOW, ref)['status'], 'accepted')

    def test_validation_duplicate_invalid_times_and_rejected_status(self):
        invalid = [document([row(), row()]), document([row(end='2026-12-11T12:00:00Z')]),
                   document([row(date=TOMORROW)]), document([row()], quality={'status':'rejected'})]
        for candidate in invalid:
            with self.assertRaises(ValueError):
                quality.validate(candidate, NOW)

    def test_same_channel_simultaneous_slots_flagged_without_rejecting(self):
        first = row()
        second = row(1, source='tvmaze-gb', start=first['start'], end=first['end'])
        result = quality.assess(document([first, second]), NOW)
        self.assertEqual(result['status'], 'accepted')
        warning = next(w for w in result['warnings'] if 'start-time conflicts' in w)
        self.assertTrue(warning.startswith('1 potential'))
        self.assertNotIn('Synthetic', warning)

    def test_slot_audit_ignores_distinct_channels_repeats_and_ineligible_rows(self):
        first = row()
        others = [row(channel='rte2'), row(1),
                  row(source='tvmaze-gb', stale=True),
                  row(source='verified', publicationEligible=False),
                  row(source='tvmaze-gb', status='cancelled'),
                  row(category='Streaming')]
        self.assertEqual(quality.slot_audit([first, *others], NOW), 0)

    def test_conflict_reason_partition_is_deterministic_and_does_not_merge(self):
        def pair(index, first, second):
            a = row(index, **first)
            b = row(index, source="tvmaze-gb", **second)
            return [a, b]
        rows = (pair(0, {"season": 2026}, {"season": 1})
                + pair(1, {"episodeNumber": 7}, {"episodeNumber": 8})
                + pair(2, {"eventId": "fixture:a"}, {"eventId": "fixture:b"})
                + pair(3, {"releaseYear": 1980}, {"releaseYear": 2020})
                + pair(4, {"endConfidence": "confirmed"},
                       {"endConfidence": "confirmed", "end": DAY + "T13:55:00Z"})
                + pair(5, {"episodeId": "tvmaze:1"}, {"episodeId": "tvmaze:1"})
                + pair(6, {"programmeId": "same"}, {"programmeId": "same"}))
        before = json.dumps(rows, sort_keys=True)
        reasons = quality.slot_conflict_reasons(rows, NOW)
        self.assertEqual(reasons, dict.fromkeys(quality.SLOT_REASONS, 1))
        self.assertEqual(reasons, quality.slot_conflict_reasons(list(reversed(rows)), NOW))
        audit = quality.schedule_audit(document(rows), NOW)
        self.assertEqual(audit["startConflicts"], 7)
        self.assertEqual(audit["startConflictReasons"], reasons)
        self.assertEqual(before, json.dumps(rows, sort_keys=True))
        self.assertNotIn("Synthetic", json.dumps(audit))
        self.assertNotIn("fixture:a", json.dumps(audit))
        self.assertNotIn("tvmaze:1", json.dumps(audit))

    def test_conflict_signals_respect_freshness_and_do_not_infer_identity(self):
        a = row(season=13, episodeNumber=35, programmeId="sky:series")
        b = row(source="tvmaze-gb", season=13, episodeId="tvmaze:3849298")
        c = row(source="verified", season=14, stale=True)
        counts = quality.slot_conflict_reasons([a, b, c], NOW)
        self.assertEqual(counts["insufficient-identity"], 1)
        self.assertEqual(sum(counts.values()), 1)
        self.assertEqual(quality.slot_conflict_reasons([a, {**b, "channel": "rte2"}], NOW),
                         dict.fromkeys(quality.SLOT_REASONS, 0))
        self.assertEqual(quality.slot_reason([a, {**b, "season": 2026, "episodeNumber": 99}]),
                         "season-disagreement")
        self.assertEqual(quality.slot_reason([a, {**b, "episodeNumber": 17}]),
                         "episode-disagreement")

    def test_reference_never_copies_title_or_metadata(self):
        ref = self.baseline([row()])
        self.assertNotIn('Synthetic', json.dumps(ref))
        self.assertNotIn('example.test', json.dumps(ref))

    def test_mismatched_cached_unit_cannot_be_reused_or_retained_after_failure(self):
        old = {'source':'tvmaze-gb','day':DAY,'rows':[row(source='tvmaze-gb')], 'succeededAt':iso(NOW)}
        for source,day in [('tvmaze-ie',DAY),('tvmaze-gb',TOMORROW)]:
            job=refresh.Job('reassigned',source,day,3,lambda:[row(source=source,day=day)])
            result=refresh.run_job(job,old,NOW,False)
            self.assertEqual((result['source'],result['day']),(source,day))
            self.assertEqual(result['rows'][0]['source'],source)
            def fail():
                raise URLError('synthetic')
            failed=refresh.run_job(refresh.Job('reassigned',source,day,3,fail),old,NOW,False)
            self.assertNotIn('rows',failed)
            self.assertNotIn('succeededAt',failed)

    def test_deferral_preserves_real_failure_without_advancing_verification(self):
        from guide.public_epg import DeferredError, ScheduleIdentityError
        job = refresh.Job('test', 'tvmaze-ie', DAY, 6, lambda: [row()])
        accepted = refresh.run_job(job, {}, NOW, False)
        later = NOW + timedelta(hours=1)
        def fail():
            raise ScheduleIdentityError("synthetic")
        failed = refresh.run_job(refresh.Job('test','tvmaze-ie',DAY,6,fail),
                                 accepted, later, True)
        def defer():
            raise DeferredError("synthetic")
        deferred = refresh.run_job(refresh.Job('test','tvmaze-ie',DAY,6,defer),
                                   failed, later + timedelta(hours=1), True)
        self.assertEqual(deferred['error'], 'ScheduleIdentityError')
        self.assertEqual(deferred['attemptedAt'], failed['attemptedAt'])
        self.assertEqual(deferred['succeededAt'], accepted['succeededAt'])
        self.assertEqual(deferred['rows'], accepted['rows'])
        self.assertEqual(deferred['deferredAt'], iso(later + timedelta(hours=1)))
        data = refresh.published_snapshot({'test': deferred}, later, NOW.date(), NOW.date())
        self.assertTrue(data['listings'][0]['stale'])
        recovered = refresh.run_job(job, deferred, later + timedelta(hours=2), True)
        self.assertNotIn('deferredAt', recovered)
        self.assertNotIn('error', recovered)

    def test_budget_deferral_does_not_inherit_mismatched_unit_or_extend_freshness(self):
        job = refresh.Job('test','tvmaze-ie',DAY,6,lambda: [row()])
        accepted = refresh.run_job(job, {}, NOW, False)
        recent = refresh.defer_job(job, accepted, NOW + timedelta(hours=1))
        self.assertNotIn('error', recent)
        self.assertEqual(recent['succeededAt'], accepted['succeededAt'])
        older = refresh.defer_job(job, accepted, NOW + timedelta(hours=7))
        self.assertEqual(older['error'], 'DeferredError')
        self.assertEqual(older['attemptedAt'], accepted['attemptedAt'])
        for changes in ({'day':TOMORROW}, {'source':'tvmaze-gb'}):
            unit = refresh.defer_job(job, {**accepted, **changes}, NOW)
            self.assertEqual(unit['error'], 'DeferredError')
            self.assertNotIn('rows', unit)
            self.assertNotIn('attemptedAt', unit)
            self.assertNotIn('succeededAt', unit)

    def test_cached_error_retains_stale_data_but_not_freshness(self):
        unit = {'source':'tvmaze-ie','day':DAY,'rows':[row()], 'succeededAt':iso(NOW),'error':'HTTP 503'}
        snapshot = refresh.published_snapshot({'x':unit}, NOW, NOW.date(), NOW.date())
        self.assertTrue(snapshot['listings'][0]['stale'])
        self.assertEqual(quality.assess(snapshot, NOW)['status'], 'rejected')

    def test_manual_reloading_does_not_renew_verification(self):
        old = row(source='verified', verifiedAt=iso(NOW-timedelta(days=2)))
        unit = {'source':'verified','day':DAY,'rows':[old], 'succeededAt':iso(NOW)}
        snapshot = refresh.published_snapshot({'x':unit}, NOW, NOW.date(), NOW.date())
        self.assertTrue(snapshot['listings'][0]['stale'])
        self.assertEqual(snapshot['listings'][0]['verifiedAt'], old['verifiedAt'])

    def test_rejected_refresh_preserves_output_cache_reference_and_recovery(self):
        original = [row(i) for i in range(8)]
        future = [row(0, day=TOMORROW)]
        def fail():
            raise URLError('synthetic outage')
        def plan(run):
            return [refresh.Job('ie:today','tvmaze-ie',DAY,3,run),
                    refresh.Job('ie:tomorrow','tvmaze-ie',TOMORROW,3,lambda:future)]
        with TemporaryDirectory() as folder, patch.object(refresh.tmdb,'apply',return_value={'status':'disabled'}):
            path = Path(folder); out = path/'schedule.json'; cache = path/'cache'
            with patch.object(refresh,'jobs',return_value=plan(lambda:original)):
                self.assertEqual(refresh.refresh(out,cache,NOW,2,True,public=True),0)
            before = out.read_bytes(); ref = (cache/'quality-reference.json').read_bytes(); units = (cache/'units.json').read_bytes()
            with patch.object(refresh,'jobs',return_value=plan(fail)):
                self.assertEqual(refresh.refresh(out,cache,NOW+timedelta(minutes=1),2,True,public=True),1)
                self.assertEqual(out.read_bytes(),before)
                self.assertEqual((cache/'quality-reference.json').read_bytes(),ref)
                self.assertEqual((cache/'units.json').read_bytes(),units)
                out.unlink()  # new CI runner, restored cache but no previous output
                self.assertEqual(refresh.refresh(out,cache,NOW+timedelta(minutes=2),2,True,public=True),1)
                self.assertFalse(out.exists())
            with patch.object(refresh,'jobs',return_value=plan(lambda:original)):
                self.assertEqual(refresh.refresh(out,cache,NOW+timedelta(minutes=3),2,True,public=True),0)
                self.assertEqual(json.loads(out.read_text())['quality']['status'],'accepted')
                self.assertNotEqual((cache/'quality-reference.json').read_bytes(),ref)


class AuditTests(TestCase):
    def test_overlap_excludes_estimates_and_contiguous_slots(self):
        first = row(endConfidence="confirmed")
        other = row(1, start=DAY+"T13:05:00Z", endConfidence="confirmed")
        audit = lambda second: quality.schedule_audit(document([first, second]), NOW)
        self.assertEqual(audit(other)["overlappingStarts"], 1)
        for changes in (dict(stale=True), dict(status="cancelled"), dict(publicationEligible=False),
                        dict(endConfidence="estimated"), dict(channel="rte2"), dict(start=first["end"]),
                        dict(start=first["start"])):
            self.assertEqual(audit({**other, **changes})["overlappingStarts"], 0)

    def test_channel_days_include_real_alternatives_and_separate_deferred(self):
        checks = {DAY:{c:{"status":"complete"} for c in ("rte-one","rte2","tg4")},
                  TOMORROW:{"rte-one":{"status":"deferred"}}}
        guest = row(channel="rte2")
        main = row(alternatives=[guest])
        report = quality.assess(document([main],channelChecks=checks), NOW)
        self.assertEqual(report["audit"]["completeWithoutFreshSlots"], 1)
        self.assertEqual(report["audit"]["incompleteChecks"], 1)
        self.assertNotIn("Synthetic", json.dumps(report))
        guest["stale"] = True
        self.assertEqual(quality.schedule_audit(document([main],channelChecks=checks), NOW)["completeWithoutFreshSlots"], 2)

    def test_evidence_gaps_are_actionable_without_automatic_deletion(self):
        match = row(category="Sport",fixtureStart=DAY+"T13:30:00Z",timeKind="Coverage starts")
        report = quality.schedule_audit(document([match,row(category="Streaming")]), NOW)
        self.assertEqual(report["fixtureTimeConflicts"], 1)
        self.assertEqual(report["releaseEvidenceGaps"], 1)


class RecoveryTests(TestCase):
    def test_newer_reference_blocks_old_runner_before_fetching(self):
        with TemporaryDirectory() as folder, patch.object(refresh, "jobs") as jobs:
            path = Path(folder)
            out = path / "schedule.json"
            out.write_text("last valid publication")
            prior = quality.reference(document([row()]), NOW)
            refresh.write_json(path / "quality-reference.json", prior)
            result = refresh.refresh(out, path, NOW - timedelta(seconds=1), 2, False, public=True)
            self.assertEqual(result, 1)
            jobs.assert_not_called()
            self.assertEqual(out.read_text(), "last valid publication")
            self.assertEqual(refresh.read_json(path / "quality-reference.json", {}), prior)

    def test_interruption_before_atomic_replace_leaves_last_publication(self):
        with TemporaryDirectory() as folder:
            out = Path(folder) / "schedule.json"
            refresh.write_json(out, document([row()]))
            before = out.read_bytes()
            with patch.object(refresh.os, "replace", side_effect=OSError("interrupted")), self.assertRaises(OSError):
                refresh.write_json(out, document([row(1)]))
            self.assertEqual(out.read_bytes(), before)
            self.assertEqual(list(Path(folder).iterdir()), [out])

    def test_simultaneous_rate_limit_bad_json_and_outage_keep_last_evidence(self):
        from urllib.error import HTTPError
        with TemporaryDirectory() as folder, patch.object(refresh, "urlopen") as opener:
            opener.side_effect = HTTPError(URL, 429, "slow", {"Retry-After": "120"}, None)
            cache = refresh.Cache(Path(folder), NOW)
            jobs = [("tvmaze-ie", lambda: cache.request(URL, 0)),
                    ("tvmaze-gb", lambda: json.loads("broken")),
                    ("rnz", lambda: (_ for _ in ()).throw(URLError("offline")))]
            failed = {}
            for name, run in jobs:
                old = dict(source=name, day=DAY, rows=[row(source=name)], succeededAt=iso(NOW))
                unit = refresh.run_job(refresh.Job(name, name, DAY, 3, run), old, NOW + timedelta(hours=1), True)
                self.assertEqual(unit["succeededAt"], old["succeededAt"])
                self.assertEqual(unit["rows"], old["rows"])
                self.assertIn("error", unit)
                failed[name] = unit
            self.assertEqual(failed["tvmaze-ie"]["error"], "HTTP 429")
            opener.assert_called_once()
            snapshot = refresh.published_snapshot(failed, NOW + timedelta(hours=1), NOW.date(), NOW.date())
            self.assertEqual(quality.assess(snapshot, NOW + timedelta(hours=1))["status"], "rejected")

    def test_postponement_does_not_confirm_a_new_airtime(self):
        from guide.sources import sportsdb
        item, = sportsdb({"events": [{"strLeague": "NBA", "idEvent": "one", "strEvent": "A v B",
                                      "strStatus": "Postponed", "dateEvent": DAY}]}, queried_date=DAY)
        self.assertTrue(item["postponed"])
        self.assertEqual(item["status"], "rescheduled")
        self.assertIsNone(item["start"])


class CacheHistoryRecoveryTests(TestCase):
    def test_invalid_cached_history_cannot_block_recheck_or_survive_failure(self):
        job = refresh.Job('test', 'tvmaze-ie', DAY, 6, lambda: [row()])
        accepted = refresh.run_job(job, {}, NOW, False)
        later = NOW + timedelta(hours=1)
        for changes in ({"succeededAt":"not-a-timestamp"}, {"succeededAt":iso(later+timedelta(hours=1))},
                        {"succeededAt":"2026-12-11T12:00:00"}, {"attemptedAt":17},
                        {"attemptedAt":iso(NOW-timedelta(hours=1))},
                        {"deferredAt":iso(NOW-timedelta(hours=1))},
                        {"rows":{}}, {"rows":[None]}, {"maxAgeHours":float('nan')}):
            with self.subTest(changes=changes):
                invalid = {**accepted, **changes}
                self.assertFalse(refresh.valid_cached_history(invalid, later))
                recovered = refresh.run_job(job, invalid, later, False)
                self.assertEqual(recovered['succeededAt'], iso(later))
                deferred = refresh.defer_job(job, invalid, later)
                self.assertEqual(deferred['error'], 'DeferredError')
                self.assertNotIn('succeededAt', deferred)
                self.assertNotIn('rows', deferred)
                def fail():
                    raise URLError('synthetic')
                failed = refresh.run_job(refresh.Job('test','tvmaze-ie',DAY,6,fail), invalid, later, False)
                self.assertNotIn('succeededAt', failed)
                self.assertEqual(failed['attemptedAt'], iso(later))
        self.assertTrue(refresh.valid_cached_history(accepted, later))

    def test_invalid_http_cache_does_not_supply_body_or_conditional_headers(self):
        with TemporaryDirectory() as folder:
            cache = refresh.Cache(Path(folder), NOW)
            path = cache.path / "http" / (refresh.sha256(URL.encode()).hexdigest() + ".json")
            response = MagicMock()
            response.geturl.return_value = URL
            response.read.return_value = b"fresh"
            response.headers.get_content_charset.return_value = "utf-8"
            response.headers.get.return_value = None
            opener = MagicMock()
            opener.__enter__.return_value = response
            for invalid in ([], {"body":"old","checkedAt":"invalid","ETag":"old-tag"},
                            {"body":"future","checkedAt":iso(NOW+timedelta(hours=1)),"ETag":"future-tag"},
                            {"checkedAt":iso(NOW)}, {"body":42,"checkedAt":iso(NOW)}):
                with self.subTest(invalid=invalid):
                    refresh.write_json(path, invalid)
                    with patch.object(refresh, "urlopen", return_value=opener) as fetch:
                        self.assertEqual(cache.request(URL, 24), "fresh")
                        fetch.assert_called_once()
                        request = fetch.call_args.args[0]
                        self.assertNotIn("If-none-match", request.headers)
                        self.assertNotIn("If-modified-since", request.headers)
            with patch.object(refresh, "urlopen") as fetch:
                self.assertEqual(cache.request(URL, 24), "fresh")
                fetch.assert_not_called()

    def test_non_mapping_unit_cache_recovers_without_weakening_publication_gate(self):
        with TemporaryDirectory() as folder, patch.object(refresh.tmdb,'apply',return_value={'status':'disabled'}):
            path = Path(folder)
            out, cache = path/'schedule.json', path/'cache'
            refresh.write_json(cache/'units.json', [])
            plan = [refresh.Job('ie:today','tvmaze-ie',DAY,3,lambda:[row(i) for i in range(8)]),
                    refresh.Job('ie:tomorrow','tvmaze-ie',TOMORROW,3,lambda:[row(0,day=TOMORROW)])]
            with patch.object(refresh,'jobs',return_value=plan):
                self.assertEqual(refresh.refresh(out,cache,NOW,2,True,public=True),0)
            self.assertEqual(json.loads(out.read_text())['quality']['status'],'accepted')
