"""Regression coverage for the source-generated shared job hero.

The header + hero may change, but all original job-body sections, content,
status safeguards, resume parser hooks, CTA destinations and SEO remain intact.
"""
import json
import unittest
from pathlib import Path

import generate


ROOT = Path(__file__).resolve().parents[1]


class SharedHeroTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.jobs = json.loads((ROOT / "data/jobs.json").read_text(encoding="utf-8"))

    def test_all_job_pages_receive_new_hero_and_original_body(self):
        self.assertGreaterEqual(len(self.jobs), 150)
        for job in self.jobs:
            with self.subTest(page=job["page"]):
                body = generate.render_job_page(job, self.jobs)
                self.assertIn('class="hdj3-hero"', body)
                self.assertIn('href="../assets/job-hero.css"', body)
                self.assertIn("Resume Readiness Check", body)
                self.assertIn("Job Overview</h2>", body)
                self.assertIn(">Eligibility</h2>", body)
                self.assertIn("Skills Mentioned</h2>", body)
                self.assertIn("Key Responsibilities</h2>", body)
                if "review the official requirements and apply if" in str(job.get("who", "")).casefold():
                    self.assertNotIn("Who Should Apply?</h2>", body)
                else:
                    self.assertIn("Who Should Apply?</h2>", body)
                self.assertIn('id="resumeMatch"', body)
                self.assertEqual(body.count('id="resumeFile"'), 1)
                self.assertEqual(body.count('id="resumeMatch"'), 1)
                self.assertIn("function runSampleMatch()", body)
                self.assertIn("async function readResumeFile(file)", body)
                self.assertIn("https://hdcareers.in/" + job["page"], body)
                self.assertIn("Useful Before You Apply", body)
                self.assertIn("Need a correction?", body)
                self.assertLess(body.index('class="hdj3-hero"'), body.index('id="resumeMatch"'))
                self.assertIn(job["company"], body)

    def test_expired_and_uncertain_pages_warn_before_applying(self):
        job = next(j for j in self.jobs if j.get("status") == "active")
        pending_job = dict(job, _verification_pending=True)
        pending_body = generate.render_job_page(pending_job, self.jobs)
        self.assertIn("Job may have expired — verify before applying.", pending_body)
        self.assertIn("The latest automated check could not confirm availability", pending_body)
        self.assertIn("RECHECK AVAILABILITY", pending_body)
        self.assertNotIn("Application Closed", pending_body)

        expired_job = dict(job, status="expired")
        expired_body = generate.render_job_page(expired_job, self.jobs)
        self.assertIn("Job may have expired — verify before applying.", expired_body)
        self.assertIn("listing is marked expired or closed", expired_body)
        self.assertIn("Application Closed", expired_body)
        self.assertNotIn('data-hd-track="job_apply_click"', expired_body)

        live_body = generate.render_job_page(job, self.jobs)
        self.assertNotIn("Job may have expired — verify before applying.", live_body)

    def test_status_does_not_get_upgraded_by_hero(self):
        for job in self.jobs:
            body = generate.render_job_page(job, self.jobs)
            hero = body.split('<section class="hdj3-hero"', 1)[1].split('</section>', 1)[0]
            if job["status"] == "expired":
                self.assertIn("ARCHIVED JOB", hero)
                self.assertNotIn('data-hd-track="job_apply_click"', hero)
                self.assertIn("Browse Active Jobs", hero)
            elif job.get("_verification_pending"):
                self.assertIn("RECHECK AVAILABILITY", hero)
                self.assertIn("Availability unconfirmed", hero)
            else:
                self.assertIn("VERIFIED SNAPSHOT", hero)
                self.assertIn(job["apply"].replace("&", "&amp;"), hero)

    def test_same_resume_assessment_engine_and_source_data(self):
        job = next(j for j in self.jobs if j["company"] == "EY" and j["status"] == "active")
        body = generate.render_job_page(job, self.jobs)
        self.assertIn('src="/assets/resume-assessment.js"', body)
        self.assertIn('src="/assets/resume-keywords.js"', body)
        self.assertIn('onclick="document.getElementById(\'resumeFile\').click()"', body)
        self.assertIn('onclick="runSampleMatch()"', body)
        self.assertEqual(body.count('class="hdj3-card"'), 1)


    def test_job_hero_uses_identical_content_gutters_as_original_body(self):
        css = (ROOT / "assets/job-hero.css").read_text(encoding="utf-8")
        self.assertIn(".hdj3-shell{max-width:72rem;margin:0 auto;padding:28px 1rem 35px}", css)
        self.assertIn(".hdj3-shell{padding-inline:1rem}", css)
        self.assertNotIn(".hdj3-shell{max-width:1280px", css)
        for job in self.jobs:
            with self.subTest(page=job["page"]):
                body = generate.render_job_page(job, self.jobs)
                self.assertIn('<section class="max-w-6xl mx-auto px-4 py-7', body)
                self.assertIn('<div class="hdj3-shell">', body)

    def test_low_end_mobile_job_content_never_waits_for_scroll_animation(self):
        css = (ROOT / "assets/job-hero.css").read_text(encoding="utf-8")
        # Both independent scroll animation systems must be overridden by a
        # visible-by-default stylesheet scoped to the generated job pages.
        self.assertIn(".reveal-on-scroll,.hd-motion{", css)
        for rule in ("opacity:1!important;", "visibility:visible!important;",
                     "transform:none!important;", "will-change:auto!important;"):
            self.assertIn(rule, css)
        self.assertIn(".hdj3-hero::before,.hdj3-hero::after{display:none}", css)
        for job in self.jobs:
            with self.subTest(page=job["page"]):
                body = generate.render_job_page(job, self.jobs)
                self.assertIn('href="../assets/job-hero.css"', body)
                self.assertIn("Job Overview</h2>", body)
                self.assertIn("Skills Mentioned</h2>", body)
                self.assertIn("Key Responsibilities</h2>", body)
                self.assertIn('id="resumeMatch"', body)
                self.assertIn('src="/assets/resume-assessment.js"', body)



class JobPostingSchemaTests(unittest.TestCase):
    def fixture(self, **kwargs):
        job = {"role": "Software Engineer Intern", "company": "Example",
               "status": "active", "date": "1 Dec 2026", "loc": "Bengaluru, Karnataka, India",
               "apply": "https://example.com/careers/1", "desc": "Build software.",
               "workMode": "On-site", "cat": "internship"}
        job.update(kwargs)
        return job

    def test_legacy_intern_without_invented_values(self):
        data = generate.job_schema_data(self.fixture(), "https://hdcareers.in/jobs/example.html")
        self.assertEqual(data["employmentType"], "INTERN")
        self.assertEqual(data["jobLocation"]["address"]["addressRegion"], "Karnataka")
        self.assertNotIn("postalCode", data["jobLocation"]["address"])
        self.assertNotIn("streetAddress", data["jobLocation"]["address"])
        self.assertNotIn("baseSalary", data)
        self.assertNotIn("validThrough", data)

    def test_source_fields_are_preserved_and_visible(self):
        j = self.fixture()
        j["employerJobPosting"] = {"sourceUrl": j["apply"], "datePosted": "2026-11-15T12:00:00Z",
            "validThrough": "2099-01-01", "employmentType": ["INTERN", "FULL_TIME"],
            "baseSalary": {"currency": "INR", "value": {"minValue": 20000, "maxValue": 30000, "unitText": "MONTH"}},
            "jobLocation": {"address": {"streetAddress": "Example Road", "postalCode": "560001",
                "addressLocality": "Bengaluru", "addressRegion": "Karnataka", "addressCountry": "IN"}}}
        data = generate.job_schema_data(j, "https://hdcareers.in/jobs/example.html")
        self.assertEqual(data["datePosted"], "2026-11-15")
        self.assertEqual(data["validThrough"], "2099-01-01")
        self.assertEqual(data["baseSalary"]["value"]["maxValue"], 30000)
        self.assertEqual(data["jobLocation"]["address"]["postalCode"], "560001")
        visible = generate.render_job_schema_details(j, "https://hdcareers.in/jobs/example.html")
        for value in ("560001", "Example Road", "2099-01-01", "30,000.00", "Full Time"):
            self.assertIn(value, visible)

    def test_remote_and_unknown_employment(self):
        j = self.fixture(role="Engineer", cat="it", workMode="Remote", loc="Remote – India")
        data = generate.job_schema_data(j, "https://hdcareers.in/jobs/example.html")
        self.assertEqual(data["jobLocationType"], "TELECOMMUTE")
        self.assertEqual(data["applicantLocationRequirements"]["name"], "India")
        self.assertNotIn("jobLocation", data)
        self.assertNotIn("employmentType", data)

    def test_expired_pending_and_passed_deadline(self):
        for change in ({"status": "expired"}, {"_verification_pending": True}, {"closingAt": "2000-01-01"}):
            self.assertEqual(generate.job_posting_schema(self.fixture(**change), "https://hdcareers.in/jobs/example.html"), "")

    def test_estimated_salary_and_wrong_source_ignored(self):
        j = self.fixture(salary="Estimated INR 5 LPA", employerJobPosting={"sourceUrl": "https://other.example/job", "baseSalary": {"currency": "INR", "value": {"value": 5, "unitText": "YEAR"}}})
        self.assertNotIn("baseSalary", generate.job_schema_data(j, "https://hdcareers.in/jobs/example.html"))


if __name__ == "__main__":
    unittest.main()
