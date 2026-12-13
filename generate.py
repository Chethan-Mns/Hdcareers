from __future__ import annotations

import argparse
import html
import json
import re
import urllib.parse
from collections import Counter
from datetime import datetime
from pathlib import Path
from string import Template
from scripts.job_classification import classified

ROOT = Path(__file__).resolve().parent
DATA_FILE = ROOT / "data" / "jobs.json"
INDEX_FILE = ROOT / "index.html"
AVAILABILITY_FILE = ROOT / "data" / "availability-status.json"
APPROVED_COMPANY_LOGOS = {str(k).strip().lower(): v for k, v in json.loads((ROOT / "data" / "approved-company-logos.json").read_text(encoding="utf-8")).items()}

REQUIRED = [
    "id", "page", "domain", "company", "salary", "logo", "role", "roleTag",
    "loc", "locationFilter", "batch", "elig", "cat", "expType", "expYears",
    "date", "desc", "resp", "apply", "status", "verifiedDate", "sourceName",
    "skills", "who", "workMode"
]

CAT_LABEL = {
    "it": "IT & Software",
    "nonit": "Non-IT",
    "internship": "Internship",
    "apprenticeship": "Apprenticeship",
    "campus": "Off-Campus",
    "remote": "Remote / WFH",
    "walkin": "Walk-in",
    "experienced": "Experienced",
    "govt": "Government Job",
}

CAT_BREADCRUMB = {
    "it": "IT / Software Jobs",
    "nonit": "Non-IT Jobs",
    "internship": "Internships",
    "apprenticeship": "Apprenticeships",
    "campus": "Off-Campus Jobs",
    "remote": "Remote / WFH Jobs",
    "walkin": "Walk-in Jobs",
    "experienced": "Experienced Jobs",
    "govt": "Government Jobs",
}

CAT_ICON = {
    "it": "fa-laptop-code",
    "nonit": "fa-briefcase",
    "internship": "fa-user-graduate",
    "apprenticeship": "fa-screwdriver-wrench",
    "campus": "fa-building",
    "remote": "fa-house-laptop",
    "walkin": "fa-people-arrows",
    "experienced": "fa-briefcase",
    "govt": "fa-landmark",
}

LOCAL_LOGOS = {
    "Infosys": "infosys.svg",
    "Zoho": "zoho.svg",
    "TCS": "tcs.svg",
    "Amazon": "amazon.svg",
    "Wipro": "wipro.svg",
    "Cognizant": "cognizant.svg",
    "Swiggy": "swiggy.svg",
    "HCLTech": "hcltech.svg",
    "Deloitte": "deloitte.svg",
    "ISRO": "isro.svg",
}

COMPACT_LOCAL_LOGOS = {
    "Deloitte": "deloitte-mark.svg",
    "Amazon": "amazon-mark.svg",
    "Wipro": "wipro-mark.svg",
    "Qualcomm": "qualcomm-mark.svg",
    "Advanced Centre for Treatment, Research and Education in Cancer (ACTREC)": "actrec-mark.svg",
    "Electronics Corporation of India Limited (ECIL)": "ecil-mark.svg",
    "Cochin Shipyard Limited": "cochin-shipyard-mark.svg",
    "Cochin Shipyard Limited – CMSRU": "cochin-shipyard-mark.svg",
}

DIRECT_LOGOS = {
    "DRDO – VRDE": "https://drdo.gov.in/drdo/sites/default/files/inline-images/logo_0.png",
    "DRDO – LRDE": "https://drdo.gov.in/drdo/sites/default/files/inline-images/logo_0.png",
    "DRDO – DYSL-SM": "https://drdo.gov.in/drdo/sites/default/files/inline-images/logo_0.png",
    "DRDO – Research Centre Imarat (RCI)": "https://drdo.gov.in/drdo/sites/default/files/inline-images/logo_0.png",
    "DRDO – Proof & Experimental Establishment (PXE)": "https://drdo.gov.in/drdo/sites/default/files/inline-images/logo_0.png",
    "Advanced Centre for Treatment, Research and Education in Cancer (ACTREC)": "https://actrec.gov.in/themes/actrec/images/SSA/Images/ACTREC_LOGO.png",
    "Electronics Corporation of India Limited (ECIL)": "https://www.ecil.co.in/images/ECIL_NewLogos2.png",
}

LOGO_DOMAINS = {
    "Amazon.jobs": "amazon.com", "Amazon": "amazon.com", "NTT Data": "nttdata.com", "NTT DATA": "nttdata.com",
    "IBM": "ibm.com", "PWC": "pwc.com", "PwC": "pwc.com", "PricewaterhouseCoopers Services LLP": "pwc.com",
    "Accenture": "accenture.com", "Infosys": "infosys.com", "Zoho": "zoho.com", "TCS": "tcs.com",
    "Wipro": "wipro.com", "Cognizant": "cognizant.com", "Swiggy": "swiggy.com", "HCLTech": "hcltech.com",
    "Deloitte": "deloitte.com", "ISRO": "isro.gov.in", "Citi": "citi.com", "Cohere Health": "coherehealth.com",
    "Hevo Data": "hevodata.com", "Qualcomm": "qualcomm.com", "SAP": "sap.com", "Priceline": "priceline.com",
    "Canonical": "canonical.com", "IndiGo": "goindigo.in", "DRDO – VRDE": "drdo.gov.in", "DRDO – LRDE": "drdo.gov.in",
    "DRDO – DYSL-SM": "drdo.gov.in", "DRDO – Research Centre Imarat (RCI)": "drdo.gov.in",
    "Advanced Centre for Treatment, Research and Education in Cancer (ACTREC)": "actrec.gov.in",
    "Electronics Corporation of India Limited (ECIL)": "ecil.co.in", "Cochin Shipyard Limited": "cochinshipyard.in",
    "Cochin Shipyard Limited – CMSRU": "cochinshipyard.in"
}

GENERIC_RECRUITING_HOSTS = ("myworkdayjobs.com", "myworkdaysite.com", "greenhouse.io", "lever.co", "successfactors.com", "taleo.net", "oraclecloud.com", "icims.com", "smartrecruiters.com", "workable.com", "infosysapps.com", "ashbyhq.com", "teamtailor.com", "jobvite.com", "bamboohr.com", "recruitee.com", "applytojob.com", "ultipro.com", "workday.com")
TRUSTED_STANDALONE_CAREER_HOSTS = ("amazon.jobs",)

PAGE_TEMPLATE = Template("""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>$page_title</title>
<meta name="description" content="$meta_description">
<meta name="robots" content="$robots_meta">
<link rel="canonical" href="$canonical">
<meta property="og:type" content="article">
<meta property="og:title" content="$page_title">
<meta property="og:description" content="$meta_description">
<meta property="og:url" content="$canonical">
$structured_data
<link rel="icon" type="image/png" href="/assets/hd-careers-icon-64.png">
<link rel="apple-touch-icon" href="/assets/hd-careers-logo.png">
<link rel="stylesheet" href="../assets/public-header.css">
<link rel="stylesheet" href="../assets/job-hero.css">
<script defer src="../assets/employer-logo-display.js"></script>
<script defer src="../assets/public-header.js"></script>
<script defer src="/assets/analytics.js"></script>\n<link rel="stylesheet" href="../assets/tailwind-built.css">
<link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.5.1/css/all.min.css" media="print" onload="this.media='all'">
<!-- PDF and DOCX readers are downloaded only when a visitor selects a resume. -->
<style>
:root{--primary:#0b6fe8;--primary2:#0058c7;--dark:#071b35;--slate:#f4f7fb}
*{box-sizing:border-box}html{scroll-behavior:smooth}body{margin:0;background:var(--slate);font-family:Inter,'Segoe UI',system-ui,-apple-system,sans-serif;color:var(--dark);-webkit-font-smoothing:antialiased}
#resumeMatch{scroll-margin-top:88px}
a,button{transition:.18s ease}.card{transition:transform .18s ease,box-shadow .18s ease}.card:hover{transform:translateY(-2px);box-shadow:0 14px 30px rgba(7,27,53,.08)}
.hero{background:radial-gradient(circle at 90% 15%,rgba(40,145,255,.26),transparent 26%),linear-gradient(135deg,#071b35 0%,#0b3972 58%,#0b6fe8 100%)}
.score-layout{display:grid;grid-template-columns:160px minmax(0,1fr);gap:14px;align-items:stretch}.overall-tile,.metric-tile{border:1px solid #dbe4ef;border-radius:16px;min-width:0}.overall-tile{background:linear-gradient(145deg,#eff6ff,#f8fbff);padding:18px;display:flex;flex-direction:column;justify-content:center;gap:5px;text-align:center}.overall-tile strong{font-size:36px;line-height:1.1;white-space:nowrap;font-variant-numeric:tabular-nums}.score-caption{font-size:12px;line-height:1.4;color:#64748b}.match-metrics{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px}.metric-tile{background:#fff;padding:16px;display:flex;flex-direction:column;justify-content:center;gap:5px}.metric-label{font-size:11px;font-weight:800;text-transform:uppercase;letter-spacing:.04em;color:#64748b}.metric-value{font-size:22px;line-height:1.2;font-weight:900;color:#0f2745}.metric-note{font-size:12px;line-height:1.45;color:#64748b}.skill-panel{border-radius:16px;padding:16px;min-width:0}.skill-panel h3{font-weight:900}.match-tip{display:flex;gap:10px;align-items:flex-start}.match-tip i{margin-top:3px}.match-note{font-size:12px;line-height:1.55;color:#64748b}@media(max-width:1100px){.score-layout{grid-template-columns:1fr}.match-metrics{grid-template-columns:repeat(3,minmax(0,1fr))}}@media(max-width:640px){#resumeMatch{padding:16px}.overall-tile{padding:15px}.overall-tile strong{font-size:32px}.match-metrics{grid-template-columns:1fr}.metric-tile{padding:14px}.metric-value{font-size:20px}.skill-panel{padding:14px}}
.match-ring{background:conic-gradient(var(--primary) calc(var(--score)*1%),#e2e8f0 0);position:relative}.match-ring:after{content:"";position:absolute;inset:8px;background:white;border-radius:999px}.match-score{position:relative;z-index:1}
.reveal-on-scroll{opacity:0;transform:translateY(18px);transition:opacity .45s ease,transform .45s ease}.reveal-on-scroll.is-visible{opacity:1;transform:none}
@media (prefers-reduced-motion:reduce){html{scroll-behavior:auto}.reveal-on-scroll{opacity:1!important;transform:none!important;transition:none!important}}
</style>
</head>
<body>
<div class="bg-[var(--primary)] text-white text-xs sm:text-sm"><div class="max-w-6xl mx-auto px-4 py-2 flex items-center justify-center gap-2 text-center"><span class="bg-white/20 font-bold px-2 py-0.5 rounded text-[10px]">HD</span><span>Fresh job updates with official application sources</span><a href="/telegram.html" class="font-bold underline">Join Telegram</a></div></div>
<header class="sticky top-0 z-40 bg-white/95 backdrop-blur border-b border-slate-200">
<div class="max-w-6xl mx-auto px-4 h-16 flex items-center justify-between gap-4">
<a href="../index.html" class="flex items-center gap-3 min-w-0"><img src="../assets/hd-careers-logo-small.webp" alt="HD Careers logo" width="112" height="94" class="w-11 h-11 object-contain rounded-xl bg-white border border-slate-100 p-1"><div><p class="font-black leading-none text-lg">HD Careers</p><p class="text-[10px] text-slate-500 mt-1">Jobs • Internships • Career updates</p></div></a>
<nav class="hidden md:flex items-center gap-5 text-sm font-semibold text-slate-600"><a href="../index.html">Home</a><a href="../index.html#jobs">Latest Jobs</a><a href="../insights.html">Insights</a><a href="../career-resources.html">Resources</a><a href="../about.html">About</a><a href="../contact.html">Contact</a></nav>
<div class="flex items-center gap-2"><a href="https://instagram.com/hd_careers" target="_blank" rel="noopener" class="w-10 h-10 rounded-xl bg-pink-50 text-pink-600 flex items-center justify-center" aria-label="Instagram"><i class="fa-brands fa-instagram"></i></a><a href="/telegram.html" class="w-10 h-10 rounded-xl bg-sky-50 text-sky-600 flex items-center justify-center" aria-label="Telegram"><i class="fa-brands fa-telegram"></i></a></div>
</div>
</header>
<main>
<section class="hdj3-hero" aria-label="Job introduction">
<div class="hdj3-shell">
<nav class="hdj3-crumb" aria-label="Breadcrumb"><a href="../index.html">HD Careers</a><i class="fa-solid fa-chevron-right" aria-hidden="true"></i><a href="../index.html#jobs">Opportunities</a><i class="fa-solid fa-chevron-right" aria-hidden="true"></i><strong>$company</strong></nav>
<div class="hdj3-layout">
<div class="hdj3-intro">
<div class="hdj3-verified"><span class="hdj3-pill $hero_status_class"><i class="fa-solid fa-shield-halved" aria-hidden="true"></i> $hero_status</span><span class="hdj3-date">Checked $verified_date · $hero_status_note</span></div>
<div class="hdj3-employer"><span class="hdj3-logo $hero_logo_class">$logo_image</span><span><strong>$company</strong><small>Careers · Exact employer link provided</small></span></div>
<h1>$hero_role</h1>
<div class="hdj3-tags">$hero_tags</div>
<p class="hdj3-desc">$hero_intro</p>
<div class="hdj3-facts">
<span><i class="fa-solid fa-location-dot" aria-hidden="true"></i>$loc</span>
<span><i class="fa-solid fa-briefcase" aria-hidden="true"></i>$hero_experience</span>
<span><i class="fa-solid $cat_icon" aria-hidden="true"></i>$cat_label</span>
</div>
<div class="hdj3-cta">$hero_apply_cta
<a class="hdj3-secondary" href="#resumeMatch" data-hd-track="resume_checker_open"><i class="fa-solid fa-wand-magic-sparkles" aria-hidden="true"></i> Check My Resume</a>
<button class="hdj3-share" type="button" onclick="shareJob()" data-hd-track="share_click"><i class="fa-solid fa-share-nodes" aria-hidden="true"></i> Share</button>
</div>
<p class="hdj3-disclaimer">Applications are submitted only on the employer's website. A previous verification does not guarantee that a vacancy is still open.</p>
</div>
<div class="hdj3-card" aria-labelledby="hdj3-resume-heading">
<div class="hdj3-card-head"><span class="hdj3-card-icon"><i class="fa-regular fa-file-lines" aria-hidden="true"></i></span><span class="hdj3-card-head-copy"><strong id="hdj3-resume-heading">Resume Readiness Check</strong><small>Job-specific. Instant. Private.</small></span><span class="hdj3-free">FREE</span></div>
<div class="hdj3-card-body"><h2>How well does your resume match?</h2><p>Check for role-relevant skills before you apply. Helpful insights, without inflated ATS scores.</p>
<div class="hdj3-drop"><div class="hdj3-upload-icon"><i class="fa-solid fa-arrow-up-from-bracket" aria-hidden="true"></i></div><strong>Upload your resume or explore a sample</strong><small>PDF, DOCX or TXT · No account needed</small><div class="hdj3-upload-actions">
<button type="button" class="hdj3-primary" onclick="document.getElementById('resumeFile').click()" data-hd-track="resume_checker_open">Choose Resume</button>
<button type="button" class="hdj3-secondary" onclick="runSampleMatch()" data-hd-track="resume_checker_sample">See Sample Analysis</button>
</div><small>Uses the existing HD Careers resume matcher below. Maximum 5 MB.</small></div>
<div class="hdj3-privacy"><span><i class="fa-solid fa-lock" aria-hidden="true"></i> Processed only in your browser</span><strong>No upload · No login</strong></div>
</div><div class="hdj3-card-foot"><span><i class="fa-solid fa-check" aria-hidden="true"></i> Missing skills</span><span><i class="fa-solid fa-check" aria-hidden="true"></i> Skill evidence</span><span><i class="fa-solid fa-check" aria-hidden="true"></i> Improve honestly</span></div>
</div></div></div></section>
<section class="max-w-6xl mx-auto px-4 py-7 sm:py-9 grid lg:grid-cols-[1fr_320px] gap-6 items-start">
<div class="space-y-5">
$status_notice
<div class="card bg-white border border-slate-200 rounded-2xl p-5 sm:p-6"><h2 class="text-xl font-black">Job Overview</h2><p class="text-slate-600 leading-relaxed mt-3">$desc</p><div class="grid sm:grid-cols-2 gap-3 mt-5"><div class="bg-slate-50 rounded-xl p-4"><p class="text-xs text-slate-500">Company</p><p class="font-bold mt-1">$company</p></div><div class="bg-slate-50 rounded-xl p-4"><p class="text-xs text-slate-500">Role</p><p class="font-bold mt-1">$role_tag</p></div><div class="bg-slate-50 rounded-xl p-4"><p class="text-xs text-slate-500">Location</p><p class="font-bold mt-1">$loc</p></div><div class="bg-slate-50 rounded-xl p-4"><p class="text-xs text-slate-500">Experience</p><p class="font-bold mt-1">$candidate / $exp_years</p></div><div class="bg-slate-50 rounded-xl p-4"><p class="text-xs text-slate-500">Qualification / Batch</p><p class="font-bold mt-1">$batch</p></div><div class="bg-slate-50 rounded-xl p-4"><p class="text-xs text-slate-500">Salary / Stipend</p><p class="font-bold mt-1">$salary</p></div></div></div>
<div id="resumeMatch" class="card bg-white border border-blue-200 rounded-2xl p-5 sm:p-6 shadow-sm">
<div class="flex flex-col sm:flex-row sm:items-start sm:justify-between gap-3"><div><div class="inline-flex items-center gap-2 text-xs font-bold text-blue-700 bg-blue-50 px-2.5 py-1 rounded-full"><i class="fa-solid fa-wand-magic-sparkles"></i> Resume ↔ JD Match</div><h2 class="text-xl sm:text-2xl font-black mt-3">How well does your resume match this job?</h2><p class="text-sm text-slate-600 mt-2 max-w-2xl">Upload a PDF, DOCX or TXT resume. Your file is processed in your browser and is not uploaded to HD Careers. This is a JD match estimate, not the employer's ATS score.</p></div><span class="text-xs font-bold text-emerald-700 bg-emerald-50 px-3 py-1.5 rounded-full whitespace-nowrap"><i class="fa-solid fa-lock mr-1"></i> Local processing</span></div>
<div class="mt-5 rounded-2xl border-2 border-dashed border-blue-200 bg-blue-50/40 p-5 text-center"><input id="resumeFile" type="file" accept=".pdf,.docx,.txt,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document,text/plain" class="hidden"><label for="resumeFile" class="inline-flex cursor-pointer items-center justify-center bg-[var(--primary)] hover:bg-[var(--primary2)] text-white font-extrabold px-5 py-3 rounded-xl"><i class="fa-solid fa-file-arrow-up mr-2"></i> Upload Resume</label><button type="button" data-hd-track="resume_checker_sample" onclick="runSampleMatch()" class="ml-0 sm:ml-2 mt-2 sm:mt-0 inline-flex items-center justify-center border border-blue-200 bg-white text-blue-700 font-bold px-5 py-3 rounded-xl hover:bg-blue-50"><i class="fa-solid fa-flask mr-2"></i> See Sample</button><p id="resumeFileName" class="text-xs text-slate-500 mt-3">Max 5 MB • PDF, DOCX or TXT</p></div>
<div id="matchLoading" class="hidden mt-5 rounded-xl bg-slate-50 border border-slate-200 p-4 text-sm text-slate-600"><i class="fa-solid fa-spinner fa-spin mr-2"></i> Reading resume and comparing it with this job...</div>
<div id="matchError" class="hidden mt-5 rounded-xl bg-red-50 border border-red-200 p-4 text-sm text-red-800"></div>
<div id="matchResult" class="hidden mt-6 space-y-4">
<div class="score-layout">
<div class="overall-tile"><span class="score-caption font-bold uppercase tracking-wide">Overall match</span><strong id="overallScore">0%</strong><span id="matchLabel" class="score-caption"></span></div>
<div class="match-metrics">
<div class="metric-tile"><span class="metric-label">Skills matched</span><strong id="skillsSummary" class="metric-value">0 / 0</strong><span id="skillsDetail" class="metric-note">Compared with skills mentioned in this job.</span></div>
<div class="metric-tile"><span class="metric-label">Relevant work experience</span><strong id="experienceValue" class="metric-value">—</strong><span id="experienceRequirement" class="metric-note">Checking employment history only.</span></div>
<div class="metric-tile"><span class="metric-label">Qualification</span><strong id="qualificationValue" class="metric-value">—</strong><span id="qualificationDetail" class="metric-note">Compared with published education requirements.</span></div>
</div></div>
<div class="grid md:grid-cols-2 gap-4">
<div class="skill-panel border border-emerald-200 bg-emerald-50/60"><h3 class="text-emerald-900"><i class="fa-solid fa-circle-check mr-1"></i> Skills matched</h3><div id="matchedSkills" class="flex flex-wrap gap-2 mt-3"></div></div>
<div class="skill-panel border border-amber-200 bg-amber-50/60"><h3 class="text-amber-900"><i class="fa-solid fa-triangle-exclamation mr-1"></i> Skills not detected</h3><div id="missingSkills" class="flex flex-wrap gap-2 mt-3"></div><p class="match-note mt-3">Not detected does not mean you lack the skill. Add it only if you genuinely have that experience.</p></div>
</div>
<div class="rounded-2xl border border-blue-100 bg-blue-50/40 p-4 sm:p-5"><h3 class="font-black text-slate-900"><i class="fa-solid fa-lightbulb text-blue-600 mr-2"></i> Suggestions</h3><ul id="matchSuggestions" class="text-sm text-slate-700 mt-3 space-y-3"></ul></div>
<p class="match-note">This is an estimate based on requirements explicitly stated in the job description. Education dates, graduation years and college duration are never counted as work experience. Requirements not specified by the employer are excluded from the overall score.</p>
</div>
</div>
<div class="card bg-white border border-slate-200 rounded-2xl p-5 sm:p-6"><h2 class="text-xl font-black"><i class="fa-solid fa-circle-check text-[var(--primary)] mr-2"></i>Eligibility</h2><p class="mt-4 text-slate-600 leading-relaxed">$elig</p></div>
<div class="card bg-white border border-slate-200 rounded-2xl p-5 sm:p-6"><h2 class="text-xl font-black"><i class="fa-solid fa-screwdriver-wrench text-[var(--primary)] mr-2"></i>Skills Mentioned</h2><div class="flex flex-wrap gap-2 mt-4">$skills</div></div>
<div class="card bg-white border border-slate-200 rounded-2xl p-5 sm:p-6"><h2 class="text-xl font-black"><i class="fa-solid fa-list-check text-[var(--primary)] mr-2"></i>Key Responsibilities</h2><ul class="mt-4 space-y-3 text-slate-600">$responsibilities</ul></div>
$who_section
$job_content_sections
$role_evidence
<div class="card bg-white border border-slate-200 rounded-2xl p-5 sm:p-6">
<p class="text-xs font-black uppercase tracking-[.12em] text-[var(--primary)]">HD Careers original resources</p>
<h2 class="text-xl font-black mt-2">Useful Before You Apply</h2>
<div class="grid sm:grid-cols-3 gap-3 mt-4 text-sm">
<a href="../resources/how-to-check-job-genuine.html" class="rounded-xl border border-slate-200 p-4 hover:border-blue-300 hover:bg-blue-50/40"><p class="font-extrabold">Check if the job is genuine</p><p class="text-slate-500 mt-1">Six verification checks for domains, job IDs and application links.</p></a>
<a href="../resources/resume-matcher-methodology.html" class="rounded-xl border border-slate-200 p-4 hover:border-blue-300 hover:bg-blue-50/40"><p class="font-extrabold">Understand your match score</p><p class="text-slate-500 mt-1">What skills, experience and qualification scores actually mean.</p></a>
<a href="../editorial-policy.html" class="rounded-xl border border-slate-200 p-4 hover:border-blue-300 hover:bg-blue-50/40"><p class="font-extrabold">How we verify jobs</p><p class="text-slate-500 mt-1">See our source, validation, freshness and correction workflow.</p></a>
</div>
</div>
$apply_section
<div class="card bg-white border border-slate-200 rounded-2xl p-5 sm:p-6"><h2 class="text-xl font-black"><i class="fa-solid fa-shield-halved text-[var(--primary)] mr-2"></i>Source & Verification</h2><p class="mt-3 text-slate-600">Source: <strong>$source_name</strong></p><p class="mt-1 text-slate-600">Last checked by HD Careers: <strong>$verified_date</strong></p><a href="$apply" target="_blank" rel="noopener nofollow" class="mt-4 inline-flex items-center text-[var(--primary)] font-bold">Open official source <i class="fa-solid fa-arrow-up-right-from-square ml-2 text-xs"></i></a><p class="mt-3 text-xs text-slate-500">Job information can change after publication. The employer's official page is the final source for eligibility, deadlines and application availability.</p></div>
$related_jobs
<div class="rounded-2xl bg-amber-50 border border-amber-200 p-5 text-sm text-amber-900"><p class="font-extrabold"><i class="fa-solid fa-triangle-exclamation mr-1"></i> Important</p><p class="mt-1 leading-relaxed">HD Careers is an independent job information platform. We do not charge candidates for applications and we are not the employer or recruitment agency for the jobs listed here.</p></div>
</div>
<aside class="space-y-5 lg:sticky lg:top-24">
<div class="card bg-white border border-slate-200 rounded-2xl p-5"><div class="flex items-center gap-3">$summary_logo<div><h3 class="font-black text-lg">Job Summary</h3><p class="text-xs text-slate-500">$company</p></div></div><div class="mt-4 divide-y divide-slate-100 text-sm"><div class="py-3 flex justify-between gap-4"><span class="text-slate-500">Status</span><span class="font-bold text-right">$status_label</span></div><div class="py-3 flex justify-between gap-4"><span class="text-slate-500">Category</span><span class="font-bold text-right">$cat_label</span></div><div class="py-3 flex justify-between gap-4"><span class="text-slate-500">Experience</span><span class="font-bold text-right">$exp_years</span></div><div class="py-3 flex justify-between gap-4"><span class="text-slate-500">Work mode</span><span class="font-bold text-right">$work_mode</span></div><div class="py-3 flex justify-between gap-4"><span class="text-slate-500">Verified</span><span class="font-bold text-right">$verified_date</span></div></div>$sidebar_action</div>
<div class="rounded-2xl p-5 text-white" style="background:linear-gradient(135deg,#0f9d58,#128c4c)"><h3 class="font-black text-lg">Get the next job first</h3><p class="text-sm text-green-50 mt-1">Join HD Careers for fresh job alerts.</p><a href="https://whatsapp.com/channel/0029VbAxOna7NoZvhuKX362z" target="_blank" rel="noopener" class="mt-4 block text-center bg-white text-green-700 font-bold py-2.5 rounded-xl">Join WhatsApp</a></div>
<div class="card bg-white border border-slate-200 rounded-2xl p-5"><h3 class="font-black">Need a correction?</h3><p class="text-sm text-slate-500 mt-2">Report an expired or inaccurate listing.</p><a href="../contact.html" class="text-sm text-[var(--primary)] font-semibold mt-3 block">Contact HD Careers</a></div>
</aside>
</section>
</main>
<footer class="bg-[var(--dark)] text-slate-300 mt-4"><div class="max-w-6xl mx-auto px-4 py-8"><div class="flex flex-col lg:flex-row justify-between gap-6"><div><p class="text-white font-black">HD Careers</p><p class="text-slate-400 text-xs mt-1 max-w-md">Independent job information platform helping candidates find and verify opportunities from official employer sources.</p></div><div class="flex flex-wrap gap-x-5 gap-y-2 text-sm"><a href="../insights.html" class="hover:text-white">Insights</a><a href="../career-resources.html" class="hover:text-white">Career Resources</a><a href="../editorial-policy.html" class="hover:text-white">Verification Policy</a><a href="../about.html" class="hover:text-white">About</a><a href="../contact.html" class="hover:text-white">Contact</a><a href="../privacy-policy.html" class="hover:text-white">Privacy Policy</a><a href="../terms.html" class="hover:text-white">Terms</a><a href="../disclaimer.html" class="hover:text-white">Disclaimer</a></div></div><p class="text-xs text-slate-500 mt-6">&copy; 2026 HD Careers. All rights reserved.</p></div></footer>
<div id="toast" class="hidden fixed bottom-5 left-1/2 -translate-x-1/2 bg-slate-900 text-white text-sm font-semibold px-4 py-2.5 rounded-full shadow-2xl z-50"></div>
<script src="/assets/resume-keywords.js"></script>
<script src="/assets/resume-assessment.js"></script>
<script>
const revealObserver=('IntersectionObserver' in window)?new IntersectionObserver((entries)=>{entries.forEach(entry=>{if(entry.isIntersecting){entry.target.classList.add('is-visible');revealObserver.unobserve(entry.target)}})},{threshold:.12}):null;
document.querySelectorAll('.card, aside > div').forEach(el=>{el.classList.add('reveal-on-scroll');if(revealObserver)revealObserver.observe(el);else el.classList.add('is-visible')});
const MATCH_PROFILE=$match_profile;
const SAMPLE_RESUME=$sample_resume;

const resumeFile=document.getElementById('resumeFile');
if(resumeFile)resumeFile.addEventListener('change',async e=>{const file=e.target.files&&e.target.files[0];if(!file)return;document.getElementById('resumeFileName').textContent=file.name+' • '+Math.max(1,Math.round(file.size/1024))+' KB';if(file.size>5*1024*1024){showMatchError('Please choose a resume smaller than 5 MB.');return}setMatchLoading(true);try{const text=await readResumeFile(file);if(text.trim().length<80)throw new Error('Could not read enough text from this resume. Try a text-based PDF, DOCX or TXT file.');renderMatch(analyzeResume(text));if(window.hdTrack)window.hdTrack('resume_checker_use')}catch(err){showMatchError(err&&err.message?err.message:'Could not read this resume.')}finally{setMatchLoading(false)}});
const resumeLibraryLoads={};
function ensureResumeLibrary(url,key){if(window[key])return Promise.resolve();if(!resumeLibraryLoads[key])resumeLibraryLoads[key]=new Promise((resolve,reject)=>{const script=document.createElement('script');script.src=url;script.async=true;script.onload=()=>window[key]?resolve():reject(new Error('Resume file reader unavailable. Please try again.'));script.onerror=()=>reject(new Error('Could not load '+key+' reader. Check your connection.'));document.head.appendChild(script)});return resumeLibraryLoads[key]}
async function readResumeFile(file){const name=file.name.toLowerCase();if(name.endsWith('.txt'))return await file.text();if(name.endsWith('.docx')){await ensureResumeLibrary('https://cdnjs.cloudflare.com/ajax/libs/mammoth/1.8.0/mammoth.browser.min.js','mammoth');const result=await mammoth.extractRawText({arrayBuffer:await file.arrayBuffer()});return result.value||''}if(name.endsWith('.pdf')){await ensureResumeLibrary('https://cdnjs.cloudflare.com/ajax/libs/pdf.js/3.11.174/pdf.min.js','pdfjsLib');pdfjsLib.GlobalWorkerOptions.workerSrc='https://cdnjs.cloudflare.com/ajax/libs/pdf.js/3.11.174/pdf.worker.min.js';const pdf=await pdfjsLib.getDocument({data:new Uint8Array(await file.arrayBuffer())}).promise;let text='';for(let i=1;i<=pdf.numPages;i++){const page=await pdf.getPage(i);const content=await page.getTextContent();text+='\\n'+content.items.map(x=>x.str+(x.hasEOL?'\\n':' ')).join('')}return text}throw new Error('Supported formats are PDF, DOCX and TXT.')}
function norm(s){return String(s||'').toLowerCase().replace(/[^a-z0-9+#.]+/g,' ').replace(/\\s+/g,' ').trim()}
function requiredYears(s){const t=String(s||'').toLowerCase();if(/entry|fresher|0\\s*year/.test(t))return 0;const m=t.match(/(\\d+(?:\\.\\d+)?)\\s*(?:\\+|[-–]\\s*\\d+)?\\s*years?/);return m?Number(m[1]):null}
function resumeYears(text){const vals=[...String(text).matchAll(/(\\d+(?:\\.\\d+)?)\\s*\\+?\\s*(?:years?|yrs?)/gi)].map(m=>Number(m[1])).filter(x=>x>=0&&x<50);return vals.length?Math.max(...vals):null}
function educationNeed(){const x=norm(MATCH_PROFILE.education+' '+MATCH_PROFILE.eligibility);if(/master|mtech|m tech|mba|post graduate|postgraduate/.test(x))return'masters';if(/bachelor|btech|b tech|b\\.?e|graduate engineer|degree/.test(x))return'bachelors';return'not-specified'}
function educationFound(text){const x=norm(text);if(/master|mtech|m tech|mba|mca|m sc|msc|post graduate|postgraduate/.test(x))return'masters';if(/bachelor|btech|b tech|b e |b\\.e\\.|bsc|b sc|bca|degree/.test(x))return'bachelors';return'not-detected'}
function roleTerms(){const stop=new Set(['engineer','analyst','developer','associate','senior','junior','software','technology','support','data','role']);return norm(MATCH_PROFILE.role).split(' ').filter(x=>x.length>3&&!stop.has(x))}
function analyzeResume(text){const a=ResumeAssessment.assess(MATCH_PROFILE,text);return{assessment:a,keywordResult:a.keywords,overall:a.overall,skillsScore:a.keywords.score,matched:a.keywords.matched,missing:a.keywords.missing,req:a.exp.required,got:a.exp.years}}
function runSampleMatch(){document.getElementById('resumeFileName').textContent='Sample resume • demonstration only';renderMatch(analyzeResume(SAMPLE_RESUME))}
function setMatchLoading(on){document.getElementById('matchLoading').classList.toggle('hidden',!on);document.getElementById('matchError').classList.add('hidden');if(on)document.getElementById('matchResult').classList.add('hidden')}
function showMatchError(msg){const el=document.getElementById('matchError');el.textContent=msg;el.classList.remove('hidden');document.getElementById('matchResult').classList.add('hidden')}
function pill(text,cls){return '<span class="px-2.5 py-1 rounded-full text-xs font-bold '+cls+'">'+escapeHtml(text)+'</span>'}
function escapeHtml(s){return String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]))}
function renderMatch(r){document.getElementById('matchError').classList.add('hidden');document.getElementById('matchResult').classList.remove('hidden');const total=r.keywordResult.keywords.length,matched=r.matched.length,exp=r.assessment.exp,qual=r.assessment.qual;document.getElementById('overallScore').textContent=r.overall===null?'—':r.overall+'%';document.getElementById('matchLabel').textContent=r.overall===null?'Not enough published requirements':r.overall>=80?'Strong estimated match':r.overall>=60?'Good estimated match':r.overall>=40?'Partial estimated match':'Low estimated match';document.getElementById('skillsSummary').textContent=matched+' / '+total;document.getElementById('skillsDetail').textContent=(r.skillsScore===null?'No skill list detected':r.skillsScore+'% of published skills matched');document.getElementById('experienceValue').textContent=exp.years===null?'Not detected':(exp.years+' yr'+(exp.years===1?'':'s'));document.getElementById('experienceRequirement').textContent=exp.requirementType==='minimum'?('Job asks for '+exp.required+'+ years'):exp.requirementType==='entry-level'?'Entry-level / no minimum required':'No minimum experience specified';document.getElementById('qualificationValue').textContent=qual.score===100?'Matched':qual.score===0?'Needs review':'Not specified';document.getElementById('qualificationDetail').textContent=qual.score===null?'No specific degree requirement published':('Resume: '+qual.foundLabel+' • Job: '+qual.needLabel);document.getElementById('matchedSkills').innerHTML=r.matched.length?r.matched.map(x=>pill(x,'bg-white text-emerald-800 border border-emerald-200')).join(''):'<span class="text-sm text-emerald-800">No listed skill was confidently detected.</span>';document.getElementById('missingSkills').innerHTML=r.missing.length?r.missing.map(x=>pill(x,'bg-white text-amber-800 border border-amber-200')).join(''):'<span class="text-sm text-amber-800">All published skills were detected.</span>';const tips=[];if(r.matched.length)tips.push('Your strongest detected matches include '+r.matched.slice(0,4).join(', ')+'.');if(r.missing.length)tips.push('Review '+r.missing.slice(0,4).join(', ')+'. Add them only if they accurately reflect your real skills or project/work experience.');if(exp.requirementType==='minimum'&&exp.years===null)tips.push('The job asks for '+exp.required+'+ years of experience, but relevant employment dates were not confidently detected. Make your work-history dates and role titles clear.');else if(exp.requirementType==='minimum'&&exp.years<exp.required)tips.push('Detected relevant work experience is '+exp.years+' years versus '+exp.required+'+ years requested. Check that all relevant employment is clearly listed.');else if(exp.requirementType==='minimum'&&exp.years>=exp.required)tips.push('Your detected relevant work experience meets the published minimum.');if(qual.score===0)tips.push('The required qualification was not confidently detected. State your degree clearly if you meet the requirement.');if(!tips.length)tips.push('Your resume covers the major published requirements. Keep claims specific, accurate and measurable.');document.getElementById('matchSuggestions').innerHTML=tips.slice(0,4).map(x=>'<li class="match-tip"><i class="fa-solid fa-arrow-right text-blue-600 text-xs"></i><span>'+escapeHtml(x)+'</span></li>').join('');document.getElementById('resumeMatch').scrollIntoView({behavior:'smooth',block:'start'})}
async function shareJob(){const url=window.location.href;const title=$share_title;const text=$share_text+"\\nView job: "+url;try{if(navigator.share){await navigator.share({title,text,url})}else{await navigator.clipboard.writeText(text);showToast('Job link copied')}}catch(e){}}
function showToast(msg){const t=document.getElementById('toast');t.textContent=msg;t.classList.remove('hidden');clearTimeout(window.__toast);window.__toast=setTimeout(()=>t.classList.add('hidden'),1700)}
</script>
</body>
</html>
""")


def load_jobs() -> list[dict]:
    if not DATA_FILE.exists():
        raise SystemExit(f"Missing {DATA_FILE.relative_to(ROOT)}")

    try:
        jobs = json.loads(DATA_FILE.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise SystemExit(f"Invalid JSON in {DATA_FILE.relative_to(ROOT)}: {exc}") from exc

    if not isinstance(jobs, list) or not jobs:
        raise SystemExit("data/jobs.json must contain a non-empty JSON array")

    seen_ids = set()
    seen_pages = set()

    for pos, job in enumerate(jobs, start=1):
        if not isinstance(job, dict):
            raise SystemExit(f"Job #{pos} must be an object")

        missing = [key for key in REQUIRED if key not in job]
        if missing:
            raise SystemExit(f"Job #{pos} is missing: {', '.join(missing)}")

        if job["id"] in seen_ids:
            raise SystemExit(f"Duplicate job id: {job['id']}")
        seen_ids.add(job["id"])

        page = str(job["page"])
        if page in seen_pages:
            raise SystemExit(f"Duplicate job page: {page}")
        seen_pages.add(page)

        if not page.startswith("jobs/") or not page.endswith(".html") or ".." in Path(page).parts:
            raise SystemExit(f"Invalid job page path: {page}")

        if job["cat"] not in CAT_LABEL:
            raise SystemExit(f"Unsupported category '{job['cat']}' for job id {job['id']}")

        if job["expType"] not in {"fresher", "experienced", "not-specified"}:
            raise SystemExit(f"Unsupported expType '{job['expType']}' for job id {job['id']}")

        if job["status"] not in {"active", "expired"}:
            raise SystemExit(f"Unsupported status '{job['status']}' for job id {job['id']}")

        if not isinstance(job["resp"], list) or not job["resp"]:
            raise SystemExit(f"Job id {job['id']} must have at least one responsibility")

        if not isinstance(job["skills"], list):
            raise SystemExit(f"Job id {job['id']} must have at least one skill")

        if not str(job["who"]).strip() or not str(job["sourceName"]).strip() or not str(job["verifiedDate"]).strip():
            raise SystemExit(f"Job id {job['id']} requires who, sourceName and verifiedDate")

        if not isinstance(job["logo"], list) or len(job["logo"]) != 2:
            raise SystemExit(f"Job id {job['id']} logo must be [initials, color]")

    return jobs


def esc(value) -> str:
    return html.escape(str(value), quote=True)


def render_responsibilities(items: list[str]) -> str:
    rows = []
    for index, item in enumerate(items, start=1):
        rows.append(
            '<li class="flex gap-3">'
            f'<span class="w-6 h-6 rounded-full bg-blue-50 text-[var(--primary)] text-xs font-bold flex items-center justify-center shrink-0">{index}</span>'
            f'<span>{esc(item)}</span>'
            '</li>'
        )
    return "".join(rows)


def render_skills(items: list[str]) -> str:
    if not items:
        return '<span class="text-sm text-slate-600">Skills are not listed here. Refer to the official employer job description.</span>'
    return "".join(
        f'<span class="px-3 py-1.5 rounded-full bg-blue-50 border border-blue-100 text-sm font-semibold text-blue-800">{esc(item)}</span>'
        for item in items
    )


def render_expanded_guidance(job: dict) -> str:
    """Add useful, role-specific guidance without inventing employer facts."""
    company = esc(job["company"])
    role = esc(job["roleTag"])
    skills = ", ".join(str(x) for x in job["skills"][:5])
    skills_html = esc(skills) if skills else "the listed skills"
    return f'''<div class="card bg-white border border-slate-200 rounded-2xl p-5 sm:p-6"><p class="text-xs font-black uppercase tracking-[.12em] text-[var(--primary)]">HD Careers guidance</p><h2 class="text-xl font-black mt-2">How to evaluate this opportunity</h2><p class="mt-4 text-slate-600 leading-relaxed">Start with the official requirements for the {role} role at {company}. Compare your education, relevant employment timeline and hands-on work with what the employer has published. The employer page is the final source for eligibility, deadlines, work mode and application availability.</p><p class="mt-4 text-slate-600 leading-relaxed">Review the work behind the title, not only the title itself. A candidate may have relevant evidence from a different title if they have completed similar tasks. At the same time, a familiar title does not prove experience with every technology. Be ready to explain what you personally built, maintained, tested or improved.</p></div>
<div class="card bg-white border border-slate-200 rounded-2xl p-5 sm:p-6"><p class="text-xs font-black uppercase tracking-[.12em] text-[var(--primary)]">Resume guidance</p><h2 class="text-xl font-black mt-2">Show evidence for the important skills</h2><p class="mt-4 text-slate-600 leading-relaxed">For this listing, the main terms include {skills_html}. Include a skill only when you can support it with work, an academic project or a clearly labelled personal project. For each important skill, connect the technology to a task and an outcome. For example, describe the source and destination of a data flow, the checks you performed, or the issue you resolved.</p><p class="mt-4 text-slate-600 leading-relaxed">Use specific examples instead of repeating keywords. Mention the tools you actually used, your level of responsibility and results you can explain. Use numbers only when you can support them. Keep employer data, credentials and internal code private, and never add experience that is not true.</p></div>
<div class="card bg-white border border-slate-200 rounded-2xl p-5 sm:p-6"><p class="text-xs font-black uppercase tracking-[.12em] text-[var(--primary)]">Preparation guide</p><h2 class="text-xl font-black mt-2">Prepare one end-to-end example</h2><p class="mt-4 text-slate-600 leading-relaxed">Choose one relevant project and practise explaining its purpose, inputs, processing steps, outputs and users. Explain how you handled a missing field, duplicate record, late input or failed run. If you have not implemented a solution, describe it as a proposed approach rather than claiming it as professional experience.</p><p class="mt-4 text-slate-600 leading-relaxed">Review basic quality checks, such as missing identifiers, unexpected row counts, duplicate keys and invalid dates. Think about which issues should stop processing and which should create an alert. This helps you explain your reasoning clearly during an employer conversation.</p></div>
<div class="card bg-white border border-slate-200 rounded-2xl p-5 sm:p-6"><p class="text-xs font-black uppercase tracking-[.12em] text-[var(--primary)]">Application checklist</p><h2 class="text-xl font-black mt-2">Before you submit</h2><p class="mt-4 text-slate-600 leading-relaxed">Open the official application page and confirm the title, location, job ID and current status. Re-check any closing date and requirements there because a listing can change after HD Careers verifies it. Review the resume that the employer portal reads, especially dates, qualification and contact details, before submitting.</p><p class="mt-4 text-slate-600 leading-relaxed">The resume matcher on this page is a text-based comparison aid. Its skills, relevant experience and qualification percentages do not predict an interview, replace an employer ATS or decide eligibility. Applications are handled by the employer.</p></div>'''


def render_role_evidence(job: dict) -> str:
    """Candidate preparation guidance grounded in known job facts, not invented requirements."""
    tasks = [str(x).strip() for x in job.get("resp", []) if str(x).strip()][:3]
    if not tasks:
        return ""
    rows = "".join(
        '<li class="rounded-xl border border-slate-200 p-4"><p class="font-bold text-slate-900">' + esc(task) +
        '</p><p class="mt-2 text-sm text-slate-600">Prepare a truthful example showing your approach, decisions and result. If this is new to you, explain a learning plan rather than inventing work experience.</p></li>'
        for task in tasks
    )
    return ('<section class="card bg-white border border-slate-200 rounded-2xl p-5 sm:p-6">'
            '<p class="text-xs font-black uppercase text-blue-700">HD Careers candidate worksheet</p>'
            '<h2 class="text-xl font-black mt-2">Prepare for the work mentioned in this role</h2>'
            '<p class="mt-3 text-sm text-slate-600">These prompts are editorial preparation tips derived from listed responsibilities, not employer selection criteria or guaranteed interview questions.</p>'
            '<ul class="grid gap-3 mt-4">' + rows + '</ul></section>')


def render_job_content_sections(job: dict, jobs: list[dict]) -> str:
    """Show additional verified facts only; do not pad every listing with generic FAQs."""
    company = str(job.get("company", "")).strip()
    sections = []
    job_ref = str(job.get("jobId") or "").strip()
    industry = str(job.get("industry") or "").strip()
    headquarters = str(job.get("headquarters") or "").strip()
    company_overview = str(job.get("companyOverview") or "").strip()
    selection = [str(x).strip() for x in job.get("selectionProcess", []) if str(x).strip()]
    dates = [str(x).strip() for x in job.get("importantDates", []) if str(x).strip()]

    # Employer profiles and hiring steps appear only when those facts are actually present.
    facts = [("Requisition / job ID", job_ref), ("Industry", industry),
             ("Headquarters", headquarters)]
    facts_html = "".join(
        f'<div class="rounded-xl border border-slate-200 bg-slate-50 p-3"><dt class="text-xs text-slate-500">{esc(label)}</dt><dd class="font-semibold text-slate-900 mt-1">{esc(value)}</dd></div>'
        for label, value in facts if value
    )
    if company_overview or facts_html:
        sections.append(
            '<section class="card bg-white border border-slate-200 rounded-2xl p-5 sm:p-6">'
            f'<h2 class="text-xl font-black">Employer and requisition details</h2>'
            + (f'<p class="mt-3 text-slate-600">{esc(company_overview)}</p>' if company_overview else '')
            + (f'<dl class="grid sm:grid-cols-2 gap-3 mt-4">{facts_html}</dl>' if facts_html else '')
            + '</section>'
        )

    if selection:
        rows = "".join(f'<li class="mt-2">{esc(step)}</li>' for step in selection)
        sections.append(
            '<section class="card bg-white border border-slate-200 rounded-2xl p-5 sm:p-6">'
            '<h2 class="text-xl font-black">Employer-stated selection process</h2>'
            f'<ol class="list-decimal pl-5 mt-3 text-slate-600">{rows}</ol></section>'
        )
    if dates:
        rows = "".join(f'<li class="mt-2">{esc(day)}</li>' for day in dates)
        sections.append(
            '<section class="card bg-white border border-slate-200 rounded-2xl p-5 sm:p-6">'
            '<h2 class="text-xl font-black">Dates specified by the employer</h2>'
            f'<ul class="list-disc pl-5 mt-3 text-slate-600">{rows}</ul></section>'
        )

    same_company = [
        other for other in jobs
        if other.get("id") != job.get("id")
        and other.get("status") == "active"
        and str(other.get("company", "")).strip().casefold() == company.casefold()
    ]
    if same_company:
        cards = "".join(
            f'<a class="block rounded-xl border border-slate-200 p-3 hover:bg-blue-50" href="{esc(Path(str(other["page"])).name)}">'
            f'<strong>{esc(other["role"])}</strong><span class="block mt-1 text-xs text-slate-500">{esc(other["loc"])}</span></a>'
            for other in same_company[:3]
        )
        sections.append(
            '<section class="card bg-white border border-slate-200 rounded-2xl p-5 sm:p-6">'
            f'<h2 class="text-xl font-black">Other active {esc(company)} jobs</h2>'
            f'<div class="grid sm:grid-cols-2 gap-3 mt-4">{cards}</div></section>'
        )
    return "\n".join(sections)


def _host(value: str) -> str:
    raw = str(value or "").strip()
    try:
        host = urllib.parse.urlparse(raw if "://" in raw else "https://" + raw).hostname or ""
        return host.lower().removeprefix("www.")
    except Exception:
        return ""


def _company_logo_domain(job: dict) -> str:
    company = str(job.get("company", ""))
    fallback = str(job.get("domain", ""))
    return _host(LOGO_DOMAINS.get(company, fallback))


def _is_generic_recruiting_host(host: str) -> bool:
    clean = _host(host)
    return any(clean == item or clean.endswith("." + item) for item in GENERIC_RECRUITING_HOSTS)


def _career_host_is_trusted(job: dict) -> bool:
    apply_host = _host(str(job.get("apply", "")))
    if not apply_host or _is_generic_recruiting_host(apply_host):
        return False
    if any(apply_host == item or apply_host.endswith("." + item) for item in TRUSTED_STANDALONE_CAREER_HOSTS):
        return True
    official = _company_logo_domain(job)
    if not official:
        return True
    return apply_host == official or apply_host.endswith("." + official)


def career_favicon_url(job: dict) -> str:
    if not _career_host_is_trusted(job):
        return ""
    direct = str(job.get("careerIconUrl", "")).strip()
    return direct if direct.startswith("https://") else ""


def career_domain_favicon(job: dict) -> str:
    if not _career_host_is_trusted(job):
        return ""
    apply_url = str(job.get("apply", "")).strip()
    if not apply_url.startswith("https://"):
        return ""
    encoded = urllib.parse.quote(apply_url, safe="")
    return f"https://www.google.com/s2/favicons?domain_url={encoded}&sz=256"


def logo_sources(company: str, domain: str) -> tuple[str, str]:
    selected = LOGO_DOMAINS.get(company, domain).lower().replace("https://", "").replace("http://", "").split("/")[0]
    google = f"https://www.google.com/s2/favicons?domain_url=https%3A%2F%2F{urllib.parse.quote(selected)}&sz=256"
    duck = f"https://icons.duckduckgo.com/ip3/{urllib.parse.quote(selected)}.ico"
    return google, duck


def logo_candidates(job: dict) -> list[str]:
    """Allow only user-approved or project-local branded assets, never ATS icons."""
    company = str(job.get("company", "")).strip()
    key = company.casefold()
    approved = APPROVED_COMPANY_LOGOS.get(key, "")
    if not approved and key.startswith("deloitte"):
        approved = APPROVED_COMPANY_LOGOS.get("deloitte", "")
    if not approved and re.match(r"^drdo\b", key):
        approved = APPROVED_COMPANY_LOGOS.get("drdo", "")
    cached = str(job.get("logoPath", "")).strip()
    source_host = _host(str(job.get("logoSourceDomain", "")))
    if source_host and _is_generic_recruiting_host(source_host):
        cached = ""
    compact = COMPACT_LOCAL_LOGOS.get(company)
    local = LOCAL_LOGOS.get(company)
    direct = DIRECT_LOGOS.get(company)
    sources = [
        "../" + approved if approved else "",
        "../" + cached if cached.startswith("assets/company-icons/") else "",
        f"../assets/logos/{compact}" if compact else "",
        f"../assets/logos/{local}" if local else "",
        direct if direct and direct.startswith("https://") else "",
    ]
    return list(dict.fromkeys(x for x in sources if x))


def logo_zoom_style(company: str) -> str:
    """Presentation only: preserve every existing asset's bytes."""
    return {
        "arm": "transform:scale(1.22);transform-origin:center;",
        "rubrik": "transform:scale(1.24);transform-origin:center;",
        "new street technologies": "transform:scale(1.25);transform-origin:center;",
        "wayfair": "transform:scale(1.24);transform-origin:center;",
    }.get(company.strip().casefold(), "")


def logo_onerror(job: dict) -> str:
    candidates = logo_candidates(job)
    fallbacks = candidates[1:] if candidates else []
    encoded = json.dumps(fallbacks, ensure_ascii=False).replace("'", "\\'")
    company = str(job.get("company", ""))
    mark = str((job.get("logo") or [company[:2] or "HD"])[0])[:8]
    mark_js = json.dumps(mark, ensure_ascii=False)
    return (
        "onerror='const f=" + encoded + ";const i=+(this.dataset.fallback||0);"
        "if(i<f.length){this.dataset.fallback=i+1;this.src=f[i];}"
        "else{this.onerror=null;const p=this.parentElement;if(p){this.remove();"
        "const s=document.createElement(\"span\");s.textContent=" + mark_js + ";"
        "s.style.fontWeight=\"900\";s.style.color=\"#0b6fe8\";p.appendChild(s);}}'"
    )


def render_related_jobs(job: dict, jobs: list[dict]) -> str:
    active = [j for j in jobs if j["id"] != job["id"] and j.get("status") == "active"]
    ranked = sorted(
        active,
        key=lambda j: (
            0 if j.get("cat") == job.get("cat") else 1,
            0 if j.get("expType") == job.get("expType") else 1,
            -int(j.get("id", 0)),
        ),
    )[:4]
    if not ranked:
        return ""
    cards = []
    for other in ranked:
        href = Path(str(other["page"])).name
        cards.append(
            '<a class="block rounded-xl border border-slate-200 p-4 hover:border-blue-300 hover:bg-blue-50/40" '
            f'href="{esc(href)}"><p class="font-black">{esc(other["company"])}</p>'
            f'<p class="text-sm text-slate-600 mt-1">{esc(other["role"])}</p>'
            f'<p class="text-xs text-slate-400 mt-2">{esc(other["loc"])}</p></a>'
        )
    return (
        '<div class="card bg-white border border-slate-200 rounded-2xl p-5 sm:p-6">'
        '<h2 class="text-xl font-black"><i class="fa-solid fa-link text-[var(--primary)] mr-2"></i>Related Jobs</h2>'
        '<div class="grid sm:grid-cols-2 gap-3 mt-4">' + "".join(cards) + '</div></div>'
    )


def schema_date(value: str) -> str:
    raw = str(value or "").strip()
    if "T" in raw:
        try:
            return datetime.fromisoformat(raw.replace("Z", "+00:00")).date().isoformat()
        except ValueError:
            pass
    if not raw or raw.lower() in {"not specified", "n/a"}:
        return ""
    for fmt in ("%d %b %Y", "%d %B %Y", "%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y"):
        try:
            return datetime.strptime(raw, fmt).date().isoformat()
        except ValueError:
            pass
    return ""


def annotate_latest_availability(jobs: list[dict]) -> None:
    """Do not advertise unconfirmed checks as newly verified active."""
    if not AVAILABILITY_FILE.exists():
        return
    try:
        data = json.loads(AVAILABILITY_FILE.read_text(encoding="utf-8"))
        items = data.get("items", [])
        if not isinstance(items, list):
            return
    except (OSError, ValueError, AttributeError):
        return
    by_id = {str(item.get("id")): item for item in items if isinstance(item, dict)}
    for job in jobs:
        if job.get("status") != "active":
            continue
        item = by_id.get(str(job.get("id")))
        if not item or item.get("state") != "review" or item.get("url") != job.get("apply"):
            continue
        try:
            checked = datetime.fromisoformat(str(item["checkedAt"]).replace("Z", "+00:00"))
        except (KeyError, TypeError, ValueError):
            continue
        verified_raw = str(job.get("manualLiveVerifiedAt") or "")
        if verified_raw and job.get("manualLiveVerifiedUrl") == job.get("apply"):
            try:
                verified = datetime.fromisoformat(verified_raw.replace("Z", "+00:00"))
                if verified.tzinfo and checked.tzinfo and verified > checked:
                    continue
            except ValueError:
                pass
        job["_verification_pending"] = True


def schema_text(value) -> str:
    if isinstance(value, dict):
        value = value.get("name", "")
    if not isinstance(value, str):
        return ""
    value = value.strip()
    return "" if value.casefold() in {"", "not specified", "not disclosed", "n/a", "unknown", "none"} else value


def employer_schema(job: dict) -> dict:
    source = job.get("employerJobPosting")
    if isinstance(source, dict) and source.get("sourceUrl") == job.get("apply"):
        return source
    return {}


def schema_employment(job: dict, source: dict) -> list[str]:
    allowed = {"FULL_TIME", "PART_TIME", "CONTRACTOR", "TEMPORARY", "INTERN", "VOLUNTEER", "PER_DIEM", "OTHER"}
    aliases = {"FULLTIME": "FULL_TIME", "PARTTIME": "PART_TIME", "INTERNSHIP": "INTERN",
               "CONTRACT": "CONTRACTOR", "APPRENTICESHIP": "OTHER", "APPRENTICE": "OTHER"}
    raw = source.get("employmentType") or job.get("employmentType") or []
    raw = raw if isinstance(raw, list) else [raw]
    result = []
    for item in raw:
        key = re.sub(r"[\s-]+", "_", schema_text(item).upper())
        key = aliases.get(key, key)
        if key in allowed and key not in result:
            result.append(key)
    if result:
        return result
    # Employment type is not the same as IT/non-IT or fresher status.
    title = str(job.get("role", ""))
    mode = str(job.get("workMode", ""))
    if re.search(r"\b(?:intern|internship)\b", title, re.I) or job.get("cat") == "internship":
        result.append("INTERN")
    elif re.search(r"\bapprentice(?:ship)?s?\b", title, re.I) or job.get("cat") == "apprenticeship":
        result.append("OTHER")
    if re.search(r"\bfull[- ]time\b", mode, re.I):
        result.append("FULL_TIME")
    if re.search(r"\bpart[- ]time\b", mode, re.I):
        result.append("PART_TIME")
    return list(dict.fromkeys(result))


def schema_salary(source: dict) -> dict | None:
    # Google requires actual employer-provided base pay, never CTC, estimates or guesses.
    raw = source.get("baseSalary")
    if not isinstance(raw, dict) or not isinstance(raw.get("value"), dict):
        return None
    currency = schema_text(raw.get("currency")).upper()
    value = raw["value"]
    unit = schema_text(value.get("unitText")).upper()
    if not re.fullmatch(r"[A-Z]{3}", currency) or unit not in {"HOUR", "DAY", "WEEK", "MONTH", "YEAR"}:
        return None
    def amount(v):
        if isinstance(v, bool):
            return None
        try:
            n = float(str(v).replace(",", ""))
            return n if 0 < n < 1e12 else None
        except (ValueError, TypeError, OverflowError):
            return None
    exact, low, high = (amount(value.get(k)) for k in ("value", "minValue", "maxValue"))
    quantitative = {"@type": "QuantitativeValue", "unitText": unit}
    if exact is not None:
        quantitative["value"] = exact
    elif low is not None and high is not None and low <= high:
        quantitative.update(minValue=low, maxValue=high)
    else:
        return None
    return {"@type": "MonetaryAmount", "currency": currency, "value": quantitative}


def schema_place(raw: dict) -> dict | None:
    if not isinstance(raw, dict):
        return None
    address = raw.get("address", raw)
    if not isinstance(address, dict):
        return None
    fields = {key: schema_text(address.get(key)) for key in
              ("streetAddress", "addressLocality", "addressRegion", "postalCode", "addressCountry")}
    if fields["addressCountry"].casefold() == "india":
        fields["addressCountry"] = "IN"
    if not fields["addressCountry"]:
        return None
    return {"@type": "Place", "address": {"@type": "PostalAddress", **{k: v for k, v in fields.items() if v}}}


def schema_locations(job: dict, source: dict) -> dict:
    raw = source.get("jobLocation") or job.get("jobLocation") or []
    raw = raw if isinstance(raw, list) else [raw]
    places = [place for item in raw if (place := schema_place(item))]
    loc = schema_text(job.get("loc"))
    explicit_india = bool(re.search(r"\bIndia\b", loc, re.I))
    remote = schema_text(source.get("jobLocationType")).upper() == "TELECOMMUTE"
    # An explicitly India-based, fully remote job may use applicant country instead of an office.
    if not remote and str(job.get("workMode", "")).strip().casefold() == "remote":
        remote = bool(re.fullmatch(r"(?:remote\s*[-—–,]?\s*india|india)", loc, re.I))
    if remote:
        requirements = source.get("applicantLocationRequirements") or []
        requirements = requirements if isinstance(requirements, list) else [requirements]
        countries = []
        for item in requirements:
            if isinstance(item, dict) and item.get("@type") == "Country":
                name = schema_text(item.get("name"))
                if name:
                    countries.append({"@type": "Country", "name": name})
        if not countries and explicit_india:
            countries = [{"@type": "Country", "name": "India"}]
        if countries:
            result = {"jobLocationType": "TELECOMMUTE",
                      "applicantLocationRequirements": countries[0] if len(countries) == 1 else countries}
            if places:
                result["jobLocation"] = places[0] if len(places) == 1 else places
            return result
        # Do not invent applicant geography for an unspecified remote role.
        return {}
    if not places and loc:
        # Preserve precise employer-supplied addresses above. Legacy location strings
        # contain city/state/country only; never choose a company's HQ or city PIN.
        parts = [p.strip() for p in loc.split(",") if p.strip()]
        if explicit_india and parts and parts[-1].casefold() == "india" and len(parts) in (2, 3) and not re.search(r"[/;()]|\b(?:or|remote|multiple|worldwide|not specified)\b", loc, re.I):
            address = {"addressLocality": parts[0], "addressCountry": "IN"}
            if len(parts) == 3:
                address["addressRegion"] = parts[1]
            place = schema_place(address)
            if place:
                places.append(place)
        elif explicit_india:
            places.append({"@type": "Place", "address": {"@type": "PostalAddress", "addressCountry": "IN"}})
        elif not re.search(r"\b(?:remote|worldwide|APAC)\b", loc, re.I):
            # Existing listings are India-targeted, with some city-only records.
            places.append({"@type": "Place", "address": {"@type": "PostalAddress", "addressLocality": loc, "addressCountry": "IN"}})
    if places:
        return {"jobLocation": places[0] if len(places) == 1 else places}
    return {}


def schema_deadline(job: dict, source: dict) -> str:
    raw = schema_text(job.get("closingAt")) or schema_text(source.get("validThrough"))
    if not raw:
        return ""
    try:
        return datetime.fromisoformat(raw.replace("Z", "+00:00")).isoformat() if "T" in raw else schema_date(raw)
    except ValueError:
        return schema_date(raw)


def job_schema_data(job: dict, canonical: str) -> dict:
    if str(job.get("status", "active")) != "active" or job.get("_verification_pending"):
        return {}
    source = employer_schema(job)
    posted = next((d for raw in (source.get("datePosted"), job.get("employerPostedAt"),
                                 job.get("postedDate"), job.get("date")) if (d := schema_date(raw))), "")
    locations = schema_locations(job, source)
    if not posted or not locations:
        return {}
    deadline = schema_deadline(job, source)
    if deadline:
        try:
            from datetime import timezone, timedelta
            local = timezone(timedelta(hours=5, minutes=30))
            dt = datetime.fromisoformat(deadline)
            if len(deadline) == 10:
                dt = dt.replace(hour=23, minute=59, second=59)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=local)
            if dt < datetime.now(timezone.utc):
                return {}
        except ValueError:
            deadline = ""
    description_parts = [
        str(job.get("desc", "")).strip(),
        "Eligibility: " + str(job.get("elig", "")).strip() if job.get("elig") else "",
        "Responsibilities: " + "; ".join(str(x) for x in job.get("resp", []) if str(x).strip()),
        "Skills: " + ", ".join(str(x) for x in job.get("skills", []) if str(x).strip()),
    ]
    data = {
        "@context": "https://schema.org", "@type": "JobPosting",
        "title": str(job.get("role", "")),
        "description": "".join("<p>" + html.escape(part) + "</p>" for part in description_parts if part),
        "datePosted": posted, "directApply": False, "url": canonical,
        "hiringOrganization": {"@type": "Organization", "name": str(job.get("company", ""))},
        **locations,
    }
    types = schema_employment(job, source)
    if types:
        data["employmentType"] = types[0] if len(types) == 1 else types
    salary = schema_salary(source)
    if salary:
        data["baseSalary"] = salary
    if deadline:
        data["validThrough"] = deadline
    return data


def job_posting_schema(job: dict, canonical: str) -> str:
    data = job_schema_data(job, canonical)
    if not data:
        return ""
    return '<script type="application/ld+json">' + json.dumps(data, ensure_ascii=False).replace("</", "<\\/") + "</script>"


def render_job_schema_details(job: dict, canonical: str) -> str:
    """Make supplementary schema facts visible on the same listing."""
    data = job_schema_data(job, canonical)
    if not data:
        return ""
    rows = []
    types = data.get("employmentType")
    if types:
        labels = {"OTHER": "Other / apprenticeship (as applicable)", "INTERN": "Internship"}
        types = types if isinstance(types, list) else [types]
        rows.append(("Employment type", ", ".join(labels.get(t, t.replace("_", " ").title()) for t in types)))
    salary = data.get("baseSalary")
    if salary:
        v = salary["value"]
        amount = f'{v["value"]:,.2f}' if "value" in v else f'{v["minValue"]:,.2f} – {v["maxValue"]:,.2f}'
        rows.append(("Employer-stated base salary", f'{salary["currency"]} {amount} / {v["unitText"].lower()}'))
    if data.get("validThrough"):
        rows.append(("Application deadline", data["validThrough"]))
    locations = data.get("jobLocation") or []
    for loc in (locations if isinstance(locations, list) else [locations]):
        address = loc.get("address", {})
        if address.get("streetAddress") or address.get("postalCode"):
            rows.append(("Workplace address", ", ".join(address[k] for k in ("streetAddress", "addressLocality", "addressRegion", "postalCode", "addressCountry") if address.get(k))))
    if data.get("jobLocationType") == "TELECOMMUTE":
        countries = data.get("applicantLocationRequirements", [])
        countries = countries if isinstance(countries, list) else [countries]
        rows.append(("Remote applicant location", ", ".join(c["name"] for c in countries)))
    if not rows:
        return ""
    facts = "".join(f'<div class="mt-2"><dt class="font-semibold">{esc(label)}</dt><dd>{esc(value)}</dd></div>' for label, value in rows)
    return '<section class="card bg-white border border-slate-200 rounded-2xl p-5 sm:p-6"><h2 class="text-xl font-black">Additional job details</h2><dl class="mt-3 text-slate-600">' + facts + '</dl></section>'


def _company_logo_preview_source(job: dict) -> tuple[str, str, str]:
    """Use the existing approved employer logo asset; never generate a new image.

    Only repository-hosted images are eligible: social crawlers should not rely on
    remote favicon services or an ATS provider's logo. The approved job-page logo
    priority remains unchanged.
    """
    formats = {
        ".png": "image/png",
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".webp": "image/webp",
    }
    for candidate in logo_candidates(job):
        if not candidate.startswith("../assets/"):
            continue
        relative = candidate.removeprefix("../")
        if not re.fullmatch(r"assets/[A-Za-z0-9_./-]+", relative) or ".." in Path(relative).parts:
            continue
        path = ROOT / relative
        mime = formats.get(path.suffix.lower())
        if not mime or not path.is_file():
            continue
        if not 250 <= path.stat().st_size <= 800_000:
            # An empty/oversized asset is worse than the known-good brand fallback.
            continue
        return "https://hdcareers.in/" + relative, mime, str(job.get("company") or "") + " logo"
    return "https://hdcareers.in/assets/hd-careers-logo.png", "image/png", "HD Careers logo"


def _company_logo_og_meta(job: dict, html: str) -> str:
    """Set a logo-only social link preview for every generated HD Careers job page."""
    page = str(job.get("page") or "")
    if not re.fullmatch(r"jobs/[a-z0-9-]+\.html", page):
        raise RuntimeError("Unrecognized job page for OG image")
    canonical = "https://hdcareers.in/" + page
    anchor = '<meta property="og:url" content="' + canonical + '">'
    if html.count(anchor) != 1:
        raise RuntimeError("Missing unique OG canonical for job preview")
    if 'property="og:image"' in html:
        raise RuntimeError("Unexpected duplicate social preview image")
    image, mime, alt = _company_logo_preview_source(job)
    tags = "\n".join([
        '<meta property="og:image" content="' + esc(image) + '">',
        '<meta property="og:image:secure_url" content="' + esc(image) + '">',
        '<meta property="og:image:type" content="' + mime + '">',
        '<meta property="og:image:alt" content="' + esc(alt) + '">',
        '<meta name="twitter:card" content="summary">',
        '<meta name="twitter:image" content="' + esc(image) + '">',
    ])
    return html.replace(anchor, anchor + "\n" + tags, 1)


def render_job_page(job: dict, jobs: list[dict]) -> str:
    company = str(job["company"])
    role = str(job["role"])
    heading = f"{company} {role}"
    page_title = f"{heading} | HD Careers"
    classification = classified(job)
    candidate = {"fresher": "Fresher", "experienced": "Experienced", "not-specified": "Experience not specified"}[classification["expType"]]
    field_label = "IT" if classification["field"] == "it" else "Non-IT"
    cat = classification["cat"]
    if classification["training"]:
        candidate = "Apprenticeship" if cat == "apprenticeship" else "Internship"
    else:
        candidate = candidate + " " + field_label
    status = str(job.get("status", "active"))
    pending = status == "active" and bool(job.get("_verification_pending"))
    status_label = "Verification pending" if pending else "Active" if status == "active" else "Expired / Closed"
    candidates = logo_candidates(job)
    favicon_url = candidates[0] if candidates else ""
    owner_logo = favicon_url.startswith("../assets/company-owner/")
    dataflair_logo = company.casefold() == "dataflair web services pvt ltd"
    if favicon_url:
        if owner_logo:
            mark = str((job.get("logo") or [company[:2] or "HD"])[0])[:3]
            color = str((job.get("logo") or ["HD", "#0b6fe8"])[1]) if len(job.get("logo") or []) > 1 else "#0b6fe8"
            logo_image = (f'<img src="{esc(favicon_url)}" alt="{esc(company)} logo" '
                          f'data-hd-employer-logo="1" data-mark="{esc(mark)}" data-color="{esc(color)}" '
                          f'onload="if(window.hdEnhanceLogo)window.hdEnhanceLogo(this)" '
                          f'class="hd-logo-art object-contain" style="{logo_zoom_style(company)}" '
                          + logo_onerror(job) + '>')
        else:
            # Restore original fit and markup for existing approved/cached logos.
            logo_image = (f'<img src="{esc(favicon_url)}" alt="{esc(company)} logo" '
                          f'class="w-[88%] h-[88%] object-contain" style="{logo_zoom_style(company)}" '
                          + logo_onerror(job) + '>')
    else:
        initials = esc(str((job.get("logo") or [company[:2]])[0])[:8])
        logo_image = f'<span class="font-black text-blue-700 text-xl">{initials}</span>'
    if owner_logo:
        summary_logo = (
            '<div class="hd-logo-summary hd-owner-logo w-14 h-14 rounded-xl border border-slate-200 flex items-center justify-center overflow-hidden">'
            + logo_image + '</div>'
        )
    else:
        summary_logo = (
            '<div class="' + ('hd-dataflair-logo ' if dataflair_logo else '') + 'w-14 h-14 rounded-xl border border-slate-200 bg-white flex items-center justify-center overflow-hidden">'
            + f'<img src="{esc(favicon_url)}" alt="{esc(company)} logo" class="w-[72%] h-[72%] object-contain" '
            + logo_onerror(job) + '></div>'
        )
    canonical = f"https://hdcareers.in/{str(job['page']).lstrip('/')}"
    meta_description = f"{heading} in {job.get('loc', '')}: eligibility, responsibilities and employer application link. Checked {job.get('verifiedDate', '')}."
    robots_meta = "index,follow,max-image-preview:large" if status == "active" else "noindex,follow"
    structured_data = job_posting_schema(job, canonical)
    breadcrumb = {"@context": "https://schema.org", "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "HD Careers", "item": "https://hdcareers.in/"},
            {"@type": "ListItem", "position": 2, "name": "Jobs", "item": "https://hdcareers.in/#jobs"},
            {"@type": "ListItem", "position": 3, "name": heading, "item": canonical}
        ]}
    structured_data += '<script type="application/ld+json">' + json.dumps(breadcrumb, ensure_ascii=False).replace("</", "<\\/") + '</script>'
    share_text = f"{company} - {role}\\n{job['loc']}"

    if status == "active":
        status_badge = ('<span class="bg-amber-400/20 border border-amber-200/30 px-3 py-1 rounded-full text-xs font-bold">Verification pending</span>' if pending else '<span class="bg-green-400/20 border border-green-200/20 px-3 py-1 rounded-full text-xs font-bold"><i class="fa-solid fa-circle-check mr-1"></i> Active</span>')
        hero_action = f'<a href="{esc(job["apply"])}" target="_blank" rel="noopener nofollow" data-hd-track="job_apply_click" class="flex-1 text-center bg-white text-[var(--primary)] font-extrabold px-5 py-3 rounded-xl hover:bg-blue-50">Official Apply <i class="fa-solid fa-arrow-up-right-from-square ml-1"></i></a>'
        status_notice = ('<div class="rounded-2xl bg-amber-50 border border-amber-200 p-4 text-sm text-amber-900"><strong>⚠️ Job may have expired — verify before applying.</strong> The latest automated check could not confirm availability. This does not establish that the employer has closed the job.</div>' if pending else f'<div class="rounded-2xl bg-emerald-50 border border-emerald-200 p-4 text-sm text-emerald-900"><strong>Verified active:</strong> HD Careers checked the official source on {esc(job["verifiedDate"])}. Availability can still change, so confirm once more before submitting.</div>')
        apply_section = (
            '<div class="card bg-white border border-blue-200 rounded-2xl p-5 sm:p-6 shadow-sm"><div class="flex items-start gap-3"><span class="w-11 h-11 rounded-xl bg-blue-50 text-[var(--primary)] flex items-center justify-center shrink-0"><i class="fa-solid fa-paper-plane"></i></span><div><h2 class="text-xl font-black">Ready to Apply?</h2><p class="text-sm text-slate-500 mt-1">Review the requirements above, check your resume match if useful, and continue only through the official employer page.</p></div></div>'
            f'<div class="mt-4 space-y-3 text-slate-600"><p>1. Open the official {esc(company)} application page using the button below.</p><p>2. Re-check the current eligibility, location and any deadline on the employer site.</p><p>3. Complete the application only on the official employer or authorized recruitment portal.</p></div>'
            f'<a href="{esc(job["apply"])}" target="_blank" rel="noopener nofollow" data-hd-track="job_apply_click" class="mt-5 inline-flex items-center justify-center bg-green-500 hover:bg-green-600 text-white font-extrabold px-6 py-3 rounded-xl">Continue to Official Website <i class="fa-solid fa-arrow-up-right-from-square ml-2"></i></a></div>'
        )
        sidebar_action = f'<a href="{esc(job["apply"])}" target="_blank" rel="noopener nofollow" data-hd-track="job_apply_click" class="mt-4 block text-center bg-[var(--primary)] hover:bg-[var(--primary2)] text-white font-extrabold py-3 rounded-xl">Apply on Official Site</a>'
    else:
        status_badge = '<span class="bg-red-400/20 border border-red-200/20 px-3 py-1 rounded-full text-xs font-bold"><i class="fa-solid fa-circle-xmark mr-1"></i> Expired</span>'
        hero_action = '<span class="flex-1 text-center bg-white/20 text-white font-extrabold px-5 py-3 rounded-xl cursor-not-allowed">Application Closed</span>'
        status_notice = f'<div class="rounded-2xl bg-red-50 border border-red-200 p-4 text-sm text-red-900"><strong>⚠️ Job may have expired — verify before applying.</strong> This listing is marked expired or closed on HD Careers and is not an active opening. The page remains available for reference; browse Latest Jobs for current opportunities.</div>'
        apply_section = '<div class="card bg-white border border-slate-200 rounded-2xl p-5 sm:p-6"><h2 class="text-xl font-black">Application Closed</h2><p class="mt-3 text-slate-600">This job is no longer treated as an active opening on HD Careers. Browse current jobs instead of relying on an old application link.</p><a href="../index.html#jobs" class="mt-5 inline-flex bg-[var(--primary)] text-white font-bold px-5 py-3 rounded-xl">Browse Latest Jobs</a></div>'
        sidebar_action = '<a href="../index.html#jobs" class="mt-4 block text-center bg-slate-900 text-white font-extrabold py-3 rounded-xl">Browse Active Jobs</a>'

    # Source-backed metadata only: do not invent qualifications, salary or a Live status.
    skill_names = [str(s).strip() for s in job.get("skills", []) if str(s).strip()]
    hero_keywords = []
    role_text = str(job["role"])
    if "risk management" in role_text.casefold():
        hero_keywords.append("Risk Management")
    for skill in skill_names:
        if skill.casefold() not in {s.casefold() for s in hero_keywords}:
            hero_keywords.append(skill)
        if len(hero_keywords) == 2:
            break
    hero_tags = "".join(
        '<span><i class="fa-solid ' + ("fa-chart-simple" if n == 0 else "fa-database") +
        '" aria-hidden="true"></i> ' + esc(label) + '</span>'
        for n, label in enumerate(hero_keywords)
    )
    hero_description = str(job.get("desc", "")).strip()
    hero_intro = re.split(r"(?<=[.!?])\s+", hero_description, maxsplit=1)[0]
    if len(hero_intro) > 250:
        hero_intro = hero_intro[:247].rsplit(" ", 1)[0] + "…"
    hero_status = ("RECHECK AVAILABILITY" if pending else
                   "VERIFIED SNAPSHOT" if status == "active" else "ARCHIVED JOB")
    hero_status_note = ("Availability unconfirmed" if pending else
                        "Live status may change" if status == "active" else
                        "Application marked closed")
    hero_apply_cta = (
        f'<a class="hdj3-primary" href="{esc(job["apply"])}" target="_blank" '
        'rel="noopener nofollow" data-hd-track="job_apply_click">'
        'Official Apply <i class="fa-solid fa-arrow-up-right-from-square" aria-hidden="true"></i></a>'
        if status == "active" else
        '<a class="hdj3-primary" href="../index.html#jobs">Browse Active Jobs</a>'
    )

    who_text = str(job.get("who", "")).strip()
    generic_who = "review the official requirements and apply if" in who_text.casefold()
    who_section = (
        '<div class="card bg-white border border-slate-200 rounded-2xl p-5 sm:p-6">'
        '<h2 class="text-xl font-black"><i class="fa-solid fa-user-check text-[var(--primary)] mr-2"></i>Who Should Apply?</h2>'
        f'<p class="mt-4 text-slate-600 leading-relaxed">{esc(who_text)}</p></div>'
        if who_text and not generic_who else ""
    )

    values = {
        "page_title": esc(page_title),
        "meta_description": esc(meta_description),
        "canonical": esc(canonical),
        "robots_meta": esc(robots_meta),
        "structured_data": structured_data,
        "breadcrumb": esc(CAT_BREADCRUMB[cat]),
        "breadcrumb_job": esc(f"{company} {job['roleTag']}"),
        "favicon_url": favicon_url,
        "logo_image": logo_image,
        "summary_logo": summary_logo,
        "hero_logo_class": "hd-owner-logo" if owner_logo else ("hd-dataflair-logo" if dataflair_logo else ""),
        "company": esc(company),
        "logo_onerror": logo_onerror(job),
        "cat_icon": CAT_ICON[cat],
        "cat_label": esc(CAT_LABEL[cat]),
        "candidate": candidate,
        "status_badge": status_badge,
        "status_label": status_label,
        "salary": esc(job["salary"]),
        "heading": esc(heading),
        "hero_role": esc(role.replace(" - ", " — ")),
        "hero_experience": esc(f"{candidate} · {job['expYears']}"),
        "hero_intro": esc(hero_intro),
        "hero_tags": hero_tags,
        "hero_status": hero_status,
        "hero_status_class": "hdj3-pending" if pending else "hdj3-closed" if status != "active" else "",
        "hero_status_note": hero_status_note,
        "hero_apply_cta": hero_apply_cta,
        "loc": esc(job["loc"]),
        "work_mode": esc(job["workMode"]),
        "batch": esc(job["batch"]),
        "date": esc(job["date"]),
        "verified_date": esc(job["verifiedDate"]),
        "apply": esc(job["apply"]),
        "desc": esc(job["desc"]),
        "role_tag": esc(job["roleTag"]),
        "exp_years": esc(job["expYears"]),
        "elig": esc(job["elig"]),
        "skills": render_skills(job["skills"]),
        "who": esc(job["who"]),
        "who_section": who_section,
        "responsibilities": render_responsibilities(job["resp"]),
        "job_content_sections": render_job_schema_details(job, canonical) + render_job_content_sections(job, jobs),
        "role_evidence": render_role_evidence(job),
        "source_name": esc(job["sourceName"]),
        "hero_action": hero_action,
        "status_notice": status_notice,
        "apply_section": apply_section,
        "sidebar_action": sidebar_action,
        "related_jobs": render_related_jobs(job, jobs),
        "match_profile": json.dumps({
            "company": company,
            "role": str(job["roleTag"]),
            "experience": str(job["expYears"]),
            "education": str(job["batch"]),
            "eligibility": str(job["elig"]),
            "description": str(job["desc"]),
            "skills": [str(x) for x in job["skills"]],
            "responsibilities": [str(x) for x in job["resp"]],
        }, ensure_ascii=False),
        "sample_resume": json.dumps(
            (
                f"{job['roleTag']} professional with "
                + (str(job['expYears']) if job['expType'] == 'experienced' else "entry-level project experience")
                + ". Skills: " + ", ".join(str(x) for x in job["skills"][:max(2, min(4, len(job["skills"])-1))])
                + ". Education: " + str(job["batch"])
                + ". Worked on projects related to " + ", ".join(str(x) for x in job["resp"][:2]) + "."
            ),
            ensure_ascii=False,
        ),
        "share_title": json.dumps(page_title, ensure_ascii=False),
        "share_text": json.dumps(share_text, ensure_ascii=False),
    }

    return _company_logo_og_meta(job, PAGE_TEMPLATE.substitute(values))


def find_jobs_array_end(source: str, open_index: int) -> int:
    """Find the closing bracket, ignoring string contents and JS comments."""
    if source[open_index:open_index+1] != "[":
        raise SystemExit("Homepage JOBS array opening bracket not found")
    depth = 0
    quote = None
    escaped = False
    comment = None
    i = open_index
    while i < len(source):
        char = source[i]
        nxt = source[i+1] if i+1 < len(source) else ""
        if comment == "line":
            if char == "\n":
                comment = None
        elif comment == "block":
            if char == "*" and nxt == "/":
                comment = None
                i += 1
        elif quote:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == quote:
                quote = None
        elif char == "/" and nxt in ("/", "*"):
            comment = "line" if nxt == "/" else "block"
            i += 1
        elif char in ('"', "'", chr(96)):
            quote = char
        elif char == "[":
            depth += 1
        elif char == "]":
            depth -= 1
            if depth == 0:
                end = i + 1
                if not re.search(r"\bconst\s+CATS\s*=", source[end:end+800]):
                    raise SystemExit("Homepage JOBS array is not followed by const CATS")
                return end
            if depth < 0:
                break
        i += 1
    raise SystemExit("Could not find the end of the JOBS array in index.html")


def update_index(jobs: list[dict], dry_run: bool) -> bool:
    source = INDEX_FILE.read_text(encoding="utf-8")
    source = source.replace('</script>\\n</head>', '</script>\n</head>')
    source = re.sub(r"const APPROVED_COMPANY_LOGOS=\{[^\n]*\};", "const APPROVED_COMPANY_LOGOS=" + json.dumps(APPROVED_COMPANY_LOGOS, ensure_ascii=False, separators=(",", ":")) + ";", source, count=1)
    start_marker = "const JOBS = ["
    start = source.find(start_marker)
    if start == -1:
        raise SystemExit("Could not find 'const JOBS = [' in index.html")

    # Formatting around the JOBS array is independent of its payload.
    end = find_jobs_array_end(source, start + len(start_marker) - 1)

    # Normalize homepage classification at generation time, including historical roles.
    # Preserve the verified source records; only public display metadata is updated.
    active_jobs = [dict(job, **{key: value for key, value in classified(job).items()
                               if key in ("cat", "field", "expType")})
                   for job in jobs if job.get("status") == "active"]
    # Keep only card/search/modal fields in the homepage payload; full verified
    # job records stay in data/jobs.json and detailed job pages.
    public_fields = ("id", "company", "role", "roleTag", "loc", "locationFilter",
                     "batch", "cat", "field", "categories", "expType", "expYears", "date", "verifiedDate",
                     "publishedAt", "manualPublishRequestedAt", "manualLiveVerifiedAt", "browserVerifiedAt",
                     "desc", "elig", "resp", "skills", "apply", "page", "salary",
                     "status", "domain", "logo", "logoPath", "logoSourceDomain",
                     "careerIconUrl", "_verification_pending")
    jobs_json = "[\n" + ",\n".join(
        json.dumps({key: job[key] for key in public_fields if key in job},
                   ensure_ascii=False, separators=(",", ":"))
        for job in active_jobs
    ) + "\n]"
    replacement = "const JOBS = " + jobs_json
    updated = source[:start] + replacement + source[end:]
    # Real HTML job links remain discoverable when the interactive JavaScript UI fails.
    link_rows = "".join(
        '<li class="rounded-lg border border-slate-200 p-3">'
        + '<a class="font-bold text-blue-700 hover:underline" href="/' + esc(job["page"]) + '">'
        + esc(job["company"]) + ' — ' + esc(job["role"]) + '</a>'
        + '<p class="text-xs text-slate-500 mt-1">' + esc(job["loc"]) + '</p></li>'
        for job in active_jobs[:12]
    )
    fallback = ('<!-- HD-STATIC-JOBS-START -->\n'
        '<nav id="jobFallback" aria-label="Latest job links" class="mt-4 rounded-2xl border border-slate-200 bg-white p-5">'
        '<h3 class="font-bold text-slate-900">Recently listed jobs</h3>'
        '<p class="text-sm text-slate-500 mt-2">Official-source job summaries on HD Careers. These links also work without interactive search.</p>'
        '<ul class="mt-4 grid sm:grid-cols-2 gap-3">' + link_rows + '</ul></nav>\n'
        '<!-- HD-STATIC-JOBS-END -->')
    pattern = r"<!-- HD-STATIC-JOBS-START -->.*?<!-- HD-STATIC-JOBS-END -->"
    if not re.search(pattern, updated, flags=re.S):
        raise SystemExit("Static homepage job link marker is missing")
    updated = re.sub(pattern, lambda _: fallback, updated, count=1, flags=re.S)
    # Remove legacy featured-job SEO grids. The interactive Jobs section already
    # exposes the listings; repeated static grids clutter the homepage.
    featured_pattern = r'<section id="featured-job-links-seo".*?</section>\s*'
    updated = re.sub(featured_pattern, "", updated, flags=re.S)
    # Embed verified city markers into generated HTML. This avoids CDN, blocked JSON routes,
    # authentication/caching failures and blank previews; refreshed on each publishing run.
    map_json = json.dumps({"cityPins": build_public_insights(jobs)["cityPins"]},
                          ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    map_tag = '<script type="application/json" id="hd-map-data">' + map_json + '</script>'
    map_pattern = r'<script type="application/json" id="hd-map-data">.*?</script>'
    if re.search(map_pattern, updated, flags=re.S):
        updated = re.sub(map_pattern, lambda _: map_tag, updated, count=1, flags=re.S)
    else:
        updated = updated.replace("</body>", map_tag + "\n</body>", 1)

    if updated == source:
        return False

    if not dry_run:
        INDEX_FILE.write_text(updated, encoding="utf-8")
    return True


def write_job_pages(jobs: list[dict], dry_run: bool) -> tuple[int, int, int]:
    created = 0
    changed = 0
    deleted = 0
    expected = {str(job["page"]) for job in jobs}

    jobs_dir = ROOT / "jobs"
    if jobs_dir.exists():
        for target in jobs_dir.glob("*.html"):
            rel = target.relative_to(ROOT).as_posix()
            if rel not in expected:
                deleted += 1
                if not dry_run:
                    target.unlink()

    for job in jobs:
        target = ROOT / job["page"]
        output = render_job_page(job, jobs)

        if not target.exists():
            created += 1
            if not dry_run:
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(output, encoding="utf-8")
            continue

        current = target.read_text(encoding="utf-8")
        if current != output:
            changed += 1
            if not dry_run:
                target.write_text(output, encoding="utf-8")

    return created, changed, deleted


def _snapshot_date(active_jobs: list[dict]) -> str:
    dates = []
    for job in active_jobs:
        raw = str(job.get("verifiedDate", "")).strip()
        for fmt in ("%d %b %Y", "%d %B %Y", "%Y-%m-%d"):
            try:
                dates.append(datetime.strptime(raw, fmt))
                break
            except ValueError:
                pass
    return max(dates).strftime("%-d %B %Y") if dates else "Current snapshot"


def _rank_rows(counter: Counter, limit: int = 8) -> str:
    rows = counter.most_common(limit)
    peak = rows[0][1] if rows else 1
    return "".join(
        f'<div class="rank"><div class="rank-label">{esc(label)}</div>'
        f'<div class="bar"><i style="width:{max(8, round(value / peak * 100))}%"></i></div>'
        f'<div class="rank-value">{value}</div></div>'
        for label, value in rows
    )


def render_editorial_insights(jobs: list[dict], prefix: str = "") -> str:
    """Evidence-led interpretation of the current HD Careers sample, rendered without JS."""
    active = [j for j in jobs if j.get("status") == "active"]
    if not active:
        return ""
    employers = Counter(str(j.get("company") or "").strip() for j in active if j.get("company"))
    skills = Counter(str(x).strip() for j in active for x in j.get("skills", []) if str(x).strip())
    mapped = build_public_insights(jobs).get("cityPins", [])
    fresher = sum(j.get("expType") == "fresher" for j in active)
    company_name, company_count = employers.most_common(1)[0] if employers else ("None", 0)
    skill_name, skill_count = skills.most_common(1)[0] if skills else ("None stated", 0)
    mapped_total = sum(int(p["count"]) for p in mapped)
    top_city = mapped[0] if mapped else None
    fresher_pct = round(100 * fresher / len(active))
    city_insight = (
        f'{esc(top_city["city"])} accounts for <strong>{top_city["count"]} of {mapped_total}</strong> '
        'active single-city listings in this sample. Multi-city and remote roles are not assigned a guessed city.'
        if top_city and mapped_total else
        'No single-city location breakdown is available for the current sample.'
    )
    return f"""
<section class="hi-card hi-shown" aria-labelledby="hiEditorialTitle">
  <h2 id="hiEditorialTitle">What the current listings actually show</h2>
  <p class="hi-sub">HD Careers editorial interpretation of its own actively listed roles, based on employer-linked records. These are listing counts, not vacancy estimates or national hiring statistics.</p>
  <div class="hi-grid equal">
    <div><h3>Who can use this sample?</h3>
      <p>Of <strong>{len(active)}</strong> active listings, <strong>{fresher}</strong> ({fresher_pct}%) are tagged fresher or early-career based on recorded eligibility. This is a navigation aid, not a claim that every graduate qualifies; check each employer's requirements.</p>
      <p>We use a separate "experience not specified" tag where a firm requirement could not be confirmed.</p></div>
    <div><h3>What skill terms appear?</h3>
      <p><strong>{esc(skill_name)}</strong> appears in <strong>{skill_count}</strong> active listing records. A mention reflects our recorded source information, not the strength or level of skill the employer expects.</p>
      <p>Compare each job's required qualifications before deciding what to learn or add to your resume.</p></div>
    <div><h3>Where are these roles concentrated?</h3>
      <p>{city_insight}</p>
      <p>The most frequently represented employer in this database is <strong>{esc(company_name)}</strong> with <strong>{company_count}</strong> listings. This count does not measure total employer hiring.</p></div>
  </div>
  <p class="hi-caption"><strong>Method:</strong> We count one currently Active HD Careers record per listing; skill phrases are counted from stored job fields, and locations only when they can be mapped unambiguously. Records can change after re-verification, closure or an editorial correction. <a href="{prefix}editorial-policy.html">Read the verification policy.</a></p>
</section>
"""


def render_insights_page(jobs: list[dict], detailed: bool = False) -> str:
    premium = ROOT / "assets" / "premium-insights-template.html"
    if premium.exists():
        active_jobs = [job for job in jobs if job.get("status") == "active"]
        prefix = "../" if detailed else ""
        title = "Weekly Hiring Insights" if detailed else "Hiring Insights"
        canonical = "https://hdcareers.in/insights/weekly-hiring-insights.html" if detailed else "https://hdcareers.in/insights.html"
        introduction = "A detailed breakdown of our active job listings." if detailed else "Data-driven hiring insights for candidates and recruiters."
        return (premium.read_text(encoding="utf-8")
                .replace("{{TITLE}}", title)
                .replace("{{CANONICAL}}", canonical)
                .replace("{{INTRO}}", introduction)
                .replace("{{SNAPSHOT}}", _snapshot_date(active_jobs))
                .replace("{{EDITORIAL_INSIGHTS}}", render_editorial_insights(jobs, prefix))
                .replace("{{MAP_DATA}}", json.dumps({"cityPins": build_public_insights(jobs)["cityPins"]}, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c"))
                .replace("{{PREFIX}}", prefix))
    active = [job for job in jobs if job.get("status") == "active"]
    companies = Counter(str(job.get("company", "")).strip() for job in active if str(job.get("company", "")).strip())
    def insight_location(raw):
        label = str(raw or "Other").strip()
        if "/" in label or " or " in label.casefold() or " - " in label:
            return label
        city = label.split(",", 1)[0].strip().casefold()
        return {"bengaluru": "Bengaluru", "bangalore": "Bengaluru",
                "mumbai": "Mumbai", "hyderabad": "Hyderabad"}.get(city, label)

    locations = Counter(insight_location(job.get("locationFilter") or job.get("loc") or "Other") for job in active)
    skills = Counter(
        str(skill).strip()
        for job in active
        for skill in job.get("skills", [])
        if str(skill).strip()
    )
    categories = Counter()
    for job in active:
        cats = job.get("categories") if isinstance(job.get("categories"), list) else []
        if not cats and job.get("cat"):
            cats = [job.get("cat")]
        for cat in cats:
            label = CAT_LABEL.get(str(cat), str(cat).replace("-", " ").title())
            categories[label] += 1

    fresher = sum(1 for job in active if job.get("expType") == "fresher")
    experienced = sum(1 for job in active if job.get("expType") == "experienced")
    govt = sum(1 for job in active if "govt" in (job.get("categories") or []) or job.get("cat") == "govt")
    snapshot = _snapshot_date(active)
    prefix = "../" if detailed else ""
    canonical = "https://hdcareers.in/insights/weekly-hiring-insights.html" if detailed else "https://hdcareers.in/insights.html"
    title = "HD Careers Weekly Hiring Insights" if detailed else "HD Careers Hiring Insights"
    subtitle = (
        "A detailed snapshot calculated from the active listings in the HD Careers database."
        if detailed else
        "Original analysis calculated from active HD Careers job listings. Counts describe our current database, not the entire employment market."
    )
    top_company = companies.most_common(1)[0][0] if companies else "Not enough data"
    top_location = locations.most_common(1)[0][0] if locations else "Not enough data"
    top_skill = skills.most_common(1)[0][0] if skills else "Not enough data"

    extra = ""
    if detailed:
        extra = f'''
<section class="section">
<div class="grid cols-2">
<div class="card"><h2 class="section-title">What this snapshot says</h2>
<p class="section-copy">Within the active HD Careers database, the most frequently represented employer is <strong>{esc(top_company)}</strong>, the most common location tag is <strong>{esc(top_location)}</strong>, and the most frequently listed skill phrase is <strong>{esc(top_skill)}</strong>. These observations can change as jobs are added or expire.</p>
<p class="section-copy">Fresher-tagged listings: <strong>{fresher}</strong>. Experienced listings: <strong>{experienced}</strong>. Government-tagged listings: <strong>{govt}</strong>.</p></div>
<div class="note good"><strong>Methodology</strong><br>Only jobs currently marked active are counted. Company names, locations, categories and skill phrases come from the structured HD Careers job records. We do not estimate national hiring volume from this sample and we do not treat a listing count as the number of vacancies.</div>
</div>
</section>
<section class="section">
<h2 class="section-title">How candidates can use this</h2>
<div class="grid cols-3">
<div class="card resource-card"><h3>Choose what to learn</h3><p>Repeated skill phrases can help you identify technologies worth researching, but only add a skill to your resume when you genuinely have evidence for it.</p></div>
<div class="card resource-card"><h3>Compare locations</h3><p>Location counts show where our current active listings are concentrated. They are useful for browsing, not as a claim about the whole job market.</p></div>
<div class="card resource-card"><h3>Find related jobs</h3><p>Use the categories and employer patterns as a starting point, then verify each role on its official application source.</p></div>
</div>
</section>'''

    link_block = (
        '<a href="../career-resources.html" class="badge">Career Resources</a>'
        if detailed else
        '<a href="insights/weekly-hiring-insights.html" class="badge">Open detailed weekly snapshot →</a>'
    )

    return f'''<!DOCTYPE html>
<html lang="en"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)} | HD Careers</title>
<meta name="description" content="Data-driven hiring insights calculated from active HD Careers job listings, including employers, locations, skills and categories.">
<meta name="robots" content="index,follow"><link rel="canonical" href="{canonical}">
<link rel="icon" href="{prefix}assets/hd-careers-icon-64.png"><link rel="stylesheet" href="{prefix}assets/editorial.css"><link rel="stylesheet" href="{prefix}assets/public-header.css"><script defer src="{prefix}assets/public-header.js"></script><script defer src="{prefix}assets/analytics.js"></script><script defer src="{prefix}assets/insights-live.js"></script>
<script type="application/ld+json">{json.dumps({"@context":"https://schema.org","@type":"Article","headline":title,"author":{"@type":"Organization","name":"HD Careers"},"publisher":{"@type":"Organization","name":"HD Careers"},"dateModified":snapshot,"mainEntityOfPage":canonical}, ensure_ascii=False)}</script>
</head><body>
<header class="site-header"><div class="wrap nav"><a class="brand" href="{prefix}index.html"><img src="{prefix}assets/hd-careers-logo-small.webp" alt="HD Careers" width="112" height="94"><span><strong>HD Careers</strong><span>Jobs • Insights • Career resources</span></span></a><nav class="nav-links"><a href="{prefix}index.html">Jobs</a><a class="active" href="{prefix}insights.html">Insights</a><a href="{prefix}career-resources.html">Career Resources</a><a href="{prefix}editorial-policy.html">Verification Policy</a><a href="{prefix}about.html">About</a><a href="{prefix}contact.html">Contact</a></nav></div></header>
<section class="hero"><div class="wrap"><div class="eyebrow">HD Careers own-data analysis</div><h1>{esc(title)}</h1><p>{esc(subtitle)}</p><p style="font-size:12px;margin-top:15px;color:#93c5fd">Snapshot based on listings verified through {esc(snapshot)}.</p></div></section>
<main class="wrap section">
<div class="grid cols-4">
<div class="card metric"><span>Active listings</span><strong>{len(active)}</strong><p>Jobs currently marked active in our database.</p></div>
<div class="card metric"><span>Employers</span><strong>{len(companies)}</strong><p>Unique employer names represented by active listings.</p></div>
<div class="card metric"><span>Fresher listings</span><strong>{fresher}</strong><p>Active jobs tagged as fresher opportunities.</p></div>
<div class="card metric"><span>Experienced listings</span><strong>{experienced}</strong><p>Active jobs tagged as experienced opportunities.</p></div>
</div>
<section class="section grid cols-3">
<div class="card"><h2 class="section-title">Most-mentioned skills</h2><p class="section-copy">Exact skill phrases appearing across active listings.</p>{_rank_rows(skills)}</div>
<div class="card"><h2 class="section-title">Top location tags</h2><p class="section-copy">City names normalized for these statistics; multi-location tags kept separate.</p>{_rank_rows(locations)}</div>
<div class="card"><h2 class="section-title">Listing categories</h2><p class="section-copy">A job can belong to more than one category.</p>{_rank_rows(categories)}</div>
</section>
<div class="note"><strong>Important:</strong> this is an analysis of the HD Careers database, not a survey of the entire Indian or global labour market. Counts change as jobs are published, expire or are corrected.</div>
<div style="margin-top:18px">{link_block}</div>
{extra}
<section class="section"><div class="grid cols-2"><div class="card resource-card"><span class="badge">Transparency</span><h3>How HD Careers verifies jobs</h3><p>See how source links, extraction, validation, expiry checks and corrections are handled.</p><a href="{prefix}editorial-policy.html">Read the policy →</a></div><div class="card resource-card"><span class="badge">Job safety</span><h3>How to check if a job is genuine</h3><p>Use our six-step verification checklist before sharing personal information or applying.</p><a href="{prefix}resources/how-to-check-job-genuine.html">Read the guide →</a></div></div></section>
</main>
<footer class="footer"><div class="wrap"><div class="footer-links"><a href="{prefix}index.html">Jobs</a><a href="{prefix}career-resources.html">Career Resources</a><a href="{prefix}editorial-policy.html">Verification Policy</a><a href="{prefix}privacy-policy.html">Privacy</a><a href="{prefix}contact.html">Contact</a></div><small>© 2026 HD Careers. Insights are derived from our current listing database and should not be interpreted as complete market statistics.</small></div></footer>
</body></html>'''


def build_public_insights(jobs: list[dict]) -> dict:
    """Small public, non-sensitive dashboard dataset regenerated on every job-data publish."""
    active = [job for job in jobs if job.get("status") == "active"]
    locations = Counter()
    for job in active:
        label = str(job.get("locationFilter") or job.get("loc") or "Other").strip()
        if "/" not in label and " or " not in label.casefold() and " - " not in label:
            city = label.split(",", 1)[0].strip().casefold()
            label = {"bengaluru": "Bengaluru", "bangalore": "Bengaluru",
                     "mumbai": "Mumbai", "hyderabad": "Hyderabad"}.get(city, label)
        locations[label] += 1
    employers = Counter(str(j.get("company", "")).strip() for j in active if str(j.get("company", "")).strip())
    skills = Counter(str(skill).strip() for j in active for skill in j.get("skills", []) if str(skill).strip())
    categories = Counter(str(j.get("cat") or "Other") for j in active)
    verified = Counter()
    for j in active:
        try:
            day = datetime.strptime(str(j.get("verifiedDate", "")).strip(), "%d %b %Y")
            verified[day.strftime("%Y-%m-%d")] += 1
        except ValueError:
            continue
    # Map markers represent only unambiguous, city-specific Active job listings.
    # Multi-city, statewide and unspecified locations are not assigned guessed pins.
    city_geo = {
        "Bengaluru": (12.9716, 77.5946, ("bengaluru", "bangalore")),
        "Mumbai": (19.0760, 72.8777, ("mumbai",)),
        "Hyderabad": (17.3850, 78.4867, ("hyderabad",)),
        "Chennai": (13.0827, 80.2707, ("chennai",)),
        "Delhi": (28.6139, 77.2090, ("new delhi", "delhi")),
        "Gurugram": (28.4595, 77.0266, ("gurugram", "gurgaon")),
        "Noida": (28.5355, 77.3910, ("noida",)),
        "Pune": (18.5204, 73.8567, ("pune",)),
        "Kolkata": (22.5726, 88.3639, ("kolkata",)),
        "Madurai": (9.9252, 78.1198, ("madurai",)),
        "Indore": (22.7196, 75.8577, ("indore",)),
        "Ahmedabad": (23.0225, 72.5714, ("ahmedabad",)),
        "Jaipur": (26.9124, 75.7873, ("jaipur",)),
        "Kochi": (9.9312, 76.2673, ("kochi",)),
        "Nagpur": (21.1458, 79.0882, ("nagpur",)),
        "Mohali": (30.7046, 76.7179, ("mohali",)),
        "Saharanpur": (29.9680, 77.5510, ("saharanpur",)),
        "Navi Mumbai": (19.0330, 73.0297, ("navi mumbai",)),
    }
    city_counts = Counter()
    for job in active:
        loc = str(job.get("locationFilter") or job.get("loc") or "").casefold().strip()
        if not loc or "/" in loc or " or " in loc or "preferred location" in loc or "multiple location" in loc or "india -" in loc:
            continue
        # Avoid double-mapping Navi Mumbai as Mumbai.
        if "navi mumbai" in loc:
            city_counts["Navi Mumbai"] += 1
            continue
        found = [name for name, (_, _, aliases) in city_geo.items()
                 if name != "Navi Mumbai" and any(re.search(r"(?<![a-z])" + re.escape(alias) + r"(?![a-z])", loc)
                 for alias in aliases)]
        if len(found) == 1:
            city_counts[found[0]] += 1
    city_pins = [
        {"city": city, "lat": city_geo[city][0], "lng": city_geo[city][1], "count": count}
        for city, count in city_counts.most_common()
    ]
    curated_logos = {}
    logo_path = ROOT / "data" / "company-logos.json"
    if logo_path.exists():
        try:
            curated_logos = json.loads(logo_path.read_text(encoding="utf-8"))
        except (ValueError, OSError):
            curated_logos = {}
    def company_logo_for(name):
        icon = APPROVED_COMPANY_LOGOS.get(name.lower(), "")
        if not icon:
            icon = str((curated_logos.get(name) or {}).get("localPath") or "")
        return icon if icon.startswith("assets/") and ".." not in icon else ""
    return {
        "verifiedThrough": _snapshot_date(active),
        "active": len(active),
        "employers": len(employers),
        "freshers": sum(j.get("expType") == "fresher" for j in active),
        "experienced": sum(j.get("expType") == "experienced" for j in active),
        "locations": [{"label": k, "count": v} for k, v in city_counts.most_common(8)],
        "cityPins": city_pins,
        "topCompanies": [{"name": k, "count": v, "logo": company_logo_for(k)} for k, v in employers.most_common(12)],
        "topSkills": [{"label": k, "count": v} for k, v in skills.most_common(14)],
        "categories": [{"label": k, "count": v} for k, v in categories.most_common()],
        "verificationDaily": [{"date": k, "count": v} for k, v in sorted(verified.items())]
    }


def write_insights_files(jobs: list[dict], dry_run: bool) -> int:
    changed = 0
    targets = [
        (ROOT / "insights.html", render_insights_page(jobs, detailed=False)),
        (ROOT / "insights" / "weekly-hiring-insights.html", render_insights_page(jobs, detailed=True)),
        (ROOT / "data" / "insights-summary.json", json.dumps(build_public_insights(jobs), ensure_ascii=False, indent=2) + "\n"),
    ]
    for path, content in targets:
        current = path.read_text(encoding="utf-8") if path.exists() else ""
        if current != content:
            changed += 1
            if not dry_run:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(content, encoding="utf-8")
    return changed


def write_support_files(jobs: list[dict], dry_run: bool) -> int:
    changed = 0
    urls = [
        "https://hdcareers.in/",
        "https://hdcareers.in/about.html",
        "https://hdcareers.in/contact.html",
        "https://hdcareers.in/privacy-policy.html",
        "https://hdcareers.in/terms.html",
        "https://hdcareers.in/disclaimer.html",
        "https://hdcareers.in/insights.html",
        "https://hdcareers.in/insights/weekly-hiring-insights.html",
        "https://hdcareers.in/career-resources.html",
        "https://hdcareers.in/editorial-policy.html",
        "https://hdcareers.in/resources/how-to-check-job-genuine.html",
        "https://hdcareers.in/resources/job-scam-red-flags.html",
        "https://hdcareers.in/resources/how-to-find-official-careers-page.html",
        "https://hdcareers.in/resources/resume-matcher-methodology.html",
        "https://hdcareers.in/resources/online-assessment-preparation.html",
        "https://hdcareers.in/resources/resume-tips-for-freshers.html",
        "https://hdcareers.in/resources/job-application-checklist.html",
        "https://hdcareers.in/resources/how-to-check-if-a-job-is-still-open.html",
    ]
    active_jobs = [job for job in jobs if job.get("status") == "active"]
    sitemap_rows = [f"  <url><loc>{html.escape(url)}</loc></url>\n" for url in urls]
    for job in active_jobs:
        url = f"https://hdcareers.in/{job['page']}"
        lastmod = schema_date(str(job.get("verifiedDate", ""))) or schema_date(str(job.get("date", "")))
        lastmod_xml = f"<lastmod>{html.escape(lastmod)}</lastmod>" if lastmod else ""
        sitemap_rows.append(f"  <url><loc>{html.escape(url)}</loc>{lastmod_xml}</url>\n")
    sitemap = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "".join(sitemap_rows) + "</urlset>\n"
    robots = "User-agent: *\nAllow: /\nDisallow: /admin/\nDisallow: /api/\n\nSitemap: https://hdcareers.in/sitemap.xml\n"

    for path, content in [(ROOT / "sitemap.xml", sitemap), (ROOT / "robots.txt", robots)]:
        current = path.read_text(encoding="utf-8") if path.exists() else ""
        if current != content:
            changed += 1
            if not dry_run:
                path.write_text(content, encoding="utf-8")
    return changed


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate HD Careers homepage data, job pages, sitemap and robots files from data/jobs.json."
    )
    parser.add_argument("--dry-run", action="store_true", help="Show what would change without writing files.")
    args = parser.parse_args()

    jobs = load_jobs()
    annotate_latest_availability(jobs)
    index_changed = update_index(jobs, args.dry_run)
    created, changed, deleted = write_job_pages(jobs, args.dry_run)
    insights_changed = write_insights_files(jobs, args.dry_run)
    support_changed = write_support_files(jobs, args.dry_run)

    # Render meaningful initial content even with JavaScript disabled.
    from scripts.adsense_readiness import pre_render_site
    snapshot_changed = pre_render_site(jobs, args.dry_run)

    # Keep Google's AdSense site-connection code on every published public page.
    from scripts.adsense_install import install as install_adsense
    adsense_changed = install_adsense(args.dry_run)

    mode = "DRY RUN" if args.dry_run else "DONE"
    active = sum(1 for job in jobs if job.get("status") == "active")
    expired = len(jobs) - active
    print(f"[{mode}] {len(jobs)} jobs loaded ({active} active, {expired} expired)")
    print(f"index.html: {'would update' if args.dry_run and index_changed else 'updated' if index_changed else 'no change'}")
    print(f"job pages: {created} new, {changed} updated, {deleted} removed")
    print(f"insights pages: {insights_changed} changed")
    print(f"support files: {support_changed} changed")
    print(f"crawler-ready static snapshots: {snapshot_changed} changed")
    print(f"AdSense verification: {len(adsense_changed)} public HTML pages tagged")

    if not args.dry_run:
        print("Run: python3 generate.py")


if __name__ == "__main__":
    main()
