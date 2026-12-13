"""Team-specific settings.

Seed rule (Task 2b): the random seed is the sum of the last four digits of all
team members' student IDs. We interpret "last four digits" as the 4-digit
number formed by them, e.g. IDs ...1234, ...5678 and ...9012 give 1234 + 5678 + 9012 = 15924.

Team (4 members): Arif Yalçınkaya, Arda Serim, Ali Cemil Özdemir, Barış Sevinç.
Seed = 5774 + 5090 + 4419 + 1017 = 16300.
(Before the fourth member joined, the seed was 15283; those MediDrone results are
archived in results/archive/medidrone_seed15283/.)

Written for this project with AI assistance (Claude); see AI_USAGE_AND_SECTION7.md.
"""
TEAM_MEMBERS = ["Arif Yalçınkaya", "Arda Serim", "Ali Cemil Özdemir", "Barış Sevinç"]
STUDENT_ID_LAST4 = [5774, 5090, 4419, 1017]


def team_seed():
    if STUDENT_ID_LAST4 is None:
        raise SystemExit("Set STUDENT_ID_LAST4 in team_config.py first.")
    return sum(STUDENT_ID_LAST4)


# Seeds of the tiny ground-truth instances (fixed, so they are reproducible).
TINY_INSTANCES = [(7, 7), (8, 8), (9, 9)]     # (number of customers, seed)

# Augerat Set A benchmarks (Task 2a). Place the .vrp files from CVRPLIB in data/.
BENCHMARKS = ["A-n32-k5", "A-n45-k6", "A-n60-k9", "A-n80-k10"]
