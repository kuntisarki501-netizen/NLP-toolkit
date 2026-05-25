#!/usr/bin/env python3
"""
AI Toolkit CLI — summarize, translate, and analyse sentiment using the Google Gemini API.
Powered by the official google-genai SDK (GA, 2025+).
"""

import argparse
import json
import os
import sys
import textwrap

from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

# ── Colour helpers ────────────────────────────────────────────────────────────

RESET  = "\033[0m"
BOLD   = "\033[1m"
CYAN   = "\033[36m"
GREEN  = "\033[32m"
YELLOW = "\033[33m"
RED    = "\033[31m"
DIM    = "\033[2m"

def header(title: str, colour: str = CYAN) -> str:
    bar = "─" * (len(title) + 4)
    return f"\n{colour}{BOLD}┌{bar}┐\n│  {title}  │\n└{bar}┘{RESET}\n"

def wrap(text: str, width: int = 80, indent: str = "  ") -> str:
    return textwrap.fill(text, width=width, initial_indent=indent,
                         subsequent_indent=indent)

# ── Gemini client ─────────────────────────────────────────────────────────────

def get_client() -> genai.Client:
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        print(
            f"{RED}Error:{RESET} GEMINI_API_KEY not found.\n"
            f"  Add it to a {BOLD}.env{RESET} file or export it as an env var.\n"
            f"  Get a free key at: https://aistudio.google.com/apikey",
            file=sys.stderr,
        )
        sys.exit(1)
    return genai.Client(api_key=api_key)


def call_gemini(
    client: genai.Client,
    system: str,
    user: str,
    model: str = "gemini-2.5-flash",
) -> str:
    response = client.models.generate_content(
        model=model,
        contents=user,
        config=types.GenerateContentConfig(
            system_instruction=system,
            max_output_tokens=1024,
            temperature=0.3,
        ),
    )
    return response.text.strip()

# ── Feature handlers ──────────────────────────────────────────────────────────

def summarize(client: genai.Client, text: str, length: str) -> None:
    length_map = {
        "short":  "one concise sentence",
        "medium": "two or three sentences",
        "long":   "a detailed paragraph",
    }
    detail = length_map.get(length, "two or three sentences")

    system = (
        "You are a precise summarisation assistant. "
        "Return only the summary — no preamble, no labels, no markdown."
    )
    prompt = f"Summarise the following text in {detail}:\n\n{text}"

    print(header("SUMMARY", CYAN))
    result = call_gemini(client, system, prompt)
    print(wrap(result))
    print()


def translate(client: genai.Client, text: str, target_lang: str) -> None:
    system = (
        "You are a professional translator. "
        "Return only the translated text — no preamble, no labels, no markdown."
    )
    prompt = f"Translate the following text into {target_lang}:\n\n{text}"

    print(header(f"TRANSLATION → {target_lang.upper()}", YELLOW))
    result = call_gemini(client, system, prompt)
    print(wrap(result))
    print()


def sentiment(client: genai.Client, text: str, detailed: bool) -> None:
    if detailed:
        system = (
            "You are a sentiment analysis expert. "
            "Respond ONLY with a valid JSON object — no markdown fences, no extra text. "
            "The object must contain exactly these keys: "
            '"label" (one of: Positive, Negative, Neutral, Mixed), '
            '"score" (float 0.0–1.0, your confidence), '
            '"emotions" (array of up to 3 detected emotions as strings), '
            '"reasoning" (one sentence explaining your verdict).'
        )
        prompt = f"Analyse the sentiment of this text:\n\n{text}"
        raw = call_gemini(client, system, prompt)

        # strip accidental markdown fences if the model adds them
        clean = raw.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()

        try:
            data = json.loads(clean)
        except json.JSONDecodeError:
            print(f"{RED}Could not parse detailed sentiment response:{RESET}\n{raw}")
            return

        label     = data.get("label", "Unknown")
        score     = float(data.get("score", 0.0))
        emotions  = data.get("emotions", [])
        reasoning = data.get("reasoning", "")

        colour = {
            "Positive": GREEN, "Negative": RED,
            "Neutral": DIM, "Mixed": YELLOW,
        }.get(label, RESET)

        bar_filled = int(score * 20)
        bar = f"[{'█' * bar_filled}{'░' * (20 - bar_filled)}]"

        print(header("SENTIMENT ANALYSIS", colour))
        print(f"  {BOLD}Label     :{RESET} {colour}{label}{RESET}")
        print(f"  {BOLD}Confidence:{RESET} {bar} {score:.0%}")
        print(f"  {BOLD}Emotions  :{RESET} {', '.join(emotions) if emotions else 'N/A'}")
        print(f"  {BOLD}Reasoning :{RESET}")
        print(wrap(reasoning))

    else:
        system = (
            "You are a sentiment analysis assistant. "
            "Reply with exactly one word — one of: Positive, Negative, Neutral, Mixed. "
            "No punctuation, no explanation."
        )
        prompt = f"What is the sentiment of this text?\n\n{text}"
        result = call_gemini(client, system, prompt, model="gemini-2.5-flash")

        label = result.strip().capitalize()
        colour = {
            "Positive": GREEN, "Negative": RED,
            "Neutral": DIM, "Mixed": YELLOW,
        }.get(label, RESET)

        print(header("SENTIMENT", colour))
        print(f"  {colour}{BOLD}{label.upper()}{RESET}")

    print()

# ── CLI plumbing ──────────────────────────────────────────────────────────────

def read_input(args_text: list[str] | None, from_stdin: bool) -> str:
    if from_stdin or not sys.stdin.isatty():
        text = sys.stdin.read().strip()
        if not text:
            print(f"{RED}Error:{RESET} No text received from stdin.", file=sys.stderr)
            sys.exit(1)
        return text
    if args_text:
        return " ".join(args_text)
    print(
        f"{RED}Error:{RESET} Provide text via positional args or pipe it in with --stdin.",
        file=sys.stderr,
    )
    sys.exit(1)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ai-toolkit",
        description=f"{BOLD}AI Toolkit CLI (Gemini){RESET} — summarize, translate, and analyse sentiment.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=textwrap.dedent("""\
            examples:
              python ai_toolkit.py summarize "Your long text here..." --length short
              python ai_toolkit.py translate "Bonjour le monde" --lang English
              python ai_toolkit.py sentiment "I love this!" --detailed
              cat article.txt | python ai_toolkit.py summarize --stdin --length long
        """),
    )
    parser.add_argument(
        "--model", default="gemini-2.5-flash",
        help="Gemini model to use (default: gemini-2.5-flash)",
    )
    parser.add_argument("--stdin", action="store_true", help="Read input text from stdin")

    sub = parser.add_subparsers(dest="command", required=True, metavar="COMMAND")

    # summarize
    p_sum = sub.add_parser("summarize", aliases=["sum", "s"], help="Summarise text")
    p_sum.add_argument("text", nargs="*", help="Text to summarise")
    p_sum.add_argument(
        "--length", choices=["short", "medium", "long"], default="medium",
        help="Summary length (default: medium)",
    )

    # translate
    p_tr = sub.add_parser("translate", aliases=["tr", "t"], help="Translate text")
    p_tr.add_argument("text", nargs="*", help="Text to translate")
    p_tr.add_argument(
        "--lang", default="Spanish", metavar="LANGUAGE",
        help="Target language (default: Spanish)",
    )

    # sentiment
    p_se = sub.add_parser("sentiment", aliases=["se", "sent"], help="Analyse sentiment")
    p_se.add_argument("text", nargs="*", help="Text to analyse")
    p_se.add_argument(
        "--detailed", action="store_true",
        help="Return label, confidence, emotions, and reasoning",
    )

    return parser


def main() -> None:
    parser = build_parser()
    args   = parser.parse_args()
    text   = read_input(args.text, args.stdin)
    client = get_client()
    cmd    = args.command

    if cmd in ("summarize", "sum", "s"):
        summarize(client, text, args.length)
    elif cmd in ("translate", "tr", "t"):
        translate(client, text, args.lang)
    elif cmd in ("sentiment", "se", "sent"):
        sentiment(client, text, args.detailed)
    else:
        parser.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()