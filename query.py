import os
import requests
from collections import defaultdict

username = os.environ.get("LEETCODE_USERNAME", "")
LEETCODE_SESSION = os.environ.get("LEETCODE_SESSION", "")
CSRF_TOKEN = os.environ.get("LEETCODE_CSRF", "")

if not username or not LEETCODE_SESSION or not CSRF_TOKEN:
    print("Missing required environment variables. Set all three:")
    print('  export LEETCODE_USERNAME="your_username"')
    print('  export LEETCODE_SESSION="..."')
    print('  export LEETCODE_CSRF="..."')
    print()
    print("To get the cookies:")
    print("  1. Log in to leetcode.com")
    print("  2. DevTools (F12) > Application > Cookies > leetcode.com")
    print("  3. Copy the LEETCODE_SESSION and csrftoken values")
    exit(1)

submissions_query = """
query ($offset: Int!, $limit: Int!, $slug: String) {
    submissionList(offset: $offset, limit: $limit, questionSlug: $slug) {
        hasNext
        submissions {
            id
            title
            titleSlug
            timestamp
            statusDisplay
            lang
            runtime
            memory
        }
    }
}
"""

url = "https://leetcode.com/graphql"
headers = {
    "Content-Type": "application/json",
    "Referer": f"https://leetcode.com/u/{username}/",
    "User-Agent": "Mozilla/5.0",
    "x-csrftoken": CSRF_TOKEN,
    "Cookie": f"LEETCODE_SESSION={LEETCODE_SESSION}; csrftoken={CSRF_TOKEN}",
}


def query_api(query, variables=None):
    resp = requests.post(
        url, json={"query": query, "variables": variables or {}}, headers=headers
    )
    data = resp.json()
    if "errors" in data:
        for err in data["errors"]:
            print(f"  API Error: {err['message']}")
        exit(1)
    return data["data"]


def fetch_tags_for_slugs(slugs):
    """Batch-fetch topic tags for a list of problem slugs using GraphQL aliases."""
    tag_map = {}
    for i in range(0, len(slugs), 30):
        batch = slugs[i : i + 30]
        parts = []
        for j, slug in enumerate(batch):
            parts.append(
                f'q{j}: question(titleSlug: "{slug}") {{ topicTags {{ name }} }}'
            )
        result = query_api("query { " + " ".join(parts) + " }")
        for j, slug in enumerate(batch):
            qdata = result.get(f"q{j}")
            if qdata and qdata.get("topicTags"):
                tag_map[slug] = [t["name"] for t in qdata["topicTags"]]
        print(
            f"  fetched tags for {min(i + 30, len(slugs))}/{len(slugs)} problems...",
            end="\r",
            flush=True,
        )
    print()
    return tag_map


# --- Fetch ALL submissions ---
print("Fetching all submissions...", flush=True)
all_submissions = []
offset = 0
page_size = 20
while True:
    data = query_api(
        submissions_query, {"offset": offset, "limit": page_size, "slug": ""}
    )
    batch = data["submissionList"]["submissions"]
    all_submissions.extend(batch)
    print(f"  fetched {len(all_submissions)} submissions...", end="\r", flush=True)
    if not data["submissionList"]["hasNext"] or not batch:
        break
    offset += page_size

print(f"  fetched {len(all_submissions)} total submissions.   ")

# Aggregate per problem
problems = defaultdict(lambda: {"attempts": [], "statuses": defaultdict(int)})
for sub in all_submissions:
    slug = sub["titleSlug"]
    problems[slug]["title"] = sub["title"]
    problems[slug]["attempts"].append(int(sub["timestamp"]))
    problems[slug]["statuses"][sub["statusDisplay"]] += 1

# --- Fetch tags for ALL attempted problems ---
all_slugs = list(problems.keys())
print(f"Fetching tags for {len(all_slugs)} attempted problems...", flush=True)
slug_tags = fetch_tags_for_slugs(all_slugs)

# Build accurate solve counts per tag from submission data
tag_solve_counts = defaultdict(int)
for slug, info in problems.items():
    if info["statuses"].get("Accepted", 0) > 0:
        for tag in slug_tags.get(slug, []):
            tag_solve_counts[tag] += 1

# --- Tags breakdown (from real submission data) ---
tag_wrong_counts = defaultdict(int)
tag_total_counts = defaultdict(int)
tag_struggled_problems = defaultdict(int)
for slug, info in problems.items():
    total = sum(info["statuses"].values())
    wrong = sum(c for s, c in info["statuses"].items() if s != "Accepted")
    for tag in slug_tags.get(slug, []):
        tag_total_counts[tag] += total
        if wrong > 0:
            tag_wrong_counts[tag] += wrong
            tag_struggled_problems[tag] += 1

all_tags = set(tag_solve_counts.keys()) | set(tag_wrong_counts.keys())
tag_list = []
for tag in all_tags:
    tag_list.append((tag, tag_solve_counts.get(tag, 0)))
tag_list.sort(key=lambda x: x[1], reverse=True)

print("--- Tags (solved) ---")
if tag_list:
    max_tag_len = max(len(t) for t, s in tag_list if s > 0)
    for tag, solved in tag_list:
        if solved > 0:
            print(f"  {tag:<{max_tag_len}}  {solved}")

# --- Most Wrong Submissions ---
print("\n--- Most Wrong Submissions ---")
wrong_problems = []
for slug, info in problems.items():
    wrong = sum(
        count
        for status, count in info["statuses"].items()
        if status != "Accepted"
    )
    if wrong > 0:
        total = sum(info["statuses"].values())
        accepted = info["statuses"].get("Accepted", 0)
        wrong_problems.append(
            (slug, info["title"], wrong, total, accepted, info["statuses"])
        )

wrong_problems.sort(key=lambda x: x[2], reverse=True)
top_wrong = wrong_problems[:20]
if top_wrong:
    max_title_len = max(len(t) for _, t, _, _, _, _ in top_wrong)
    max_result_len = len("UNSOLVED")
    for slug, title, wrong, total, accepted, statuses in top_wrong:
        status_str = ", ".join(
            f"{s}: {c}" for s, c in sorted(statuses.items(), key=lambda x: -x[1])
        )
        result = "solved" if accepted else "UNSOLVED"
        print(f"  {title:<{max_title_len}}  [{result:<{max_result_len}}]  {wrong:>2} wrong / {total:>2} total  ({status_str})")

# --- Unsolved Problems (attempted but never accepted) ---
unsolved = []
for slug, info in problems.items():
    if info["statuses"].get("Accepted", 0) == 0:
        total_attempts = sum(info["statuses"].values())
        unsolved.append((slug, info["title"], total_attempts, info["statuses"]))

unsolved.sort(key=lambda x: x[2], reverse=True)
print(f"\n--- Unsolved Problems ({len(unsolved)}) ---")
if unsolved:
    max_title_len = max(len(t) for _, t, _, _ in unsolved)
    for slug, title, total_attempts, statuses in unsolved:
        status_str = ", ".join(
            f"{s}: {c}" for s, c in sorted(statuses.items(), key=lambda x: -x[1])
        )
        print(f"  {title:<{max_title_len}}  {total_attempts:>2} attempts  ({status_str})")

# --- Topics to Study (by weakness) ---
# Interview importance weights based on consensus across FAANG, non-FAANG,
# new grad, and experienced prep resources (Blind 75, NeetCode 150, Grind 75, etc.)
TAG_IMPORTANCE = {
    # Tier 1 — Must Master (1.0)
    "Array": 1.0, "String": 1.0, "Hash Table": 1.0, "Two Pointers": 1.0,
    "Binary Search": 1.0, "Dynamic Programming": 1.0,
    # Tier 2 — Core (0.9)
    "Tree": 0.9, "Binary Tree": 0.9,
    "Depth-First Search": 0.9, "Breadth-First Search": 0.9, "Graph": 0.9,
    "Linked List": 0.9, "Sliding Window": 0.9, "Recursion": 0.9,
    # Tier 3 — Important (0.75)
    "Stack": 0.75, "Backtracking": 0.75, "Greedy": 0.75,
    "Heap (Priority Queue)": 0.75, "Sorting": 0.75, "Matrix": 0.75,
    "Topological Sort": 0.75,
    # Tier 4 — Moderate (0.5)
    "Monotonic Stack": 0.5, "Trie": 0.5,
    "Union-Find": 0.5, "Queue": 0.5, "Bit Manipulation": 0.5,
    "Math": 0.5, "Shortest Path": 0.5, "Design": 0.5,
    "Binary Search Tree": 0.5, "Prefix Sum": 0.5, "Counting": 0.5,
    "Ordered Set": 0.5,
    # Tier 5 — Niche (0.25)
    "Segment Tree": 0.25, "Divide and Conquer": 0.25, "Data Stream": 0.25,
    "Game Theory": 0.25, "Rolling Hash": 0.25, "Bitmask": 0.25,
    "Quickselect": 0.25, "Merge Sort": 0.25, "Doubly-Linked List": 0.25,
    "Randomized": 0.25, "Iterator": 0.25, "Brainteaser": 0.25,
}
DEFAULT_IMPORTANCE = 0.25  # unknown tags get niche weight

# Score = importance * practice_gap
#   importance    — how much this topic matters for interviews
#   practice_gap  — (1 - solved/max_solved)^1.5, steeper dropoff as you practice more
max_solved = max(tag_solve_counts.values()) if tag_solve_counts else 1
tag_scores = []
for tag in all_tags:
    importance = TAG_IMPORTANCE.get(tag, DEFAULT_IMPORTANCE)
    solved = tag_solve_counts.get(tag, 0)
    practice_gap = (1 - (solved / max_solved)) ** 1.5
    score = importance * practice_gap
    if score > 0:
        tag_scores.append((tag, score, importance, solved))

tag_scores.sort(key=lambda x: x[1], reverse=True)
top_tags = tag_scores[:15]
print("\n--- Topics to Study (by weakness) ---")
if top_tags:
    max_tag_len = max(len(t) for t, _, _, _ in top_tags)
    print(f"  {'Tag':<{max_tag_len}}  {'Score':>5}  {'Imp':>4}  Solved")
    for tag, score, importance, solved in top_tags:
        print(f"  {tag:<{max_tag_len}}  {score:>5.2f}  {importance:>4.2f}  {solved}")

# --- Overall Submission Breakdown ---
print("\n--- Overall Submission Breakdown ---")
all_statuses = defaultdict(int)
for info in problems.values():
    for status, count in info["statuses"].items():
        all_statuses[status] += count
total = sum(all_statuses.values())
sorted_statuses = sorted(all_statuses.items(), key=lambda x: -x[1])
if sorted_statuses:
    max_status_len = max(len(s) for s, _ in sorted_statuses)
    for status, count in sorted_statuses:
        pct = count / total * 100
        print(f"  {status:<{max_status_len}}  {count:>4}  ({pct:>5.1f}%)")
    print(f"  {'Total':<{max_status_len}}  {total:>4}")
