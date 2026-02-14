# LeetCode Weakness Finder

Analyzes your LeetCode submission history to find your weak spots and what to study next.

## What it does

- **Tags breakdown** — how many problems you've solved per topic (fundamental, intermediate, advanced)
- **Most wrong submissions** — problems where you failed the most, with status breakdown (Wrong Answer, TLE, Runtime Error, etc.)
- **Unsolved problems** — problems you attempted but never got Accepted, so you can revisit them
- **Topics to study** — cross-references your failed submissions with problem tags to rank which topics you should prioritize. Higher weakness score = study this first.
- **Overall submission breakdown** — acceptance rate across all your submissions

## Setup

### 1. Install dependencies

```bash
pip install requests
```

### 2. Get your LeetCode cookies

1. Log in to [leetcode.com](https://leetcode.com)
2. Open DevTools (`F12`) > **Application** > **Cookies** > `https://leetcode.com`
3. Copy the values for `LEETCODE_SESSION` and `csrftoken`

### 3. Set environment variables

```bash
export LEETCODE_USERNAME="your_username"
export LEETCODE_SESSION="your_session_cookie"
export LEETCODE_CSRF="your_csrftoken_cookie"
```

## Usage

```bash
python query.py
```

## Example output

```
--- Tags (Fundamental) ---
  Array: 79
  String: 33
  Two Pointers: 28
  ...

--- Most Wrong Submissions ---
  Merge k Sorted Lists [solved] — 12 wrong / 14 total (Wrong Answer: 7, TLE: 3, Accepted: 2)
  ...

--- Unsolved Problems (3) ---
  Pythagorean Distance Nodes in a Tree — 8 attempts (TLE: 5, Wrong Answer: 2, Runtime Error: 1)
  ...

--- Topics to Study (by weakness) ---
  Tag — weakness score | wrong submissions | struggled problems | solved
  Heap (Priority Queue) — 6.00 | 6 wrong | 4 problems | 0 solved
  Binary Search — 2.06 | 35 wrong | 11 problems | 16 solved
  ...

--- Overall Submission Breakdown ---
  Accepted: 250 (52.1%)
  Wrong Answer: 150 (31.3%)
  ...
```

## How the weakness score works

Each tag is scored using three factors:

```
score = importance * practice_gap
practice_gap = (1 - solved / max_solved) ^ 1.5
```

- **importance** — hardcoded weight (0.25–1.0) based on how often the topic appears in real SWE interviews, derived from consensus across Blind 75, NeetCode 150, Grind 75, FAANG prep guides, and community data
- **practice_gap** — `(1 - solved / max_solved)^1.5` — tags you haven't practiced much score higher, with a steeper curve so well-practiced tags drop off faster

### Importance tiers

| Tier | Weight | Topics |
|------|--------|--------|
| Must Master | 1.0 | Array, String, Hash Table, Two Pointers, Binary Search, DP |
| Core | 0.9 | Tree, Binary Tree, DFS, BFS, Graph, Linked List, Sliding Window, Recursion |
| Important | 0.75 | Stack, Backtracking, Greedy, Heap, Sorting, Matrix, Topological Sort |
| Moderate | 0.5 | Monotonic Stack, Trie, Union-Find, Bit Manipulation, Math, etc. |
| Niche | 0.25 | Segment Tree, Divide and Conquer, Game Theory, Rolling Hash, etc. |

Topics you haven't practiced but are important for interviews float to the top. Niche topics stay low even if you haven't touched them.

## Notes

- Session cookies expire periodically — if you get auth errors, grab fresh ones from your browser
- The script paginates through your entire submission history, so it may take a minute if you have a lot of submissions
- Only uses LeetCode's public GraphQL API at `https://leetcode.com/graphql`
