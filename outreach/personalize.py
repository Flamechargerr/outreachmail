"""
Generates a personalized email body for each contact from the
candidate_profile.md content and a Jinja-style template.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from enrich import Contact


@dataclass
class Profile:
    name: str = ""
    email: str = ""
    phone: str = ""
    linkedin: str = ""
    github: str = ""
    portfolio: str = ""
    one_liner: str = ""
    skills: list[str] = None
    experiences: list[str] = None
    seeking: list[str] = None
    school: str = ""

    def __post_init__(self):
        if self.skills is None:
            self.skills = []
        if self.experiences is None:
            self.experiences = []
        if self.seeking is None:
            self.seeking = []


def load_profile(path: Path) -> Profile:
    if not path.exists():
        return Profile()
    text = path.read_text(encoding="utf-8")
    p = Profile()

    # quick + dirty markdown parsing (good enough, no extra deps)
    for line in text.splitlines():
        if line.startswith("- **Email**:"):
            p.email = line.split(":", 1)[1].strip()
        elif line.startswith("- **Phone**:"):
            p.phone = line.split(":", 1)[1].strip()
        elif line.startswith("- **LinkedIn**:"):
            p.linkedin = line.split(":", 1)[1].strip()
        elif line.startswith("- **GitHub**:"):
            p.github = line.split(":", 1)[1].strip()
        elif line.startswith("- **Portfolio**:"):
            p.portfolio = line.split(":", 1)[1].strip()
        elif line.startswith("**Seeking**"):
            pass

    name_match = re.search(r"^# Candidate Profile:\s*(.+)$", text, re.MULTILINE)
    if name_match:
        p.name = name_match.group(1).strip()

    seeking_match = re.search(r"## Seeking\s*\n((?:- .+\n?)+)", text)
    if seeking_match:
        p.seeking = [l.strip("- ").strip() for l in seeking_match.group(1).splitlines() if l.strip()]

    skills_match = re.search(r"## Technical Skills\s*\n((?:- .+\n?)+)", text)
    if skills_match:
        skills_line = skills_match.group(1)
        p.skills = re.findall(r"\*\*([^*]+)\*\*", skills_line)
        if not p.skills:
            p.skills = [s.strip("- ").strip() for s in skills_line.splitlines() if s.strip()]

    p.one_liner = "3rd-year Data Science student at MIT Manipal, building in AI/ML, LLMs, RAG, and quantitative finance."
    p.school = "MIT Manipal"

    return p


def render_email(c: Contact, profile: Profile, sender_addr: str, physical_address: str) -> tuple[str, str]:
    """
    Returns (subject, body). Body is plain text with proper line breaks.
    """
    first_name = c.first.capitalize() if c.first else "there"
    company = c.company or c.domain.split(".")[0].capitalize() if c.domain else "your team"
    role_hint = _pick_relevant_role(c.title, profile)

    skills_str = ", ".join(profile.skills[:4]) if profile.skills else "Python, SQL, ML/AI"

    subject = f"{profile.name} — {role_hint} application ({company})"

    body = f"""Hi {first_name},

{profile.one_liner} Your work on {company}'s hiring caught my eye — I'm reaching out because {role_hint} openings at {company} align directly with what I've been building.

A few highlights that map to your roles:
- Intellect (FinTech) — built an EMI collection platform with Python/SQL/Spark; cut manual reporting ~40%.
- MedRAG — production RAG over medical KBs using LangChain + FAISS (+30% answer accuracy).
- QuantEdge — Spark + PostgreSQL ETL with Streamlit quant signals (NLP + time-series).
- J.P. Morgan Forage — natural-gas pricing engine + credit-risk model with logistic regression + FICO bucketing.

Skills: {skills_str}.

If {company} has any {role_hint} or adjacent internships open (or know someone I should talk to), I'd really appreciate a referral or a 10-min chat. Resume + portfolio attached / linked below.

{profile.linkedin}
{profile.github}
{profile.portfolio}

Thank you for your time — completely understand if the timing isn't right.

—
{physical_address}
You received this because I found your profile as a recruiter for {company}. If you'd prefer not to hear from me again, reply "unsubscribe" and I'll remove you immediately: {sender_addr}
"""
    return subject, body


def _pick_relevant_role(title: str, profile: Profile) -> str:
    """Pick a role that matches both the recruiter's title and the candidate's seeking list."""
    title_l = title.lower() if title else ""
    if any(k in title_l for k in ["quant", "research", "model"]):
        return "Quantitative Research"
    if any(k in title_l for k in ["data", "analytics", "analyst"]):
        return "Data Science / Analytics"
    if any(k in title_l for k in ["ml", "ai", "machine learning", "engineer"]):
        return "ML/AI Engineering"
    if any(k in title_l for k in ["tech", "software", "swe"]):
        return "Software Engineering"
    # fallback — Data Science is the user's primary target
    return "Data Science"


def main() -> int:
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument("--profile", type=Path, default=Path("../candidate_profile.md"))
    p.add_argument("--sender-addr", default="tripathy.anamay23@gmail.com")
    p.add_argument("--physical-address",
                   default="MIT Manipal, Madhava Nagar, Manipal, Karnataka 576104, India")
    p.add_argument("--contact-name", default="Test Recruiter")
    p.add_argument("--contact-title", default="Talent Acquisition")
    p.add_argument("--contact-company", default="Acme Capital")
    args = p.parse_args()

    profile = load_profile(args.profile)
    c = Contact(name=args.contact_name, first=args.contact_name.split()[0].lower(),
                title=args.contact_title, company=args.contact_company)
    subject, body = render_email(c, profile, args.sender_addr, args.physical_address)
    print(f"Subject: {subject}\n")
    print(body)
    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main())