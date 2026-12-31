import argparse
import asyncio
import csv
from pathlib import Path

from agent_v1 import support_agent_v1

TICKETS_FOLDER = Path(__file__).parent.parent / "support_tickets"

# runtime argument -> (input file, output file)
FILES = {
    0: ("sample_support_tickets.csv", "sample_output.csv"),
    1: ("support_tickets.csv", "output.csv"),
}

OUTPUT_COLUMNS = ["issue", "subject", "company", "response", "product_area", "status", "request_type", "justification"]

async def run(mode):
    input_file, output_file = FILES[mode]

    with open(TICKETS_FOLDER / input_file, encoding="utf-8") as file:
        questions = list(csv.DictReader(file))

    with open(TICKETS_FOLDER / output_file, "w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=OUTPUT_COLUMNS)
        writer.writeheader()

        for index, question in enumerate(questions, start=1):
            print(f"===== ticket {index} of {len(questions)} =====")

            result = await support_agent_v1(question)

            writer.writerow({
                "issue": question["Issue"],
                "subject": question["Subject"],
                "company": question["Company"],
                **result,
            })
            file.flush() # save each row right away, so a crash does not lose the finished tickets

    print("output written to", output_file)

def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", type=int, choices=[0, 1], help="0 = sample tickets, 1 = real tickets")
    args = parser.parse_args()

    asyncio.run(run(args.mode))

if __name__ == "__main__":
    main()
