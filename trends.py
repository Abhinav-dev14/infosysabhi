import os
import re
import sys
import argparse
from collections import Counter
from urllib.parse import urlparse

import matplotlib.pyplot as plt
from dotenv import load_dotenv
from serpapi import GoogleSearch


load_dotenv()

# Common domains that usually are not product brands for this chart.
GENERIC_SITES = {
    "amazon",
    "wikipedia",
    "reddit",
    "youtube",
    "facebook",
    "instagram",
    "twitter",
    "x",
    "linkedin",
    "pinterest",
    "ebay",
    "target",
    "walmart",
}

STOPWORDS = {
    "best",
    "buy",
    "shop",
    "official",
    "store",
    "online",
    "for",
    "with",
    "and",
    "the",
    "in",
    "of",
    "to",
}


def get_serpapi_key() -> str:
    """Read SerpAPI key from env with support for both common variable names."""
    api_key = os.getenv("SERPAPI_API_KEY") or os.getenv("SERP_API_KEY")
    if not api_key:
        raise ValueError(
            "Missing SerpAPI key. Set SERPAPI_API_KEY (or SERP_API_KEY) in .env."
        )
    return api_key


def normalize_brand(text: str) -> str:
    """Normalize potential brand names for stable counting and chart labels."""
    cleaned = re.sub(r"[^A-Za-z0-9& ]+", " ", text or "").strip()
    cleaned = re.sub(r"\s+", " ", cleaned)
    if not cleaned:
        return "Unknown"
    return " ".join(word.capitalize() for word in cleaned.split()[:3])


def extract_brand_from_link(link: str) -> str:
    """Try to infer brand from domain name (e.g. nike.com -> Nike)."""
    if not link:
        return ""

    try:
        host = urlparse(link).netloc.lower()
    except ValueError:
        return ""

    host = host.replace("www.", "")
    domain_part = host.split(".")[0]

    if not domain_part or domain_part in GENERIC_SITES:
        return ""
    return normalize_brand(domain_part)


def extract_brand_from_title(title: str, prompt: str) -> str:
    """Fallback brand extraction from title tokens when domain is too generic."""
    if not title:
        return "Unknown"

    # Keep the first semantic segment first, then parse words.
    segment = re.split(r"[-|:]", title)[0]
    prompt_words = {w.lower() for w in re.findall(r"[A-Za-z0-9]+", prompt)}
    words = re.findall(r"[A-Za-z0-9&]+", segment)

    filtered = [
        w
        for w in words
        if w.lower() not in STOPWORDS and w.lower() not in prompt_words and len(w) > 1
    ]

    if not filtered:
        return "Unknown"
    return normalize_brand(filtered[0])


def fetch_organic_results(prompt: str, num_results: int, location: str) -> list[dict]:
    """Execute SerpAPI Google search and return organic results list."""
    params = {
        "q": prompt,
        "engine": "google",
        "location": location,
        "hl": "en",
        "gl": "us",
        "num": num_results,
        "api_key": get_serpapi_key(),
    }
    search = GoogleSearch(params)
    results = search.get_dict()
    return results.get("organic_results", [])


def build_brand_frequency(organic_results: list[dict], prompt: str) -> Counter:
    """Build frequency map from search results using link-first extraction."""
    brands: list[str] = []

    for item in organic_results:
        link = item.get("link", "")
        title = item.get("title", "")

        brand = extract_brand_from_link(link)
        if not brand:
            brand = extract_brand_from_title(title, prompt)
        brands.append(brand)

    return Counter(brands)


def plot_brand_frequency(brand_counts: Counter, prompt: str, top_n: int = 10) -> None:
    """Draw the frequency chart in the style you asked for."""
    top_items = brand_counts.most_common(top_n)
    labels = [item[0] for item in top_items]
    counts = [item[1] for item in top_items]

    fig, ax = plt.subplots(figsize=(10, 6))
    bars = ax.bar(labels, counts, color="#2D7DB3", edgecolor="black", linewidth=0.6)

    ax.set_title("Search Result Frequency by Brand", fontsize=16)
    ax.set_xlabel("Brand", fontsize=12)
    ax.set_ylabel("Mentions", fontsize=12)
    ax.set_ylim(0, max(counts) + 1)
    plt.xticks(rotation=45, ha="right")

    for bar, count in zip(bars, counts):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 0.05,
            str(count),
            ha="center",
            va="bottom",
            fontsize=11,
            fontweight="bold",
        )

    plt.tight_layout()
    plt.show()


def search_trends(prompt: str, num_results: int = 20, location: str = "India") -> Counter:
    """Search via SerpAPI, print result details, and render brand frequency chart."""
    print(f"\n[SEARCH] Query: {prompt}")
    organic = fetch_organic_results(prompt=prompt, num_results=num_results, location=location)

    if not organic:
        print("[X] No organic results found.")
        return Counter()

    print(f"[OK] Found {len(organic)} organic results:\n")
    for idx, item in enumerate(organic, start=1):
        print(f"{idx}. {item.get('title', 'N/A')}")
        print(f"   Link: {item.get('link', 'N/A')}")
        print(f"   Snippet: {item.get('snippet', 'N/A')}\n")

    brand_counts = build_brand_frequency(organic_results=organic, prompt=prompt)
    plot_brand_frequency(brand_counts=brand_counts, prompt=prompt)

    print("[CHART] Chart displayed successfully.")
    print("[TOP BRANDS]", brand_counts.most_common(10))
    return brand_counts


def parse_args() -> argparse.Namespace:
    """Parse optional CLI args so script can run non-interactively."""
    parser = argparse.ArgumentParser(
        description="Search trends with SerpAPI and display a brand frequency chart."
    )
    parser.add_argument(
        "prompt",
        nargs="?",
        default="",
        help="Search prompt, e.g. Shoes, Laptops, Headphones",
    )
    parser.add_argument(
        "--num-results",
        type=int,
        default=20,
        help="Number of organic results to request from SerpAPI (default: 20).",
    )
    parser.add_argument(
        "--location",
        default="India",
        help="Search location for SerpAPI (default: India).",
    )
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    user_prompt = args.prompt.strip()

    if not user_prompt:
        try:
            user_prompt = input("Enter your search prompt (e.g. Shoes, Laptops): ").strip()
        except KeyboardInterrupt:
            print("\n[INFO] Input cancelled by user. Exiting.")
            sys.exit(0)

    if not user_prompt:
        print("[WARNING] No prompt provided. Exiting.")
        sys.exit(0)

    try:
        search_trends(user_prompt, num_results=args.num_results, location=args.location)
    except KeyboardInterrupt:
        print("\n[INFO] Execution interrupted by user.")