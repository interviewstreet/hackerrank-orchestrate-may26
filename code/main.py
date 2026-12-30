import asyncio
import csv
from pathlib import Path

from agent_v1 import support_agent_v1

SAMPLE_TICKETS_PATH = Path(__file__).parent.parent / "support_tickets" / "sample_support_tickets.csv"

async def run():
    # load all sample questions from the file - support_tickets/sample_support_tickets.csv
    with open(SAMPLE_TICKETS_PATH, encoding="utf-8") as file:
        sample_questions = list(csv.DictReader(file))

    first_question = sample_questions[0]

    await support_agent_v1(first_question)

    # suppor agent v1 is supposed to print the recorded result
    # no return value as of now

def main() -> None:
    print("Hello from support-agent!")
    asyncio.run(run())

if __name__ == "__main__":
    main()
