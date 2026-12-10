"""Fixed synthetic context cases. Held-out rows are excluded from tuning."""

from evaluations.cases import evidence

BACKGROUND = (
    ("account", "User account welcome guide",
     "Set the name displayed in collaborative workspaces. Users can review their profile from the account menu."),
    ("audit", "Audit event export",
     "Choose a department in the security console and export events for calendar months as an archive."),
    ("invoice", "Invoice approval guidelines",
     "The cost centre owner reviews purchase orders, checks the currency of the invoice and forwards it to Finance."),
    ("meeting", "Retro meeting agenda",
     "List two improvements for the next sprint. Record one owner and one observable completion condition."),
    ("facilities", "Facilities building entry",
     "Staff must sign in visitors at the north entrance. Badges issued at reception remain active until 7 pm."),
    ("feedback", "Proposal feedback survey",
     "Respondents selected design clarity, mobile performance and accessible navigation as the most important criteria."),
    ("hiring", "Hiring panel checks",
     "The panel records one example of task ownership and one example of navigating stakeholder feedback."),
    ("privacy", "Personal data guidance",
     "Delete obsolete contact lists according to the retention schedule. Record the deletion in the internal register."),
    ("regional", "Regional logistics update",
     "The loading dock accepts local deliveries before noon. International orders continue through the west warehouse."),
    ("asset", "Brand image gallery",
     "Photography can be downloaded from the gallery in screen and print sizes. Review permission notes before reuse."),
    ("training", "Internal training report",
     "The onboarding cohort completed a self-guided module. Verified completion remains required for later workshops."),
    ("schedule", "Office schedule",
     "Operations posted the weekly meeting calendar online. Team leads can request an alternative time."),
)


def case(
    key: str, split: str, query: str, records: tuple, facts: dict[str, str],
    required: tuple[str, ...] = (), budget: int = 1150,
) -> dict:
    return {
        "id": key,
        "split": split,
        "input": {
            "version": 1,
            "query": query,
            "records": [evidence(*record) for record in (*BACKGROUND, *records)],
            "required_ids": list(required),
            "budget_chars": budget,
        },
        "facts": facts,
    }


def cases() -> tuple[dict, ...]:
    return (
        case("supplier-list-price", "development", "What is Harbor Labs' current seat price in USD?", (
            ("unrelated", "Last June's reseller sheet", "A former reseller listed a Tern Systems package for USD 52."),
            ("current", "Harbor Labs seat price", "Harbor Labs costs USD 36 per seat in September."),
        ), {"current": "USD 36"}),
        case("permit-deadline", "development", "When is the October lake access permit filing deadline?", (
            ("correct", "October lake permit notice", "Submit the lake access permit by October 6 at noon."),
            ("other", "Summer dock permit notice", "Dock access permits for this summer closed on June 12."),
        ), {"correct": "October 6 at noon"}),
        case("compare-support-hours", "development", "Compare the Silver and Gold plan support hours", (
            ("silver", "Silver plan support hours", "The Silver plan includes 20 support hours each quarter."),
            ("gold", "Gold plan support hours", "The Gold plan includes 48 support hours each quarter."),
            ("bronze", "Bronze plan support", "Bronze plan customers sign up for a monthly support clinic."),
        ), {"silver": "20 support hours", "gold": "48 support hours"}),
        case("mandatory-inclusion", "development", "What does the access token renewal playbook say?", (
            ("control", "Emergency control record", "The incident commander must countersign an emergency exception."),
            ("renewal", "Access token renewal schedule", "Rotate access tokens every 45 days."),
        ), {"control": "incident commander must countersign", "renewal": "every 45 days"}, required=("control",)),
        case("late-query", "held-out", "When is the warehouse refrigeration annual inspection date?", (
            ("prior", "Warehouse storage permit", "The refrigeration filing was previously due January 4."),
            ("video", "Annual safety training recap", "The video mentions inspection scheduling without a confirmed date."),
            ("power", "Warehouse refrigeration electricity report", "The cold room used 442 kWh this quarter."),
            ("updated", "Warehouse refrigeration inspection date notice", "The annual visit is confirmed for March 8 at 14:30."),
        ), {"updated": "March 8 at 14:30"}),
        case("competing-release-notices", "held-out", "What are rev A and rev B's reported Alta release dates?", (
            ("draft", "Alta release revision A", "Revision A listed an expected release of April 22."),
            ("approved", "Alta release revision B", "Revision B set the approved release date to May 13."),
            ("other", "Alta press mentions", "The marketing team is waiting on final sign-off for launch language."),
        ), {"draft": "April 22", "approved": "May 13"}),
        case("diacritics-and-currency", "held-out", "Quel est le tarif mensuel par siège pour L'Étoile ?", (
            ("tarif", "Tarif mensuel pour L'Étoile", "Le tarif pour L'Étoile est de 41 € par siège."),
            ("tarif-equinoxe", "Tarif mensuel pour Équinoxe", "Équinoxe facture 49 € par unité facturable."),
        ), {"tarif": "41 € par siège"}),
        case("alias-without-lexical-overlap", "held-out",
             "How long does the kitty cleanup subscription suspend collections?", (
                 ("article", "Subscription suspension configuration", "Collections can resume automatically after a time window."),
                 ("billing", "Community kitten charity billing", "A former help post mentioned 12 days before charges resume."),
                 ("answer", "FCP restoration delay", "Feline Care Plan invoices restart after 17 days."),
             ), {"answer": "17 days"}, budget=760),
    )
