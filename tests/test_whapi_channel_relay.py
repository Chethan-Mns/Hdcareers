"""Offline safety tests for the Whapi.Cloud Channel relay (no live messages)."""
import os
import sys
import unittest
from pathlib import Path
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import whapi_channel_relay as m


class WhapiChannelRelayTests(unittest.TestCase):
    def setUp(self):
        self.cid = "120363171744447809@newsletter"

    def test_exact_admin_or_owner_role(self):
        self.assertTrue(m.admin_status({"id": self.cid, "user_role": "admin"}, self.cid))
        self.assertTrue(m.admin_status({"id": self.cid, "role": "owner"}, self.cid))
        self.assertTrue(m.admin_status({"newsletter": {"id": self.cid, "role": "ADMIN"}}, self.cid))
        self.assertFalse(m.admin_status({"id": self.cid, "role": "subscriber"}, self.cid))
        self.assertFalse(m.admin_status({"id": "1234567890@newsletter", "role": "admin"}, self.cid))
        self.assertFalse(m.admin_status({"id": self.cid}, self.cid))

    def test_channel_id_requires_internal_jid(self):
        with patch.dict(os.environ, {"WHAPI_CHANNEL_ID": self.cid}):
            self.assertEqual(m.channel_id(), self.cid)
        with patch.dict(os.environ, {"WHAPI_CHANNEL_ID": "https://whatsapp.com/channel/123"}):
            with self.assertRaises(ValueError):
                m.channel_id()

    def test_message_id_is_required_and_not_a_delivery_proof(self):
        self.assertEqual(m.message_id({"sent": True, "message": {"id": "abc123"}}), "abc123")
        self.assertEqual(m.message_id({"id": {"_serialized": "msg123"}}), "msg123")
        self.assertIsNone(m.message_id({"sent": False, "message": {"id": "abc123"}}))
        self.assertIsNone(m.message_id({"status": "pending"}))
        self.assertIsNone(m.message_id({"message": []}))

    def test_no_live_calls_when_disabled(self):
        with patch.dict(os.environ, {"WHAPI_CHANNEL_ENABLED": "false"}):
            with self.assertRaises(RuntimeError):
                m.must_be_enabled()
        with patch.dict(os.environ, {"WHAPI_CHANNEL_ENABLED": "true",
                                     "WAHA_CHANNEL_ENABLED": "true"}):
            with self.assertRaises(RuntimeError):
                m.must_be_enabled()
        with patch.dict(os.environ, {"WHAPI_CHANNEL_ENABLED": "true",
                                     "WAHA_CHANNEL_ENABLED": "false"}):
            m.must_be_enabled()

    def test_one_whatsapp_post_per_sixty_minutes_even_after_telegram_burst(self):
        start = datetime(2026, 11, 24, 3, 35, tzinfo=timezone.utc)
        pages = [f"jobs/fresher-{i}.html" for i in range(3)]
        jobs = {p: {"page":p,"status":"active"} for p in pages}
        tg = {str(i): {"page":p,"status":"delivered","channel":"@HD_Careers",
                       "messageId":500+i,"deliveredAt":(start+timedelta(seconds=i)).isoformat()}
              for i,p in enumerate(pages)}
        doc = {"version":1,"activationAt":(start-timedelta(hours=2)).isoformat(),"items":{}}
        one=m.claim_limited(doc,tg,jobs,(start+timedelta(minutes=1)).isoformat(),"first")
        self.assertEqual(one,pages[0])
        doc["items"][one].update(status="provider_accepted",
                                 acceptedAt=(start+timedelta(minutes=1)).isoformat())
        self.assertIsNone(m.claim_limited(doc,tg,jobs,(start+timedelta(minutes=59)).isoformat(),"too-early"))
        self.assertNotIn(pages[1],doc["items"])
        two=m.claim_limited(doc,tg,jobs,(start+timedelta(minutes=61)).isoformat(),"second")
        self.assertEqual(two,pages[1])
        doc["items"][two].update(status="provider_accepted",
                                 acceptedAt=(start+timedelta(minutes=61)).isoformat())
        self.assertIsNone(m.claim_limited(doc,tg,jobs,(start+timedelta(minutes=90)).isoformat(),"early3"))
        self.assertEqual(m.claim_limited(doc,tg,jobs,(start+timedelta(minutes=122)).isoformat(),"third"),pages[2])

    def test_paired_hourly_receipt_does_not_inherit_whatsapp_delay(self):
        first = datetime(2026, 11, 30, 3, 37, tzinfo=timezone.utc)
        next_tg = first + timedelta(hours=1)
        previous_wa = first + timedelta(minutes=4)
        page = "jobs/paired-next.html"
        doc = {"version":1,"activationAt":(first-timedelta(days=1)).isoformat(),
               "items":{"jobs/paired-first.html":{"status":"provider_accepted",
                        "telegramDeliveredAt":first.isoformat(),"acceptedAt":previous_wa.isoformat(),
                        "channelId":m.APPROVED_CHANNEL}}}
        tg = {"next":{"page":page,"channel":"@HD_Careers","status":"delivered",
                      "messageId":200,"deliveredAt":next_tg.isoformat()}}
        jobs = {page:{"page":page,"status":"active"}}
        self.assertEqual(m.next_wake_seconds(doc,tg,jobs,next_tg.isoformat()),0)
        self.assertEqual(m.claim_limited(doc,tg,jobs,next_tg.isoformat(),"paired"),page)

    def test_paired_recovery_floor_and_uncertain_claim(self):
        first = datetime(2026, 11, 30, 3, 37, tzinfo=timezone.utc)
        next_tg = first + timedelta(hours=1)
        page = "jobs/paired-next.html"
        doc = {"version":1,"activationAt":(first-timedelta(days=1)).isoformat(),
               "items":{"jobs/paired-first.html":{"status":"provider_accepted",
                        "telegramDeliveredAt":first.isoformat(),"acceptedAt":next_tg.isoformat(),
                        "channelId":m.APPROVED_CHANNEL}}}
        tg = {"next":{"page":page,"channel":"@HD_Careers","status":"delivered",
                      "messageId":200,"deliveredAt":next_tg.isoformat()}}
        jobs = {page:{"page":page,"status":"active"}}
        self.assertEqual(m.next_wake_seconds(doc,tg,jobs,next_tg.isoformat()),120)
        self.assertIsNone(m.claim_limited(doc,tg,jobs,next_tg.isoformat(),"early"))
        doc["items"]["jobs/paired-first.html"]["status"]="uncertain"
        self.assertEqual(m.next_wake_seconds(doc,tg,jobs,next_tg.isoformat()),3600)
        doc["items"]["jobs/paired-first.html"]["status"]="provider_accepted"
        due = next_tg + timedelta(minutes=2)
        self.assertEqual(m.claim_limited(doc,tg,jobs,due.isoformat(),"recovered"),page)

    def test_old_todays_backlog_not_mirrored_tomorrow(self):
        today=datetime(2026,11,24,3,40,tzinfo=timezone.utc)
        yesterday=today-timedelta(days=1)
        old="jobs/old-post.html"
        fresh="jobs/new-post.html"
        jobs={p:{"page":p,"status":"active"} for p in (old,fresh)}
        tg={"yesterday":{"page":old,"status":"delivered","channel":"@HD_Careers",
                          "messageId":770,"deliveredAt":yesterday.isoformat()},
            "today":{"page":fresh,"status":"delivered","channel":"@HD_Careers",
                     "messageId":771,"deliveredAt":today.isoformat()}}
        doc={"version":1,"activationAt":(yesterday-timedelta(days=2)).isoformat(),"items":{}}
        picked=m.claim_limited(doc,tg,jobs,(today+timedelta(minutes=2)).isoformat(),"run")
        self.assertEqual(picked,fresh)
        self.assertEqual(doc["items"][old]["status"],"skipped_previous_day")

    def test_precommitted_inflight_wa_blocks_new_claim(self):
        t=datetime(2026,11,24,3,30,tzinfo=timezone.utc)
        doc={"version":1,"activationAt":(t-timedelta(days=1)).isoformat(),
             "items":{"jobs/first.html":{"status":"sending","claimId":"previous"}}}
        tg={"1":{"page":"jobs/other.html","status":"delivered","channel":"@HD_Careers",
                 "messageId":123,"deliveredAt":t.isoformat()}}
        self.assertIsNone(m.claim_limited(doc,tg,{"jobs/other.html":{"page":"jobs/other.html","status":"active"}},t.isoformat(),"new"))

    def test_wake_recovers_four_seconds_early_check(self):
        ford=datetime(2026,11,23,5,44,41,tzinfo=timezone.utc)
        early=ford+timedelta(minutes=59,seconds=56)
        page="jobs/zinfi-technologies-fresher-software-engineer.html"
        doc={"version":1,"activationAt":(ford-timedelta(days=1)).isoformat(),
             "items":{"jobs/ford-motor-company-software-engineer.html":{
                "status":"provider_accepted",
                "acceptedAt":ford.isoformat(),
                "telegramDeliveredAt":(ford-timedelta(hours=1)).isoformat(),
                "channelId":m.APPROVED_CHANNEL}}}
        tg={"zinfi":{"page":page,"channel":"@HD_Careers","status":"delivered",
                     "messageId":738,"deliveredAt":(ford-timedelta(hours=1)).isoformat()}}
        jobs={page:{"page":page,"status":"active"}}
        self.assertEqual(m.next_wake_seconds(doc,tg,jobs,early.isoformat()),4)
        self.assertEqual(m.next_wake_seconds(doc,tg,jobs,(early+timedelta(seconds=4)).isoformat()),0)
        doc["items"][page]={"status":"provider_accepted","telegramDeliveredAt":tg["zinfi"]["deliveredAt"],
                             "channelId":m.APPROVED_CHANNEL,"acceptedAt":(early+timedelta(seconds=5)).isoformat()}
        self.assertIsNone(m.next_wake_seconds(doc,tg,jobs,(early+timedelta(seconds=6)).isoformat()))

    def test_wake_does_not_replay_previous_day_or_inflight(self):
        now=datetime(2026,11,24,7,0,tzinfo=timezone.utc)
        old=now-timedelta(hours=22)
        page="jobs/zinfi-technologies-fresher-software-engineer.html"
        tg={"old":{"page":page,"channel":"@HD_Careers","status":"delivered",
                   "messageId":738,"deliveredAt":old.isoformat()}}
        jobs={page:{"page":page,"status":"active"}}
        d={"version":1,"activationAt":(old-timedelta(hours=1)).isoformat(),"items":{}}
        self.assertIsNone(m.next_wake_seconds(d,tg,jobs,now.isoformat()))
        tg["old"]["deliveredAt"]=now.isoformat()
        d["items"]["jobs/other.html"]={"status":"sending","claimId":"run"}
        self.assertIsNone(m.next_wake_seconds(d,tg,jobs,now.isoformat()))

    def test_untrusted_path_rejected(self):
        with self.assertRaises(ValueError):
            m.api("//evil.example/messages/text")

    def test_admin_verification_uses_exact_jid_without_sending(self):
        with patch.dict(os.environ, {"WHAPI_CHANNEL_ID": self.cid}):
            with patch.object(m, "api", return_value={"id": self.cid, "user_role": "owner"}) as f:
                m.verify_admin()
                f.assert_called_once_with("/newsletters/" + self.cid)
        with patch.dict(os.environ, {"WHAPI_CHANNEL_ID": self.cid}):
            with patch.object(m, "api", return_value={"id": self.cid, "user_role": "subscriber"}):
                with self.assertRaises(RuntimeError):
                    m.verify_admin()


if __name__ == "__main__":
    unittest.main()
