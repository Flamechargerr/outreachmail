#!/usr/bin/env python3
"""
Consolidate web_search results (copied from the conversation) into a single CSV of recruiter leads.

Usage:
    python consolidate_searches.py

This script contains all the search results gathered from the matrix MCP web_search
tool. It parses them, dedupes by LinkedIn username, and writes a clean CSV.

Output: data/leads/all_recruiters.csv
"""
from __future__ import annotations
import csv
import json
import re
from pathlib import Path

OUT_DIR = Path(__file__).parent / "data"
OUT_CSV = OUT_DIR / "leads" / "all_recruiters.csv"

LINKEDIN_RE = re.compile(r"https?://(?:www\.)?linkedin\.com/in/([a-zA-Z0-9\-_%]+)/?", re.IGNORECASE)
NAME_RE = re.compile(r"\*\*([^*]+)\*\*")


# ──────────────── ALL SEARCH RESULTS INLINE ────────────────
# Format: (query_text, response_json_dict)
# Inlined from the matrix web_search MCP calls.

SEARCHES: list[tuple[str, dict]] = [
    # ── Big Tech (priority) ──
    ("google_recruiter", {"results": [
        {"link": "https://www.linkedin.com/in/tariah-j-a64513a8", "content": "**Tariah J**\n**Outreach Program Manager**\n**PhD Recruiter at Google**\nAtlanta, Georgia, United States\n1222 followers · 500+ connections\n### Experience\n- **Outreach Program Manager**\n**Google**\nSeptember 2025 - Present\nAtlanta, Georgia, United States\nBungee (Short Term Assignment)\n- **Senior Recruit**"},
        {"link": "https://www.linkedin.com/in/sonia-aswani-a923a523", "content": "**Sonia Aswani**\n**Senior Staffing Lead - Google Cloud Platform**\n**Senior Staffing Lead @ Google | Talent Acquisition, Recruiting**\nHyderabad, Telangana, India\n37718 followers · 500+ connections\n- **Senior Staffing Lead - Google Cloud Platform**\n**Google**\nApril 2020 - Present"},
        {"link": "https://www.linkedin.com/in/emily-albino-81870814", "content": "**Emily Albino**\n**Recruiter, Early Career SWE**\n**Recruiter, Early Career SWE at Google**\nAustin, Texas Metropolitan Area United States"},
        {"link": "https://www.linkedin.com/in/tomwoolnough", "content": "**Tom Woolnough**\n**Recruiting Manager**\n**Recruiting at Google**\nSan Francisco, California, United States"},
        {"link": "https://www.linkedin.com/in/ericbarradas", "content": "**Eric Barradas**\n**Executive Talent - Google YouTube**\n**Talent Acquisition Leader - Executive Talent, Google/YouTube**\nSan Francisco Bay Area United States\n33102 followers · 500+ connections\nEmail me directly at ebarradas@google.com"},
        {"link": "https://www.linkedin.com/in/fangamanda", "content": "**Amanda Fang**\n**Recruiter**\n**Technical Hiring | Recruiter at Google**\nXinyi District, Taipei City, Taiwan"},
        {"link": "https://www.linkedin.com/in/ccain", "content": "**Christina Cain**\n**Recruiting Manager**\n**Recruiting Manager at Google**\nBoulder, Colorado, United States"},
        {"link": "https://www.linkedin.com/in/yareli-hernandez", "content": "**Yareli H**\n**Job Architecture Program Manager**\n**People Operations at Google**\nAustin, Texas, United States"},
        {"link": "https://www.linkedin.com/in/danielcotterell", "content": "**Daniel Cotterell**\n**Recruiting Manager - UX, T PgM & SWE**\n**Recruitment Manager @ Google - Corporate Functions**\nGreater Cheltenham Area United Kingdom"},
        {"link": "https://www.linkedin.com/in/jmartling", "content": "**Jennifer Anderson**\n**Recruiter**\n**Recruiter at Google**\nSan Francisco Bay Area United States"},
        {"link": "https://www.linkedin.com/in/courtney-davidson-06471ab8", "content": "**Courtney Davidson**\n**Recruiter**\n**Technical Recruiter at Google**\nLos Angeles Metropolitan Area United States"},
        {"link": "https://www.linkedin.com/in/ericpolkow", "content": "**Eric Polkow**\n**Head Of Tech Talent**\n**Talent @ Quince**\nAustin, Texas, United States\nBuilt Google's first early-career tech sourcing team"},
        {"link": "https://www.linkedin.com/in/timothy-cooper-450671215", "content": "**Timothy Cooper**\n**Campus Recruiter**\n**Campus Recruiter at Google**\nMountain View, California, United States"},
        {"link": "https://www.linkedin.com/in/zachary-meyer-a50152130", "content": "**Zachary M**\n**Recruiter**\n**Recruiter @ Google | Master's in Industrial/Organizational Psychology**\nAtlanta, Georgia, United States"},
        {"link": "https://www.linkedin.com/in/joanna-perlman", "content": "**Joanna Perlman**\n**Full Life Cycle Recruiter**\n**Non-Tech Hiring for Google**\nGreater Philadelphia United States"},
        {"link": "https://www.linkedin.com/in/brooke-leikam-146a6916", "content": "**Brooke Leikam**\n**Recruiting Manager, PhD Early Career**\n**Recruiting Manager at Google**\nSan Diego, California, United States"},
        {"link": "https://www.linkedin.com/in/eoi-3456", "content": "**Enrique Ortiz**\n**Sr. Technical Recruiter Google Core, LATAM**\n**Sr. Technical Recruiter at Google | Talent Acquisition | HR | Software Engineering Hiring | AI for TA 🦄**\nMexico City, Mexico"},
        {"link": "https://www.linkedin.com/in/kristentripp1", "content": "**Kristen Tripp**\n**Global Recruiter**\n**Global Recruiter at Google**\nBoulder, Colorado, United States"},
        {"link": "https://www.linkedin.com/in/kaceybauer", "content": "**Kacey Bauer**\n**Recruiter (Tech & Non-Tech)**\n**Recruiter at Google**\nBoulder, Colorado, United States"},
        {"link": "https://www.linkedin.com/in/frankie-petterson-075282306", "content": "**Frankie Petterson**\n**Director Of Recruiting**\n**Director of Recruiting at Google**\nNew York, United States"},
    ]}),

    # ── Microsoft ──
    ("microsoft_recruiter", {"results": [
        {"link": "https://www.linkedin.com/in/chioma-acholonu", "content": "**Chioma Acholonu**\n**Senior Early In Profession Recruiter**\n**Early in Profession Recruiter at Microsoft**\nNew York City Metropolitan Area United States"},
        {"link": "https://www.linkedin.com/in/kdumanoir", "content": "**Katherine D**\n**Technical Sourcing Lead**\n**Talent Acquisition @ Microsoft☁️**\nAustin, Texas, United States"},
        {"link": "https://www.linkedin.com/in/madeleine-lorraine", "content": "**Maddie Lorraine**\n**Specialized Recruiter Early In Profession, Global Talent Acquisition**\n**Specialized Recruiter @ Microsoft**\nPhoenix, Arizona, United States"},
        {"link": "https://www.linkedin.com/in/andrewclark265", "content": "**Andrew C**\n**Recruiter - Early In Profession**\n**Recruiter - Early in Profession - Microsoft**\nRedmond, Washington, United States"},
        {"link": "https://www.linkedin.com/in/alliruiz", "content": "**Allison Ruiz**\n**Technical Recruiter - Microsoft AI**\n**Tech Recruiter @ Microsoft AI | Champion for Diversity, Equity & Inclusion**"},
        {"link": "https://www.linkedin.com/in/kristyweeres", "content": "**Kristy Weeres**\n**Talent Acquisition Sr. Manager, University Recruiting - Americas Business Engagement**"},
        {"link": "https://www.linkedin.com/in/kristinstraube", "content": "**Kristin Straube**\n**Senior Recruiter - Global Talent Acquisition - Early In Profession Talent**\n**Senior Recruiter - Global Talent Acquisition - Early in Profession Talent**\nAustin, Texas, United States"},
        {"link": "https://www.linkedin.com/in/ryanrodriguez", "content": "**Ryan Rodriguez**\n**Sr. Recruiter**\n**Sr. Recruiter at Microsoft**\nGreater Seattle Area United States"},
        {"link": "https://www.linkedin.com/in/kelsey-sa", "content": "**Kelsey Saboori**\n**Talent Sourcer - Cleared Engineering**\n**Talent Acquisition @ Microsoft**"},
        {"link": "https://www.linkedin.com/in/damon-coupe-99305419", "content": "**Damon Coupe**\n**Account Manager- Early In Profession Recruiting**\n**Account Manager at Microsoft**"},
        {"link": "https://www.linkedin.com/in/rojohayes", "content": "**Hayes**\n**University Talent Sourcing Recruiter**\n**Early in Profession Recruiter at Microsoft | Specializing in University and Conference Engagements.**\nSeattle, Washington, United States"},
        {"link": "https://www.linkedin.com/in/youcancallmeem", "content": "**Emily Gaudy**\n**Senior Recruiter, Go-to-Market (GTM)**\n**Recruiter at Microsoft**"},
        {"link": "https://www.linkedin.com/in/briana-alcala", "content": "**Briana A**\n**Senior Talent Acquisition Specialist**\n**Senior Talent Acquisition Specialist**\nDetroit Metropolitan Area United States"},
        {"link": "https://www.linkedin.com/in/sabrina-young-phr-1a520751", "content": "**Sabrina Young, PHR**\n**Sr. Talent Acquisition Manager at Microsoft**\nDallas-Fort Worth Metroplex"},
        {"link": "https://www.linkedin.com/in/renatenorman", "content": "**Renate Norman**\n**Vice President, Early In Profession, Executive And Corp Functions Talent Acquisition**"},
        {"link": "https://www.linkedin.com/in/michael-christman-86459a14", "content": "**Michael Christman**\n**Senior Recruiter Cloud Operations Innovation**\n**Senior Recruiter @ Microsoft | Everything Data Center**\nAtlanta Metropolitan Area United States"},
        {"link": "https://www.linkedin.com/in/raluca-hanu-3088a6116", "content": "**Raluca Hanu**\n**Global Talent Acquisition, Senior Technical Recruiter For EMEA Datacenter Engineering**\n**Microsoft Senior Recruiter | Building Talent Pipelines for EMEA Datacenters**"},
        {"link": "https://www.linkedin.com/in/bethteigue", "content": "**Beth Teigue**\n**Director HR Consulting- Global Scalable Solutions**\n**Global HR Leader at Microsoft**"},
        {"link": "https://www.linkedin.com/in/tessaharmon1", "content": "**Tessa Pulliam**\n**Member Of Recruitment Staff, Senior Technical Sourcer**\n**Talent @ Microsoft | CoreAI**"},
    ]}),

    # ── Meta ──
    ("meta_recruiter", {"results": [
        {"link": "https://www.linkedin.com/in/chris-clarke-b02b9950", "content": "**Chris Clarke**\n**Principal Recruiter**\n**Talent Acquisition @ Meta**\nSan Francisco Bay Area United States"},
        {"link": "https://www.linkedin.com/in/adderlyn-lora-hr", "content": "**Adderlyn Lora**\n**Research (Reality Labs) Recruiter**\n**University Recruiting - Research, Reality Labs**\nNew York City Metropolitan Area United States"},
        {"link": "https://www.linkedin.com/in/sandrajun", "content": "**Sandra Williams**\n**Technical Recruiter**\n**Talent Acquisition at Meta**\nSan Francisco Bay Area United States"},
        {"link": "https://www.linkedin.com/in/kathleenroberts2", "content": "**Kathleen Roberts**\n**Senior University Recruiter - AI Research**\n**Experienced University Recruiter with Expertise in Top Talent Acquisition**\nSeattle, Washington, United States"},
        {"link": "https://www.linkedin.com/in/joannaaduran", "content": "**Joanna Duran**\n**PhD, Senior Recruiter Machine Learning Systems & Infrastructure**\n**Senior Recruiter @ Meta | AI | HR Professional | Talent Acquisition | DEI Advocate**"},
        {"link": "https://www.linkedin.com/in/emilie-warner-5b13469", "content": "**Emilie Warner**\n**Recruiter**\n**Recruiter at Meta**\nNew York, New York, United States"},
        {"link": "https://www.linkedin.com/in/lizmichaelson", "content": "**Liz Michaelson Gann**\n**Leadership Recruiter**\n**Recruiting @ Meta**\nDenver, Colorado, United States"},
        {"link": "https://www.linkedin.com/in/justinmahmud", "content": "**Justin Mahmud**\n**Sr. Executive Recruiter, Talent X**\n**Sr. Executive Recruiter, Talent X @ ♾ Meta**"},
        {"link": "https://www.linkedin.com/in/allisonsteinkopf", "content": "**Allison Steinkopf**\n**Senior Leader, Talent Acquisition**\n**Senior Recruiting Leader | Executive & Technical Recruiting | Building & Scaling Global Recruiting Orgs at Meta**"},
        {"link": "https://www.linkedin.com/in/tristan-ogorman", "content": "**Tristan O'gorman**\n**Senior Talent Acquisition Partner, Early Career Talent**\n**Senior Talent Acquisition Partner, Early Career @ GM | Ex-Meta**"},
        {"link": "https://www.linkedin.com/in/monica-n-45240a101", "content": "**Monica N**\n**Technical Recruiter**\n**Technical Recruiting**\nMenlo Park, California, United States"},
        {"link": "https://www.linkedin.com/in/michell-liu", "content": "**Michell Liu**\n**Technical Recruiter**\n**Technical Recruiter at Meta**\nNew York City Metropolitan Area United States"},
        {"link": "https://www.linkedin.com/in/jade-park", "content": "**Jade P**\n**Full Cycle Recruiter, Emerging Talent**\n**Technical University Recruiter (Full Cycle) @ Meta | Full Cycle Recruiter | Technical Recruiter/ Sourcer**"},
        {"link": "https://www.linkedin.com/in/sarastamm", "content": "**Sara Gutierrez**\n**Senior Technical Recruiter**\n**Senior Technical Recruiter @ Meta | SHRM-CP | ex-Salesforce**"},
        {"link": "https://www.linkedin.com/in/jamiethai", "content": "**Jamie Thai**\n**Recruiting Manager, Data Science**\n**Recruiting Leader @ Meta**"},
        {"link": "https://www.linkedin.com/in/katelewisrecruiter", "content": "**Kate Lewis**\n**UK&I Talent Attraction & Employer Branding Manager**\n**International Talent Acquisition Leader. Ex-Meta, Ex-Microsoft**"},
        {"link": "https://www.linkedin.com/in/jizelle", "content": "**Jizelle Joson**\n**Talent Acquisition**\n**Talent @ Peregrine**\nSan Francisco, California, United States"},
        {"link": "https://www.linkedin.com/in/shiraoatis", "content": "**Shira Oatis**\n**Talent Acquisition**\n**Talent Acquisition @ Meta**\nAustin, Texas, United States"},
        {"link": "https://www.linkedin.com/in/kolinjones", "content": "**Kolin Jones**\n**Recruiting Partnerships Program Manager**\n**Recruiting Partnerships Program Manager (Events)**"},
        {"link": "https://www.linkedin.com/in/alexlim30", "content": "**Alex Lim**\n**Technical Recruiter**\n**Technical Recruiter at Meta**\nMountain View, California, United States"},
        {"link": "https://www.linkedin.com/in/adamdharrison", "content": "**Adam Harrison**\n**Principal Technical Recruiter @ Meta | Early Careers | PhD · ML · AI · Rotational Programs**"},
    ]}),

    # ── Amazon ──
    ("amazon_recruiter", {"results": [
        {"link": "https://www.linkedin.com/in/kathrynacarlson", "content": "**Kathryn C**\n**Recruiter**\n**Recruiter for Amazon University Talent Acquisition**\nSeattle, Washington, United States"},
        {"link": "https://www.linkedin.com/in/jackson-davison-mba-9a950980", "content": "**Jackson Davison**\n**Recruiter, Amazon University Talent Acquisition**\nUnited States"},
        {"link": "https://www.linkedin.com/in/trina-kong-3a889b136", "content": "**Trina Kong**\n**Talent Acquisition Manager**\n**Recruitment Manager at Amazon**\nGreater London, England, United Kingdom"},
        {"link": "https://www.linkedin.com/in/joannavidales", "content": "**Joanna Vidales**\n**Recruiting Business Partner**\n**AWS | Recruiting Business Partner | Data Center Recruiter | Tech Recruiter | Operations Recruiter | High-Volume Recruiter | University Talent Acquisition | Ex- Oracle Recruiter | Bilingual | HR**"},
        {"link": "https://www.linkedin.com/in/liz-martinez88", "content": "**Liz Martinez**\n**Sr. Recruiting Business Partner- Amazon University Talent Acquisition**"},
        {"link": "https://www.linkedin.com/in/ashley-robinson-m-s-ed-91825983", "content": "**Ashley Robinson**\n**Recruiter, Amazon University Talent Acquisition**\n**Recruiter | Amazon University Talent Acquisition**"},
        {"link": "https://www.linkedin.com/in/gabrielfrivera", "content": "**Gabriel Rivera**\n**Recruiter**\n**Recruiter for Amazon University Talent Acquisition (AUTA) at Amazon**\nSeattle, Washington, United States\nriveragf99@gmail.com"},
        {"link": "https://www.linkedin.com/in/beccabarnett", "content": "**Becca Barnett**\n**Recruiter**\n**Recruiter at Amazon, Amazon University Talent Acquisition**\nPortland, Oregon Metropolitan Area United States"},
        {"link": "https://www.linkedin.com/in/ninablessing", "content": "**Nina Blessing**\n**Recruiter - Amazon University Talent Acqusition**\n**Recruiter @Amazon**\nGermany"},
        {"link": "https://www.linkedin.com/in/susie-kim-705713b9", "content": "**Susie Kim**\n**Full Lifecycle Recruiter**\n**University Recruiter @ Amazon | AUTA**\nGreater Seattle Area United States"},
        {"link": "https://www.linkedin.com/in/reginamkendrick", "content": "**Regina Anderson**\n**Technical Recruiter**\n**Technical Recruiter**\nNew York, New York, United States"},
        {"link": "https://www.linkedin.com/in/skylarwatford", "content": "**Skylar Watford**\n**Technical Recruiter**\n**Talent Acquisition Professional | Technical Recruiter at Amazon**"},
        {"link": "https://www.linkedin.com/in/dianarodr", "content": "**Diana Rodriguez**\n**Recruiter**\n**Campus Recruiter for Operations at Amazon**"},
        {"link": "https://www.linkedin.com/in/karen-ohen", "content": "**Karen Ohen**\n**University Operations Recruiter**\n**University Operations Recruiter at Amazon**"},
        {"link": "https://www.linkedin.com/in/jack-pradel", "content": "**Jack Pradel**\n**Senior Recruiter, Amazon University Talent Acquisition**\nDetroit Metropolitan Area United States"},
        {"link": "https://www.linkedin.com/in/jthomson3", "content": "**Jenny Thomson**\n**Manager, Talent Acquisition**\n**Recruiting Manager at Amazon**"},
        {"link": "https://www.linkedin.com/in/amymil", "content": "**Amy Miller**\n**Head of Talent & People Ops**\n**Recruiting Manager at Amazon**\ncompleted the Big Tech hat trick leading and scaling hiring for Microsoft, Google, and Amazon"},
        {"link": "https://www.linkedin.com/in/julieross-", "content": "**Julie Ross**\n**Manager, Talent Acquisition**\n**Manager, Talent Acquisition at Amazon**"},
        {"link": "https://www.linkedin.com/in/tamiludwig", "content": "**Tami Ludwig**\n**Principal Recruiter, Global Strategic Recruiting - Amazon Science**\n**Principal Recruiter at Amazon**"},
        {"link": "https://www.linkedin.com/in/victoria-loughlin", "content": "**Victoria Loughlin**\n**Regional Full Life Cycle Recruiter at Amazon**\nCurrently lead full-cycle recruitment across FL, KS, MO and OK for Amazon's University Talent Acquisition"},
    ]}),

    # ── Banks ──
    ("goldman_sachs_recruiter", {"results": [
        {"link": "https://www.linkedin.com/in/gracendonnelly", "content": "**Grace Donnelly**\n**Vice President**\n**Vice President, Campus Recruiter at Goldman Sachs**"},
        {"link": "https://www.linkedin.com/in/sheena-curran-02b297168", "content": "**Sheena Curran**\n**Recruiter**\n**Talent Acquisition Specialist at Goldman Sachs**"},
        {"link": "https://www.linkedin.com/in/kris-gerken-50929b65", "content": "**Kris Gerken**\n**Associate, Core Early Careers Recruiter**"},
        {"link": "https://www.linkedin.com/in/vicki-tung-53175931", "content": "**Vicki Tung**\n**Global Head Of Goldman Sachs Talent Acquisition**"},
        {"link": "https://www.linkedin.com/in/charlotte-taylor-936a71215", "content": "**Charlotte Taylor**\n**Campus Recruiter**\n**Campus Recruiter at Goldman Sachs**"},
        {"link": "https://www.linkedin.com/in/robert-rahul-18a201112", "content": "**Robert Rahul**\n**Associate - India Campus Recruitment**"},
        {"link": "https://www.linkedin.com/in/raunak-chaudhary-b2b95a150", "content": "**Raunak Chaudhary**\n**Associate - Campus Recruitment**"},
        {"link": "https://www.linkedin.com/in/taylor-mac-kenzie-80708238", "content": "**Taylor Mac Kenzie**\n**Campus Recruiter - Vice President**"},
        {"link": "https://www.linkedin.com/in/sarah-procida-90280337", "content": "**Sarah Procida**\n**Director, Recruiting & Talent Development**"},
        {"link": "https://www.linkedin.com/in/erikakcoleman", "content": "**Erika Coleman**\n**Vice President, Talent Acquisition**"},
        {"link": "https://www.linkedin.com/in/saisharan0411", "content": "**Sai Sharan**\n**Campus Recruitment Coordinator**"},
        {"link": "https://www.linkedin.com/in/jenny-s-yang-18639335", "content": "**Jenny S Yang**\n**APAC Talent Acquisition, Recruiter**"},
        {"link": "https://www.linkedin.com/in/hollyformosa", "content": "**Holly Rockwood**\n**Head Of Lateral Talent Acquisition, Investment Banking, Americas**"},
        {"link": "https://www.linkedin.com/in/melissa-borg-2543b98", "content": "**Melissa Borg**\n**Corporate Vice President Talent Acquisition Partner**"},
        {"link": "https://www.linkedin.com/in/caroline-cooper-9440665a", "content": "**Caroline Cooper**\n**Campus Recruiting Associate**"},
    ]}),

    ("jpmorgan_recruiter", {"results": [
        {"link": "https://www.linkedin.com/in/kyla-mcnally-a21ba215", "content": "**Kyla Mcnally**\n**Head Of Talent For Corporate Functions**\n**Managing Director - Talent and Employee Experience at JPMorgan Chase & Co.**"},
        {"link": "https://www.linkedin.com/in/hayley-ayala-497a3461", "content": "**Hayley Ayala**\n**Vice President, Head Of Talent Acquisition For US, LATAM & GFG Client Service**"},
        {"link": "https://www.linkedin.com/in/ryan-ruiz-088076231", "content": "**Ryan Ruiz**\n**Senior Associate, Recruiting**\n**Recruiter • JPMorgan Chase & Co.**"},
        {"link": "https://www.linkedin.com/in/erin-huson-rupp-52247a4", "content": "**Erin Huson Rupp**\n**Vice President, Talent Acquisition, JPMorgan Wealth Management**"},
        {"link": "https://www.linkedin.com/in/clare-dougherty-1373a47", "content": "**Clare Dougherty**\n**Executive Director, Talent Acquisition Lead At J.P. Morgan**"},
        {"link": "https://www.linkedin.com/in/cynthia-ann-martinez", "content": "**Cynthia Martinez**\n**Sr Associate Recruiter-Firm Wide Functions**"},
        {"link": "https://www.linkedin.com/in/jennifer-hobbs-74714b1a2", "content": "**Jennifer Hobbs**\n**Senior Recruiter**\n**Recruiter at JPMorgan Chase & Co.**"},
        {"link": "https://www.linkedin.com/in/zayna-saleh", "content": "**Zayna Saleh**\n**Recruiter**\n**Recruiter at JPMorganChase , supporting CAO**"},
        {"link": "https://www.linkedin.com/in/angelajwilson1", "content": "**Angela Gooden**\n**JPMorgan Chase Commercial And Investment Bank**"},
        {"link": "https://www.linkedin.com/in/andrew-g-stone-57260612", "content": "**Andrew G Stone**\n**US Private Bank Talent Acquisition - East Region**"},
        {"link": "https://www.linkedin.com/in/geeta-khanna-01127b14", "content": "**Geeta Khanna**\n**Recruiter**\n**Manager -Recruiter at JP Morgan**"},
        {"link": "https://www.linkedin.com/in/bhavikavaghela", "content": "**Bhavika Vaghela**\n**Associate Recruiter, J.P. Morgan, CIB Talent Acquisition - EMEA Front Office Payments**"},
        {"link": "https://www.linkedin.com/in/matthew-fuss", "content": "**Matthew Fuss**\n**Senior Associate- Talent Acquisition Finance Recruiter- Office Of The CFO- J.P. Morgan Chase**"},
        {"link": "https://www.linkedin.com/in/sarah-garcia-nym", "content": "**Sarah Garcia**\n**CCB Campus Recruiter**\n**CCB Campus Recruiter at JPMorgan Chase & Co.**"},
    ]}),

    ("morgan_stanley_recruiter", {"results": [
        {"link": "https://www.linkedin.com/in/cathy-walker", "content": "**Cathy Walker**\n**Senior Recruiter, Talent Acquisition**\n**Talent Acquisition, Morgan Stanley**"},
        {"link": "https://www.linkedin.com/in/edwin-brian-639b18110", "content": "**Edwin Brian**\n**Recruiter**\n**Recruiter at Morgan Stanley**"},
        {"link": "https://www.linkedin.com/in/emily-brown-a963a752", "content": "**Emily Brown**\n**Talent Acquisition Recruiter**\n**Talent Acquisition at Morgan Stanley**"},
        {"link": "https://www.linkedin.com/in/jennifer-daley-21aa04b", "content": "**Jennifer Daley**\n**Executive Director**\n**Executive Director, Talent Acquisition Operations, Morgan Stanley**"},
        {"link": "https://www.linkedin.com/in/hannah-mckenzie-2220381a7", "content": "**Hannah Mckenzie**\n**Investment Management Campus Recruiter**"},
        {"link": "https://www.linkedin.com/in/mitch-brodsky-697304101", "content": "**Mitch Brodsky**\n**Vice President - Firmwide Head Of Campus Recruiting**"},
        {"link": "https://www.linkedin.com/in/alicia-atkins-55053783", "content": "**Alicia Atkins**\n**Vice President, Talent Acquisition Business Partner For Company & US Banks**"},
        {"link": "https://www.linkedin.com/in/jake-sergeant-97267679", "content": "**Jake Sergeant**\n**Senior Recruiter - Finance, North America**"},
        {"link": "https://www.linkedin.com/in/taryn-o%E2%80%99sullivan-4a9b3a7", "content": "**Taryn O Sullivan**\n**Director, Talent Acquisition COO Team**"},
        {"link": "https://www.linkedin.com/in/rashidabegum", "content": "**Rashida Begum**\n**Talent Acquisition Specialist Morgan Stanley Certified Diversity Recruiter**"},
        {"link": "https://www.linkedin.com/in/maggielukawski", "content": "**Maggie Lukawski**\n**Senior Recruiter**\n**Senior Recruiter, Morgan Stanley**"},
        {"link": "https://www.linkedin.com/in/riley-bissinger", "content": "**Riley Bissinger**\n**Campus Recruiter at Morgan Stanley**"},
    ]}),

    ("blackrock_recruiter", {"results": [
        {"link": "https://www.linkedin.com/in/caitlyn-lopacinski-024139127", "content": "**Caitlyn Lopacinski**\n**Vice President, Recruiting**\n**Recruiter at BlackRock**"},
        {"link": "https://www.linkedin.com/in/anthonyparisinyc", "content": "**Anthony Parisi**\n**Recruiter, IShares**\n**Talent Acquisition, Institutional and Client Business at BlackRock**"},
        {"link": "https://www.linkedin.com/in/corey-hutchison-b6b82b22", "content": "**Corey Hutchison**\n**Talent Acquisition Associate**\n**Vice President, Talent Acquisition at BlackRock**"},
        {"link": "https://www.linkedin.com/in/tyler-diodato-53ab07b2", "content": "**Tyler Diodato**\n**Talent Acquisition - Aladdin**"},
        {"link": "https://www.linkedin.com/in/brad-isbell-8b218914", "content": "**Brad Isbell**\n**Director Talent Acquisition**"},
        {"link": "https://www.linkedin.com/in/claudia-suarez", "content": "**Claudia Suarez**\n**Campus Recruiting Manager, Vice President**"},
        {"link": "https://www.linkedin.com/in/jackiekam", "content": "**Jackie K**\n**Vice President, APAC Head Of Campus Recruitment And Early Careers**"},
        {"link": "https://www.linkedin.com/in/nigelwilliamssphr", "content": "**Nigel Williams**\n**Managing Director, Global Head Of Talent Acquisition**"},
        {"link": "https://www.linkedin.com/in/dhruv-chadha-6562b326", "content": "**Dhruv Chadha**\n**Vice President And Head- India Talent Acquisition**"},
        {"link": "https://www.linkedin.com/in/andreabirgermajer", "content": "**Andi Birgermajer**\n**Associate, Investments Recruiter**"},
        {"link": "https://www.linkedin.com/in/karen-wong-weiling", "content": "**Karen Wong**\n**Director Talent Acquisition**"},
        {"link": "https://www.linkedin.com/in/szilagyidaniel", "content": "**Daniel Szilagyi**\n**Vice President, Talent Acquisition Client Lead**"},
        {"link": "https://www.linkedin.com/in/gwendolyncunningham", "content": "**Gwendolyn Cunningham**\n**Talent Acquisition Recruiting Partner**"},
    ]}),

    # ── Apple / Netflix / Nvidia / Salesforce ──
    ("apple_recruiter", {"results": [
        {"link": "https://www.linkedin.com/in/tutsontiffany", "content": "**Tiffany T**\n**Recruiter at Apple**\nRecruiter at Apple. Apple University of California, Santa Barbara."},
        {"link": "https://www.linkedin.com/in/amberlyrogers", "content": "**Amberly Rogers**\n**Recruiter - Leadership Recruitment at Apple**\n**Recruiter · Leadership Recruitment at Apple · Expansion Project Manager, Global Talent Attraction**"},
        {"link": "https://www.linkedin.com/in/jeremyyjones", "content": "**Jeremy Jones**\n**Talent Acquisition @Apple**\n**Talent Acquisition @Apple | I currently partner with the System Intelligence team**"},
        {"link": "https://www.linkedin.com/in/dawnhamilton", "content": "**Dawn Hamilton**\n**Senior Talent Acquisition Specialist, Apple**\n**Senior Recruiter/Sourcer of Engineering Talent | ex-DoorDash**"},
        {"link": "https://www.linkedin.com/in/megan-pearson-002a8226", "content": "**Megan Pearson**\n**Senior Recruiter at Apple, Product Marketing and PR**\n**Senior Recruiter at Apple**"},
        {"link": "https://www.linkedin.com/in/mariacopello", "content": "**Maria Copello**\n**Corporate Recruiter with Apple**\n**Corporate Recruiter with Apple**"},
        {"link": "https://www.linkedin.com/in/david-alvarez-8b46a4", "content": "**David Alvarez**\n**Global Talent Acquisition Leader**\nSeventeen years ago, Steve Jobs challenged Apple ... HR Business Partner /Technical Recruiter - Silicon Design"},
        {"link": "https://www.linkedin.com/in/johnbclough", "content": "**John Clough**\n**Senior Recruiter @ Apple**\nSpearheaded talent acquisition efforts to identify top-tier professionals for Apple Ads"},
        {"link": "https://www.linkedin.com/in/jeff-runnels-mba-950b0345", "content": "**Jeff Runnels**\n**University Relations and Recruiting at Apple**\nUniversity Relations Recruiter at Apple"},
        {"link": "https://www.linkedin.com/in/yvette-rodriguez", "content": "**Yvette Rodriguez**\n**Executive Recruiting at Apple**\nHead of Talent Acquisition · Relativity Media"},
    ]}),

    ("netflix_recruiter", {"results": [
        {"link": "https://www.linkedin.com/in/nicolemanwarren", "content": "**Nicole Young**\n**Talent Acquisition Manager at Netflix**\nI am a highly motivated full cycle Recruiter and Talent Acquisition Team Manager with over 15 years of experience"},
        {"link": "https://www.linkedin.com/in/amandacorrado1", "content": "**Amanda Corrado**\n**Recruiter at Netflix**\nAs the second hire to the Talent Acquisition team, I helped scale The ..."},
        {"link": "https://www.linkedin.com/in/jessicastalker1", "content": "**Jessica Kirkpatrick**\n**Talent Acquisition @Netflix**\nTalent Acquisition. Netflix. Apr 2024"},
        {"link": "https://www.linkedin.com/in/lisa-walker-a2ab8062", "content": "**Lisa Walker**\n**Talent Recruiter at Netflix**\nTalent Acquisition. I partner directly with"},
        {"link": "https://www.linkedin.com/in/samantha-weigand-74b46741", "content": "**Samantha Weigand**\n**Talent Acquisition at Netflix**\nSenior Recruiter - Engineering. Netflix. Oct 2023 - Present 2 years 10"},
        {"link": "https://www.linkedin.com/in/annie-cosgrove", "content": "**Annie Wroth**\n**Talent Acquisition at Netflix**\nrecruiter with experience in entertainment, start-up, and big tech"},
        {"link": "https://www.linkedin.com/in/dionna-nesbit", "content": "**Dionna Nesbit**\n**Talent Acquisition at Netflix**\nRecruiter, University Relations. Warner Bros. Entertainment"},
        {"link": "https://www.linkedin.com/in/alinaariashr", "content": "**Alina Arias**\n**Technical Recruiter at Netflix**\nTalent Acquisition Manager. Modicum."},
        {"link": "https://www.linkedin.com/in/mariahdwilliams", "content": "**Mariah Williams**\n**Talent Acquisition at Netflix**\nTechnical Recruiter. Netflix. Nov 2023"},
        {"link": "https://www.linkedin.com/in/dmvargas7", "content": "**Daisy Richemond**\n**Recruiter of all things. Talent Acquisition @ Netflix**"},
    ]}),

    ("nvidia_recruiter", {"results": [
        {"link": "https://www.linkedin.com/in/098765432", "content": "**Megan Long**\n**Talent Acquisition @ NVIDIA**\nSenior Technical Sourcing Recruiter. NVIDIA. Dec 2023"},
        {"link": "https://www.linkedin.com/in/kyle-mayer-2b289a54", "content": "**Kyle Mayer**\n**Talent Acquisition @ Nvidia**\nTrusted talent partner to VPs / Executives and full-cycle recruiter"},
        {"link": "https://www.linkedin.com/in/shanaalexander", "content": "**Nashana Alexander**\n**NVIDIA University Recruiter**\n**Talent Acquisition Specialist/Senior Full Cycle Recruiter - EX - META**"},
        {"link": "https://www.linkedin.com/in/finnegan", "content": "**Kevin Finnegan**\n**Senior Recruiter/Manager with extensive experience**\nTalent Acquisition"},
        {"link": "https://www.linkedin.com/in/devin-constant-85007320b", "content": "**Devin Constant**\n**Sr. Technical Recruiter @ NVIDIA | MBA**\nSenior Technical Recruiter with over 14 years experience"},
        {"link": "https://www.linkedin.com/in/bella-yanovsky-4a17ba3", "content": "**Bella Yanovsky**\n**Sr. Technical Recruiter @ Nvidia**\nSenior Technical Recruiter - Talent Acquisition"},
        {"link": "https://www.linkedin.com/in/theresepetralia", "content": "**Therese Petralia**\n**Senior Talent Acquisition Partner - Engineering at NVIDIA**\nPrincipal Recruiter, Contractor- Marketing. Symantec"},
        {"link": "https://www.linkedin.com/in/milansewell", "content": "**Milan S.**\n**Early Career Talent at NVIDIA**\nrecruiter is my ability to ramp quickly in complex technical spaces"},
        {"link": "https://www.linkedin.com/in/kallyqiao", "content": "**Kally Qiao**\n**Senior Recruiter @ NVIDIA**\nAs a Senior Recruiter at NVIDIA, I have over eight years of expertise in recruiting"},
        {"link": "https://www.linkedin.com/in/trisha-lydon", "content": "**Trisha Lydon**\n**Data-Driven Talent Acquisition Pro**\nResearch Recruiter. NVIDIA. Dec 2024 - Present"},
    ]}),

    ("salesforce_recruiter", {"results": [
        {"link": "https://www.linkedin.com/in/danielmanthri", "content": "**Daniel Manthri**\n**AI-Native Recruiting Leader at Salesforce**\nDirector, Recruiting - Technology and Products | India, APAC. Salesforce"},
        {"link": "https://www.linkedin.com/in/stacyschall", "content": "**Stacy S.**\n**Senior University Recruiter @Salesforce**\nTalent Acquisition Advisor. HP."},
        {"link": "https://www.linkedin.com/in/justinharrah", "content": "**Justin Harrah**\n**Director of Recruiting @ Salesforce**\n**Director of Recruiting @ Salesforce | Building High-Velocity TA Functions**"},
        {"link": "https://in.linkedin.com/in/jayalakshmi-jayaprakash-851aa094", "content": "**Jayalakshmi Jayaprakash**\n**Hiring Talents @ Salesforce**\nSenior Talent Recruiter at Salesforce"},
        {"link": "https://www.linkedin.com/in/chadrobertson", "content": "**Chad Robertson**\n**Director - Talent Attraction @ Salesforce**\nSr Recruiter. Aquent."},
        {"link": "https://www.linkedin.com/in/alexandrakahen", "content": "**Alexandra Kahen**\n**Talent Attraction Partner @ Salesforce**\nSenior Talent Acquisition Specialist. Northwell Health"},
        {"link": "https://www.linkedin.com/in/jasonlitman", "content": "**Jason Litman**\n**Head of Salesforce Talent Acquisition & Recruitment**\nLead Recruiter Americas. Rule Financial."},
        {"link": "https://www.linkedin.com/in/yvonnelillis", "content": "**Yvonne Lillis**\n**Talent Advisor, Sales AMER @ Salesforce**\nSenior Recruiter, Talent Acquisition. Intersection Co."},
        {"link": "https://in.linkedin.com/in/nikhil-dang-6791b3b1", "content": "**Nikhil Dang**\n**Talent Acquisition at Salesforce**\nExperienced Technology Recruiter with a strong track record"},
        {"link": "https://www.linkedin.com/in/jessicawolcott", "content": "**Jessica Wolcott**\n**Recruiter, Salesforce**\nExperienced, data driven Talent Acquisition Recruiter"},
    ]}),

    # ── Banks (BofA / Citi / Wells Fargo / Capital One) ──
    ("bank_of_america_recruiter", {"results": [
        {"link": "https://www.linkedin.com/in/brettstoner", "content": "**Brett Stoner**\n**Talent Acquisition Consultant | Military Champion**\nCorporate Recruiter at Bank of America. Global Technology"},
        {"link": "https://www.linkedin.com/in/laurenrothschild", "content": "**Lauren Rothschild**\n**Talent Acquisition at Bank of America**\nGraduate Recruiter. University at Buffalo."},
        {"link": "https://www.linkedin.com/in/cesar-delara-178574ba", "content": "**Cesar DeLara**\n**Vice President Talent Acquisition at Bank of America**\nTalent Acquisition Recruiter. RBC Capital Markets."},
        {"link": "https://www.linkedin.com/in/hoygreene", "content": "**Hoy Greene**\n**Private Bank Recruiter at Bank of America**\nTalent acquisition and Executive Recruiting in Technology, Wealth & Investment Management"},
        {"link": "https://www.linkedin.com/in/kati-jones-090472", "content": "**Kati Jones**\n**VP, Talent Acquisition Consultant l, Bank of America**\nRecruiter, Talent Acquisition Team"},
        {"link": "https://www.linkedin.com/in/maria-gabriele-990740158", "content": "**Maria Gabriele**\n**Enterprise Campus Strategy Recruiter at Bank of America**\nTalent Acquisition Consultant. Bank of America."},
        {"link": "https://www.linkedin.com/in/keshaalexander", "content": "**Kesha Richardson**\n**VP, Executive Recruiter at Bank of America**\nExecutive Recruiter with 13+ years of talent acquisition experience"},
        {"link": "https://www.linkedin.com/in/forrest-williams-90a55113", "content": "**Forrest Williams**\n**VP - Talent Acquisition Consultant I**\nSupporting Bank of America"},
        {"link": "https://www.linkedin.com/in/hilda-alvarez1b173", "content": "**Hilda Alvarez**\n**Vice President, Talent Acquisition Recruiter, Bank of America Merrill Wealth Management**"},
        {"link": "https://www.linkedin.com/in/cathy-dibona-4762775", "content": "**Cathy DiBona**\n**SVP, Talent Acquisition Executive - Global Corporate & Investment Banking**\nTalent Acquisition Executive. Bank of America."},
    ]}),

    ("citi_recruiter", {"results": [
        {"link": "https://in.linkedin.com/in/shivani-shastri-95153087", "content": "**Shivani Shastri**\n**Talent Acquisition Partner @ Citi India**\nRecruiter of the Year 2015-16. Hexagon Executive Search."},
        {"link": "https://ca.linkedin.com/in/karkeradivya", "content": "**Divya Karkera**\n**Talent Acquisition Specialist @ Citi**\nRecruiter, Talent Acquisition & People Insights. Citi."},
        {"link": "https://in.linkedin.com/in/shubhangi-arora-b37a537b", "content": "**Shubhangi Arora**\n**Talent Acquisition Specialist @ Citi**\nNaukri Maestro Recruiter. Naukri.com."},
        {"link": "https://www.linkedin.com/in/andrea-gusick-69743848", "content": "**Andrea Gusick**\n**Talent Acquisition @ Citi**\nRecruiter. Citi."},
        {"link": "https://www.linkedin.com/in/danielavelez7", "content": "**Daniela Velez**\n**Citi Technology Campus Recruiter and Summer Program Manager**\nEarly Career Talent Acquisition and Program Management"},
        {"link": "https://www.linkedin.com/in/brookewertan", "content": "**Brooke Wertan**\n**Higher Education - Talent Acquisition - Early Careers**\nSenior Recruiter. Citi."},
        {"link": "https://uk.linkedin.com/in/mariamclachlan", "content": "**Maria McLachlan**\n**MD, Global Talent Acquisition @ Citi**\nDriving Talent Acquisition, Assessment & Selection Strategy"},
        {"link": "https://www.linkedin.com/in/gracy-colliver-109b473", "content": "**Gracy Colliver**\n**VP, Talent Acquisition Lead - NAM Global Functions**\nSeasoned recruiter making things happen"},
        {"link": "https://www.linkedin.com/in/joshmeltz", "content": "**Josh Meltz**\n**Vice President, Talent Acquisition Experienced Recruiter**\nInvestment Management, Asset Management & Investment Banking. Citi."},
        {"link": "https://www.linkedin.com/in/miguellookingfortalent", "content": "**Miguel Martinez**\n**Talent Acquisition-Sourcing-Recruiting & Workforce Intelligence @ Citi Bank**"},
    ]}),

    ("wells_fargo_recruiter", {"results": [
        {"link": "https://www.linkedin.com/in/sarah-simkins-8b828bb8", "content": "**Sarah Simkins**\n**Senior Recruiter | Building Teams That Drive Success**\nWith 19 years at Wells Fargo, I've built a career rooted in"},
        {"link": "https://www.linkedin.com/in/sydney-torrey", "content": "**Sydney Torrey**\n**Recruiter @ Wells Fargo | National Branch Network (DC & MD)**\nTalent Acquisition. Wells Fargo."},
        {"link": "https://www.linkedin.com/in/brooke-fierro-96811883", "content": "**Brooke Fierro**\n**Recruiter @ Wells Fargo | Talent Acquisition**\nWith over a decade of experience in talent acquisition"},
        {"link": "https://www.linkedin.com/in/peter-merli-37495a2", "content": "**Peter Merli**\n**Talent Acquisition Lead Recruiter @ Wells Fargo**\nI oversee talent acquisition efforts for the CCBIT groups"},
        {"link": "https://www.linkedin.com/in/erinfrutiger", "content": "**Erin Frutiger**\n**Wells Fargo Recruiter (AVP) - Consumer Banking & Lending (CBL)**"},
        {"link": "https://www.linkedin.com/in/nastasjakapordelis", "content": "**Nastasja Kapordelis**\n**Merchant Services - Senior Recruiter Talent Acquisition Strategy and Delivery at Wells Fargo**"},
        {"link": "https://www.linkedin.com/in/terry-t-9966441", "content": "**Terry T.**\n**Senior Recruiter | Talent Strategist | Career Advocate at Wells Fargo**\nEnterprise Talent Acquisition"},
        {"link": "https://www.linkedin.com/in/shana-adams-missouri1223", "content": "**Shana Adams**\n**Senior Recruiter at Wells Fargo**\nChampioning Career Growth & Building High"},
        {"link": "https://www.linkedin.com/in/leslie-lliso-8687631a", "content": "**Leslie Lliso**\n**Senior Recruiter @ Wells Fargo | Talent Advisor**\nover 35 years of experience"},
        {"link": "https://www.linkedin.com/in/patricia-perez-35980255", "content": "**Patricia Perez**\n**Regional Recruiter @ Wells Fargo**\nApplicant Tracking Systems, Onboarding"},
    ]}),

    ("capital_one_recruiter", {"results": [
        {"link": "https://www.linkedin.com/in/kellyhoffmanta", "content": "**Kelly Hoffman**\n**Principal Recruiter, Enterprise Services Recruiting at Capital One**\nResults driven Talent Acquisition professional"},
        {"link": "https://www.linkedin.com/in/ryanstanford1", "content": "**Ryan Stanford**\n**Senior Manager, Talent Acquisition - Capital One Shopping**\nTechnical Recruiter/Recruiter Lead. Aerotek."},
        {"link": "https://www.linkedin.com/in/meghan-semler", "content": "**Meghan Semler**\n**Senior Recruiter at Capital One || Talent Acquisition**\nRisk Management."},
        {"link": "https://www.linkedin.com/in/priya-sharma-564354225", "content": "**Priya Sharma**\n**Senior Associate Recruiter at Capital One**\nover five years of professional experience"},
        {"link": "https://www.linkedin.com/in/sean-detolve-48363387", "content": "**Sean DeTolve**\n**Principal Talent Acquisition at Capital One**\nExperienced Technical Recruiter/ Talent Acquisition Partner"},
        {"link": "https://www.linkedin.com/in/myrecruiterjamiefeinstein", "content": "**Jamie Feinstein**\n**Talent Acquisition Specialist**\nRecruiter Card Technology. Capital One."},
        {"link": "https://www.linkedin.com/in/ashleyannsegura", "content": "**Ashley Segura**\n**Talent Acquisition - Senior Recruiter at Capital One**"},
        {"link": "https://www.linkedin.com/in/connordean", "content": "**Connor Dean**\n**Principal Technical Recruiter at Capital One**\n15+ years of experience in talent acquisition for technology roles"},
        {"link": "https://www.linkedin.com/in/jessica-harman-8653a772", "content": "**Jessica Harman**\n**Principal Recruiter, Talent Acquisition - Product, Sales & Non-Analyst Recruitment**\nCapital One Shopping, PPX & Velocity Black"},
        {"link": "https://www.linkedin.com/in/laurenottokillian", "content": "**Lauren Otto-Killian**\n**Senior Recruiter at Capital One**\nHuman Resources Talent Acquisition professional"},
    ]}),

    # ── Quant / HF ──
    ("citadel_recruiter", {"results": [
        {"link": "https://www.linkedin.com/in/akim29", "content": "**Angela Kim**\n**Campus Recruiter at Citadel**\nTalent Acquisition Recruiter. Uncommon Schools."},
        {"link": "https://www.linkedin.com/in/aleccampagna", "content": "**Alec Campagna**\n**Recruiting at Citadel Securities**\nTalent Acquisition Lead. Stepful."},
        {"link": "https://www.linkedin.com/in/katie-quagliano-phr-92b755141", "content": "**Katie Quagliano**\n**Campus Recruiting at Citadel**\nUniversity Talent Acquisition Specialist. DRW."},
        {"link": "https://www.linkedin.com/in/amandajeanmorris", "content": "**Amanda Morris**\n**Recruiter at Citadel**\nCorporate Talent Acquisition Intern. American Family Insurance."},
        {"link": "https://www.linkedin.com/in/kelly-conroy-a8265018", "content": "**Kelly Conroy**\n**Technical Recruiter at Citadel**\nHead of Talent Acquisition. City Storage Systems."},
        {"link": "https://www.linkedin.com/in/paige-filosa-zaccaria-8674b622", "content": "**Paige Filosa**\n**Senior Recruiter at Citadel**\nTalent Acquisition Partner - Corporate Functions. Bloomberg LP."},
        {"link": "https://www.linkedin.com/in/lizconwaycitadel", "content": "**Liz Conway**\n**Business Development & Global Recruiting at Citadel**\nSenior Recruiter. Optiver."},
        {"link": "https://uk.linkedin.com/in/katielaing", "content": "**Katie Kanaan**\n**Head of EMEA Campus Recruiting**\nTalent Acquisition Specialist - Quantitative Research. G-Research."},
    ]}),

    ("jane_street_recruiter", {"results": [
        {"link": "https://www.linkedin.com/in/chloe-tatosian", "content": "**Chloe Tatosian**\n**Recruiter at Jane Street**\nVP, Talent Acquisition Partner. Galaxy."},
        {"link": "https://hk.linkedin.com/in/elaine-chan-she-her-hers-1132285a", "content": "**Elaine Chan**\n**Campus Recruitment | Talent Acquisition at Jane Street**\nCampus Recruiter. Jane Street."},
        {"link": "https://www.linkedin.com/in/sapir-levinhar-be", "content": "**Sapir Levinhar Be**\n**Recruiting @ Jane Street**\nTalent Acquisition. 37:533:311:01."},
        {"link": "https://www.linkedin.com/in/kristin-irish", "content": "**Kristin Irish**\n**Early Career Leader & Coach**\nJane Street. Accomplished early career talent acquisition"},
    ]}),

    ("two_sigma_recruiter", {"results": [
        {"link": "https://www.linkedin.com/in/chensilvia", "content": "**Silvia Chen**\n**Engineering Talent Acquisition at Two Sigma**\nSenior Recruiter (18% firm-wide RIF). Coinbase."},
        {"link": "https://www.linkedin.com/in/claudia-ordo%C3%B1ez-a461145", "content": "**Claudia Ordoñez**\n**Senior Vice President, Global Talent Acquisition ex Two Sigma**\nExecutive Search Recruiter - Global Asset Management"},
        {"link": "https://www.linkedin.com/in/lisa-eliz-vance", "content": "**Lisa Vance**\n**Engineering Talent Acquisition at Two Sigma**\nSenior Recruiter. Cockroach Labs."},
        {"link": "https://www.linkedin.com/in/evananger", "content": "**Evan Anger**\n**Managing Director, Head of Talent Acquisition**\nExperience: Two Sigma"},
        {"link": "https://www.linkedin.com/in/joe-kotlowski-94535bb8", "content": "**Joe Kotlowski**\n**Vice President Talent Acquisition at Two Sigma**\nPrincipal, Financial Technology Recruiter. Selby Jennings."},
        {"link": "https://www.linkedin.com/in/helen-yip", "content": "**Helen Yip**\n**Campus Recruiter & Program Manager, Engineering Talent Acquisition**\nTwo Sigma."},
        {"link": "https://www.linkedin.com/in/matt-halper", "content": "**Matt Halper**\n**People Operations & Talent Leader**\nVice President. Two Sigma."},
    ]}),

    ("hrt_recruiter", {"results": [
        {"link": "https://www.linkedin.com/in/dave-bryant-8684453b", "content": "**Dave Bryant**\n**Sr. Technical Recruiter at Hudson River Trading**\nUS Talent Acquisition Sourcer - Financial Products. Bloomberg LP."},
        {"link": "https://www.linkedin.com/in/brittany-rhoa", "content": "**Brittany Rhoa**\n**Campus Recruiting at Hudson River Trading**\nEarly Talent Recruiter. Kohl's."},
        {"link": "https://www.linkedin.com/in/haley-mandell-94779521", "content": "**Haley Mandell**\n**Campus Recruiter at Hudson River Trading**\nExperienced Talent Acquisition leader"},
        {"link": "https://www.linkedin.com/in/ali-feldman", "content": "**Ali Feldman**\n**Tech Recruiting Manager | ex-HRT, ex-Cash App**\nSole recruiter owning all of Cash's mobile and InfoSec roles"},
        {"link": "https://www.linkedin.com/in/danabarclay", "content": "**Dana Barclay**\n**Campus Recruiter at Hudson River Trading**\nAug 2021 - Jul 2025 4 years."},
        {"link": "https://www.linkedin.com/in/xiongangela", "content": "**Angela Xiong**\n**Inspiring and Empowering Early Professionals to Lead Fulfilled Careers**\nEarly Talent Recruiter. Kohl's Department Stores."},
        {"link": "https://www.linkedin.com/in/loribethmanzolillo", "content": "**LoriBeth Manzolillo**\n**People Operations at Hudson River Trading**\nPeople & Talent leader at top-tier tech and finance firms"},
        {"link": "https://uk.linkedin.com/in/barryotoole", "content": "**Barry O'Toole**\n**Technical Recruiter - Hudson River Trading**\nSamuel Whitbread Community College."},
        {"link": "https://www.linkedin.com/in/christina-song-19384987", "content": "**Christina Song**\n**Campus Recruiting and Internship Programs @ HRT**\nTechnical Recruiter. Hudson River Trading."},
    ]}),

    ("bridgewater_recruiter", {"results": [
        {"link": "https://www.linkedin.com/in/anil-george-7a075057", "content": "**Anil George**\n**Recruiter at Bridgewater Associates**\nGlobal Human Resources professional with proven expertise across HR functional areas"},
        {"link": "https://www.linkedin.com/in/davidgmann", "content": "**David Mann**\n**Talent Acquisition - Bridgewater Associates/AIA Labs**\nLead Recruiter (AIA Labs). Bridgewater Associates."},
        {"link": "https://www.linkedin.com/in/lucindasweazey", "content": "**Lucinda Sweazey**\n**Quantum UK, Bridgewater Associates**\nBuild out talent strategy 3+ years in advance"},
        {"link": "https://www.linkedin.com/in/joycemaureen", "content": "**Maureen Joyce**\n**Talent Acquisition at Bridgewater Associates**\nFull cycle recruiter focused on management and talent hiring"},
        {"link": "https://www.linkedin.com/in/bill-farrell-2860564", "content": "**Bill Farrell**\n**Talent Acquisition at Bridgewater Associates**\nTeam Lead, Talent Acquisition, Technology"},
        {"link": "https://www.linkedin.com/in/shaina-fishkind-degesys-30237a46", "content": "**Shaina Fishkind Degesys**\n**Talent Leader | Reflection AI | Former Bridgewater Associates**\nRecruiter, Technology. Bridgewater Associates."},
        {"link": "https://www.linkedin.com/in/clare-kanaley", "content": "**Clare Kanaley**\n**gtm recruiter @ clay**\nFounding Recruiter @ Forus. Talent Associate. Bridgewater Associates."},
    ]}),

    ("jump_optiver_drw_recruiter", {"results": [
        {"link": "https://www.linkedin.com/in/emily-whalen-449a1b3", "content": "**Emily Whalen**\n**Talent Acquisition at Jump Trading Group**\nRecruiter. Citadel LLC."},
        {"link": "https://www.linkedin.com/in/daniel-montellese-12783329", "content": "**Daniel Montellese**\n**Talent Acquisition, APAC at Jump Trading**\nTechnical Sourcer / Recruiter. Google."},
        {"link": "https://uk.linkedin.com/in/mairi-macduff-duncan-90074311", "content": "**Mairi Macduff-Duncan**\n**Talent Acquisition Lead**\nExperience: DRW. Jump Trading LLC. 5 years 3 months"},
        {"link": "https://www.linkedin.com/in/averdoscia", "content": "**Alexandra Verdoscia**\n**Senior Recruiter @ Optiver**\nTalent Acquisition Partner. Celonis."},
        {"link": "https://www.linkedin.com/in/dwaksmundski", "content": "**Dawn Waksmundski**\n**Talent Acquisition Lead @ DRW**\nTalent Acquisition Recruiter - Experienced Hire. EY."},
        {"link": "https://uk.linkedin.com/in/ella-wickremeratne", "content": "**Ella Wickremeratne**\n**Campus Recruitment Manager at Optiver**\nCampus Recruiter. Optiver."},
        {"link": "https://sg.linkedin.com/in/patricia-rivera-09a8887", "content": "**Patricia Rivera**\n**Talent Acquisition | Tech Recruitment | HFT**\nDRW Trading Group. Jump Trading Group. 10 years 3 months"},
        {"link": "https://www.linkedin.com/in/jessicafriedland", "content": "**Jessica Friedland**\n**Recruiter at Jump Trading, LLC**\nUniversity of Chicago."},
        {"link": "https://uk.linkedin.com/in/andrew-catchpole-1b32455", "content": "**Andrew Catchpole**\n**Talent Acquisition / Business Development Lead**\nDRW. Jump Trading LLC."},
        {"link": "https://hk.linkedin.com/in/marksperanza", "content": "**Mark Speranza**\n**Talent Acquisition, APAC @ Jump Trading**\nRecruiter, Americas & APAC. Moody's Corporation."},
    ]}),

    # ── Consulting: MBB + Big 4 ──
    ("mbb_recruiter", {"results": [
        {"link": "https://www.linkedin.com/in/derekj5", "content": "**Derek Johnson**\n**Global Talent Acquisition Recruiter @ Bain & Company**"},
        {"link": "https://www.linkedin.com/in/lesliejaynehoward", "content": "**Leslie Howard**\n**Campus Recruiter | Talent Acquisition Strategist | BCG**\nI'm a talent acquisition leader specializing in campus recruiting"},
        {"link": "https://www.linkedin.com/in/jufms", "content": "**Julia Baumann**\n**Principal | Private Equity Executive Search**\nTalent Acquisition Specialist. Boston Consulting Group (BCG)."},
        {"link": "https://www.linkedin.com/in/eric-jackson-02598846", "content": "**Eric Jackson**\n**Talent Acquisition Manager at Boston Consulting Group (BCG)**\nHR Recruiter. Services for the UnderServed."},
        {"link": "https://www.linkedin.com/in/andykurtzman", "content": "**Andy Kurtzman**\n**Digital and Strategy Consulting Talent**\nProvided talent acquisition services to multiple businesses and McKinsey Solutions"},
        {"link": "https://www.linkedin.com/in/miller-jackson", "content": "**Miller Jackson**\n**Senior Recruiter at McKinsey & Company**\nEarly Careers Talent Acquisition, Campus Recruiting"},
        {"link": "https://www.linkedin.com/in/anthony-la-rosa-fli", "content": "**Anthony La Rosa**\n**Experienced Hire Talent Acquisition Senior Specialist at Boston Consulting Group (BCG)**\nover five years of"},
        {"link": "https://www.linkedin.com/in/hinalp", "content": "**Hinal Patel**\n**Senior Recruiter @ McKinsey & Company**\nDriving Graduate Recruitment Strategies"},
    ]}),

    ("big4_recruiter", {"results": [
        {"link": "https://www.linkedin.com/in/loripaul18", "content": "**Lori Paul**\n**Talent Acquisition Manager at KPMG**\nKPMG US."},
        {"link": "https://www.linkedin.com/in/jenniferking303", "content": "**Jennifer King**\n**Manager of Talent Acquisition at KPMG US**\nexperienced‑hire recruiting across"},
        {"link": "https://www.linkedin.com/in/gina-vacsulka-3205b123", "content": "**Gina Vacsulka**\n**Talent Acquisition Manager @ PwC**\nTalent Acquisition Recruiter. Verizon Wireless."},
        {"link": "https://www.linkedin.com/in/adrienne-anderson-5b356740", "content": "**Adrienne Anderson**\n**Experienced Talent Acquisition Leader**\nEmployer Branding Expert. Deloitte."},
        {"link": "https://www.linkedin.com/in/lbarnes20906", "content": "**Lauren Barnes**\n**Senior Talent Acquisition Specialist/ Senior Recruiter**\nKPMG US. Towson University."},
        {"link": "https://www.linkedin.com/in/tori-brown-888a9251", "content": "**Tori Brown**\n**Manager, Talent Acquisition - KPMG**\nPassionate, Energetic, Relationship Building Recruiter"},
        {"link": "https://www.linkedin.com/in/charlie-white-7a27ab91", "content": "**Charlie White**\n**Talent Acquisition Manager | Big 4 | Deloitte Consulting**\nTalent Acquisition Sourcing Manager"},
        {"link": "https://www.linkedin.com/in/avery-ching-47007959", "content": "**Avery Ching**\n**Manager - University Talent Acquisition at KPMG US**\nSenior Associate - Campus Recruiter."},
        {"link": "https://www.linkedin.com/in/heather-gardell-93b3436a", "content": "**Heather Gardell**\n**Manager, Talent Acquisition, Experienced Hire**\nKPMG US."},
        {"link": "https://www.linkedin.com/in/elizabeth-abboreno-5469b322", "content": "**Elizabeth Abboreno**\n**KPMG University Talent Acquisition Recruiting Manager**"},
    ]}),

    # ── Growth tech / others (Stripe / Coinbase / Datadog / Snowflake / Oracle / Adobe / Intel / Cisco) ──
    ("growth_tech_recruiter", {"results": [
        {"link": "https://www.linkedin.com/in/dan-supernova", "content": "**Dan Nova**\n**Talent Acquisition @Coinbase**\nCrypto ₿ Ξ | Web3 | Defi"},
        {"link": "https://www.linkedin.com/in/quanwest", "content": "**Quan West**\n**AMER ACQ, PubSec, SLED & LATAM at Snowflake**\nover 5 years of experience in talent acquisition"},
        {"link": "https://www.linkedin.com/in/peteradloff", "content": "**Pete Radloff**\n**Datadog**\nLinkedIn Recruiter and AI-Driven Talent Acquisition Professional"},
        {"link": "https://www.linkedin.com/in/lindsaybrown15", "content": "**Lindsay Brown**\n**Talent Acquisition @ Stripe**\nRecruiter. Stripe."},
        {"link": "https://www.linkedin.com/in/sakshi-sharma-63340a115", "content": "**Sakshi Sharma**\n**Technical Recruiter @ Coinbase**\nTalent Sourcing."},
        {"link": "https://www.linkedin.com/in/anja-pietrowicz-1a470411", "content": "**Anja Pietrowicz**\n**Talent Leader @ Coinbase**\nPrincipal Recruiter. Coinbase."},
        {"link": "https://www.linkedin.com/in/kileyquint", "content": "**Kiley Quint**\n**High-Growth Hiring | Candidate Experience**\nRecruiter. Snowflake."},
        {"link": "https://www.linkedin.com/in/jenny-mckenna", "content": "**Jenny M.**\n**Talent Acquisition @ Datadog**\nRecruiter at Datadog, supporting full-cycle recruiting for G&A"},
        {"link": "https://www.linkedin.com/in/trevorhiltz", "content": "**Trevor Hiltz**\n**Global Recruiter @ Stripe**\nTop Talent Matchmaker. ex-Google."},
        {"link": "https://www.linkedin.com/in/lindsaymasontn", "content": "**Lindsay Mason**\n**Talent @ Coinbase**\nExecutive and Business Recruiting Expert"},
    ]}),

    ("enterprise_tech_recruiter", {"results": [
        {"link": "https://www.linkedin.com/in/tyler-smith-5a5454235", "content": "**Tyler Smith**\n**Talent Acquisition @ Cisco**\nTechnical Recruiter. Cisco."},
        {"link": "https://www.linkedin.com/in/johnlisa22", "content": "**Lisa Penick**\n**Senior Talent Advisor**\nContract Recruiter through Randstad Sourceright. Cisco Systems."},
        {"link": "https://www.linkedin.com/in/triciaguyer", "content": "**Tricia Guyer**\n**Adobe**\nHighly accomplished, agile, global Talent Acquisition Leader"},
        {"link": "https://www.linkedin.com/in/elaporte", "content": "**Eric LaPorte**\n**Senior Executive Recruiter / Sourcer / Talent Acquisition**\nOracle. University of Colorado Colorado Springs."},
        {"link": "https://www.linkedin.com/in/michellesmithoracle", "content": "**Michelle Smith**\n**Senior Principal Talent Advisor, Global Business**\nOracle Consulting, Corporate Development, Oracle Sales and Partner."},
        {"link": "https://www.linkedin.com/in/jsmith1012", "content": "**Jen Smith**\n**Senior Talent Advisor @ Cisco | Silicon One Hardware**\nSenior Technical Recruiter at Cisco"},
        {"link": "https://www.linkedin.com/in/markstevensadobe", "content": "**Mark Stevens**\n**Sr. Director, Talent Acquisition at Adobe**\nTalent Acquisition Leader focused on the selection and recruitment"},
        {"link": "https://www.linkedin.com/in/alex-hayes-8923053b", "content": "**Alex Hayes**\n**Early Careers @ Adobe**\nover 10 years of demonstrated history working in the fast-paced Technology industry"},
        {"link": "https://www.linkedin.com/in/patrush", "content": "**Pat Rush**\n**Talent Acquisition Leader**\nExperience: Cisco."},
        {"link": "https://www.linkedin.com/in/shanewiesjahn", "content": "**Shane Wiesjahn**\n**Lead Talent Partner @ Adobe**\nCertified Diversity Recruiter."},
    ]}),

    # ── INDIA + EARLY CAREERS BATCH (mailmeteor verified pipeline) ──
    ("google_india_recruiter", {"results": [
        {"link": "https://in.linkedin.com/in/perminder-kaur-4b4ba86a", "content": "**Perminder Kaur**\n**Senior Recruiter@Google, India**\nEx-Gartner. Ex-Sapient. Gurgaon, India."},
        {"link": "https://in.linkedin.com/in/nnarendrababu", "content": "**Narendra Babu**\n**Technical Recruiter at Google**\nGoogle Bangalore University. Hyderabad, India."},
        {"link": "https://in.linkedin.com/in/shailajapittie", "content": "**Shailaja Pittie**\n**Executive Recruiting and DEI Practitioner @ Google**\nTalent acquisition leader with over 15 years"},
        {"link": "https://in.linkedin.com/in/shwetha-s-l-7904a924", "content": "**Shwetha S L**\n**Talent Acquisition - Senior Recruiter @ Google**\nBengaluru, Karnataka, India."},
        {"link": "https://in.linkedin.com/in/nitin-mishra-6a10697", "content": "**Nitin Mishra**\n**Recruiting Manager- Google**\nPartnered closely with the executive team, including the India CEO"},
        {"link": "https://in.linkedin.com/in/supriyasahu", "content": "**Supriya Sahu**\n**Technical Recruiter(Google Cloud)**\nGurgaon, India. Trust and Safety, gTech, Sales+ and YouTube."},
        {"link": "https://in.linkedin.com/in/jhoomchoudhary", "content": "**Jhoom Choudhary**\n**Tech Recruiter @ Google**\nBengaluru, Karnataka, India."},
        {"link": "https://in.linkedin.com/in/varun-sharma-b7a1017a", "content": "**Varun Sharma**\n**Senior Technical Recruiter at Google**\nDeloitte India Talent Acquisition Lead"},
        {"link": "https://in.linkedin.com/in/kavyashreeav", "content": "**Kavya Shree**\n**Technical Recruiter @ Google**\nOver 7+Years Experience. Bengaluru, India."},
    ]}),

    ("microsoft_india_recruiter", {"results": [
        {"link": "https://in.linkedin.com/in/rohan-shashank-260b6776", "content": "**Rohan Shashank**\n**Recruiter at Microsoft**\nMicrosoft. Bengaluru, Karnataka, India."},
        {"link": "https://in.linkedin.com/in/pallavi-seth", "content": "**Pallavi Seth**\n**Early Careers Recruiter APAC at Microsoft**\nSpearhead end-to-end early careers talent acquisition across India"},
        {"link": "https://in.linkedin.com/in/ramya-h-r-859155a", "content": "**Ramya H R**\n**Lead Talent Acquisition Specialist @ Microsoft**\nTalent Acquisition Lead. Microsoft. Bengaluru, India."},
        {"link": "https://in.linkedin.com/in/bhaskar-shrotriya-81181613", "content": "**Bhaskar Shrotriya**\n**Early Careers Talent Partner**\nFull Cycle Lateral Recruiter at Microsoft Industry Solutions - India."},
        {"link": "https://in.linkedin.com/in/megha-awasthi", "content": "**Megha Awasthi**\n**Recruiting Leaders at Microsoft**\nLead Recruiter. Microsoft."},
        {"link": "https://in.linkedin.com/in/gouthami-peddi-677a9b58", "content": "**Gouthami Peddi**\n**Recruiter at Microsoft Corporation**\nHyderabad Area, India."},
        {"link": "https://in.linkedin.com/in/manju-singh-68b3b8124", "content": "**Manju Singh**\n**Technical Recruiter at MICROSOFT INDIA**"},
        {"link": "https://in.linkedin.com/in/aakriti-bhasin-756b6932", "content": "**Aakriti Bhasin**\n**Lead Recruiter at Microsoft India**\nTalent Acquisition Specialist. Strategic Hiring Partner."},
        {"link": "https://in.linkedin.com/in/bhagyalaxmireddy", "content": "**Bhagya Laxmi Reddy**\n**Global Talent Acquisition Partner**\nSpecialist Recruiter at Microsoft India."},
        {"link": "https://in.linkedin.com/in/abhilash-v-6459b730", "content": "**Abhilash V**\n**Microsoft**\nTechnical Recruiter at Microsoft, focusing on hiring for Cloud."},
        {"link": "https://in.linkedin.com/in/samdanibasha", "content": "**Syed Sandhani**\n**Passionate Tech Recruiter solving complex hiring**\nTalent acquisition partner in Microsoft for across the teams in India"},
    ]}),

    ("amazon_india_recruiter", {"results": [
        {"link": "https://in.linkedin.com/in/priyanka-arora-787612a9", "content": "**Priyanka Arora**\n**Employer Branding/Recruitment Marketing**\nTalent Acquisition professional with 10+ years of experience across Amazon India"},
        {"link": "https://in.linkedin.com/in/abishr", "content": "**Abish R**\n**Talent Acquisition Leader | 14+ Years in Tech**\nTalent Acquisition Manager - Product and Engineering R&D - India"},
        {"link": "https://in.linkedin.com/in/jeevan-kumar-a-l-815b47111", "content": "**Jeevan Kumar A L**\n**Full Lifecycle Recruiter at Amazon**\nBengaluru, Karnataka, India."},
        {"link": "https://in.linkedin.com/in/pranavpande", "content": "**Pranav Pande**\n**Head of Talent Acquisition, India - University & Early Career Recruiting at Amazon**\nTalent Acquisition Recruiter. Capgemini."},
        {"link": "https://in.linkedin.com/in/nishtha-jha-844804125", "content": "**Nishtha Jha**\n**Early Careers and Tech and Non Tech Hiring**\nBengaluru, India. Full Lifecycle Recruiter II & Program Manager - Amazon University Talent Acquisition (APAC)."},
        {"link": "https://in.linkedin.com/in/priyanka-sinha-3439abb", "content": "**Priyanka Sinha**\n**Technical Recruiter at Amazon**\nSENIOR TECHNICAL RECRUITER | AI-DRIVEN TALENT. Bangalore, India."},
        {"link": "https://in.linkedin.com/in/arul-kumaran-362307a7", "content": "**Arul Kumaran**\n**Talent Acquisition Professional/ Tech Hiring**\nTalent Acquisition Specialist. Amazon."},
        {"link": "https://in.linkedin.com/in/murali-krishna-60548b140", "content": "**Murali Krishna**\n**Senior Technical Recruiter @ Amazon | Tech Hiring**\nHyderabad, Telangana, India."},
        {"link": "https://in.linkedin.com/in/madhuri-alahari-7b669161", "content": "**Madhuri Alahari**\n**Recruiter II @ Amazon**\nRecruiter II at Amazon, helping the world's leading e-commerce company find talent"},
        {"link": "https://in.linkedin.com/in/uday-kumar-b0330778", "content": "**Uday Kumar**\n**Recruiting BP II, Talent Acquisition Team**\nRecruiter. Amazon.in. Hyderabad, Telangana, India."},
    ]}),

    ("salesforce_india_recruiter", {"results": [
        {"link": "https://in.linkedin.com/in/danielmanthri", "content": "**Daniel Manthri**\n**AI-Native Recruiting Leader at Salesforce**\nI lead Technology & Product recruiting at Salesforce across India. Hyderabad Area."},
        {"link": "https://in.linkedin.com/in/jayalakshmi-jayaprakash-851aa094", "content": "**Jayalakshmi Jayaprakash**\n**Hiring Talents @ Salesforce**\nSenior Talent Recruiter at Salesforce. Bangalore Urban, India."},
        {"link": "https://in.linkedin.com/in/swathikosli", "content": "**Swathi K**\n**Talent Acquisition at Salesforce**\nTalent Acquisition Recruiter. Salesforce. Hyderabad Area, India."},
        {"link": "https://in.linkedin.com/in/megha-subramanian", "content": "**Megha Subramanian**\n**Talent Acquisition at Salesforce India**\nHiring Software Engineers. Sourcing Recruiter- Tech, Product & Customer Success Group India."},
        {"link": "https://in.linkedin.com/in/rakeshvisweswaraiah", "content": "**Rakesh Visweswaraiah**\n**Campus Recruiting India Head at Salesforce**\n7 years dedicated to driving recruitment excellence at Salesforce."},
        {"link": "https://in.linkedin.com/in/bhavana-preet-47baa921", "content": "**Bhavana Preet**\n**Talent Acquisition Specialist**\nSenior Recruiter @ Salesforce. Salesforce Bangalore University."},
        {"link": "https://in.linkedin.com/in/g-priyanka-3856b2309", "content": "**G Priyanka**\n**Technical Recruiter at Salesforce**\nHuman Resources Business Partner & Talent Acquisition Business Partner."},
        {"link": "https://in.linkedin.com/in/johnmosesraj", "content": "**John Moses Raj**\n**Talent Acquisition @ Salesforce**\nBengaluru, Karnataka, India."},
    ]}),

    ("adobe_india_recruiter", {"results": [
        {"link": "https://in.linkedin.com/in/agrlankur", "content": "**Ankur Agrawal**\n**Talent Acquisition Leader @ Adobe**\nLeading Engineering hiring for Creative Cloud Products & Platforms Teams for India."},
        {"link": "https://in.linkedin.com/in/maria-leena-dpaul-7a6b0223", "content": "**Maria Leena Dpaul**\n**Talent Acquisition Manager at Adobe**\nBangalore Urban. Adobe. Feb 2022 - Feb 2024."},
        {"link": "https://in.linkedin.com/in/kalyani-tripathi-644a43a7", "content": "**Kalyani Tripathi**\n**Technology Recruiter at Adobe**\nTalent Acquisition Specialist at Adobe. Noida Area, India."},
        {"link": "https://in.linkedin.com/in/anukreeti-chaturvedi-32a842157", "content": "**Anukreeti Chaturvedi**\n**Talent Partner @ Adobe**\nAdobe. Noida, Uttar Pradesh, India."},
        {"link": "https://in.linkedin.com/in/himanshi-goel-3063b7115", "content": "**Himanshi Goel**\n**Talent Recruiter @ Adobe || Sales Hiring**\nHiring India. Noida, Uttar Pradesh, India."},
        {"link": "https://in.linkedin.com/in/virupaksha", "content": "**Virupaksha A**\n**Director Talent Acquisition @ Adobe**\nBengaluru, Karnataka, India."},
        {"link": "https://in.linkedin.com/in/kamranrizvi1987", "content": "**Kamran Rizvi**\n**Sr. Manager, Talent Acquisition at Adobe**\nLead hiring initiatives for our engineering teams across Noida and Bangalore."},
        {"link": "https://in.linkedin.com/in/rajujerin", "content": "**Jerin Raju**\n**University Recruiting Leader | Early Talent Programs**\n10 years of building Adobe India's university recruiting function."},
        {"link": "https://in.linkedin.com/in/vivek-tiwari-05671a116", "content": "**Vivek Tiwari**\n**Senior Talent Partner at Adobe**\nNoida, Uttar Pradesh, India."},
    ]}),

    ("oracle_india_recruiter", {"results": [
        {"link": "https://in.linkedin.com/in/ashok-reddy-69b17115a", "content": "**Ashok Reddy**\n**Principal Talent Advisor (Campus) at Oracle India Pvt Ltd.**\nCampus Recruiter. Oracle. Jun 2019 - Aug 2022."},
        {"link": "https://in.linkedin.com/in/raghavendrashetty", "content": "**Raghavendra Shetty**\n**Senior Director TA - JAPAC & EMEA at Oracle**\nChosen for 'PropelOR' top talent development program at Oracle."},
        {"link": "https://in.linkedin.com/in/sri-hari-v-038393170", "content": "**SRI HARI V**\n**Talent Advisor (Campus Recruiter) @ Oracle**\nCoimbatore, Tamil Nadu, India."},
        {"link": "https://in.linkedin.com/in/deepan-raj", "content": "**Deepan Raj**\n**Sr. Talent Advisor | Hiring the Best**\nAccount Manager and Senior Talent Advisor for Oracle India - Oracle's Cloud."},
        {"link": "https://in.linkedin.com/in/manish-kumar-sinha-he-him-1510b615", "content": "**Manish Kumar Sinha**\n**Principal Talent Advisor at Oracle**\nKarnataka, India."},
        {"link": "https://in.linkedin.com/in/keerthana-nagaraj-2b0196140", "content": "**Keerthana Nagaraj**\n**Campus and Early Careers/ DEI Hiring | Oracle**\nTalent Advisor Campus. University Recruiter."},
        {"link": "https://in.linkedin.com/in/muthurajs", "content": "**Muthurajkumar S**\n**Senior Manager at Oracle India**\nSenior Manager Talent Acquisition. Oracle. Bangalore Urban, Karnataka, India."},
        {"link": "https://in.linkedin.com/in/followsathesh", "content": "**Sathesh Kumar**\n**Senior Director @ Oracle | Talent Acquisition**\nover 17 years of Oracle Talent Acquisition experience."},
        {"link": "https://in.linkedin.com/in/divyashreekt", "content": "**Divyashree KT**\n**Recruiter-2-Oracle Talent Advisor at Oracle India PVT LTD(IDC)**\nBangalore."},
        {"link": "https://in.linkedin.com/in/mandeep-kaur-9a0b1535", "content": "**Mandeep Kaur**\n**Talent Engagement & Acquisition at Oracle**\nOverseen talent need for Oracle Global Services Center (GSC)."},
    ]}),

    ("ibm_india_recruiter", {"results": [
        {"link": "https://in.linkedin.com/in/vaishalisinghibm", "content": "**Vaishali Singh**\n**Talent Acquisition Manager at IBM India Pvt. Ltd.**\nTalent Acquisition. IBM. Dec 2013 - Present."},
        {"link": "https://in.linkedin.com/in/ashish-kumar-a-l-478548147", "content": "**Ashish Kumar A L**\n**Talent Acquisition Recruiter at IBM**\nBangalore Urban, Karnataka, India."},
        {"link": "https://in.linkedin.com/in/sreekanth-varma-1459b913", "content": "**Sreekanth Varma**\n**Team Lead Talent Acquisition**\nLeading Talent Acquisition initiatives for IBM India."},
        {"link": "https://in.linkedin.com/in/sowmya-odeyar-88160062", "content": "**Sowmya Odeyar**\n**Talent Acquisition Partner - IBM India Software Labs**\nBengaluru, Karnataka, India."},
        {"link": "https://in.linkedin.com/in/karthik-t-s", "content": "**Karthik T.S**\n**Product & Technology Recruiter at IBM India software labs**\nLeadership. Technology hiring."},
        {"link": "https://in.linkedin.com/in/vsharatnag", "content": "**V Sharat Nag**\n**Talent Acquisition Partner at IBM India Private Limited**\nBengaluru."},
        {"link": "https://in.linkedin.com/in/adyasha-sahu-5759a629", "content": "**ADYASHA SAHU**\n**Entry Level Hiring Manager**\nPrincipal Talent Acquisition Partner. IBM. Noida Area, India."},
        {"link": "https://in.linkedin.com/in/shylashreemc", "content": "**Shylashree M C**\n**Talent Acquisition Specialist**\nIBM. Bengaluru, Karnataka, India."},
        {"link": "https://in.linkedin.com/in/priyankasbhat", "content": "**Priyanka Bhat**\n**Talent Acquisition Partner - Future Now Center, IBM**\nRecruiter at IBM. Talent Acquisition Recruiter. Sungard."},
        {"link": "https://in.linkedin.com/in/divya-pillai-390aba138", "content": "**Divya Pillai**\n**GDN Team Lead - Hybrid Cloud & Data**\nTalent Acquisition Partner. IBM. Pune, Maharashtra, India."},
    ]}),

    ("cisco_india_recruiter", {"results": [
        {"link": "https://in.linkedin.com/in/priyadharshini-manavalan-100230118", "content": "**Priyadharshini Manavalan**\n**Talent Acquisition Manager at Cisco India Engineering**\nCisco Systems. 19 years 6 months."},
        {"link": "https://in.linkedin.com/in/ravi-kiran-651b8a43", "content": "**Ravi Kiran**\n**Technical Recruiter at Cisco**\nTalent Acquisition Recruiter. Cisco. Bengaluru Area, India."},
        {"link": "https://in.linkedin.com/in/shruthiarvind", "content": "**Shruthi Aravinda**\n**Talent Acquisition Coordinator @ Cisco**\nBangalore Urban, Karnataka, India."},
        {"link": "https://in.linkedin.com/in/rolsondsouza", "content": "**Rolson D'Souza**\n**Talent Acquisition Leader**\nTalent Acquisition Manager - India. Microsoft. Aug 2016 - Aug 2023."},
        {"link": "https://in.linkedin.com/in/disha-dangi-66a9309b", "content": "**Disha Dangi**\n**Senior Recruiter at Cisco #WeAreCisco**\nBengaluru, Karnataka, India."},
        {"link": "https://in.linkedin.com/in/arnabpoddar", "content": "**Arnab Poddar**\n**Leader, Talent Acquisition - Cisco India**\nGlobal HR Early Talent - Recruitment. SAP."},
        {"link": "https://in.linkedin.com/in/amruta-shah", "content": "**Amruta Shah**\n**Strategic Talent Acquisition Partner at Splunk-Cisco**\nHyderabad, Telangana, India."},
        {"link": "https://in.linkedin.com/in/abhishek-bhardwaj-1854749", "content": "**Abhishek Bhardwaj**\n**Global Talent Acquisition Leader**\nTalent Acquisition Leader - IBM Consulting. IBM. Bangalore Urban, Karnataka, India."},
        {"link": "https://in.linkedin.com/in/arun-s-63386a10a", "content": "**Arun S**\n**Talent Acquisition Recruiter**\nCisco. Dec 2019 - Oct 2021. Bengaluru Area, India."},
    ]}),

    ("jpmorgan_india_recruiter", {"results": [
        {"link": "https://in.linkedin.com/in/jigna-thakkar-917160b1", "content": "**Jigna Thakkar**\n**HR - Talent Acquisition at JPMorgan Chase & Co.**\nSenior Recruiter - Talent Acquisition. Citi."},
        {"link": "https://in.linkedin.com/in/ananya-roy-7b5a8780", "content": "**Ananya Roy**\n**Talent acquisition at JPMORGAN**\nBengaluru, Karnataka, India."},
        {"link": "https://in.linkedin.com/in/harshavardhan-ke", "content": "**Harshavardhan KE**\n**Talent Acquisition at JPMorgan Chase**\nAssociate Technical Recruiter."},
        {"link": "https://in.linkedin.com/in/thrinadh-nekkanti-757278aa", "content": "**Thrinadh Nekkanti**\n**Senior Talent Acquisition Partner at JPMorgan Chase & Co**\nex Allegis Group, ex Cisco, recruiter by profession."},
        {"link": "https://in.linkedin.com/in/akshata-t-356615a8", "content": "**Akshata T.**\n**Associate(Manager)Talent Acquisition @ JPMorganChase**\nEnd-to-End Recruitment Expertise."},
        {"link": "https://in.linkedin.com/in/namrata-nandi-86a5a8112", "content": "**Namrata Nandi**\n**Talent acquisition**\nBengaluru, Karnataka, India. JPMorgan Chase & Co. 8 years."},
        {"link": "https://in.linkedin.com/in/yash-kale-0b1ba31b9", "content": "**Yash Kale**\n**Talent Acquisition Specialist at JP Morgan Chase & Co.**\nMumbai, Maharashtra, India."},
        {"link": "https://in.linkedin.com/in/ajith-kumar-n-7123092a", "content": "**Ajith Kumar N**\n**Associate Recruiter @ JPMorgan Chase & Co.**\nBengaluru, Karnataka, India."},
        {"link": "https://in.linkedin.com/in/harshit-bhatt-3144b7123", "content": "**Harshit Bhatt**\n**Associate, Recruiting at JPMorganChase**\nMumbai Area, India."},
        {"link": "https://in.linkedin.com/in/mdrahmathkhan", "content": "**Rahmath Khan**\n**Talent Acquisition @ JPMorgan Chase & Co.**\nHR-Recruiter(Talent Acquisition Group). Tech Mahindra."},
    ]}),

    ("goldman_india_recruiter", {"results": [
        {"link": "https://in.linkedin.com/in/sugandh-sharma", "content": "**Sugandh Sharma**\n**Recruiter @ Goldman Sachs**\nEnhancing Talent Acquisition Strategies. Bengaluru, Karnataka, India."},
        {"link": "https://in.linkedin.com/in/vivek-agnihotri023", "content": "**Vivek Agnihotri**\n**Head of Talent Acquisition at Goldman Sachs**\nBengaluru, Karnataka, India. Feb 2020 - Present."},
        {"link": "https://in.linkedin.com/in/shikha1595", "content": "**Shikha Rana**\n**Talent Acquisition @Goldman Sachs**\nBengaluru, Karnataka, India."},
        {"link": "https://in.linkedin.com/in/manya-makhija-5768a11a3", "content": "**Manya Makhija**\n**Campus Recruiter | Goldman Sachs**\nBengaluru, Karnataka, India. AMS. 2 years."},
        {"link": "https://in.linkedin.com/in/robert-rahul-18a201112", "content": "**Robert Rahul**\n**Talent Acquisition at Goldman Sachs**\nEngineering & Quant Hiring. Bangalore Urban, India."},
        {"link": "https://in.linkedin.com/in/revathy-kamath-4643a854", "content": "**Revathy Kamath**\n**Talent Acquisition - TAA TEAM MANAGER**\nTeam Manager. Goldman Sachs. Apr 2025 - Present. India."},
        {"link": "https://www.linkedin.com/in/krrunal-patel-90525228", "content": "**Krrunal Patel**\n**Talent Acquisition Specialist at Goldman Sachs**"},
        {"link": "https://in.linkedin.com/in/adnan-syed-y", "content": "**Adnan Syed**\n**Head India Recruiting at Optiver | Talent Acquisition Leader**\nEx-Goldman Sachs. Bangalore. Campus Recruitment."},
    ]}),

    ("mbb_india_recruiter", {"results": [
        {"link": "https://in.linkedin.com/in/rajatrawat13", "content": "**Rajat Rawat**\n**Senior Recruiter at McKinsey & Company**\nBest Talent Acquisition Initiative - InfyTQ. Infosys Limited."},
        {"link": "https://in.linkedin.com/in/sushant-guglani-97b8b21ab", "content": "**Sushant Guglani**\n**Talent Acquisition at McKinsey & Company**\nRecruiter, India Consulting Office. McKinsey & Company. Sep 2025."},
        {"link": "https://in.linkedin.com/in/lavanya-krishna-866b60124", "content": "**Lavanya Krishna**\n**Senior Talent Acquisition Professional**\nSenior Recruiter. McKinsey & Company. Mar 2022 - Present. Bengaluru, India."},
        {"link": "https://in.linkedin.com/in/pravin-balaji-04547ba", "content": "**Pravin Balaji**\n**Lead Recruiter at McKinsey & Company**\nSenior Recruiter. McKinsey & Company. Jun 2013 - Jun 2022. Chennai Area, India."},
        {"link": "https://in.linkedin.com/in/neha-malhotra-19861226", "content": "**Neha Malhotra**\n**Manager of Recruiting at McKinsey & Company**\nSenior Lead Recruiter. McKinsey & Company. Jul 2011 - Present."},
        {"link": "https://in.linkedin.com/in/anoushka-panwar-0062b2186", "content": "**Anoushka Panwar**\n**Junior Recruiter - McKinsey & Company**\nRecruiter @ McKinsey. Gurugram, Haryana, India."},
        {"link": "https://in.linkedin.com/in/urvashi-sharma-ba872118", "content": "**Urvashi Sharma**\n**Talent Acquisition Manager - BCG Vantage**\nRecruiting Lead. Senior Talent Acquisition Consultant."},
        {"link": "https://in.linkedin.com/in/vibhorg", "content": "**Vibhor Gupta**\n**BCG | Technology, Digital & AI Recruiting**\nBain & Company | BCG. 15 years of global recruiting experience."},
        {"link": "https://in.linkedin.com/in/neha-dua-837540154", "content": "**Neha Dua**\n**Senior Talent Acquisition Specialist at Boston Consulting Group**\nRecruiter. BCG GAMMA."},
        {"link": "https://in.linkedin.com/in/rajni-singh-3b94742", "content": "**Rajni Singh**\n**People & Talent Leader | Leadership Hiring**\nIndia Recruitment Lead for the Business Capability Network (BCN) at Bain."},
    ]}),

    ("big4_india_recruiter", {"results": [
        {"link": "https://in.linkedin.com/in/nidhi-gupta-634ab422", "content": "**Nidhi Gupta**\n**Talent Acquisition Manager at Deloitte**\nSkills Hired: Java, Azure, BigData, Fullstack Developers. India."},
        {"link": "https://in.linkedin.com/in/dhwani-goyal-70605bbb", "content": "**Dhwani Goyal**\n**Early careers Recruiter at Deloitte USI**\nAssistant Manager - Talent Acquisition. Campus Recruiter - Futureforce APAC."},
        {"link": "https://in.linkedin.com/in/rohini-sreenath-70551b93", "content": "**Rohini Sreenath**\n**XLRI | HR | Talent Acquisition at EY**\nEY India. DEI. Hiring for Risk Consulting."},
        {"link": "https://in.linkedin.com/in/geeta-verma-0423616", "content": "**Geeta Verma**\n**Talent Acquisition Leader II Executive Recruiter II Advocate**\nKPMG. Gurugram, Haryana, India."},
        {"link": "https://in.linkedin.com/in/pankhurisaluja", "content": "**Pankhuri Saluja**\n**Hiring @ Deloitte | Ex-PwC | Ex-KPMG**\nTalent Acquisition Lead. Deloitte. Mar 2022 - Present. Gurugram."},
        {"link": "https://in.linkedin.com/in/rakesh-jain-9005774", "content": "**Rakesh Jain**\n**Talent Acquisition Leader, India. Ex Deloitte, KPMG, Accenture**\nWith nearly a decade."},
        {"link": "https://in.linkedin.com/in/anamika-kumari-51a804147", "content": "**Anamika Kumari**\n**Corporate Recruiter | Strategic Talent Sourcing & Full-Cycle Hiring**\nKPMG India. Engineering & Early Career Talent."},
        {"link": "https://in.linkedin.com/in/preeti-chauhan-4269181b8", "content": "**Preeti Chauhan**\n**Tech Recruiter @KPMG India**\nGovernment and Public sector - Hiring Specialist. KPMG India. Jul 2025."},
        {"link": "https://in.linkedin.com/in/shweta-jangale-5a9440a9", "content": "**Shweta Jangale**\n**Early Talent hiring**\nUniversity Relations, Engagement & Branding. KPMG India."},
        {"link": "https://in.linkedin.com/in/shweta-tripathi-", "content": "**Shweta Tripathi**\n**Analyst @KPMG | Recruiter | Sourcing Specialist**\nTalent Acquisition Specialist and recruiter."},
    ]}),

    ("early_careers_india_recruiter", {"results": [
        {"link": "https://in.linkedin.com/in/priyanka-jobanputra-63964090", "content": "**Priyanka Jobanputra**\n**Early Careers Talent Acquisition & Program Manager**\nRecruiter - Early Careers. Associate - Early Careers Recruiter."},
        {"link": "https://in.linkedin.com/in/nikhil-kumar-s", "content": "**Nikhil Kumar S**\n**Early Careers & Campus Recruiter**\nUniversity Relations and Hiring. India's premier B-Schools."},
        {"link": "https://in.linkedin.com/in/liya-ar-383629b7", "content": "**Liya AR**\n**Talent Acquisition Specialist, Early Careers - AVEVA**\nBengaluru, Karnataka, India. 10+ years in Early Careers."},
        {"link": "https://in.linkedin.com/in/tanya-aggrawal-051098", "content": "**Tanya Aggrawal**\n**Early Careers/Campus Hiring Specialist**\nSenior Talent Acquisition Specialist. AML RightSource."},
        {"link": "https://in.linkedin.com/in/monika-dhinwa", "content": "**Monika Dhinwa**\n**Early Careers & Campus Recruiter**\nCampus Events & Employer Branding. Talent Acquisition Executive."},
        {"link": "https://in.linkedin.com/in/raveena-gowda-706696206", "content": "**Raveena Gowda**\n**Talent Acquisition | Early Careers | Campus Recruiter | lateral hiring**\nIndia. Planned and executed campus and Off Campus recruiting strategy."},
        {"link": "https://in.linkedin.com/in/aanchal-singh-06766221b", "content": "**Aanchal Singh**\n**Campus Recruitment | Early Careers Hiring**\nUniversity Relations | Talent Acquisition."},
        {"link": "https://in.linkedin.com/in/rajhsreedharan", "content": "**Rajkiran Sreedharan**\n**Senior Recruiter - Early Careers @Silicon Labs**\nTalent Acquisition Specialist & University Relations."},
        {"link": "https://in.linkedin.com/in/dhallpankaj", "content": "**Pankaj Dhall**\n**Campus Hiring & Early Careers**\nTalent Acquisition Leader."},
    ]}),

    ("quant_funds_recruiter", {"results": [
        {"link": "https://www.linkedin.com/in/david-vaccarello-190a6926", "content": "**David Vaccarello**\n**Talent Acquisition Partner at Millennium Management**\nGlobal Equities, Quantitative Strategies and Shared Services Technology."},
        {"link": "https://www.linkedin.com/in/mari-m-62a42b62", "content": "**Mari M.**\n**Talent Acquisition at Schonfeld**\nInfrastructure Recruiter. Schonfeld."},
        {"link": "https://www.linkedin.com/in/jiayinli", "content": "**Jiayin Li**\n**Quant Recruiting & Business Development at Tower Research Capital**\nPartner with executive leadership on strategic talent acquisition initiatives."},
        {"link": "https://www.linkedin.com/in/millerallison", "content": "**Allison Miller**\n**Senior Recruiting Manager**\nPoint72. 10 years 2 months. Talent Acquisition Senior Manager."},
        {"link": "https://www.linkedin.com/in/zo%C3%AB-harris-hohne-88511912a", "content": "**Zoë Harris-Hohne**\n**Talent Acquisition at Tower Research Capital**\nTalent Acquisition Recruiter. Northwestern Mutual."},
        {"link": "https://www.linkedin.com/in/jordanallison", "content": "**Jordan Decker**\n**Global Campus Recruiting at Point72**\nRecruiter, University & Emerging Talent. Meta."},
        {"link": "https://in.linkedin.com/in/thakkarchirag", "content": "**Chirag Thakkar**\n**TA - Millennium | Ex - Goldman Sachs**\nMillennium. Sep 2022 - Present. Technology Recruiter."},
        {"link": "https://www.linkedin.com/in/katarina-tornich", "content": "**Katarina Tornich**\n**Manager Talent Acquisition, Quant Trading and Research**\nTower Research Capital. Feb 2025."},
        {"link": "https://www.linkedin.com/in/brendantowey", "content": "**Brendan Towey**\n**Global Head of Talent Acquisition Operations at Millennium Management**\nTechnology Recruiter. Bloomberg LP."},
        {"link": "https://in.linkedin.com/in/prernajain143", "content": "**Prerna Jain**\n**Recruiter @ D. E. Shaw | Hiring top talent for Financial Research | Talent Acquisition**\nD. E. Shaw India Private Limited."},
        {"link": "https://www.linkedin.com/in/anthony-o-malley-411104aa", "content": "**Anthony O'Malley**\n**Recruiter at the D. E. Shaw Group**\nTalent Acquisition. Riskified. Jan 2022 - Feb 2024."},
        {"link": "https://www.linkedin.com/in/peter-appel-5836584", "content": "**Peter Appel**\n**Business Development @ Balyasny | Recruitment Strategy**\nAQR Capital Management. VP - Talent Acquisition - Quant Trading."},
        {"link": "https://www.linkedin.com/in/daveprezioso", "content": "**Dave Prezioso**\n**Balyasny Asset Management LP**\nApr 2015 - Dec 2020. Bridgewater Associates. Talent Acquisition."},
    ]}),

    # ── Stripe / Coinbase / Plaid / Twitter / Snap / Robinhood ──
    ("stripe_india_recruiter", {"results": [
        {"link": "https://in.linkedin.com/in/sowmya-chintamani", "content": "**Sowmya Chintamani**\n**Technical Recruiter at Stripe**\nBengaluru, Karnataka, India."},
        {"link": "https://in.linkedin.com/in/gopal-kharwat", "content": "**Gopal Kharwat**\n**Talent@Anthropic**\nTalent - APAC. Anthropic. Talent - India. Stripe."},
        {"link": "https://in.linkedin.com/in/uma-kashwani-b338601b", "content": "**Uma Kashwani**\n**Building Stripe Development Centre India**\nSetting the Bangalore R & D unit by bringing top industry talent."},
        {"link": "https://in.linkedin.com/in/vshinde18", "content": "**Vaishnavi Shinde**\n**Recruiter at Stripe | MBA (HR)**\nBoolean Search. End-to-end recruiting."},
        {"link": "https://in.linkedin.com/in/ravisankar-g-2a307123", "content": "**Ravisankar G**\n**Recruiting Manager - APAC at Stripe**\nBengaluru, Karnataka, India. Mar 2025 - Present."},
        {"link": "https://in.linkedin.com/in/zfraqbl", "content": "**Zafar A**\n**Recruiter at Stripe | Ex-Amazon**\nBengaluru, Karnataka, India."},
        {"link": "https://in.linkedin.com/in/omerkhalid7411466884", "content": "**Omer Khalid**\n**Global Talent Partner - B2B SaaS, Fintech**\nStripe International. Bengaluru, Karnataka, India."},
        {"link": "https://in.linkedin.com/in/karishma-borah", "content": "**Karishma Borah**\n**University Recruiting | Scaling Teams with Impact**\nTalent Acquisition Recruiter. Stripe."},
        {"link": "https://in.linkedin.com/in/altonabraham", "content": "**Alton Abraham**\n**Core Business Recruiter at Stripe, Inc.**\nBangalore Urban, Karnataka, India."},
        {"link": "https://in.linkedin.com/in/rajvibhatt7", "content": "**Rajvi Bhatt**\n**Recruiting at Stripe | Ex-Amazon**\nPassionate Tech and Non-Tech Recruiter."},
    ]}),

    ("coinbase_india_recruiter", {"results": [
        {"link": "https://in.linkedin.com/in/uphar-sharma-3887ab51", "content": "**Uphar Sharma**\n**Global Talent Acquisition Partner**\nSenior Talent Acquisition Partner. Coinbase. Mar 2021 - May 2026. India."},
        {"link": "https://in.linkedin.com/in/yourtechrecruiter", "content": "**Darshit Kanani**\n**Talent Acquisition Leader | Coinbase | Atlassian | ISB**\nRecruiter - R&D Talent Acquisition. Atlassian. Bengaluru."},
        {"link": "https://in.linkedin.com/in/maria-mathew-79ab401a1", "content": "**Maria Mathew**\n**Recruiter @ Coinbase | MSc Psychology (HRDM)**\nCoinbase (Contract) - Remote. Bengaluru, Karnataka, India."},
        {"link": "https://in.linkedin.com/in/riya-gupta-4236bb211", "content": "**Riya Gupta**\n**Scaling Global Teams @ Coinbase**\nLead Technical Recruiter. Coinbase. May 2021."},
        {"link": "https://in.linkedin.com/in/mahesh47kaushik", "content": "**Mahesh Kaushik**\n**Tech Recruiter (Product, Engineering) at Coinbase**\nCoinbase. May 2022 - May 2026. Chennai."},
        {"link": "https://in.linkedin.com/in/sharath-kashyap-he-him-his-bb16ba45", "content": "**Sharath Kashyap**\n**Recruiting Leader**\nTalent Acquisition Leader (India & Poland). LegalZoom. Lead - Talent Acquisition. Coinbase."},
        {"link": "https://in.linkedin.com/in/pawan-singh-26096685", "content": "**Pawan Singh**\n**2X Founding Recruiter || Ex-Coinbase and Redpin**\nOver ten years of experience in talent acquisition, including leadership roles at Coinbase."},
    ]}),

    ("accenture_india_recruiter", {"results": [
        {"link": "https://in.linkedin.com/in/jaishree-s-68296321a", "content": "**Jaishree S**\n**HR - Talent Acquisition Specialist / HR Recruiter at Accenture**\nBengaluru, Karnataka, India."},
        {"link": "https://in.linkedin.com/in/kshipra-udhoji-50300861", "content": "**Kshipra Udhoji**\n**Manager - Talent Acquisition | Accenture**\nProfessional Recruiter with 14 years of experience. Mumbai, Maharashtra, India."},
        {"link": "https://in.linkedin.com/in/poojaa-p-0b5778243", "content": "**Poojaa P**\n**Senior Recruiter - Talent Acquisition at Accenture**\nBengaluru, Karnataka, India."},
        {"link": "https://in.linkedin.com/in/kaushal-shetty-03a41b1b2", "content": "**Kaushal Shetty**\n**Talent Acquisition Recruiter (MEA) at Accenture**\nBengaluru, Karnataka, India."},
        {"link": "https://in.linkedin.com/in/shubham-kakkar-a9a162104", "content": "**Shubham Kakkar**\n**Senior Lead Recruiting operations at Accenture, Bangalore**\nAccenture in India."},
        {"link": "https://in.linkedin.com/in/alen-thomas-44433b257", "content": "**Alen Thomas**\n**Talent Acquisition at Accenture India Pvt Ltd.**\nAccenture. Aug 2024 - Present. Bengaluru, Karnataka, India."},
        {"link": "https://in.linkedin.com/in/soni-singh-124a616b", "content": "**SONI SINGH**\n**Talent Acquisition Senior Analyst (IT Recruiter) at Accenture**\nIndia."},
        {"link": "https://in.linkedin.com/in/kevin-rodrigues-a3a90118b", "content": "**Kevin Rodrigues**\n**Executive Talent acquisition**\nAccenture. Mumbai, Maharashtra, India."},
    ]}),

    ("indian_it_recruiter", {"results": [
        {"link": "https://in.linkedin.com/in/neha-gaur-a5a65886", "content": "**Neha Gaur**\n**Talent Acquisition Specialist at Tata Consultancy Services**\nNoida, Uttar Pradesh, India. Talent Acquisition - BFSI."},
        {"link": "https://in.linkedin.com/in/moorthym", "content": "**Moorthy M**\n**Talent Acquisition Lead at Cognizant**\nLead Technical Recruiter. IDC Technologies."},
        {"link": "https://in.linkedin.com/in/meghna-biswas-8956a1206", "content": "**Meghna Biswas**\n**HR Recruiter Talent Acquisition TCS**\nKolkata, West Bengal, India."},
        {"link": "https://in.linkedin.com/in/mithun-maharana-a5b29b293", "content": "**Mithun Maharana**\n**Technical Recruiter at TCS | Talent Acquisition Group-Centralised**\nIndia."},
        {"link": "https://in.linkedin.com/in/vishal-gupta", "content": "**Vishal Gupta**\n**Talent Acquisition Specialist @Cognizant**\nSr. Technical Recruiter. R1 RCM."},
        {"link": "https://in.linkedin.com/in/kevivguevara", "content": "**Vivekananthan V.**\n**Talent Acquisition Specialist at TCS**\nTechnical Recruiter. Swagatham Resources Management India."},
        {"link": "https://in.linkedin.com/in/gaurav-singh24", "content": "**Gaurav Singh**\n**Campus recruiter at Capgemini**\nTalent Acquisition Analyst - Campus recruiter. Noida, Uttar Pradesh, India."},
        {"link": "https://in.linkedin.com/in/avneet-singh-614868198", "content": "**Avneet Singh**\n**HR Recruiter - Talent Acquisition - Lateral Hiring - Cognizant**\nCognizant. Chandigarh University. India."},
        {"link": "https://in.linkedin.com/in/aurthurvictor", "content": "**Aurthur V.**\n**Talent Acquisition @ Infosys**\nTalent Mapping, AI for Recruiting. Infosys Bangalore University."},
        {"link": "https://in.linkedin.com/in/naga-9b6444314", "content": "**Naga**\n**Talent Acquisition Specialist**\nExperience: Infosys. Malla Reddy College of Engineering & Technology."},
    ]}),

    ("twitter_snap_plaid_recruiter", {"results": [
        {"link": "https://www.linkedin.com/in/jamesbraack", "content": "**James Braack**\n**Manager, Talent Attraction & Engagement Snap Inc.**\nLead Recruiter - People, R4R, Legal, Finance, Securities, and Communications. Snap Inc. Jun 2021 - Mar 2022."},
        {"link": "https://www.linkedin.com/in/miguel-chucaralao", "content": "**Miguel Chucaralao**\n**Technical Recruiter @ Plaid!**\nFirst-gen, Latino immigrant and college grad. Experienced in building recruiting."},
        {"link": "https://www.linkedin.com/in/sophiejasinski", "content": "**Sophie Anne Zimmerman**\n**Recruiting @ GC AI (ex-Plaid)**\nFounding Lead Recruiter. Point Card. Talent Acquisition Leadership."},
        {"link": "https://www.linkedin.com/in/jessicadlee", "content": "**Jessica Lee**\n**Global Talent Acquisition Leader | Talent Advisor**\nPlaid. State University of New York at Buffalo."},
        {"link": "https://www.linkedin.com/in/emmitt-smith-art", "content": "**Emmitt Smith**\n**Talent Acquisition at Robinhood**\nRecruiter & Sourcer | Base & Coinbase Developer Platform. Coinbase. Oct 2024."},
        {"link": "https://www.linkedin.com/in/lauren-zaroukian", "content": "**Lauren Zaroukian**\n**Talent Matching Specialist | Talent Partner | Senior Sourcer | Senior Recruiter**\nTalent Acquisition Expert - EX Roblox EX Robinhood. Upstart."},
        {"link": "https://www.linkedin.com/in/alainamanning", "content": "**Alaina Manning**\n**Talent Acquisition Lead | Ex-Block**\nSenior Technical Recruiter. Twitter. Mar 2020."},
    ]}),

    ("meta_early_career_recruiter", {"results": [
        {"link": "https://uk.linkedin.com/in/jessica-plant-3b15b944", "content": "**Jessica Plant**\n**Senior Technical Recruiter (Early Career) @ Meta**\nNottingham Trent University. United Kingdom."},
        {"link": "https://www.linkedin.com/in/kellylewis3", "content": "**Kelly Lewis**\n**Talent @ Roblox**\nAI/ML Early Career Recruiting for our Safety teams. Meta. 8 years 8 months."},
        {"link": "https://www.linkedin.com/in/kellyorenstein", "content": "**Kelly Thwaits**\n**University Recruiting Manager at Facebook**\nUniversity Recruiting Lead / Full Cycle University Recruiter. Meta. Jul 2014 - Feb 2017."},
        {"link": "https://www.linkedin.com/in/tristan-ogorman", "content": "**Tristan O'Gorman**\n**Senior Talent Acquisition Partner, Early Career @ GM | Ex-Meta**\nTechnical Recruiter for the Rotational Product Manager program."},
        {"link": "https://www.linkedin.com/in/sliakris", "content": "**Samantha Liakris**\n**Global Recruiting Leadership @ Meta**\nRedesigned and automated the recruiter prescreen. NORAM SWE University Recruiting Manager."},
        {"link": "https://www.linkedin.com/in/jamiethai", "content": "**Jamie Thai**\n**Recruiting Leader @ Meta**\nSenior Technical Recruiter, University Recruiting for Data Science Analytics."},
        {"link": "https://www.linkedin.com/in/jennykfernandez", "content": "**Jenny Fernandez**\n**Team Lead, Early Career Programs @ General Motors**\nSenior Technical Recruiter, Early Career Talent. Meta. May 2020 - Apr 2025."},
        {"link": "https://www.linkedin.com/in/shirley-de-la-cruz-24225239", "content": "**Shirley De La Cruz**\n**Emerging Talent Recruiter**\nMeta. Campus Recruiting Manager (Consultant)."},
        {"link": "https://www.linkedin.com/in/suzie-pustell", "content": "**Suzie Pustell**\n**Staffing @ Netflix | Talent Acquisition**\nMeta. Feb 2025 - Feb 2026. Austin, Texas. Early Career Recruiter & Hiring Program Manager."},
        {"link": "https://www.linkedin.com/in/rhyanguidry", "content": "**Rhyan Guidry**\n**UX Research, University Recruiting at Meta**\nBay Area Design [BAD] Recruiter : Technical Recruiter. TEKsystems."},
    ]}),

    ("india_campus_recruiter", {"results": [
        {"link": "https://in.linkedin.com/in/soumita-mazumder", "content": "**Soumita Mazumder**\n**Campus Recruitment at Morgan Stanley**\nCampus Recruiter. Morgan Stanley. Sep 2022 - Present. Mumbai, Maharashtra, India."},
        {"link": "https://in.linkedin.com/in/madhura-girkar-12850069", "content": "**Madhura Girkar**\n**Campus Recruiter | NL Dalmia | PGDM-HR 2017-19**\nCampus Recruiter. Morgan Stanley. Aug 2020 - Dec 2025. Mumbai."},
        {"link": "https://in.linkedin.com/in/shrey-kanungo", "content": "**Shrey Kanungo**\n**India Lead - Early Careers Hiring @ Bank of America**\nAt Goldman Sachs, managed end-to-end campus and lateral hiring across India."},
        {"link": "https://in.linkedin.com/in/shreya-n-kumar-07b287131", "content": "**Shreya N Kumar**\n**Campus Recruiter - Atlassian | Ex Goldman Sachs | Ex Deloitte**\nBengaluru, Karnataka, India."},
        {"link": "https://in.linkedin.com/in/soumyabhatnagar97", "content": "**Soumya Bhatnagar**\n**Campus Recruiter | Goldman Sachs**\nSBM NMIMS Mumbai. India. High-volume and niche."},
        {"link": "https://in.linkedin.com/in/saloni-dhage-a4926783", "content": "**Saloni Dhage**\n**Recruitment - Early Careers @ Goldman Sachs**\nCampus & lateral hiring across India & Philippines with focus on diversity."},
        {"link": "https://in.linkedin.com/in/clarakurian", "content": "**Clara Kurian**\n**Senior Campus Recruiter |Ex-LinkedIn, Goldman Sachs|**\nDatabricks. Stella Maris College. Bengaluru, Karnataka, India."},
        {"link": "https://in.linkedin.com/in/allavihasan", "content": "**Allavi Hasan**\n**Campus Recruiting at Nomura | Ex - LinkedIn**\nAssistant Vice President - Early Careers. Nomura. Mar 2025. Goldman Sachs. Associate, Campus Recruiter."},
    ]}),
]

# Note: This file represents a sample. The user can extend SEARCHES with more
# results from web_search to grow the list. Run the parser to dedupe + CSV.


def parse_query_company(content: str, query_slug: str = "") -> str:
    # First try the third "bold" line (the LinkedIn headline), which is usually
    # like "Senior Recruiter at Google" or "Recruiting @ Meta"
    # Pattern: "at" or "@" followed by 1–5 words. Allow mixed-case connectors
    # like "of", "the", "and" so we can capture "Bank of America".
    company_pat = r"\b(?:at|@)\s+((?:[A-Z][\w&]{1,30}(?:\s+(?:[A-Z][\w&]{1,30}|[a-z]{1,8})){0,4}))"
    bolds = NAME_RE.findall(content)
    if len(bolds) >= 3:
        headline = bolds[2]
        m = re.search(company_pat, headline)
        if m:
            return normalize_company(m.group(1).strip())
    # Fallback: try second bold (the job title) with same pattern
    if len(bolds) >= 2:
        m = re.search(company_pat, bolds[1])
        if m:
            return normalize_company(m.group(1).strip())
    # Last resort: try full content
    m = re.search(company_pat, content)
    if m:
        return normalize_company(m.group(1).strip())
    # Fallback: derive from slug
    if query_slug:
        slug_to_co = {
            "google_recruiter": "Google",
            "microsoft_recruiter": "Microsoft",
            "meta_recruiter": "Meta",
            "amazon_recruiter": "Amazon",
            "apple_recruiter": "Apple",
            "netflix_recruiter": "Netflix",
            "nvidia_recruiter": "Nvidia",
            "salesforce_recruiter": "Salesforce",
            "adobe_recruiter": "Adobe",
            "goldman_sachs_recruiter": "Goldman Sachs",
            "jpmorgan_recruiter": "JPMorgan",
            "morgan_stanley_recruiter": "Morgan Stanley",
            "bank_of_america_recruiter": "Bank of America",
            "citi_recruiter": "Citi",
            "wells_fargo_recruiter": "Wells Fargo",
            "blackrock_recruiter": "BlackRock",
            "capital_one_recruiter": "Capital One",
            "citadel_recruiter": "Citadel",
            "jane_street_recruiter": "Jane Street",
            "two_sigma_recruiter": "Two Sigma",
            "hrt_recruiter": "Hudson River Trading",
            "bridgewater_recruiter": "Bridgewater Associates",
            "jump_optiver_drw_recruiter": "Jump/Optiver/DRW",
            "mbb_recruiter": "McKinsey/BCG/Bain",
            "big4_recruiter": "Deloitte/PwC/EY/KPMG",
            "growth_tech_recruiter": "Stripe/Coinbase/Datadog/Snowflake",
            "enterprise_tech_recruiter": "Oracle/Adobe/Intel/Cisco",
            "google_india_recruiter": "Google India",
            "microsoft_india_recruiter": "Microsoft India",
            "amazon_india_recruiter": "Amazon India",
            "salesforce_india_recruiter": "Salesforce India",
            "adobe_india_recruiter": "Adobe India",
            "oracle_india_recruiter": "Oracle India",
            "ibm_india_recruiter": "IBM India",
            "cisco_india_recruiter": "Cisco India",
            "jpmorgan_india_recruiter": "JPMorgan India",
            "goldman_india_recruiter": "Goldman Sachs India",
            "mbb_india_recruiter": "McKinsey/BCG/Bain India",
            "big4_india_recruiter": "Deloitte/PwC/EY/KPMG India",
            "early_careers_india_recruiter": "Early Careers India",
            "quant_funds_recruiter": "Millennium/Point72/Schonfeld/Tower",
            "stripe_india_recruiter": "Stripe India",
            "coinbase_india_recruiter": "Coinbase India",
            "accenture_india_recruiter": "Accenture India",
            "indian_it_recruiter": "TCS/Cognizant/Capgemini/Infosys India",
            "twitter_snap_plaid_recruiter": "Twitter/Snap/Plaid/Robinhood",
            "meta_early_career_recruiter": "Meta Early Career",
            "india_campus_recruiter": "India Campus (BofA/GS/MS)",
        }
        return normalize_company(slug_to_co.get(query_slug, query_slug.replace("_", " ").title()))
    return ""


# Map messy variants that the regex pulls out → clean canonical names.
COMPANY_ALIASES = {
    # Bank naming
    "JPMorgan Chase": "JPMorgan",
    "JPMorganChase": "JPMorgan",
    "JP Morgan": "JPMorgan",
    # Quant / HF
    "Hudson River": "Hudson River Trading",
    "Bridgewater": "Bridgewater Associates",
    "Boston Consulting Group": "BCG",
    "Bain": "Bain & Company",
    "Citadel Securities": "Citadel",
    "McKinsey": "McKinsey & Company",
    "Jump Trading Group": "Jump Trading",
    # Wells Fargo partial match
    "Wells": "Wells Fargo",
    # Misc
    "KPMG US": "KPMG",
    "Cisco Systems": "Cisco",
    "Adobe Systems": "Adobe",
    "NVIDIA": "Nvidia",
}


def normalize_company(name: str) -> str:
    if not name:
        return ""
    name = name.strip().rstrip(",.;:")
    if name in COMPANY_ALIASES:
        return COMPANY_ALIASES[name] or ""
    return name


def extract_title(content: str) -> str:
    bolds = NAME_RE.findall(content)
    if len(bolds) >= 2:
        return bolds[1].strip()
    return ""


def extract_name(content: str) -> str:
    bolds = NAME_RE.findall(content)
    if bolds:
        return bolds[0].strip()
    return ""


def extract_location(content: str) -> str:
    # Get the first line that has a comma-separated location-like pattern
    for line in content.split("\n")[:6]:
        # Pattern like "City, State, Country" or "City, Country"
        m = re.match(r"^([A-Z][a-zA-Z\s]+,\s*[A-Z][a-zA-Z\s]+(?:,\s*[A-Z][a-zA-Z\s]+)?)", line.strip())
        if m:
            return m.group(1).strip()
    return ""


def main():
    OUT_CSV.parent.mkdir(parents=True, exist_ok=True)

    seen = set()
    leads = []

    for query_slug, payload in SEARCHES:
        for r in payload.get("results", []):
            link = r.get("link", "")
            m = LINKEDIN_RE.search(link)
            if not m:
                continue
            username = m.group(1).lower()
            if username in seen:
                continue
            seen.add(username)
            content = r.get("content", "") or r.get("snippet", "")
            leads.append({
                "name": extract_name(content),
                "title": extract_title(content),
                "company": parse_query_company(content, query_slug),
                "linkedin": f"https://www.linkedin.com/in/{m.group(1)}",
                "username": m.group(1),
                "location": extract_location(content),
                "source_query": query_slug,
            })

    # Sort by company for readability
    leads.sort(key=lambda x: (x["company"].lower(), x["name"].lower()))

    fields = ["name", "title", "company", "linkedin", "username", "location", "source_query"]
    with OUT_CSV.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for lead in leads:
            w.writerow(lead)

    print(f"Wrote {len(leads)} unique leads to {OUT_CSV}")
    print()
    print("Breakdown by company:")
    from collections import Counter
    c = Counter(l["company"] for l in leads)
    for co, n in c.most_common():
        print(f"  {co:30s}  {n}")


if __name__ == "__main__":
    main()