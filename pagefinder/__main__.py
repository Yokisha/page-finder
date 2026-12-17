import argparse
import sys

from pagefinder.documents import load
from pagefinder.evaluate import evaluate
from pagefinder.overview import facts, key_sentences
from pagefinder.search import PageFinder
from pagefinder.server import make_server


def main():
    parser = argparse.ArgumentParser(prog="pagefinder")
    commands = parser.add_subparsers(dest="command", required=True)
    ask = commands.add_parser("ask", help="answer one question")
    ask.add_argument("question")
    check = commands.add_parser("evaluate", help="measure answers against a question file")
    check.add_argument("questions")
    serve = commands.add_parser("serve", help="open a local web page")
    serve.add_argument("--port", type=int, default=8400)
    overview = commands.add_parser("overview", help="show the most central sentences")
    details = commands.add_parser("facts", help="list years, percentages, units and definitions")
    for command in (ask, check, serve, overview, details):
        command.add_argument("--documents", nargs="+", required=True, metavar="FILE")
    options = parser.parse_args()

    sentences, empty_pages = load(options.documents)
    for name, page in empty_pages:
        print(f"No readable text: {name}, page {page}", file=sys.stderr)

    if options.command == "overview":
        for sentence in key_sentences(sentences):
            print(f"- {sentence.text} ({sentence.document}, page {sentence.page})")
        return
    if options.command == "facts":
        for kind, sentence in facts(sentences):
            print(f"{kind}: {sentence.text} ({sentence.document}, page {sentence.page})")
        return

    finder = PageFinder(sentences)
    if options.command == "ask":
        answers = finder.ask(options.question)
        for answer in answers:
            print(f"{answer.quote}\n  {answer.document}, page {answer.page}\n")
        if not answers:
            print("Not found in these documents.")
    elif options.command == "evaluate":
        for name, value in evaluate(finder, options.questions).items():
            print(f"{name}: {value}")
    else:
        with make_server(finder, options.port) as server:
            print(f"Open http://127.0.0.1:{options.port} and press Ctrl+C to stop")
            try:
                server.serve_forever()
            except KeyboardInterrupt:
                pass


if __name__ == "__main__":
    main()
