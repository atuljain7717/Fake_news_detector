"""
generate_sample_dataset.py
---------------------------
Generates a small SAMPLE Fake.csv and True.csv so the project can be trained
and run completely offline, without needing to download anything.

IMPORTANT:
For production-grade accuracy (95%+), replace these sample files with the
full Kaggle "Fake and Real News Dataset" (see README.md -> Dataset Download).
This generator exists purely so `python train.py` works out-of-the-box.
"""

import csv
import random

random.seed(42)

REAL_TEMPLATES = [
    "The {org} announced on {day} that it will {action} in response to {topic}, "
    "according to officials briefed on the matter. The decision follows months of "
    "deliberation among {group} and is expected to take effect by {time}. "
    "Analysts say the move reflects a broader shift in {field} policy, while "
    "critics argue more transparency is needed before implementation.",
    "Researchers at {org} published a peer-reviewed study in {field} showing that "
    "{topic} has measurable effects on {group}. The study, which tracked data over "
    "{time}, was funded by {org2} and reviewed by independent scientists before "
    "publication. The authors caution that further research is required to confirm "
    "the long-term implications of the findings.",
    "City officials confirmed that {org} will invest in {topic} infrastructure over "
    "the next {time}, citing growing demand from {group}. The plan, approved after a "
    "public hearing, allocates funding for {action} and includes oversight from an "
    "independent committee. Local representatives say the project will be reviewed "
    "annually to ensure accountability.",
    "According to a report released by {org}, {topic} rates have changed significantly "
    "in the past {time}, based on data collected from {group}. Government economists "
    "attribute the trend to {field} factors and note that similar patterns have been "
    "observed in neighboring regions. The full report is available on the agency's "
    "official website.",
    "{org} held a press conference on {day} to clarify its position on {topic}, "
    "emphasizing that all statements were reviewed by legal and communications teams. "
    "Spokespeople reiterated that the organization remains committed to {action} and "
    "will provide updates to {group} as the situation develops.",
]

FAKE_TEMPLATES = [
    "SHOCKING: You won't believe what {org} is hiding about {topic}! Insiders say "
    "{group} have been secretly planning to {action} and the mainstream media REFUSES "
    "to report it. Share this before it gets DELETED! Wake up, people â€” this changes "
    "EVERYTHING you thought you knew.",
    "BREAKING!!! Anonymous source reveals that {org} covered up the truth about "
    "{topic} for {time}. Doctors are stunned, scientists are speechless, and {group} "
    "are demanding answers NOW. They don't want you to see this, but we got the proof. "
    "Forward to everyone you know before they take it down!",
    "Miracle discovery: {field} expert claims {topic} can be reversed overnight using "
    "a method that {org} doesn't want you to know about! {group} who tried it "
    "reported unbelievable results in just {time}. Click here before this article "
    "disappears forever!!!",
    "EXPOSED: Leaked documents allegedly show {org} secretly plotting to {action} "
    "without telling {group}. The deep state and {org2} are reportedly working "
    "together to silence anyone who speaks the truth about {topic}. This is bigger "
    "than you think.",
    "You won't see this on the news! {group} are FURIOUS after discovering that "
    "{org} lied about {topic} for {time}. Experts who tried to warn the public were "
    "silenced, but this banned report finally tells the REAL story everyone deserves "
    "to know.",
]

ORGS = ["the government", "a major tech company", "the World Health Organization",
        "a leading university", "the central bank", "a Fortune 500 corporation",
        "the national health agency", "a state legislature", "the United Nations",
        "a defense contractor"]
ORGS2 = ["foreign investors", "a secret committee", "global elites", "a pharmaceutical giant",
         "an unnamed think tank", "international regulators"]
TOPICS = ["climate policy", "vaccine safety", "the economy", "data privacy",
          "election security", "public health", "renewable energy", "immigration reform",
          "artificial intelligence", "food safety", "tax reform", "cybersecurity"]
GROUPS = ["local residents", "small business owners", "parents", "scientists",
          "factory workers", "college students", "retirees", "healthcare workers",
          "farmers", "taxpayers"]
ACTIONS = ["expand its operations", "tighten regulations", "cut funding", "launch a new initiative",
           "restructure its workforce", "increase oversight", "release new guidelines",
           "halt the project", "introduce new legislation", "raise prices"]
FIELDS = ["economic", "environmental", "medical", "technological", "social", "agricultural"]
DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]
TIMES = ["six months", "two years", "a decade", "several weeks", "five years", "a few days"]


def fill(template: str) -> str:
    """Fill a template string with randomly chosen placeholder values."""
    return template.format(
        org=random.choice(ORGS),
        org2=random.choice(ORGS2),
        topic=random.choice(TOPICS),
        group=random.choice(GROUPS),
        action=random.choice(ACTIONS),
        field=random.choice(FIELDS),
        day=random.choice(DAYS),
        time=random.choice(TIMES),
    )


def generate_rows(templates, n: int):
    rows = []
    subjects = ["politics", "world news", "business", "health", "technology", "us news"]
    for i in range(n):
        template = random.choice(templates)
        text = fill(template) + " " + fill(random.choice(templates))
        title = text.split(".")[0][:90]
        rows.append({
            "title": title,
            "text": text,
            "subject": random.choice(subjects),
            "date": f"{random.randint(1,28)}-{random.randint(1,12)}-{random.randint(2018,2024)}",
        })
    return rows


def write_csv(path: str, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["title", "text", "subject", "date"])
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    n_per_class = 500
    write_csv("Fake.csv", generate_rows(FAKE_TEMPLATES, n_per_class))
    write_csv("True.csv", generate_rows(REAL_TEMPLATES, n_per_class))
    print(f"Generated Fake.csv and True.csv with {n_per_class} rows each.")
