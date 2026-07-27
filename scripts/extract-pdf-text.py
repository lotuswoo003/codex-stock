import argparse
from pathlib import Path

from pypdf import PdfReader


def main() -> None:
    parser = argparse.ArgumentParser(description="Extract searchable UTF-8 text from a PDF.")
    parser.add_argument("pdf", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()

    reader = PdfReader(args.pdf)
    pages = []
    for index, page in enumerate(reader.pages, start=1):
        pages.append(f"\n===== PDF PAGE {index} =====\n")
        pages.append(page.extract_text() or "")

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text("".join(pages), encoding="utf-8")
    print(f"{args.output} ({len(reader.pages)} pages)")


if __name__ == "__main__":
    main()
